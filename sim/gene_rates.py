"""Feature: gene-specific speeds of evolution, and the DNA model of the partitions.

Real genes do not all evolve at the same speed. For the DNA model "gtr", every gene draws one of
five speeds with equal chance (their mean is 1), and all branches of its tree are multiplied by
it. The draws have their own random stream, so they do not change which genes are transferred.
"""
from newick import parse
from random_numbers import SplitMix64

SPEEDS = (0.25, 0.5, 1.0, 1.5, 1.75)
SEED_SHIFT = 100000          # the speed stream starts at gene seed + 100000
MODELS = {
    "jc": "JC",
    # exchange rates AC/AG/AT/CG/CT/GT, base frequencies A/C/G/T, gamma shape (4 classes)
    "gtr": "GTR{1.0/4.0/0.8/1.2/4.5/1.0}+F{0.27/0.23/0.23/0.27}+G4{0.5}",
}


# The speed of every gene (all 1 for the model "jc").
def gene_speeds(genes, seed, dna):
    if dna == "jc":
        return [1.0] * genes
    rng = SplitMix64(seed + SEED_SHIFT)
    return [SPEEDS[rng.pick(len(SPEEDS))] for _ in range(genes)]


# The same tree with every branch multiplied by a speed (unchanged text for speed 1).
def scale_tree(text, speed):
    if speed == 1.0:
        return text
    tree = parse(text)
    for node in tree.nodes:
        if node.length is not None:
            node.length *= speed
    return tree.to_newick()
