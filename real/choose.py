"""Feature: choose the genomes of a real dataset (PROTOCOL.md, Amendment 1).

Candidates are sorted by accession; up to 30 are drawn without replacement by a Fisher-Yates
draw with SplitMix64(2026), the random number generator of the simulated data.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
from random_numbers import SplitMix64   # noqa: E402

SEED = 2026
SIZE = 30


# The draw order of all candidates (sorted first). The first SIZE are used; if one of them
# cannot be downloaded, the next one in this order replaces it.
def draw_order(candidates, seed=SEED):
    order = sorted(candidates)
    rng = SplitMix64(seed)
    for i in range(len(order) - 1):
        j = i + rng.pick(len(order) - i)
        order[i], order[j] = order[j], order[i]
    return order
