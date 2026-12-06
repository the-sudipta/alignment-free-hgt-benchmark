"""Feature: put the outputs of the cloud jobs into the state branch, and seal them.

Each job output folder holds results/<dataset>/<run>/ and runs.tsv (bench/run_job.py). Only
finished run folders are copied; a run folder already in the state is left unchanged.

Usage: python3 bench/collect.py <folder with the job outputs> <state checkout>
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seal import seal_all   # noqa: E402


# True when a folder is a finished run folder.
def is_finished(folder):
    return os.path.isfile(os.path.join(folder, "done.txt")) or os.path.isfile(os.path.join(folder, "failed.txt"))


# Copy the finished run folders of one job output into the state.
# Returns the (dataset, run) pairs that were copied.
def copy_runs(job_results, state_results):
    copied = set()
    for dataset in sorted(os.listdir(job_results)):
        for run in sorted(os.listdir(os.path.join(job_results, dataset))):
            src = os.path.join(job_results, dataset, run)
            dest = os.path.join(state_results, dataset, run)
            if is_finished(src) and not is_finished(dest):
                shutil.rmtree(dest, ignore_errors=True)
                shutil.copytree(src, dest)
                copied.add((dataset, run))
    return copied


# Add to the state's runs.tsv the rows of a job's runs.tsv whose run was copied (header once).
# A run already in the state keeps its single row, even when a job ran it again.
def add_rows(job_rows, state_rows, copied):
    if not os.path.isfile(job_rows):
        return
    lines = open(job_rows, encoding="utf-8").read().splitlines()
    rows = [line for line in lines[1:] if tuple(line.split("\t")[:2]) in copied]
    new = not os.path.isfile(state_rows)
    with open(state_rows, "a", encoding="utf-8", newline="\n") as f:
        for line in ([lines[0]] if new else []) + rows:
            f.write(line + "\n")


# Collect every job output, then seal the new run folders.
def collect(outputs, state):
    results = os.path.join(state, "results")
    os.makedirs(results, exist_ok=True)
    total = 0
    for job in sorted(os.listdir(outputs)):
        job_dir = os.path.join(outputs, job)
        copied = set()
        if os.path.isdir(os.path.join(job_dir, "results")):
            copied = copy_runs(os.path.join(job_dir, "results"), results)
        # Copy the new run folders first, then add only their rows.
        add_rows(os.path.join(job_dir, "runs.tsv"), os.path.join(state, "runs.tsv"), copied)
        total += len(copied)
    print(f"copied {total} run folders; sealed {seal_all(results)}")


if __name__ == "__main__":
    collect(sys.argv[1], sys.argv[2])
