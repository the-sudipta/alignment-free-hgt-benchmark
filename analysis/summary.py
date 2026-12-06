"""Feature: descriptive summaries over all datasets (medians per condition, mean ranks, failures)."""
import statistics

from load_runs import METHODS, REFERENCES
from stats import mean_ranks

CONDITIONS = ["afproject", "h000", "h010", "h020", "h040", "h060", "h080", "hw020", "hw040",
              "div005", "div020", "div050", "m15", "m60", "frag",
              "real_streptococcus", "real_staphylococcus", "real_neisseria"]


# Median nRF and nQD of every method (and reference) in every condition, with run counts.
def medians(rows):
    out = []
    for run in METHODS + ["sans_tuned"] + REFERENCES:
        for cond in CONDITIONS:
            mine = [r for r in rows if r["run"] == run and r["condition"] == cond]
            if not mine:
                continue
            nrf = [r["nrf"] for r in mine if r["nrf"] is not None]
            nqd = [r["nqd"] for r in mine if r["nqd"] is not None]
            out.append({"run": run, "condition": cond, "runs": len(mine),
                        "failed": sum(r["status"] == "failed" for r in mine),
                        "median_nrf": statistics.median(nrf) if nrf else None,
                        "median_nqd": statistics.median(nqd) if nqd else None})
    return out


# Mean ranks of the twelve methods (nRF and nQD) over the datasets that all twelve finished.
def ranks(rows, conditions=None):
    out = []
    for measure in ("nrf", "nqd"):
        values = {}
        for r in rows:
            if r["run"] in METHODS and r[measure] is not None and (conditions is None or r["condition"] in conditions):
                values.setdefault(r["dataset"], {})[r["run"]] = r[measure]
        mean, used = mean_ranks(values, METHODS)
        for m in METHODS:
            out.append({"measure": measure, "method": m, "mean_rank": mean.get(m), "datasets": len(used)})
    return out
