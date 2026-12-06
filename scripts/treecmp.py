"""Distances between an estimated tree and the true (or reference) tree, read as unrooted.

  nRF  normalised Robinson-Foulds distance: splits found in only one of the two trees,
       divided by 2(m - 3) (Robinson and Foulds 1981).
  nQD  normalised quartet distance: quartets of leaves resolved in the reference whose
       topology differs in the estimate (also when unresolved there), divided by the number
       resolved in the reference (Estabrook et al. 1985). A quartet's topology follows from
       the four-point condition on path lengths counted in edges.
  MSD  matching split distance (Bogdanowicz and Giaro 2012), raw.

The output has the same layout and rounding as the comparison tables of the earlier benchmark
(tests/test_treecmp.py checks this on every reused run). Standard library only.

Usage: python scripts/treecmp.py --tree estimate.nwk --reference true.nwk > comparison.tsv
"""
import argparse
import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
from genetrees import Tree  # noqa: E402  (the Newick reader of the data generator)


def read(path):
    with open(path, encoding="utf-8") as f:
        return Tree.parse(f.read().strip())


def same_leaves(a, b):
    la, lb = sorted(a.leaf_names()), sorted(b.leaf_names())
    if la != lb:
        raise ValueError("the trees have different leaves")
    return la


def nrf(a, b):
    sa, sb = set(a.splits()), set(b.splits())
    diff = len(sa - sb) + len(sb - sa)
    m = len(a.leaf_names())
    denom = 2 * max(m - 3, 0)
    return diff, (diff / denom if denom else 0.0), denom


def leaf_distances(t, names):
    n = len(t.nodes)
    adj = [[] for _ in range(n)]
    for i, node in enumerate(t.nodes):
        for c in node.children:
            adj[i].append(c)
            adj[c].append(i)
    leaf = {node.label or "": i for i, node in enumerate(t.nodes) if not node.children}
    ids = [leaf[x] for x in names]
    out = []
    for s in ids:
        dist = [-1] * n
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    q.append(w)
        out.append([dist[j] for j in ids])
    return out


def topology(d, i, j, k, l):
    s = (d[i][j] + d[k][l], d[i][k] + d[j][l], d[i][l] + d[j][k])
    lo = min(s)
    at = [x for x in range(3) if s[x] == lo]
    return at[0] if len(at) == 1 else None


def nqd(est, ref):
    names = same_leaves(est, ref)
    de, dr = leaf_distances(est, names), leaf_distances(ref, names)
    m = len(names)
    differ = compared = unresolved = 0
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                for l in range(k + 1, m):
                    r = topology(dr, i, j, k, l)
                    if r is None:
                        unresolved += 1
                        continue
                    compared += 1
                    if topology(de, i, j, k, l) != r:
                        differ += 1
    return differ, compared, unresolved, (differ / compared if compared else 0.0)


def hungarian(cost):
    n = len(cost)
    inf = float("inf")
    u, v, p, way = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    return sum(cost[p[j] - 1][j - 1] for j in range(1, n + 1))


def msd(a, b):
    names = same_leaves(a, b)
    idx = {x: i for i, x in enumerate(names)}

    def bits(side):
        v = [False] * len(names)
        for x in side:
            v[idx[x]] = True
        return v

    sa = [bits(s) for s in a.splits()]
    sb = [bits(s) for s in b.splits()]
    n = max(len(sa), len(sb))
    if n == 0:
        return 0

    def cost(x, y):
        if x is not None and y is not None:
            same = sum(1 for p, q in zip(x, y) if p == q)
            return min(same, len(x) - same)
        s = x if x is not None else y
        ones = sum(s)
        return min(ones, len(s) - ones)

    return hungarian([[cost(sa[i] if i < len(sa) else None, sb[j] if j < len(sb) else None)
                       for j in range(n)] for i in range(n)])


def compare(tree, reference):
    t, r = read(tree), read(reference)
    m = len(t.leaf_names())
    rf, value, denom = nrf(t, r)
    qd, qc, qu, qv = nqd(t, r)
    lines = ["metric\tvalue\tdetail",
             f"nRF\t{value:.6f}\t{rf} of {2 * max(m - 3, 0)} splits differ",
             f"nQD\t{qv:.6f}\t{qd} of {qc} quartets differ; {qu} unresolved in the reference left out",
             f"MSD\t{msd(t, r)}\traw matching split distance for {m} taxa (not normalised)"]
    return "\n".join(lines) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("--tree", required=True)
    a.add_argument("--reference", required=True)
    o = a.parse_args()
    try:
        sys.stdout.write(compare(o.tree, o.reference))
    except (OSError, ValueError, KeyError) as e:
        sys.stderr.write(f"Error: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
