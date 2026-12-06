"""Feature: seeded random numbers (SplitMix64).

The same generator as the earlier transfer series, so the same seed gives the same draws.
"""

MASK = (1 << 64) - 1


class SplitMix64:
    """A small, fast random number generator with a 64-bit state."""

    # Start the generator from a seed.
    def __init__(self, seed):
        self.state = seed & MASK

    # Return the next random 64-bit integer.
    def next_u64(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    # Return a random whole number from 0 to n - 1.
    def pick(self, n):
        return self.next_u64() % n
