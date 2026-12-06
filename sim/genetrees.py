"""Gene trees with horizontal gene transfer, for AliSim's topology-unlinked partitions.

Two models (see PROTOCOL.md):

* random  - every transferred gene gets its own random subtree prune-and-regraft (SPR) of the
            species tree. This is the model of the earlier benchmark's transfer series. The code
            follows that series' generator step by step, with the same random number generator
            (SplitMix64), so the same seed gives the same gene trees; tests/test_genetrees.py
            checks this against the earlier committed transfer tables.
* highway - one donor and one recipient genome are drawn once per dataset. Every transferred
            gene moves the recipient leaf next to the donor leaf: the same SPR for every
            transferred gene, so transfer gives one coherent competing signal.

In both models exactly round(genes x fraction) genes are transferred, the moved part keeps the
length of its own branch, it is attached at the midpoint of the target branch, and the total
branch length is kept. Only the Python standard library is used.

Usage:
  python sim/genetrees.py --species species.nwk --genes 1000 --gene-length 1000
                          --fraction 0.4 --seed 7201 --model random|highway --output genes/
Writes gene_trees.nwk, partitions.nex and transfers.tsv (and, for highway, highway.tsv).
"""
import argparse
import decimal
import os
import sys

MASK = (1 << 64) - 1


class SplitMix64:
    def __init__(self, seed):
        self.state = seed & MASK

    def next_u64(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def pick(self, n):
        return self.next_u64() % n


# --- Newick ---------------------------------------------------------------------------------
class Node:
    __slots__ = ("label", "length", "children")

    def __init__(self, label=None, length=None, children=None):
        self.label = label
        self.length = length
        self.children = children if children is not None else []


class Tree:
    def __init__(self, nodes, root):
        self.nodes = nodes
        self.root = root

    # Parsing gives every node its index in post-order (children before parents), as the
    # earlier generator did; the random choices below depend on this numbering.
    @staticmethod
    def parse(text):
        s = text.strip()
        pos = 0
        nodes = []

        def skip():
            nonlocal pos
            while pos < len(s):
                c = s[pos]
                if c.isspace():
                    pos += 1
                elif c == "[":
                    end = s.index("]", pos)
                    pos = end + 1
                else:
                    break

        def label():
            nonlocal pos
            skip()
            if pos < len(s) and s[pos] == "'":
                pos += 1
                out = []
                while True:
                    if s[pos] == "'":
                        if pos + 1 < len(s) and s[pos + 1] == "'":
                            out.append("'")
                            pos += 2
                            continue
                        pos += 1
                        break
                    out.append(s[pos])
                    pos += 1
                return "".join(out)
            start = pos
            while pos < len(s) and s[pos] not in "():;,[" and not s[pos].isspace():
                pos += 1
            return s[start:pos] if pos > start else None

        def length():
            nonlocal pos
            skip()
            if pos < len(s) and s[pos] == ":":
                pos += 1
                skip()
                start = pos
                while pos < len(s) and s[pos] not in "():;,[" and not s[pos].isspace():
                    pos += 1
                return float(s[start:pos])
            return None

        def subtree():
            nonlocal pos
            children = []
            skip()
            if s[pos] == "(":
                pos += 1
                while True:
                    children.append(subtree())
                    skip()
                    if s[pos] == ",":
                        pos += 1
                    elif s[pos] == ")":
                        pos += 1
                        break
                    else:
                        raise ValueError(f"expected ',' or ')' at {pos}")
            lab = label()
            ln = length()
            if not children and lab is None:
                raise ValueError("a leaf has no name")
            nodes.append(Node(lab, ln, children))
            return len(nodes) - 1

        root = subtree()
        skip()
        if pos >= len(s) or s[pos] != ";":
            raise ValueError("expected ';' at the end of the tree")
        return Tree(nodes, root)

    def copy(self):
        return Tree([Node(n.label, n.length, list(n.children)) for n in self.nodes], self.root)

    def leaf_names(self):
        out, stack = [], [self.root]
        while stack:
            n = stack.pop()
            node = self.nodes[n]
            if not node.children:
                out.append(node.label or "")
            else:
                stack.extend(reversed(node.children))
        return out

    def to_newick(self):
        out = []

        def write(n):
            node = self.nodes[n]
            if node.children:
                out.append("(")
                for i, c in enumerate(node.children):
                    if i:
                        out.append(",")
                    write(c)
                out.append(")")
            if node.label is not None:
                out.append(quote(node.label))
            if node.length is not None:
                out.append(":" + fmt(node.length))

        write(self.root)
        return "".join(out) + ";"

    def splits(self):
        names = sorted(self.leaf_names())
        total, first = len(names), names[0]
        out = set()

        def below(n):
            node = self.nodes[n]
            if not node.children:
                leaves = [node.label or ""]
            else:
                leaves = []
                for c in node.children:
                    leaves.extend(below(c))
            side = sorted(leaves)
            if 2 <= len(side) <= total - 2:
                if first in side:
                    side = [x for x in names if x not in set(side)]
                out.add(tuple(side))
            return leaves

        below(self.root)
        return sorted(out)


def quote(label):
    if label == "" or any(c in "()[]':;," or c.isspace() for c in label):
        return "'" + label.replace("'", "''") + "'"
    return label


def fmt(x):
    """A float as Rust's `to_string` writes it: the shortest text that reads back to the same
    number, never in exponent form, and without a trailing '.0'."""
    r = repr(float(x))
    if "e" in r or "E" in r:
        r = format(decimal.Decimal(r), "f")
    if r.endswith(".0"):
        r = r[:-2]
    return r


# --- transfers ------------------------------------------------------------------------------
def parents(t):
    p = [None] * len(t.nodes)
    for i, n in enumerate(t.nodes):
        for c in n.children:
            p[c] = i
    return p


def leaves_below(t, n, out):
    node = t.nodes[n]
    if not node.children:
        out.append(node.label or "")
    for c in node.children:
        leaves_below(t, c, out)


def reachable(t):
    out, stack = [], [t.root]
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(t.nodes[n].children)
    return sorted(out)


def spr(species, choose_moved, choose_target):
    """One SPR move. choose_moved(tree, movable) and choose_target(tree, targets) return node
    indices. Returns (gene tree, moved leaves, leaves below the target edge)."""
    t = species.copy()
    total = len(t.leaf_names())
    par = parents(t)
    nodes = reachable(t)
    sizes = []
    for n in range(len(t.nodes)):
        v = []
        leaves_below(t, n, v)
        sizes.append(len(v))
    movable = [n for n in nodes if n != t.root and sizes[n] + 3 <= total]
    p = choose_moved(t, movable)
    moved = []
    leaves_below(t, p, moved)
    moved.sort()
    # prune
    q = par[p]
    t.nodes[q].children = [c for c in t.nodes[q].children if c != p]
    if len(t.nodes[q].children) == 1:
        c = t.nodes[q].children[0]
        g = par[q]
        if g is not None:
            t.nodes[c].length = (t.nodes[c].length or 0.0) + (t.nodes[q].length or 0.0)
            t.nodes[g].children = [c if x == q else x for x in t.nodes[g].children]
        else:
            t.root = c
            t.nodes[c].length = None
    # regraft at the midpoint of an edge outside the moved subtree
    par = parents(t)
    targets = [n for n in reachable(t) if n != t.root]
    target = choose_target(t, targets)
    up = par[target]
    half = (t.nodes[target].length or 0.0) / 2.0
    t.nodes[target].length = half
    t.nodes.append(Node(None, half, [target, p]))
    new = len(t.nodes) - 1
    t.nodes[up].children = [new if x == target else x for x in t.nodes[up].children]
    below = []
    leaves_below(t, target, below)
    below.sort()
    return Tree.parse(t.to_newick()), moved, below


def random_transfer(species, rng):
    """The species tree after one random SPR that changes its topology."""
    if len(species.leaf_names()) < 5:
        raise ValueError("a transfer needs at least 5 leaves")
    splits = species.splits()
    while True:
        t, moved, below = spr(species,
                              lambda tr, movable: movable[rng.pick(len(movable))],
                              lambda tr, targets: targets[rng.pick(len(targets))])
        if t.splits() != splits:
            return t, moved, below


def leaf_index(t, name):
    for i, n in enumerate(t.nodes):
        if not n.children and n.label == name:
            return i
    raise KeyError(name)


def highway_transfer(species, recipient, donor):
    """The species tree with the recipient leaf moved next to the donor leaf."""
    def moved_node(t, movable):
        i = leaf_index(t, recipient)
        assert i in movable
        return i

    return spr(species, moved_node, lambda t, targets: leaf_index(t, donor))


def choose_highway(species, rng, min_changed=2):
    """Draw the recipient, then the donor, uniformly among the leaves (sorted by name). A
    donor is kept only if the move changes at least `min_changed` splits of the species tree;
    otherwise the pair is drawn again."""
    names = sorted(species.leaf_names())
    base = set(species.splits())
    while True:
        recipient = names[rng.pick(len(names))]
        others = [x for x in names if x != recipient]
        donor = others[rng.pick(len(others))]
        t, _, _ = highway_transfer(species, recipient, donor)
        if len(base - set(t.splits())) >= min_changed:
            return recipient, donor


def chosen_genes(genes, fraction, rng):
    """Exactly round(genes x fraction) distinct gene indices (0-based, sorted). Rounding is
    half away from zero, as in the earlier generator."""
    x = genes * fraction
    k = int(decimal.Decimal(repr(x)).to_integral_value(rounding=decimal.ROUND_HALF_UP))
    k = min(k, genes)
    allg = list(range(genes))
    for i in range(k):
        j = i + rng.pick(genes - i)
        allg[i], allg[j] = allg[j], allg[i]
    return sorted(allg[:k])


def make(species_text, genes, gene_length, fraction, seed, model):
    species = Tree.parse(species_text)
    rng = SplitMix64(seed)
    chosen = set(chosen_genes(genes, fraction, rng))
    species_out = species.to_newick()
    trees, table = [], ["gene\tmoved\tattached_above"]
    highway = None
    if model == "highway" and chosen:
        recipient, donor = choose_highway(species, rng)
        ht, hm, hb = highway_transfer(species, recipient, donor)
        highway = (recipient, donor, ht.to_newick(), hm, hb)
    for g in range(genes):
        if g in chosen:
            if model == "random":
                t, moved, below = random_transfer(species, rng)
                trees.append(t.to_newick())
            else:
                trees.append(highway[2])
                moved, below = highway[3], highway[4]
            table.append(f"{g + 1}\t{','.join(moved)}\t{','.join(below)}")
        else:
            trees.append(species_out)
    nex = ["#nexus", "begin sets;"]
    for g in range(genes):
        start = g * gene_length + 1
        nex.append(f"    charset gene_{g + 1} = {start}-{start + gene_length - 1};")
    parts = ", ".join(f"JC:gene_{g}" for g in range(1, genes + 1))
    nex.append(f"    charpartition genes = {parts};")
    nex.append("end;")
    return ("\n".join(trees) + "\n", "\n".join(nex) + "\n", "\n".join(table) + "\n", highway)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("--species", required=True)
    a.add_argument("--genes", type=int, required=True)
    a.add_argument("--gene-length", type=int, required=True)
    a.add_argument("--fraction", type=float, required=True)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--model", choices=("random", "highway"), required=True)
    a.add_argument("--output", required=True)
    o = a.parse_args(argv)
    if not 0.0 <= o.fraction <= 1.0 or o.genes < 1 or o.gene_length < 1:
        sys.exit("--fraction must be between 0 and 1, --genes and --gene-length at least 1")
    with open(o.species, encoding="utf-8") as f:
        text = f.read()
    trees, nex, table, highway = make(text, o.genes, o.gene_length, o.fraction, o.seed, o.model)
    os.makedirs(o.output, exist_ok=True)
    for name, body in (("gene_trees.nwk", trees), ("partitions.nex", nex), ("transfers.tsv", table)):
        with open(os.path.join(o.output, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    if highway:
        with open(os.path.join(o.output, "highway.tsv"), "w", encoding="utf-8", newline="\n") as f:
            f.write("recipient\tdonor\n%s\t%s\n" % (highway[0], highway[1]))
    n = table.count("\n") - 1
    print(f"{o.genes} genes of {o.gene_length} sites; {n} with a transfer ({o.model}, seed {o.seed}); "
          f"written to {o.output}")


if __name__ == "__main__":
    main()
