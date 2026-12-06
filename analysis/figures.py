"""Feature: draw the figures of the paper as SVG from the analysis tables (no plotting library).

Usage: python analysis/figures.py <analysis folder> <output folder>
Each figure is written as <name>.svg and <name>.html (the HTML page is sized to the figure, so a
browser can print it to PDF). Colours: one blue ramp for magnitude, three fixed category colours.
"""
import csv
import os
import sys

INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#ffffff"
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"
RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6",
        "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
FONT = "font-family='Helvetica, Arial, sans-serif'"
NAME = {"cdmaws": "CD-MAWS", "andi": "andi", "phylonium": "phylonium", "fswm": "FSWM", "multispam": "Multi-SpaM",
        "mash": "Mash", "mashtree": "mashtree", "skmer": "Skmer", "sans": "SANS", "sans_tuned": "SANS (tuned)",
        "cvtree": "CVTree", "jolytree": "JolyTree", "peafowl": "Peafowl", "iqtree_true": "IQ-TREE (true aln.)",
        "caster_site": "CASTER-site", "treeqmc": "TREE-QMC", "wtreeqmc": "wTREE-QMC"}
REFERENCES = ["iqtree_true", "caster_site", "treeqmc", "wtreeqmc"]


# --- drawing helpers -------------------------------------------------------------------------------

# Escape text for SVG.
def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# A text element.
def text(x, y, t, size=9, color=INK2, anchor="start", weight="normal", style="normal", rotate=0):
    turn = f" transform='rotate({rotate} {x:.1f} {y:.1f})'" if rotate else ""
    return (f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' fill='{color}' text-anchor='{anchor}' "
            f"font-weight='{weight}' font-style='{style}'{turn} {FONT}>{esc(t)}</text>")


# A line element.
def line(x1, y1, x2, y2, color=GRID, w=1, dash=None):
    d = f" stroke-dasharray='{dash}'" if dash else ""
    return f"<line x1='{x1:.1f}' y1='{y1:.1f}' x2='{x2:.1f}' y2='{y2:.1f}' stroke='{color}' stroke-width='{w}'{d}/>"


# A dot with a thin white ring, so that overlapping dots stay apart.
def dot(x, y, color, r=4):
    return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r}' fill='{color}' stroke='{SURF}' stroke-width='1.5'/>"


# A rounded rectangle.
def box(x, y, w, h, fill):
    return f"<rect x='{x:.1f}' y='{y:.1f}' width='{w:.1f}' height='{h:.1f}' rx='2' fill='{fill}'/>"


# The ramp colour of a value (0 = lightest, vmax and above = darkest).
def ramp(v, vmax=0.7):
    t = max(0.0, min(1.0, v / vmax))
    return RAMP[round(t * (len(RAMP) - 1))]


# Dark text on light cells, white text on dark cells.
def ink_on(fill):
    return SURF if RAMP.index(fill) >= 7 else INK


# Write <name>.svg and <name>.html.
def save(folder, name, w, h, body):
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
           f"<rect width='{w}' height='{h}' fill='{SURF}'/>" + "".join(body) + "</svg>")
    open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8").write(svg)
    page = (f"<!doctype html><html><head><meta charset='utf-8'><style>@page{{size:{w / 96:.3f}in {h / 96:.3f}in;margin:0}}"
            f"html,body{{margin:0;padding:0;background:#fff}}svg{{display:block}}</style></head><body>{svg}</body></html>")
    open(os.path.join(folder, name + ".html"), "w", encoding="utf-8").write(page)
    print("drawn", name)


# Read a TSV table of the analysis folder.
def read(folder, name):
    return list(csv.DictReader(open(os.path.join(folder, name), encoding="utf-8"), delimiter="\t"))


# A number from a table cell (None when empty).
def num(v):
    return None if v in ("", None) else float(v)


# --- figures -----------------------------------------------------------------------------------------

# Figure 2: (A) mean ranks of the twelve methods, (B) median nRF of every method in every condition.
def fig_overview(a, out):
    ranks = {(r["measure"], r["method"]): num(r["mean_rank"]) for r in read(a, "ranks_all.tsv")}
    methods = sorted({m for _, m in ranks}, key=lambda m: ranks[("nrf", m)])
    med = {(r["run"], r["condition"]): r for r in read(a, "medians.tsv")}
    cols = [("afproject", "AF"), ("h000", "0"), ("h010", ".1"), ("h020", ".2"), ("h040", ".4"), ("h060", ".6"),
            ("h080", ".8"), ("hw020", ".2"), ("hw040", ".4"), ("div005", ".005"), ("div020", ".02"),
            ("div050", ".05"), ("m15", "15"), ("m60", "60"), ("frag", "frag"),
            ("real_streptococcus", "Str"), ("real_staphylococcus", "Sta"), ("real_neisseria", "Nei")]
    families = [("AFproject", 0, 1), ("random transfer h", 1, 7), ("highway h", 7, 9), ("branch length", 9, 12),
                ("taxa", 12, 14), ("", 14, 15), ("real genera", 15, 18)]
    rows = methods + ["sans_tuned"] + REFERENCES
    W, H = 900, 470
    b = [text(8, 18, "A", 12, INK, weight="bold"), text(26, 18, "Mean rank", 10, INK, weight="bold")]
    ax0, ax1, top, rh = 92, 230, 62, 19.5
    X = lambda r: ax0 + (r - 1) / (len(methods) - 1) * (ax1 - ax0)
    for r in (1, 4, 8, 12):
        b += [line(X(r), top - 8, X(r), top + rh * len(methods) - 10), text(X(r), top + rh * len(methods) + 4, r, 8, MUTED, "middle")]
    for i, m in enumerate(methods):
        y = top + i * rh
        b += [text(ax0 - 8, y + 3, NAME[m], 9, INK, "end"), dot(X(ranks[("nrf", m)]), y - 3.5, C1, 3.5),
              dot(X(ranks[("nqd", m)]), y + 3.5, C2, 3.5)]
    ly = top + rh * len(methods) + 22
    b += [dot(ax0, ly, C1), text(ax0 + 9, ly + 3, "nRF"), dot(ax0 + 50, ly, C2), text(ax0 + 59, ly + 3, "nQD")]
    bx, cw, ch, by = 372, 28.5, 19.5, 62
    b += [text(bx - 76, 18, "B", 12, INK, weight="bold"), text(bx - 60, 18, "Median nRF", 10, INK, weight="bold")]
    for name, s, e in families:
        if name:
            b += [text(bx + (s + e) / 2 * cw, by - 26, name, 8, INK2, "middle"), line(bx + s * cw + 2, by - 21, bx + e * cw - 2, by - 21, MUTED)]
    for j, (_, label) in enumerate(cols):
        b.append(text(bx + (j + 0.5) * cw, by - 7, label, 7.5, INK2, "middle"))
    for i, m in enumerate(rows):
        y = by + i * ch + (8 if i >= len(methods) else 0) + (8 if i > len(methods) else 0)
        b.append(text(bx - 6, y + ch / 2 + 3, NAME[m], 8.5, INK, "end"))
        for j, (cond, _) in enumerate(cols):
            r = med.get((m, cond))
            if r is None:
                continue
            x = bx + j * cw
            v = num(r["median_nrf"])
            if v is None:
                b += [box(x + 1, y + 1, cw - 2, ch - 2, "#f0efec"), text(x + cw / 2, y + ch / 2 + 3, "n/a", 7, MUTED, "middle")]
                continue
            f = ramp(v)
            label = "0" if v == 0 else f"{v:.2f}".lstrip("0")
            b += [box(x + 1, y + 1, cw - 2, ch - 2, f), text(x + cw / 2, y + ch / 2 + 3, label, 7.5, ink_on(f), "middle")]
    ky = by + len(rows) * ch + 16 + 24
    b.append(text(bx, ky - 4, "median nRF", 8))
    for k, c in enumerate(RAMP):
        b.append(f"<rect x='{bx + 52 + k * 12:.1f}' y='{ky - 12}' width='12' height='9' fill='{c}'/>")
    b += [text(bx + 52, ky + 8, "0", 7.5, MUTED, "middle"), text(bx + 52 + len(RAMP) * 12, ky + 8, "≥ 0.70", 7.5, MUTED, "middle")]
    save(out, "fig2_overview", W, H, b)


# Figure 3: random transfer from 0 to 80% of the genes - median nRF (95% CI) per method.
def fig_random(a, out):
    rows = {r["method"]: r for r in read(a, "d3_random_series.tsv")}
    levels = [("h000", 0), ("h010", 0.1), ("h020", 0.2), ("h040", 0.4), ("h060", 0.6), ("h080", 0.8)]
    methods = sorted(rows, key=lambda m: NAME[m].lower())
    cols, pw, ph, gx, gy, x0, y0 = 6, 112, 92, 18, 48, 52, 22
    W, H = x0 + cols * (pw + gx), y0 + 2 * (ph + gy) + 14
    b = [text(14, y0 + ph + gy / 2, "median nRF", 9, INK2, "middle", rotate=-90),
         text(x0 + (cols * (pw + gx) - gx) / 2, H - 8, "share h of randomly transferred genes", 9, INK2, "middle")]
    for k, m in enumerate(methods):
        px, py = x0 + (k % cols) * (pw + gx), y0 + (k // cols) * (ph + gy)
        X = lambda h: px + h / 0.8 * pw
        Y = lambda v: py + ph - v / 0.8 * ph
        b.append(text(px, py - 6, NAME[m], 9, INK, weight="bold"))
        for v in (0, 0.4, 0.8):
            b += [line(px, Y(v), px + pw, Y(v)), text(px - 4, Y(v) + 3, v, 7, MUTED, "end")]
        for h in (0, 0.4, 0.8):
            b.append(text(X(h), py + ph + 11, h, 7, MUTED, "middle"))
        pts = []
        for cond, h in levels:
            v = num(rows[m].get(f"median_{cond}"))
            if v is None:
                continue
            lo, hi = (num(x) for x in rows[m][f"ci_{cond}"].split(" to "))
            if lo is not None:
                b.append(line(X(h), Y(lo), X(h), Y(hi), C1, 1.5))
            pts.append((X(h), Y(v)))
        if len(pts) > 1:
            b.append("<polyline fill='none' stroke='%s' stroke-width='1.5' points='%s'/>" % (C1, " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)))
        b += [dot(x, y, C1, 3) for x, y in pts]
    save(out, "fig3_random_transfer", W, H, b)


# Figure 4: (A) highway minus random nRF over the ten pairs, per method; (B) donor attraction.
def fig_highway(a, out):
    d1 = read(a, "d1_nrf.tsv")
    d2 = read(a, "d2_donor_attraction.tsv")
    methods = [r["method"] for r in sorted(d1, key=lambda r: num(r["median_difference"]) or 0, reverse=True)]
    W, H = 760, 40 + 15 * len(methods) + 46
    ax0, ax1, top, rh = 120, 400, 38, 15
    X = lambda v: ax0 + (v + 0.4) / 0.8 * (ax1 - ax0)
    b = [text(8, 18, "A", 12, INK, weight="bold"), text(26, 18, "Highway minus random", 10, INK, weight="bold")]
    for v in (-0.4, -0.2, 0, 0.2, 0.4):
        b += [line(X(v), top - 10, X(v), top + rh * len(methods) - 8, INK2 if v == 0 else GRID),
              text(X(v), top + rh * len(methods) + 6, v, 8, MUTED, "middle")]
    b.append(text((ax0 + ax1) / 2, top + rh * len(methods) + 20, "difference in nRF", 9, INK2, "middle"))
    by_method = {r["method"]: r for r in d1}
    for i, m in enumerate(methods):
        y = top + i * rh
        r = by_method[m]
        b.append(text(ax0 - 8, y + 3, NAME[m], 9, INK, "end"))
        for pair in r["pairs_highway_random"].split():
            hw, rd = (float(x) for x in pair.split("-"))
            b.append(dot(X(hw - rd), y, "#9ec5f4", 3))
        med = num(r["median_difference"])
        if med is not None:
            b.append(f"<rect x='{X(med) - 1.5:.1f}' y='{y - 7:.1f}' width='3' height='14' fill='{C1}'/>")
        p = num(r["p_holm"])
        b.append(text(ax1 + 8, y + 3, f"Holm p = {p:.3f}" if p is not None else "", 8, INK2))
    bx0, bx1 = 540, 740
    BX = lambda s: bx0 + s * (bx1 - bx0)
    b += [text(bx0 - 20, 18, "B", 12, INK, weight="bold"), text(bx0, 18, "Recipient sister to donor", 10, INK, weight="bold")]
    for s in (0, 0.5, 1):
        b += [line(BX(s), top - 10, BX(s), top + rh * len(methods) - 8), text(BX(s), top + rh * len(methods) + 6, f"{s:.0%}", 8, MUTED, "middle")]
    share = {(r["method"], r["h"]): r for r in d2}
    for i, m in enumerate(methods):
        y = top + i * rh
        for k, (h, c) in enumerate((("0.2", C3), ("0.4", C2))):
            r = share.get((m, h))
            if r is None:
                continue
            # The bar shows the share; the count beside it keeps a zero share visible.
            s = num(r["share"]) or 0
            b += [f"<rect x='{bx0:.1f}' y='{y - 6 + k * 6:.1f}' width='{max(BX(s) - bx0, 1.5):.1f}' height='5' fill='{c}'/>",
                  text(BX(s) + 5, y - 1.5 + k * 6, f"{r['donor_attraction']} of {r['datasets']}", 6, INK2)]
    b.append(text((bx0 + bx1) / 2, top + rh * len(methods) + 20, "share of highway datasets", 9, INK2, "middle"))
    ly = top + rh * len(methods) + 36
    b += [f"<rect x='{bx0}' y='{ly - 7}' width='10' height='7' fill='{C3}'/>", text(bx0 + 14, ly, "h = 0.2", 8),
          f"<rect x='{bx0 + 70}' y='{ly - 7}' width='10' height='7' fill='{C2}'/>", text(bx0 + 84, ly, "h = 0.4", 8)]
    save(out, "fig4_highway", W, H, b)


# Figure 5: real genera - nRF of every method against the GTDB tree.
def fig_real(a, out):
    rows = read(a, "d4_real.tsv")
    genera = [("real_streptococcus", "Streptococcus", C1), ("real_staphylococcus", "Staphylococcus", C2),
              ("real_neisseria", "Neisseria", C3)]
    methods = sorted({r["method"] for r in rows}, key=lambda m: NAME[m].lower())
    W, H = 760, 18 + 14 * len(methods) + 46
    ax0, ax1, top, rh = 120, 660, 14, 14
    X = lambda v: ax0 + v * (ax1 - ax0)
    b = [text((ax0 + ax1) / 2, top + rh * len(methods) + 20, "nRF against the GTDB tree", 9, INK2, "middle")]
    for v in (0, 0.25, 0.5, 0.75, 1):
        b += [line(X(v), top - 10, X(v), top + rh * len(methods) - 8), text(X(v), top + rh * len(methods) + 6, v, 8, MUTED, "middle")]
    value = {(r["dataset"], r["method"]): r for r in rows}
    for i, m in enumerate(methods):
        y = top + i * rh
        b.append(text(ax0 - 8, y + 3, NAME[m], 9, INK, "end"))
        for k, (ds, _, c) in enumerate(genera):
            r = value.get((ds, m))
            if r and num(r["nrf"]) is not None:
                b.append(dot(X(num(r["nrf"])), y + (k - 1) * 3.5, c, 2.8))
            elif r:
                b.append(text(ax1 + 8 + k * 30, y + 3, "failed", 7, c))
    ly = top + rh * len(methods) + 36
    for k, (_, name, c) in enumerate(genera):
        b += [dot(ax0 + k * 110, ly - 3, c), text(ax0 + 8 + k * 110, ly, name, 8.5, INK2, style="italic")]
    save(out, "fig5_real", W, H, b)


def main():
    a, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    fig_overview(a, out)
    fig_random(a, out)
    fig_highway(a, out)
    fig_real(a, out)


if __name__ == "__main__":
    main()
