"""Feature: phylogenetic trees in Newick format (read, write, leaves and splits).

A tree is a list of nodes. Reading gives every node its index in post-order (children before
their parent), as the earlier generator did; the random transfers depend on this numbering.
"""
import decimal


class Node:
    """One node: an optional label, an optional branch length and its children (indices)."""

    def __init__(self, label=None, length=None, children=None):
        self.label = label
        self.length = length
        self.children = children if children is not None else []


class Tree:
    """A tree: its nodes and the index of its root."""

    def __init__(self, nodes, root):
        self.nodes = nodes
        self.root = root

    # Make an independent copy of the tree.
    def copy(self):
        return Tree([Node(n.label, n.length, list(n.children)) for n in self.nodes], self.root)

    # Leaf names, from left to right.
    def leaf_names(self):
        out, stack = [], [self.root]
        while stack:
            n = stack.pop()
            node = self.nodes[n]
            if node.children:
                stack.extend(reversed(node.children))
            else:
                out.append(node.label or "")
        return out

    # The tree as Newick text (with branch lengths).
    def to_newick(self):
        out = []
        write_node(self, self.root, out)
        return "".join(out) + ";"

    # The non-trivial splits of the tree, read as unrooted. Each split is given by the side
    # that does not hold the alphabetically first leaf, as a sorted tuple; the list is sorted.
    def splits(self):
        names = sorted(self.leaf_names())
        out = set()
        collect_splits(self, self.root, names, out)
        return sorted(out)


# Read one Newick tree from text (the final ';' is required).
def parse(text):
    reader = _Reader(text.strip())
    root = reader.subtree()
    reader.skip()
    if reader.pos >= len(reader.s) or reader.s[reader.pos] != ";":
        raise ValueError("expected ';' at the end of the tree")
    return Tree(reader.nodes, root)


class _Reader:
    """Reads Newick text one node at a time (used only by parse)."""

    def __init__(self, s):
        self.s, self.pos, self.nodes = s, 0, []

    # Skip white space and [comments].
    def skip(self):
        while self.pos < len(self.s):
            c = self.s[self.pos]
            if c.isspace():
                self.pos += 1
            elif c == "[":
                self.pos = self.s.index("]", self.pos) + 1
            else:
                break

    # Read a plain word (stops at a Newick symbol or white space).
    def word(self):
        start = self.pos
        while self.pos < len(self.s) and self.s[self.pos] not in "():;,[" and not self.s[self.pos].isspace():
            self.pos += 1
        return self.s[start:self.pos]

    # Read a label: quoted ('...' with '' for a quote) or plain; None if there is none.
    def label(self):
        self.skip()
        if self.pos < len(self.s) and self.s[self.pos] == "'":
            self.pos += 1
            out = []
            while True:
                if self.s[self.pos] == "'":
                    if self.s[self.pos + 1:self.pos + 2] == "'":
                        out.append("'")
                        self.pos += 2
                        continue
                    self.pos += 1
                    return "".join(out)
                out.append(self.s[self.pos])
                self.pos += 1
        return self.word() or None

    # Read ':<length>' if it is there.
    def length(self):
        self.skip()
        if self.pos < len(self.s) and self.s[self.pos] == ":":
            self.pos += 1
            self.skip()
            return float(self.word())
        return None

    # Read one subtree and return the index of its node.
    def subtree(self):
        children = []
        self.skip()
        if self.s[self.pos] == "(":
            self.pos += 1
            while True:
                children.append(self.subtree())
                self.skip()
                if self.s[self.pos] == ",":
                    self.pos += 1
                elif self.s[self.pos] == ")":
                    self.pos += 1
                    break
                else:
                    raise ValueError(f"expected ',' or ')' at position {self.pos}")
        label = self.label()
        length = self.length()
        if not children and label is None:
            raise ValueError("a leaf has no name")
        self.nodes.append(Node(label, length, children))
        return len(self.nodes) - 1


# Write one node and everything below it into the list `out`.
def write_node(tree, n, out):
    node = tree.nodes[n]
    if node.children:
        out.append("(")
        for i, child in enumerate(node.children):
            if i:
                out.append(",")
            write_node(tree, child, out)
        out.append(")")
    if node.label is not None:
        out.append(quote(node.label))
    if node.length is not None:
        out.append(":" + number_text(node.length))


# Put a label in quotes when it holds a Newick symbol or white space.
def quote(label):
    if label == "" or any(c in "()[]':;," or c.isspace() for c in label):
        return "'" + label.replace("'", "''") + "'"
    return label


# A number as the earlier generator wrote it: the shortest text that reads back to the same
# number, never with an exponent, and without a trailing '.0'.
def number_text(x):
    text = repr(float(x))
    if "e" in text or "E" in text:
        text = format(decimal.Decimal(text), "f")
    if text.endswith(".0"):
        text = text[:-2]
    return text


# Add the split above node n (and every node below it) to `out`; return the leaves below n.
def collect_splits(tree, n, names, out):
    node = tree.nodes[n]
    if not node.children:
        leaves = [node.label or ""]
    else:
        leaves = []
        for child in node.children:
            leaves.extend(collect_splits(tree, child, names, out))
    side = sorted(leaves)
    if 2 <= len(side) <= len(names) - 2:
        if names[0] in side:
            inside = set(side)
            side = [x for x in names if x not in inside]
        out.add(tuple(side))
    return leaves
