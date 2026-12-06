"""Feature: the statistics of PROTOCOL.md, Section 6 (standard library only).

  exact one-sided Wilcoxon signed-rank test (all 2^n sign assignments, zero differences dropped)
  Holm correction, Hodges-Lehmann estimate, bootstrap interval of the median,
  Kendall's tau-b, and mean ranks for the Friedman comparison
"""
import itertools
import random
import statistics


# Ranks of values (1 = smallest), ties get the mean of their ranks.
def average_ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


# Exact one-sided Wilcoxon signed-rank test for "differences are above 0".
# Returns (n without zeros, W+, p). With no non-zero difference: (0, 0, 1.0).
def wilcoxon_greater(differences):
    d = [x for x in differences if x != 0]
    n = len(d)
    if n == 0:
        return 0, 0.0, 1.0
    ranks = average_ranks([abs(x) for x in d])
    w_plus = sum(r for r, x in zip(ranks, d) if x > 0)
    count = 0
    for signs in itertools.product((0, 1), repeat=n):          # every sign assignment
        if sum(r for r, s in zip(ranks, signs) if s) >= w_plus - 1e-9:
            count += 1
    return n, w_plus, count / 2 ** n


# Holm-adjusted p values, in the order of the input.
def holm(p_values):
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted, running = [0.0] * m, 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (m - k) * p_values[i]))
        adjusted[i] = running
    return adjusted


# Hodges-Lehmann estimate: the median of all Walsh averages (d_i + d_j) / 2, i <= j.
def hodges_lehmann(differences):
    d = list(differences)
    walsh = [(d[i] + d[j]) / 2 for i in range(len(d)) for j in range(i, len(d))]
    return statistics.median(walsh) if walsh else float("nan")


# Bootstrap 95% interval of the median (percentile method, resampling the values).
def bootstrap_median(values, resamples=10000, seed=1):
    v = list(values)
    if not v:
        return float("nan"), float("nan")
    rng = random.Random(seed)
    medians = sorted(statistics.median(rng.choices(v, k=len(v))) for _ in range(resamples))
    return medians[int(0.025 * resamples)], medians[int(0.975 * resamples) - 1]


# Kendall's tau-b between two lists of numbers (ties counted as in tau-b).
def kendall_tau(x, y):
    concordant = discordant = ties_x = ties_y = 0
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            dx, dy = x[i] - x[j], y[i] - y[j]
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                ties_x += 1
            elif dy == 0:
                ties_y += 1
            elif dx * dy > 0:
                concordant += 1
            else:
                discordant += 1
    denominator = ((concordant + discordant + ties_x) * (concordant + discordant + ties_y)) ** 0.5
    return (concordant - discordant) / denominator if denominator else float("nan")


# Mean rank of every method over the datasets on which every method has a value
# (1 = smallest error). values: {dataset: {method: error}}. Returns ({method: mean rank}, datasets used).
def mean_ranks(values, methods):
    used = [ds for ds, row in values.items() if all(m in row for m in methods)]
    totals = {m: 0.0 for m in methods}
    for ds in used:
        ranks = average_ranks([values[ds][m] for m in methods])
        for m, r in zip(methods, ranks):
            totals[m] += r
    return {m: totals[m] / len(used) for m in methods} if used else {}, used
