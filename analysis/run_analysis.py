"""Feature: run the whole analysis and write its tables to results/analysis/.

Usage: python analysis/run_analysis.py <state checkout> <work folder>
Writes: runs.tsv, d1_nrf.tsv (confirmatory), d1_nqd.tsv, d2_donor_attraction.tsv,
        d3_random_series.tsv, d4_real.tsv, medians.tsv, ranks_all.tsv
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from hypotheses import d1, d2, d3, d4      # noqa: E402
from load_runs import all_runs, write_runs  # noqa: E402
from summary import medians, ranks          # noqa: E402


# Write a list of dicts as a TSV table (numbers rounded to 6 decimals).
def write_table(path, rows):
    if not rows:
        open(path, "w").close()
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) and v == v else ("" if v is None else v))
                        for k, v in r.items()})


def main():
    state, work = sys.argv[1], sys.argv[2]
    out = os.path.join(REPO, "results", "analysis")
    os.makedirs(out, exist_ok=True)
    rows = all_runs(state, work)                       # every finished run, earlier and new
    write_runs(rows, os.path.join(out, "runs.tsv"))
    write_table(os.path.join(out, "d1_nrf.tsv"), d1(rows, "nrf"))      # confirmatory
    write_table(os.path.join(out, "d1_nqd.tsv"), d1(rows, "nqd"))      # secondary
    write_table(os.path.join(out, "d2_donor_attraction.tsv"), d2(rows, state))
    write_table(os.path.join(out, "d3_random_series.tsv"), d3(rows))
    write_table(os.path.join(out, "d4_real.tsv"), d4(rows))
    write_table(os.path.join(out, "medians.tsv"), medians(rows))
    write_table(os.path.join(out, "ranks_all.tsv"), ranks(rows))
    print(f"{len(rows)} runs analysed; tables in {out}")


if __name__ == "__main__":
    main()
