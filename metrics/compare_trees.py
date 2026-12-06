"""Feature: compare an estimated tree with the true (or reference) species tree.

Writes a small table (metric, value, detail) with nRF, nQD and MSD, in the same layout and
rounding as the comparison tables of the earlier benchmark (tests/check_earlier_comparisons.py
checks this on every reused run).

Usage: python metrics/compare_trees.py --tree estimate.nwk --reference true.nwk > comparison.tsv
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sim"))
sys.path.insert(0, HERE)
from newick import parse               # noqa: E402
from tree_distances import msd, nqd, nrf  # noqa: E402


# Read one tree from a file.
def read_tree(path):
    with open(path, encoding="utf-8") as f:
        return parse(f.read().strip())


# The comparison table of two tree files, as text.
def comparison_table(tree_file, reference_file):
    tree, reference = read_tree(tree_file), read_tree(reference_file)
    m = len(tree.leaf_names())
    rf_differ, rf_value, rf_total = nrf(tree, reference)
    qd_differ, qd_compared, qd_unresolved, qd_value = nqd(tree, reference)
    lines = ["metric\tvalue\tdetail",
             f"nRF\t{rf_value:.6f}\t{rf_differ} of {rf_total} splits differ",
             f"nQD\t{qd_value:.6f}\t{qd_differ} of {qd_compared} quartets differ; "
             f"{qd_unresolved} unresolved in the reference left out",
             f"MSD\t{msd(tree, reference)}\traw matching split distance for {m} taxa (not normalised)"]
    return "\n".join(lines) + "\n"


# Command line: print the table, or an error message with exit code 1.
def main():
    a = argparse.ArgumentParser(description="nRF, nQD and MSD of a tree against a reference tree.")
    a.add_argument("--tree", required=True)
    a.add_argument("--reference", required=True)
    o = a.parse_args()
    try:
        sys.stdout.write(comparison_table(o.tree, o.reference))
    except (OSError, ValueError, KeyError) as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
