"""Feature: run one method on one dataset and record the result in a run folder.

A run folder ends with a marker: done.txt (a tree was made and compared with the true tree) or
failed.txt (with the reason). Every run is timed with GNU time (wall time, peak memory).
The commands of the methods are in bench/tools/bench_tools.sh and bench/tools/bench_refs.sh.
"""
import os
import shutil
import subprocess
import time

from datasets import REPO, input_path, true_tree

TOOLS = os.path.join(REPO, "bench", "tools")
TOOL_LIMIT_MINUTES = 330          # 5 h 30 min per run, as in the earlier benchmark
REFERENCE_STEPS = ("fasttree_genes", "caster_site", "treeqmc", "wtreeqmc")


# Write a small text file (and its folder).
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


# Run a command under GNU time and a time limit.
# Returns (exit code, seconds, peak memory in MB, whether the limit was reached).
def run_timed(command, limit_minutes, time_file, log_file, cwd=None, env=None):
    full = ["/usr/bin/time", "-v", "-o", time_file, "timeout", "-k", "60", f"{limit_minutes}m"] + command
    start = time.time()
    with open(log_file, "a", encoding="utf-8") as log:
        code = subprocess.call(full, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                               env={**os.environ, **(env or {})})
    seconds = int(round(time.time() - start))
    peak = "NA"
    try:
        for line in open(time_file, encoding="utf-8"):
            if "Maximum resident set size" in line:
                peak = str(int(line.split(":")[1]) // 1024)
    except (OSError, ValueError):
        pass
    return code, seconds, peak, code in (124, 137)


# Compare a tree in a run folder with the true tree; writes comparison.tsv.
# Returns True when the comparison worked.
def compare(folder, dataset, tree_name="tree.nwk"):
    script = os.path.join(REPO, "metrics", "compare_trees.py")
    with open(os.path.join(folder, "comparison.tsv"), "w", encoding="utf-8") as out, \
         open(os.path.join(folder, "comparison_error.txt"), "w", encoding="utf-8") as err:
        subprocess.call(["python3", script, "--tree", os.path.join(folder, tree_name),
                         "--reference", os.path.join(REPO, true_tree(dataset))], stdout=out, stderr=err)
    return os.path.getsize(os.path.join(folder, "comparison_error.txt")) == 0


# Finish a run folder: done.txt if the tree exists and could be compared, otherwise failed.txt.
def finish(folder, dataset, tree_name, code, timed_out):
    tree = os.path.join(folder, tree_name)
    if timed_out:
        write(os.path.join(folder, "failed.txt"), f"not run (time): reached the limit of {TOOL_LIMIT_MINUTES} minutes")
        return "failed"
    if os.path.isfile(tree) and os.path.getsize(tree) and compare(folder, dataset, tree_name):
        write(os.path.join(folder, "done.txt"), f"tree={tree_name}")
        return "done"
    reason = "tree not comparable with the true tree, see comparison_error.txt" if os.path.isfile(tree) else "see run.log"
    write(os.path.join(folder, "failed.txt"), f"exit {code}; {reason}")
    return "failed"


# An alignment-free tool (bench_tools.sh), with its default or a tuned setting.
def run_tool(method, setting, dataset, folder, threads, scratch):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    command = ["bash", os.path.join(TOOLS, "bench_tools.sh"), method,
               os.path.join(REPO, input_path(dataset)), folder] + ([setting] if setting else [])
    env = {"BENCH_THREADS": str(threads), "BENCH_LIMIT": f"{TOOL_LIMIT_MINUTES}m", "BENCH_SCRATCH": scratch}
    code, seconds, peak, timed_out = run_timed(command, TOOL_LIMIT_MINUTES, os.path.join(folder, "time.txt"),
                                               os.path.join(folder, "run.log"), env=env)
    return finish(folder, dataset, "tree.nwk", code, timed_out), seconds, peak


# IQ-TREE 2 with ModelFinder on the true genome alignment (simulated data only).
def run_iqtree(dataset, folder, threads):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    alignment = os.path.join(REPO, input_path(dataset))
    command = ["iqtree2", "-s", alignment, "-m", "MFP", "-nt", str(threads), "-seed", "1",
               "--prefix", "true_aln", "-redo"]
    code, seconds, peak, timed_out = run_timed(command, 330, os.path.join(folder, "time.txt"),
                                               os.path.join(folder, "iqtree.out.txt"), cwd=folder)
    for ext in ("ckp.gz", "mldist", "model.gz", "bionj", "uniqueseq.phy"):
        if os.path.exists(os.path.join(folder, "true_aln." + ext)):
            os.remove(os.path.join(folder, "true_aln." + ext))
    return finish(folder, dataset, "true_aln.treefile", code, timed_out), seconds, peak


# The alignment-based references of bench_refs.sh (FastTree gene trees, CASTER-site, TREE-QMC and
# weighted TREE-QMC) on one dataset. bench_refs.sh works in a repository-like folder, so it
# gets a private one whose data/ is a link. Returns {step: outcome}.
def run_references(dataset, out_root, threads, scratch):
    root = os.path.join(scratch, "refs_root_" + dataset)
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "results", "benchmark"))
    os.symlink(os.path.join(REPO, "data"), os.path.join(root, "data"))
    env = {"BENCH_ROOT": root, "BENCH_THREADS": str(threads), "BENCH_SCRATCH": scratch,
           "BENCH_REFS_DATASETS": dataset}
    run_timed(["bash", os.path.join(TOOLS, "bench_refs.sh")], 330, os.path.join(scratch, "refs_time.txt"),
              os.path.join(scratch, "refs.log"), env=env)
    outcomes = {}
    for step in REFERENCE_STEPS:
        src = os.path.join(root, "results", "benchmark", dataset, step)
        dest = os.path.join(out_root, dataset, step)
        if not os.path.isdir(src):
            continue
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(src, dest)
        if step != "fasttree_genes" and os.path.isfile(os.path.join(dest, "done.txt")):
            compare(dest, dataset)
        outcomes[step] = "done" if os.path.isfile(os.path.join(dest, "done.txt")) else "failed"
    runs_file = os.path.join(root, "results", "benchmark", "runs.tsv")
    return outcomes, runs_file
