"""Feature: the exact one-sided Wilcoxon signed-rank test for more pairs.

Gives the same p value as stats.wilcoxon_greater. That one lists all 2^n sign assignments, which
is slow for 20 pairs; this one counts them by their rank sum instead.
"""
from collections import Counter

from stats import average_ranks


# Test for "differences are above 0". Returns (n without zeros, W+, p).
def wilcoxon_greater(differences):
    d = [x for x in differences if x != 0]
    if not d:
        return 0, 0.0, 1.0
    doubled = [round(2 * r) for r in average_ranks([abs(x) for x in d])]   # whole numbers, also with ties
    observed = sum(r for r, x in zip(doubled, d) if x > 0)
    ways = Counter({0: 1})                    # rank sum -> number of sign assignments
    for r in doubled:
        step = Counter()
        for total, count in ways.items():
            step[total] += count              # this difference is negative
            step[total + r] += count          # this difference is positive
        ways = step
    return len(d), observed / 2, sum(c for t, c in ways.items() if t >= observed) / 2 ** len(d)
