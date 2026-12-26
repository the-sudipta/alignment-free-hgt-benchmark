"""Feature: the registered analyses E1 to E4 of the follow-up study (PROTOCOL_FOLLOWUP.md).

Usage: python analysis/followup.py <state checkout> [<manifests folder> <output folder>]
Writes to results/followup/: runs.tsv, e1_nrf.tsv (confirmatory), e1_nqd.tsv, e2_settings.tsv,
e3_references.tsv, e4_recipient.tsv
"""
import csv
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from exploratory import sister_group, tree_of                       # noqa: E402
from hypotheses import index, is_cherry                             # noqa: E402
from load_runs import METHODS, REFERENCES, rows_of_folder, write_runs  # noqa: E402
from run_analysis import write_table                                # noqa: E402
from stats import bootstrap_median, hodges_lehmann, holm            # noqa: E402
from wilcoxon_exact import wilcoxon_greater                         # noqa: E402

REPLICATES = range(1, 11)
# the pairs (highway dataset, random dataset) of every comparison
E1_PAIRS = [(f"e1_hw{h}_r{r}", f"e1_rd{h}_r{r}") for h in ("020", "040") for r in REPLICATES]
E2_PAIRS = {
    "one highway, JC": [(f"e1_hw040_r{r}", f"e1_rd040_r{r}") for r in REPLICATES],
    "three highways, JC": [(f"e2_hw3x040_r{r}", f"e1_rd040_r{r}") for r in REPLICATES],
    "one highway, GTR+G": [(f"e2_gtrhw040_r{r}", f"e2_gtrrd040_r{r}") for r in REPLICATES],
}
HIGHWAY_CONDITIONS = ("e1_hw020", "e1_hw040", "e2_hw3x040", "e2_gtrhw040")


# Highway minus random of one run (method) over a list of pairs. The stored errors have 6
# digits, so differences are rounded to 5: equal differences then stay equal (ties in the ranks).
# Returns (differences, the pairs as text, left out).
def differences(by, run, pairs, measure):
    diffs, text, left_out = [], [], 0
    for highway, rand in pairs:
        a, b = by.get((highway, run)), by.get((rand, run))
        if a and b and a[measure] is not None and b[measure] is not None:
            diffs.append(round(a[measure] - b[measure], 5))
            text.append(f"{a[measure]:.3f}-{b[measure]:.3f}")
        else:
            left_out += 1
    return diffs, text, left_out


# The descriptive numbers of a list of differences.
def describe(diffs, left_out):
    low, high = bootstrap_median(diffs)
    return {"pairs": len(diffs), "left_out": left_out,
            "higher": sum(d > 0 for d in diffs), "equal": sum(d == 0 for d in diffs), "lower": sum(d < 0 for d in diffs),
            "median_difference": statistics.median(diffs) if diffs else None,
            "ci95_low": low, "ci95_high": high, "hodges_lehmann": hodges_lehmann(diffs)}


# E1 (confirmatory for nRF): per method, one-sided exact Wilcoxon test over the 20 new pairs, Holm
# correction across the twelve methods.
def e1(by, measure="nrf"):
    out = []
    for method in METHODS:
        diffs, text, left_out = differences(by, method, E1_PAIRS, measure)
        n, w_plus, p = wilcoxon_greater(diffs)
        out.append({"method": method, **describe(diffs, left_out), "n_nonzero": n, "w_plus": w_plus, "p": p,
                    "pairs_highway_random": " ".join(text)})
    for row, p_holm in zip(out, holm([r["p"] for r in out])):
        row["p_holm"] = p_holm
        row["supported"] = "yes" if p_holm < 0.05 and (row["median_difference"] or 0) > 0 else "no"
    return out


# E2 (descriptive): the same difference at h = 0.4 in the three settings.
def e2(by):
    return [{"setting": setting, "run": run, **describe(*differences(by, run, pairs, "nrf")[::2])}
            for setting, pairs in E2_PAIRS.items() for run in METHODS + REFERENCES]


# E3 (descriptive): the E1 difference for the alignment-based references.
def e3(by):
    return [{"run": run, **describe(*differences(by, run, E1_PAIRS, "nrf")[::2])} for run in REFERENCES]


# E4 (descriptive): per condition and run, over all highways: how often the recipient and donor are
# sister leaves, and how often the donor joins the recipient's sister group (counted only where it
# is not there in the true tree).
def e4(state, manifests):
    out = []
    for condition in HIGHWAY_CONDITIONS:
        for run in METHODS + REFERENCES:
            sisters = trees = joined = countable = 0
            for r in REPLICATES:
                dataset = f"{condition}_r{r}"
                tree = tree_of(state, dataset, run)
                pair_file = os.path.join(manifests, "highway", dataset + ".tsv")
                if tree is None or not os.path.isfile(pair_file):
                    continue
                true_file = os.path.join(manifests, "trees", dataset + ".nwk")
                for pair in csv.DictReader(open(pair_file, encoding="utf-8"), delimiter="\t"):
                    recipient, donor = pair["recipient"], pair["donor"]
                    trees += 1
                    sisters += is_cherry(tree, recipient, donor)
                    if donor not in sister_group(true_file, recipient):
                        countable += 1
                        joined += donor in sister_group(tree, recipient)
            out.append({"condition": condition, "run": run, "highways": trees, "sisters": sisters,
                        "countable": countable, "donor_joined_group": joined})
    return out


def main():
    state = sys.argv[1]
    manifests = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "data", "manifests")
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(REPO, "results", "followup")
    os.makedirs(out, exist_ok=True)
    rows = rows_of_folder(os.path.join(state, "results"), followup=True)
    by = index(rows)
    write_runs(rows, os.path.join(out, "runs.tsv"))
    for name, table in (("e1_nrf", e1(by)), ("e1_nqd", e1(by, "nqd")), ("e2_settings", e2(by)),
                        ("e3_references", e3(by)), ("e4_recipient", e4(state, manifests))):
        write_table(os.path.join(out, name + ".tsv"), table)
    print(f"{len(rows)} follow-up runs analysed; tables in {out}")


if __name__ == "__main__":
    main()
