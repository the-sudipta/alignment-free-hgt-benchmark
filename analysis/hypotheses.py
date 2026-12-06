"""Feature: the pre-registered analyses D1 to D4 (PROTOCOL.md, Section 6 and Amendment 1).

Each function takes the table of all runs (load_runs.all_runs) and returns rows for a table.
"""
import csv
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "sim"))
from load_runs import METHODS                                                    # noqa: E402
from newick import parse                                                         # noqa: E402
from stats import bootstrap_median, hodges_lehmann, holm, kendall_tau, wilcoxon_greater  # noqa: E402

LEVELS = {"h000": 0.0, "h010": 0.1, "h020": 0.2, "h040": 0.4, "h060": 0.6, "h080": 0.8}


# {(dataset, run): row} for quick look-up.
def index(rows):
    return {(r["dataset"], r["run"]): r for r in rows}


# Round a number for a table ('' for a missing value).
def fmt(x, digits=4):
    return "" if x is None or x != x else f"{x:.{digits}f}"


# D1 (confirmatory): per method, highway minus random nRF over the ten pairs
# (hgt_hw020_r<r>, hgt_h020_r<r>) and (hgt_hw040_r<r>, hgt_h040_r<r>); one-sided exact Wilcoxon,
# Holm across the twelve methods. `measure` is "nrf" (primary) or "nqd" (secondary).
def d1(rows, measure="nrf"):
    by = index(rows)
    results = []
    for method in METHODS:
        diffs, pairs, left_out = [], [], 0
        for h in ("020", "040"):
            for r in range(1, 6):
                hw = by.get((f"hgt_hw{h}_r{r}", method))
                rd = by.get((f"hgt_h{h}_r{r}", method))
                if hw and rd and hw[measure] is not None and rd[measure] is not None:
                    diffs.append(hw[measure] - rd[measure])
                    pairs.append(f"{hw[measure]:.3f}-{rd[measure]:.3f}")
                else:
                    left_out += 1
        n, w_plus, p = wilcoxon_greater(diffs)
        low, high = bootstrap_median(diffs)
        results.append({"method": method, "pairs": len(diffs), "left_out_failed": left_out, "n_nonzero": n,
                        "median_difference": statistics.median(diffs) if diffs else None,
                        "ci95_low": low, "ci95_high": high, "hodges_lehmann": hodges_lehmann(diffs),
                        "w_plus": w_plus, "p": p, "pairs_highway_random": " ".join(pairs)})
    for r, p_holm in zip(results, holm([r["p"] for r in results])):
        r["p_holm"] = p_holm
        r["supported"] = "yes" if p_holm < 0.05 and (r["median_difference"] or 0) > 0 else "no"
    return results


# True when leaves a and b are sister leaves (a cherry) in a tree file.
def is_cherry(tree_file, a, b):
    tree = parse(open(tree_file, encoding="utf-8").read().strip())
    names = sorted(tree.leaf_names())
    pair = tuple(sorted((a, b)))
    other = tuple(x for x in names if x not in pair)
    splits = set(tree.splits())
    return pair in splits or other in splits


# D2 (descriptive): per method and h, the share of highway datasets with donor attraction.
def d2(rows, state):
    by = index(rows)
    out = []
    for method in METHODS:
        for h in ("020", "040"):
            hits = total = 0
            for r in range(1, 6):
                ds = f"hgt_hw{h}_r{r}"
                run = by.get((ds, method))
                if not run or run["status"] != "done":
                    continue
                pair = list(csv.DictReader(open(os.path.join(REPO, "data", "manifests", "highway", ds + ".tsv"),
                                                encoding="utf-8"), delimiter="\t"))[0]
                tree = os.path.join(state, "results", ds, method, "tree.nwk")
                total += 1
                hits += is_cherry(tree, pair["recipient"], pair["donor"])
            out.append({"method": method, "h": f"0.{h[1]}", "datasets": total, "donor_attraction": hits,
                        "share": hits / total if total else None})
    return out


# D3 (descriptive): random transfer from h = 0 to 0.8. Per method: median nRF and bootstrap
# interval at every level, and Kendall's tau between h and nRF over the datasets.
def d3(rows):
    out = []
    for method in METHODS:
        xs, ys, row = [], [], {"method": method}
        for level, h in LEVELS.items():
            values = [r["nrf"] for r in rows if r["run"] == method and r["condition"] == level and r["nrf"] is not None]
            low, high = bootstrap_median(values)
            row[f"median_{level}"] = statistics.median(values) if values else None
            row[f"ci_{level}"] = f"{fmt(low, 3)} to {fmt(high, 3)}"
            xs += [h] * len(values)
            ys += values
        row["kendall_tau"] = kendall_tau(xs, ys)
        row["datasets"] = len(xs)
        out.append(row)
    return out


# D4 (descriptive): per method and real dataset, nRF, nQD or the failure.
def d4(rows):
    return [{"dataset": r["dataset"], "method": r["run"], "status": r["status"],
             "nrf": r["nrf"], "nqd": r["nqd"]}
            for r in rows if r["condition"].startswith("real_") and r["run"] in METHODS + ["sans_tuned"]]
