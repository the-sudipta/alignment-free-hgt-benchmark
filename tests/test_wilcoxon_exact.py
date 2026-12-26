"""Checks that analysis/wilcoxon_exact.py gives the same result as the test of the first study
(analysis/stats.py) on 400 random cases with ties and zeros.

Usage: python tests/test_wilcoxon_exact.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis"))
import stats            # noqa: E402
import wilcoxon_exact   # noqa: E402

rng = random.Random(3)
for case in range(400):
    size = rng.randint(0, 11)
    values = [rng.choice([-2, -1, 0, 0, 1, 1, 2, 8]) if case % 2 else rng.gauss(0, 1) for _ in range(size)]
    a, b = stats.wilcoxon_greater(values), wilcoxon_exact.wilcoxon_greater(values)
    if a[0] != b[0] or abs(a[1] - b[1]) > 1e-9 or abs(a[2] - b[2]) > 1e-12:
        sys.exit(f"different result for {values}: {a} and {b}")
print("400 cases, all equal")
