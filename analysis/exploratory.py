"""Feature: an exploratory look at where the recipient of highway transfer is placed.

This analysis was not registered. It was added after the registered results (PROTOCOL.md, D2)
were seen, and it is reported as exploratory.

D2 asks whether the recipient and the donor become sister leaves. This analysis asks a weaker
question: is the donor inside the smallest group that holds the recipient (its sister group)?
A dataset counts only when the donor is not in that group in the true species tree.

Usage: python analysis/exploratory.py <state checkout>
Writes results/analysis/x1_recipient_group.tsv
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "sim"))
from newick import parse   # noqa: E402

RUNS = ["andi", "cdmaws", "cvtree", "fswm", "jolytree", "mash", "mashtree", "multispam", "peafowl",
        "phylonium", "sans", "skmer", "iqtree_true", "caster_site", "treeqmc", "wtreeqmc"]


# The leaves of the smallest group that holds the leaf, without the leaf itself.
def sister_group(tree_file, leaf):
    tree = parse(open(tree_file, encoding="utf-8").read().strip())
    names = set(tree.leaf_names())
    best = None
    for split in tree.splits():
        for side in (set(split), names - set(split)):
            if leaf in side and len(side) > 1 and (best is None or len(side) < len(best)):
                best = side
    return best - {leaf}


# The tree file of one run folder.
def tree_of(state, dataset, run):
    name = "true_aln.treefile" if run == "iqtree_true" else "tree.nwk"
    path = os.path.join(state, "results", dataset, run, name)
    return path if os.path.isfile(path) else None


# Per run: in how many highway datasets the donor joins the recipient's sister group.
def recipient_group(state):
    counts = {run: [0, 0] for run in RUNS}
    for h in ("020", "040"):
        for r in range(1, 6):
            dataset = f"hgt_hw{h}_r{r}"
            pair_file = os.path.join(REPO, "data", "manifests", "highway", dataset + ".tsv")
            pair = list(csv.DictReader(open(pair_file, encoding="utf-8"), delimiter="\t"))[0]
            true_file = os.path.join(REPO, "data", "manifests", "trees", dataset + ".nwk")
            # Skip a dataset where the donor is already in the group in the true tree.
            if pair["donor"] in sister_group(true_file, pair["recipient"]):
                continue
            for run in RUNS:
                tree = tree_of(state, dataset, run)
                if tree is None:
                    continue
                counts[run][1] += 1
                counts[run][0] += pair["donor"] in sister_group(tree, pair["recipient"])
    return counts


# Command line.
def main():
    counts = recipient_group(sys.argv[1])
    out = os.path.join(REPO, "results", "analysis", "x1_recipient_group.tsv")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("run\tdonor_in_group\tdatasets\n")
        for run, (hits, total) in counts.items():
            f.write(f"{run}\t{hits}\t{total}\n")
    print(f"written {out}")


if __name__ == "__main__":
    main()
