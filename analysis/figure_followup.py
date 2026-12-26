"""Feature: draw the figure of the follow-up study (E1 and E2) as SVG, in the style of figures.py.

Usage: python analysis/figure_followup.py <results/followup folder> <output folder>
(A) every pair of E1: highway minus random nRF; the area of a dot grows with the number of pairs.
(B) median difference at h = 0.4 in the three settings of E2, with the pairs that got worse and better.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import C1, C2, C3, GRID, INK, INK2, MUTED, NAME, REFERENCES   # noqa: E402
from figures import box, dot, ink_on, line, num, ramp, read, save, text   # noqa: E402

SETTINGS = [("one highway, JC", "one highway", "JC"), ("three highways, JC", "three highways", "JC"),
            ("one highway, GTR+G", "one highway", "GTR+G")]
TOP, ROW = 52, 21


# Differences of one E1 row, split by h: the first ten pairs have h = 0.2, the last ten h = 0.4.
def by_level(row):
    pairs = [tuple(float(x) for x in p.split("-")) for p in row["pairs_highway_random"].split()]
    diffs = [round(a - b, 3) for a, b in pairs]
    return diffs[:10], diffs[10:]


# Panel A: one row per method, sorted by the adjusted p value.
def panel_pairs(rows):
    x0, x1, low, high = 88, 330, -0.15, 0.30
    X = lambda v: x0 + (v - low) / (high - low) * (x1 - x0)
    bottom = TOP + ROW * len(rows) - 8
    b = [text(8, 18, "A", 12, INK, weight="bold"), text(26, 18, "Highway minus random, 20 new pairs", 10, INK, weight="bold")]
    for v in (-0.1, 0, 0.1, 0.2, 0.3):
        b += [line(X(v), TOP - 12, X(v), bottom, INK2 if v == 0 else GRID), text(X(v), bottom + 13, f"{v:g}", 8, MUTED, "middle")]
    b += [text((x0 + x1) / 2, bottom + 27, "difference in nRF", 9, INK2, "middle"),
          text(x1 + 12, TOP - 18, "Holm p", 8, INK2), text(x1 + 56, TOP - 18, "confirmed", 8, INK2)]
    for i, r in enumerate(rows):
        y = TOP + i * ROW
        b.append(text(x0 - 8, y + 3, NAME[r["method"]], 9, INK, "end"))
        for k, (diffs, color) in enumerate(zip(by_level(r), (C3, C2))):
            for v, n in sorted(collections.Counter(diffs).items()):
                b.append(dot(X(v), y - 4 + 8 * k, color, round(1.9 * n ** 0.5 + 0.8, 1)))
        b += [f"<rect x='{X(num(r['median_difference'])) - 1.25:.1f}' y='{y - 9:.1f}' width='2.5' height='18' fill='{INK}'/>",
              text(x1 + 12, y + 3, f"{num(r['p_holm']):.4f}" if num(r["p_holm"]) < 0.001 else f"{num(r['p_holm']):.3f}", 8.5, INK2),
              text(x1 + 56, y + 3, r["supported"], 8.5, INK if r["supported"] == "yes" else MUTED,
                   weight="bold" if r["supported"] == "yes" else "normal")]
    ly = bottom + 44
    b += [dot(x0, ly - 3, C3), text(x0 + 8, ly, "h = 0.2", 8), dot(x0 + 58, ly - 3, C2), text(x0 + 66, ly, "h = 0.4", 8),
          f"<rect x='{x0 + 116}' y='{ly - 9}' width='2.5' height='11' fill='{INK}'/>", text(x0 + 123, ly, "median of 20 pairs", 8)]
    return b


# Panel B: one cell per run and setting; colour = median difference, text = median and pairs worse/better.
def panel_settings(rows, methods):
    value = {(r["setting"], r["run"]): r for r in rows}
    x0, cw, rh = 545, 78, (ROW * 12 - 6) / 16
    b = [text(452, 18, "B", 12, INK, weight="bold"), text(470, 18, "Median difference at h = 0.4 (pairs worse / better)", 10, INK, weight="bold")]
    for j, (_, first, second) in enumerate(SETTINGS):
        b += [text(x0 + (j + 0.5) * cw, TOP - 23, first, 8, INK2, "middle"), text(x0 + (j + 0.5) * cw, TOP - 14, second, 8, INK2, "middle")]
    for i, m in enumerate(methods + REFERENCES):
        y = TOP - 9 + i * rh + (6 if i >= len(methods) else 0)
        b.append(text(x0 - 6, y + rh / 2 + 3, NAME[m], 8.5, INK, "end"))
        for j, (setting, _, _) in enumerate(SETTINGS):
            r = value[(setting, m)]
            v = num(r["median_difference"])
            fill = ramp(v, 0.2)
            label = "0" if v == 0 else f"{v:.3f}"
            b += [box(x0 + j * cw + 1, y + 0.75, cw - 2, rh - 1.5, fill),
                  text(x0 + (j + 0.5) * cw, y + rh / 2 + 3, f"{label}  ({r['higher']}/{r['lower']})", 7.5, ink_on(fill), "middle")]
    return b


def main():
    folder, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    e1 = read(folder, "e1_nrf.tsv")
    rows = sorted((r for r in e1), key=lambda r: (r["supported"] != "yes", num(r["p_holm"]), NAME[r["method"]].lower()))
    methods = [r["method"] for r in rows]
    save(out, "fig5_followup", 785, TOP + ROW * len(rows) + 46, panel_pairs(rows) + panel_settings(read(folder, "e2_settings.tsv"), methods))


if __name__ == "__main__":
    main()
