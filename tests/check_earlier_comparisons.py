"""Check the copied earlier runs (earlier/runs/*.tar.gz):

1. every run folder still matches its original SHA-256 seal (files.sha256);
2. for every finished evaluation run that stored a comparison table, metrics/compare_trees.py
   gives exactly the same table.

Usage: python tests/check_earlier_comparisons.py   (writes results/check_earlier_comparisons.tsv)
"""
import glob
import os
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "bench"))
sys.path.insert(0, os.path.join(REPO, "metrics"))
from compare_trees import comparison_table   # noqa: E402
from seal import check_all                    # noqa: E402

AFPROJECT = {"fish_mito", "ecoli", "ecoli_shigella_hgt", "yersinia_hgt"}


# The reference tree of an earlier dataset (copied in earlier/data/).
def reference(dataset):
    data = os.path.join(REPO, "earlier", "data")
    if dataset.startswith("sim_hgt_"):
        return os.path.join(data, "references", "sim_hgt.nwk")
    if dataset in AFPROJECT:
        return os.path.join(data, "references", dataset + ".nwk")
    return os.path.join(data, "manifests", "trees", dataset + ".nwk")


# Unpack every archive of earlier/runs into one folder.
def unpack_all(folder):
    for archive in sorted(glob.glob(os.path.join(REPO, "earlier", "runs", "*.tar.gz"))):
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")


# Recompute every stored comparison of an evaluation run. Returns rows (dataset, run, result).
def compare_all(folder):
    rows = []
    for dataset in sorted(os.listdir(folder)):
        if dataset in ("tuning", "speed"):
            continue
        for run in sorted(os.listdir(os.path.join(folder, dataset))):
            run_dir = os.path.join(folder, dataset, run)
            stored = os.path.join(run_dir, "comparison.tsv")
            if not (os.path.isfile(os.path.join(run_dir, "done.txt")) and os.path.isfile(stored)):
                continue
            mine = comparison_table(os.path.join(run_dir, "tree.nwk"), reference(dataset))
            rows.append((dataset, run, "equal" if mine == open(stored, encoding="utf-8").read() else "DIFFERENT"))
    return rows


def main():
    folder = tempfile.mkdtemp()
    unpack_all(folder)
    bad_seals = check_all(folder)
    rows = compare_all(folder)
    out = os.path.join(REPO, "results", "check_earlier_comparisons.tsv")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("dataset\trun\tresult\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    differ = sum(r[2] != "equal" for r in rows)
    print(f"seals: {len(bad_seals)} runs differ from their seal")
    print(f"comparisons: {len(rows) - differ} equal, {differ} different")
    sys.exit(1 if bad_seals or differ else 0)


if __name__ == "__main__":
    main()
