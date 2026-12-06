"""Feature: copy the reused material of our earlier benchmark into this repository, unchanged.

Copies, from a checkout of the earlier study's repository:
  * the pre-registration text                      -> earlier/PREREGISTRATION.md
  * the data manifests and reference trees          -> earlier/data/
  * the sealed run folders of the twelve independent methods, of SANS tuned, of the IQ-TREE
    reference and of the alignment-based references (evaluation, tuning and speed runs), one
    archive per dataset                             -> earlier/runs/<dataset>.tar.gz
  * their rows of the run tables                    -> earlier/runs/runs.tsv, hosts.tsv
  * the input check of the cloud runs               -> earlier/data/input_check.tsv
Runs of the authors' own methods (Q-MAWS, ML-MAWS) and their checks are not copied.

Usage: python earlier/copy_earlier.py <earlier repository> <sealed state ref>
"""
import csv
import io
import os
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = {"andi", "cdmaws", "cvtree", "fswm", "jolytree", "mash", "mashtree", "multispam", "peafowl",
        "phylonium", "sans", "sans_tuned", "skmer", "iqtree_true", "fasttree_genes", "caster_site",
        "treeqmc", "wtreeqmc"}
TOOL_PREFIXES = tuple(m + "_" for m in KEEP) + tuple(KEEP)


# Run git in the earlier repository and return its output (bytes).
def git(old, *args):
    return subprocess.run(["git", "-C", old, *args], capture_output=True, check=True).stdout


# Every file path of the sealed state under results/benchmark/.
def state_files(old, ref):
    return git(old, "ls-tree", "-r", "--name-only", ref, "results/benchmark/").decode().splitlines()


# True when a run folder belongs to a method that is copied.
def keep_run(parts):
    section = parts[2]
    if section == "tuning":            # results/benchmark/tuning/<tool>_<value>/<dataset>/...
        return parts[3].rsplit("_", 1)[0] in KEEP
    if section == "speed":             # results/benchmark/speed/<dataset>/<tool>/...
        return parts[4] in KEEP
    return len(parts) > 4 and parts[3] in KEEP   # results/benchmark/<dataset>/<method>/...


# Group the copied run folders into one archive per top-level folder (dataset, tuning or speed).
# A run folder is results/benchmark/<dataset>/<method>, tuning/<tool>_<value>/<dataset> or
# speed/<dataset>/<tool>.
def group_files(files):
    groups = {}
    for path in files:
        parts = path.split("/")
        if len(parts) < 5 or parts[2] in ("summary", "verify", "dependence", "w2c1000", "smoke", "inputs"):
            continue
        if keep_run(parts):
            depth = 5 if parts[2] in ("tuning", "speed") else 4
            folder = "/".join(parts[:depth])
            groups.setdefault(parts[2], set()).add(folder)
    return {name: sorted(folders) for name, folders in groups.items()}


# Write one archive with the files of one group, read straight from the sealed state.
def write_archive(old, ref, name, paths, folder):
    data = git(old, "archive", "--format=tar", ref, *paths)
    target = os.path.join(folder, name + ".tar.gz")
    with tarfile.open(fileobj=io.BytesIO(data)) as src, tarfile.open(target, "w:gz") as dst:
        for member in src.getmembers():
            if member.isfile():
                member.name = member.name[len("results/benchmark/"):]
                dst.addfile(member, src.extractfile(member))
    return target


# Copy the rows of runs.tsv and hosts.tsv that belong to copied runs.
def copy_rows(old, ref, folder):
    for name, column in (("runs.tsv", "method"), ("hosts.tsv", "task")):
        text = git(old, "show", f"{ref}:results/benchmark/{name}").decode()
        rows = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
        def wanted(r):
            value = r[column]
            if column == "task":
                parts = ("results/benchmark/" + value).split("/")
                return len(parts) > 3 and parts[2] not in ("smoke", "verify", "dependence", "w2c1000") and keep_run(parts + [""])
            return value.split("_")[0] in {m.split("_")[0] for m in KEEP} and not value.startswith(("qmaws", "ml_maws"))
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(r for r in rows if wanted(r))


# Copy one file or folder of the earlier repository's working tree.
def copy_path(old, rel, dest):
    src = os.path.join(old, rel)
    if os.path.isdir(src):
        shutil.copytree(src, dest, dirs_exist_ok=True)
    else:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)


def main():
    old, ref = sys.argv[1], sys.argv[2]
    runs = os.path.join(HERE, "runs")
    os.makedirs(runs, exist_ok=True)
    groups = group_files(state_files(old, ref))
    for name in sorted(groups):
        path = write_archive(old, ref, name, groups[name], runs)
        print(f"{name}: {len(groups[name])} files -> {os.path.basename(path)}", flush=True)
    copy_rows(old, ref, runs)
    copy_path(old, "docs/PREREGISTRATION.md", os.path.join(HERE, "PREREGISTRATION.md"))
    copy_path(old, "data/manifests/simulated", os.path.join(HERE, "data", "manifests"))
    copy_path(old, "data/references", os.path.join(HERE, "data", "references"))
    check = git(old, "show", f"{ref}:results/benchmark/inputs/hash_check.tsv")
    with open(os.path.join(HERE, "data", "input_check.tsv"), "wb") as f:
        f.write(check)
    chosen = git(old, "show", f"{ref}:results/benchmark/tuning/chosen.tsv")
    with open(os.path.join(runs, "tuning_chosen.tsv"), "wb") as f:
        f.write(chosen)


if __name__ == "__main__":
    main()
