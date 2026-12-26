"""Feature: list the cloud jobs that still have work, for the workflow's job matrix.

A job is (dataset, group). It still has work when one of its runs has no finished run folder
(done.txt or failed.txt) in the state branch yet. Finished runs are never run again.

Usage: python3 bench/plan_jobs.py <state checkout> [<group> ...]   (every group by default; prints
       the matrix as JSON; also written to $GITHUB_OUTPUT as `matrix` and `count` when that
       variable is set)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets import all_datasets, is_simulated   # noqa: E402
from methods import GROUPS, job_runs              # noqa: E402
from run_method import REFERENCE_STEPS            # noqa: E402


# True when a run folder in the state has its finished marker.
def finished(state, dataset, run):
    folder = os.path.join(state, "results", dataset, run)
    return os.path.isfile(os.path.join(folder, "done.txt")) or os.path.isfile(os.path.join(folder, "failed.txt"))


# The run folders a job makes (the references make four).
def run_names(group, simulated):
    names = []
    for name, kind, _, _ in job_runs(group, simulated):
        if kind == "iqtree":
            names.append("iqtree_true")
        elif kind == "refs":
            names.extend(REFERENCE_STEPS)
        else:
            names.append(name)
    return names


# Every (dataset, group) with at least one unfinished run, for the given groups.
def open_jobs(state, groups=GROUPS):
    jobs = []
    for dataset in all_datasets():
        for group in groups:
            names = run_names(group, is_simulated(dataset))
            if names and not all(finished(state, dataset, n) for n in names):
                jobs.append({"dataset": dataset, "group": group})
    return jobs


# Command line.
def main():
    groups = sys.argv[2:] or GROUPS
    unknown = set(groups) - set(GROUPS)
    if unknown:
        sys.exit(f"unknown group: {', '.join(sorted(unknown))}")
    jobs = open_jobs(sys.argv[1], groups)
    matrix = {"include": jobs}
    print(json.dumps(matrix, indent=1))
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as f:
            f.write(f"matrix={json.dumps(matrix)}\ncount={len(jobs)}\n")


if __name__ == "__main__":
    main()
