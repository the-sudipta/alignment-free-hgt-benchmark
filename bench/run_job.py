"""Feature: one cloud job - run one group of methods on one dataset.

Writes into the output folder:
  results/<dataset>/<run>/   one run folder per run (tree, comparison, logs, marker)
  runs.tsv                   one row per run: dataset, run, outcome, seconds, peak memory, computer

Usage: python3 bench/run_job.py --dataset hgt_hw020_r1 --group others --out <folder> --scratch <folder>
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import host                                                    # noqa: E402
from datasets import is_simulated                              # noqa: E402
from methods import GROUPS, job_runs                           # noqa: E402
from run_method import run_iqtree, run_references, run_tool    # noqa: E402

COLUMNS = ["dataset", "run", "outcome", "seconds", "peak_mb", "cpu_model", "cores", "memory_gb", "image"]


# Append rows (dicts) to runs.tsv, writing the header the first time.
def add_rows(path, rows):
    new = not os.path.isfile(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        if new:
            writer.writeheader()
        writer.writerows(rows)


# Rows of the references from the runs.tsv that bench_refs.sh writes (seconds and memory per step).
def reference_rows(dataset, outcomes, runs_file, computer):
    times = {}
    if os.path.isfile(runs_file):
        for line in open(runs_file, encoding="utf-8"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6 and parts[0] == dataset:
                times[parts[1]] = (parts[4], parts[5])
    return [{"dataset": dataset, "run": step, "outcome": outcome,
             "seconds": times.get(step, ("NA", "NA"))[0], "peak_mb": times.get(step, ("NA", "NA"))[1], **computer}
            for step, outcome in outcomes.items()]


# Run every run of the job, one after another, and record each one.
def run_job(dataset, group, out, scratch):
    os.makedirs(scratch, exist_ok=True)
    results = os.path.join(out, "results")
    rows_file = os.path.join(out, "runs.tsv")
    computer = host.describe()
    threads = os.cpu_count() or 1
    for name, kind, method, setting in job_runs(group, is_simulated(dataset)):
        print(f"{dataset} / {name}: start", flush=True)
        folder = os.path.join(results, dataset, name)
        if kind == "tool":
            outcome, seconds, peak = run_tool(method, setting, dataset, folder, threads, scratch)
            rows = [{"dataset": dataset, "run": name, "outcome": outcome, "seconds": seconds, "peak_mb": peak, **computer}]
        elif kind == "iqtree":
            outcome, seconds, peak = run_iqtree(dataset, os.path.join(results, dataset, "iqtree_true"), threads)
            rows = [{"dataset": dataset, "run": "iqtree_true", "outcome": outcome, "seconds": seconds, "peak_mb": peak, **computer}]
        else:   # the references of bench_refs.sh
            outcomes, runs_file = run_references(dataset, results, threads, scratch)
            rows = reference_rows(dataset, outcomes, runs_file, computer)
        add_rows(rows_file, rows)
        for r in rows:
            print(f"{dataset} / {r['run']}: {r['outcome']} ({r['seconds']} s)", flush=True)


# Command line.
def main():
    a = argparse.ArgumentParser(description="Run one group of methods on one dataset.")
    a.add_argument("--dataset", required=True)
    a.add_argument("--group", choices=GROUPS, required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--scratch", required=True)
    o = a.parse_args()
    run_job(o.dataset, o.group, o.out, o.scratch)


if __name__ == "__main__":
    main()
