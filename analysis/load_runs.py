"""Feature: read every finished run into one table.

Sources:
  earlier/runs/*.tar.gz   the reused runs of the earlier benchmark (copied, sealed)
  <state>/results/        the new runs (branch `state`)
Each row: dataset, condition, run, status, nrf, nqd, seconds. Runs without a stored comparison
(the earlier alignment-based references) are compared here with metrics/compare_trees.py.
"""
import csv
import glob
import os
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "metrics"))
from compare_trees import comparison_table   # noqa: E402

METHODS = ["andi", "cdmaws", "cvtree", "fswm", "jolytree", "mash", "mashtree", "multispam", "peafowl",
           "phylonium", "sans", "skmer"]
REFERENCES = ["iqtree_true", "caster_site", "treeqmc", "wtreeqmc"]
EXTRA = ["sans_tuned"]
AFPROJECT = ["fish_mito", "ecoli", "ecoli_shigella_hgt", "yersinia_hgt", "sim_hgt_0", "sim_hgt_250",
             "sim_hgt_500", "sim_hgt_750", "sim_hgt_1000"]
FOLLOWUP = ("e1_", "e2_")      # datasets of PROTOCOL_FOLLOWUP.md, analysed by analysis/followup.py only


# The condition (group of datasets) of a dataset id.
def condition(dataset):
    if dataset in AFPROJECT:
        return "afproject"
    if dataset.startswith(FOLLOWUP):
        return dataset[3:].rsplit("_r", 1)[0]          # e1_rd020_r1 -> rd020
    if dataset.startswith("real_"):
        return dataset
    if dataset.startswith("hgt_"):
        return dataset[4:].rsplit("_r", 1)[0]          # h000 ... h080, hw020, hw040
    return dataset[3:].rsplit("_r", 1)[0]              # bm_div005_r1 -> div005, m15, m60, frag


# The true or reference tree of a dataset.
def true_tree(dataset):
    if dataset.startswith("real_"):
        return os.path.join(REPO, "data", "manifests", "real", "trees", dataset + ".nwk")
    if dataset.startswith(("hgt_hw", "hgt_h060", "hgt_h080") + FOLLOWUP):
        return os.path.join(REPO, "data", "manifests", "trees", dataset + ".nwk")
    earlier = os.path.join(REPO, "earlier", "data")
    if dataset.startswith("sim_hgt_"):
        return os.path.join(earlier, "references", "sim_hgt.nwk")
    if dataset in AFPROJECT:
        return os.path.join(earlier, "references", dataset + ".nwk")
    return os.path.join(earlier, "manifests", "trees", dataset + ".nwk")


# nRF and nQD from a comparison table (text).
def read_comparison(text):
    values = {}
    for line in text.splitlines()[1:]:
        parts = line.split("\t")
        values[parts[0]] = float(parts[1])
    return values.get("nRF"), values.get("nQD")


# One row for one run folder.
def row_of(dataset, run, folder):
    if os.path.isfile(os.path.join(folder, "done.txt")):
        stored = os.path.join(folder, "comparison.tsv")
        if os.path.isfile(stored) and os.path.getsize(stored):
            text = open(stored, encoding="utf-8").read()
        else:
            name = "true_aln.treefile" if run == "iqtree_true" else "tree.nwk"
            text = comparison_table(os.path.join(folder, name), true_tree(dataset))
        nrf, nqd = read_comparison(text)
        status = "done"
    else:
        nrf = nqd = None
        status = "failed"
    return {"dataset": dataset, "condition": condition(dataset), "run": run, "status": status,
            "nrf": nrf, "nqd": nqd}


# Every run folder below results/<dataset>/<run>/ of one folder: those of the first study, or
# (followup=True) those of the follow-up study. The two are never mixed.
def rows_of_folder(results, followup=False):
    rows = []
    for dataset in sorted(os.listdir(results)):
        if dataset.startswith(FOLLOWUP) != followup:
            continue
        if dataset in ("tuning", "speed") or not os.path.isdir(os.path.join(results, dataset)):
            continue
        for run in sorted(os.listdir(os.path.join(results, dataset))):
            if run in METHODS + REFERENCES + EXTRA:
                folder = os.path.join(results, dataset, run)
                if os.path.isfile(os.path.join(folder, "done.txt")) or os.path.isfile(os.path.join(folder, "failed.txt")):
                    rows.append(row_of(dataset, run, folder))
    return rows


# Unpack the earlier runs into a folder (once).
def unpack_earlier(folder):
    if not os.path.isdir(folder):
        os.makedirs(folder)
        for archive in sorted(glob.glob(os.path.join(REPO, "earlier", "runs", "*.tar.gz"))):
            with tarfile.open(archive) as tar:
                tar.extractall(folder, filter="data")
    return folder


# Every finished run, earlier and new.
def all_runs(state, work):
    earlier = unpack_earlier(os.path.join(work, "earlier_runs"))
    rows = rows_of_folder(earlier)
    rows += rows_of_folder(os.path.join(state, "results"))
    return rows


# Write the table of all runs.
def write_runs(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dataset", "condition", "run", "status", "nrf", "nqd"],
                           delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "nrf": "" if r["nrf"] is None else f"{r['nrf']:.6f}",
                        "nqd": "" if r["nqd"] is None else f"{r['nqd']:.6f}"})
