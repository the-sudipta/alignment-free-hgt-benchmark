"""Feature: horizontal gene transfer on a species tree.

A transferred gene's tree is the species tree after one subtree prune-and-regraft (SPR): a
subtree is cut from its parent and attached at the midpoint of another branch. The moved part
keeps the length of its own branch, so the total branch length stays the same.

  random  - every transferred gene gets its own random SPR (the earlier transfer series)
  highway - every transferred gene gets the same SPR: one recipient leaf moved next to one donor
            (or one of several such highways, each with its own recipient and donor)
"""
import decimal

from newick import Node, parse


# --- small helpers on the node list ---------------------------------------------------------------

# The parent of every node (None for the root and for detached nodes).
def parents(tree):
    parent = [None] * len(tree.nodes)
    for i, node in enumerate(tree.nodes):
        for child in node.children:
            parent[child] = i
    return parent


# Add the leaf names below node n to the list `out`.
def leaves_below(tree, n, out):
    node = tree.nodes[n]
    if not node.children:
        out.append(node.label or "")
    for child in node.children:
        leaves_below(tree, child, out)


# The indices of the nodes that can be reached from the root, sorted.
def reachable(tree):
    out, stack = [], [tree.root]
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(tree.nodes[n].children)
    return sorted(out)


# The index of the leaf with this name.
def leaf_index(tree, name):
    for i, node in enumerate(tree.nodes):
        if not node.children and node.label == name:
            return i
    raise KeyError(name)


# --- one SPR move -------------------------------------------------------------------------------------

# One SPR move on a copy of the species tree. `choose_moved` picks the subtree to move from the
# movable nodes, `choose_target` the branch to attach it to. Returns (gene tree, moved leaves,
# leaves below the target branch).
def spr(species, choose_moved, choose_target):
    tree = species.copy()
    total = len(tree.leaf_names())
    sizes = []
    for n in range(len(tree.nodes)):
        below = []
        leaves_below(tree, n, below)
        sizes.append(len(below))
    # a subtree may be moved if it is not the whole tree and leaves at least 3 other leaves
    movable = [n for n in reachable(tree) if n != tree.root and sizes[n] + 3 <= total]
    moved_node = choose_moved(tree, movable)
    moved = []
    leaves_below(tree, moved_node, moved)
    moved.sort()
    prune(tree, moved_node)
    targets = [n for n in reachable(tree) if n != tree.root]
    target = choose_target(tree, targets)
    regraft(tree, moved_node, target)
    target_leaves = []
    leaves_below(tree, target, target_leaves)
    target_leaves.sort()
    # read the written tree again, so that the result is clean (no detached nodes)
    return parse(tree.to_newick()), moved, target_leaves


# Cut node p from its parent; a parent left with one child is removed and its branches joined.
def prune(tree, p):
    parent = parents(tree)
    q = parent[p]
    tree.nodes[q].children = [c for c in tree.nodes[q].children if c != p]
    if len(tree.nodes[q].children) == 1:
        c = tree.nodes[q].children[0]
        g = parent[q]
        if g is not None:
            tree.nodes[c].length = (tree.nodes[c].length or 0.0) + (tree.nodes[q].length or 0.0)
            tree.nodes[g].children = [c if x == q else x for x in tree.nodes[g].children]
        else:
            tree.root = c
            tree.nodes[c].length = None


# Attach node p at the midpoint of the branch above node target.
def regraft(tree, p, target):
    up = parents(tree)[target]
    half = (tree.nodes[target].length or 0.0) / 2.0
    tree.nodes[target].length = half
    tree.nodes.append(Node(None, half, [target, p]))
    new = len(tree.nodes) - 1
    tree.nodes[up].children = [new if x == target else x for x in tree.nodes[up].children]


# --- the two transfer models -----------------------------------------------------------------------

# Random model: one random SPR that changes the topology of the species tree.
def random_transfer(species, rng):
    if len(species.leaf_names()) < 5:
        raise ValueError("a transfer needs at least 5 leaves")
    splits = species.splits()
    while True:
        tree, moved, target = spr(species,
                                  lambda t, movable: movable[rng.pick(len(movable))],
                                  lambda t, targets: targets[rng.pick(len(targets))])
        if tree.splits() != splits:
            return tree, moved, target


# Highway model: the recipient leaf moved next to the donor leaf.
def highway_transfer(species, recipient, donor):
    def moved_node(tree, movable):
        index = leaf_index(tree, recipient)
        assert index in movable
        return index
    return spr(species, moved_node, lambda tree, targets: leaf_index(tree, donor))


# Draw the recipient and the donor of a highway (both uniformly among the leaves, sorted by
# name). A pair is drawn again until the move changes at least `min_changed` splits.
def choose_highway(species, rng, min_changed=2):
    names = sorted(species.leaf_names())
    base = set(species.splits())
    while True:
        recipient = names[rng.pick(len(names))]
        others = [x for x in names if x != recipient]
        donor = others[rng.pick(len(others))]
        tree, _, _ = highway_transfer(species, recipient, donor)
        if len(base - set(tree.splits())) >= min_changed:
            return recipient, donor


# Draw several highways that share no genome. The first one is the pair that choose_highway
# alone would draw; a later pair is drawn again while it holds a genome of an earlier one.
def choose_highways(species, rng, count):
    pairs, used = [], set()
    while len(pairs) < count:
        pair = choose_highway(species, rng)
        if used.isdisjoint(pair):
            pairs.append(pair)
            used.update(pair)
    return pairs


# Which genes get a transfer: exactly round(genes x fraction) distinct genes (0-based, sorted).
# Rounding is half away from zero, as in the earlier generator.
def chosen_genes(genes, fraction, rng):
    k = int(decimal.Decimal(repr(genes * fraction)).to_integral_value(rounding=decimal.ROUND_HALF_UP))
    k = min(k, genes)
    order = list(range(genes))
    for i in range(k):
        j = i + rng.pick(genes - i)
        order[i], order[j] = order[j], order[i]
    return sorted(order[:k])
