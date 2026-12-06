"""Feature: the datasets of the benchmark runs and where their files are.

Simulated datasets are listed in data/manifests/datasets.tsv; real datasets (if any) in
data/manifests/real/datasets.tsv. Paths are relative to the repository folder.
"""
import csv
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMULATED_TABLE = os.path.join(REPO, "data", "manifests", "datasets.tsv")
REAL_TABLE = os.path.join(REPO, "data", "manifests", "real", "datasets.tsv")


# Read the dataset ids of one manifest table (an empty list if the table does not exist).
def read_ids(table):
    if not os.path.isfile(table):
        return []
    with open(table, encoding="utf-8") as f:
        return [row["dataset"] for row in csv.DictReader(f, delimiter="\t")]


# Every simulated dataset id.
def simulated():
    return read_ids(SIMULATED_TABLE)


# Every real dataset id.
def real():
    return read_ids(REAL_TABLE)


# Every dataset id (simulated first).
def all_datasets():
    return simulated() + real()


# True when the dataset is simulated (then its true alignment and gene boundaries are known).
def is_simulated(dataset):
    return dataset in simulated()


# The input of a dataset: one multi-FASTA file (simulated) or a folder of genomes (real).
def input_path(dataset):
    if is_simulated(dataset):
        return os.path.join("data", "raw", "simulated", dataset, "sequences.fasta")
    return os.path.join("data", "raw", "real", dataset)


# The true (simulated) or reference (real) species tree of a dataset.
def true_tree(dataset):
    if is_simulated(dataset):
        return os.path.join("data", "manifests", "trees", dataset + ".nwk")
    return os.path.join("data", "manifests", "real", "trees", dataset + ".nwk")
