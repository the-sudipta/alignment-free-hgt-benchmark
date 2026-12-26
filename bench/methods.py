"""Feature: the methods of the benchmark runs and how they are grouped into cloud jobs.

The method table is bench/config/methods.tsv. Each dataset is run by four jobs, so that no job
comes near GitHub's limit of 6 hours: one for Peafowl, one for Multi-SpaM (the two slowest
tools), one for JolyTree (its server can be closed, PROTOCOL_FOLLOWUP.md, Amendment 2) and one for
all the other tools and the alignment-based references.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "config", "methods.tsv")
OWN_JOB = ("peafowl", "multispam", "jolytree")   # methods with a job of their own
GROUPS = OWN_JOB + ("others",)


# Read the method table: a list of dicts (method, kind, default, tuned, ...).
def read_table():
    with open(TABLE, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# The runs of one method: [(run name, setting)]. A tuned setting adds a second run.
def runs_of(row):
    runs = [(row["method"], "")]
    if row["tuned"] not in ("-", row["default"]):
        runs.append((row["method"] + "_tuned", row["tuned"]))
    return runs


# The group of a method row: its own name, or 'others'.
def group_of(row):
    return row["method"] if row["method"] in OWN_JOB else "others"


# The runs of one job: [(run name, kind, method, setting)] for one group and one dataset.
# The alignment-based references run only where the true alignment is known (simulated data).
def job_runs(group, simulated):
    out = []
    for row in read_table():
        if group_of(row) != group:
            continue
        if row["kind"] != "tool" and not simulated:
            continue
        for name, setting in runs_of(row):
            out.append((name, row["kind"], row["method"], setting))
    return out
