"""Feature: distances between two trees on the same leaves, read as unrooted.

  nRF  normalised Robinson-Foulds distance: splits found in only one tree, divided by 2(m - 3)
  nQD  normalised quartet distance: quartets resolved in the reference whose topology differs
       in the estimate (also when unresolved there), divided by the quartets resolved in the
       reference. A quartet's topology follows from the four-point condition on path lengths
       counted in edges.
  MSD  matching split distance (raw): the cheapest one-to-one matching of the two trees' splits
"""
from collections import deque


# Sorted leaf names; the two trees must have the same leaves.
def same_leaves(a, b):
    la, lb = sorted(a.leaf_names()), sorted(b.leaf_names())
    if la != lb:
        raise ValueError("the trees have different leaves")
    return la


# --- nRF -------------------------------------------------------------------------------------------

# Returns (splits that differ, nRF value, number of splits compared).
def nrf(a, b):
    sa, sb = set(a.splits()), set(b.splits())
    differ = len(sa - sb) + len(sb - sa)
    denominator = 2 * max(len(a.leaf_names()) - 3, 0)
    return differ, (differ / denominator if denominator else 0.0), denominator


# --- nQD -------------------------------------------------------------------------------------------

# Path lengths (in edges) between every pair of leaves, in the order of `names`.
def leaf_distances(tree, names):
    n = len(tree.nodes)
    neighbours = [[] for _ in range(n)]
    for i, node in enumerate(tree.nodes):
        for child in node.children:
            neighbours[i].append(child)
            neighbours[child].append(i)
    leaf = {node.label or "": i for i, node in enumerate(tree.nodes) if not node.children}
    ids = [leaf[x] for x in names]
    table = []
    for start in ids:
        dist = [-1] * n
        dist[start] = 0
        queue = deque([start])
        while queue:
            v = queue.popleft()
            for w in neighbours[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    queue.append(w)
        table.append([dist[j] for j in ids])
    return table


# Topology of quartet (i, j, k, l): 0 for ij|kl, 1 for ik|jl, 2 for il|jk, None if unresolved.
def quartet_topology(d, i, j, k, l):
    sums = (d[i][j] + d[k][l], d[i][k] + d[j][l], d[i][l] + d[j][k])
    smallest = min(sums)
    where = [x for x in range(3) if sums[x] == smallest]
    return where[0] if len(where) == 1 else None


# Returns (quartets that differ, quartets compared, quartets unresolved in the reference, nQD).
def nqd(estimate, reference):
    names = same_leaves(estimate, reference)
    de, dr = leaf_distances(estimate, names), leaf_distances(reference, names)
    m = len(names)
    differ = compared = unresolved = 0
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                for l in range(k + 1, m):
                    r = quartet_topology(dr, i, j, k, l)
                    if r is None:
                        unresolved += 1
                        continue
                    compared += 1
                    if quartet_topology(de, i, j, k, l) != r:
                        differ += 1
    return differ, compared, unresolved, (differ / compared if compared else 0.0)


# --- MSD -------------------------------------------------------------------------------------------

# Cost of matching split x with split y (None = an empty split, used to pad the smaller tree).
def split_cost(x, y):
    if x is not None and y is not None:
        same = sum(1 for p, q in zip(x, y) if p == q)
        return min(same, len(x) - same)
    s = x if x is not None else y
    ones = sum(s)
    return min(ones, len(s) - ones)


# Minimum total cost of a one-to-one matching in a square cost matrix (Hungarian method).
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


# The raw matching split distance between two trees.
def msd(a, b):
    names = same_leaves(a, b)
    index = {x: i for i, x in enumerate(names)}

    def as_bits(side):
        bits = [False] * len(names)
        for x in side:
            bits[index[x]] = True
        return bits

    sa = [as_bits(s) for s in a.splits()]
    sb = [as_bits(s) for s in b.splits()]
    n = max(len(sa), len(sb))
    if n == 0:
        return 0
    cost = [[split_cost(sa[i] if i < len(sa) else None, sb[j] if j < len(sb) else None)
             for j in range(n)] for i in range(n)]
    return hungarian(cost)
