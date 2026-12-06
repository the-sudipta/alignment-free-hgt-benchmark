"""Feature: restrict a very large Newick tree (the GTDB tree) to a few chosen leaves.

The GTDB tree has more than 100,000 leaves and is very deep, so it is read without recursion:
every node gets its parent and its label, then only the chosen leaves and the branching points
between them are kept. The result is written as topology only (no lengths, no labels inside).
"""


# Read the tree into parent links. Returns (parent list, leaf name per node or None, root).
def read_structure(text):
    parent, name = [], []
    stack = []            # open nodes: the current path from the root
    current = None        # the node just finished (a leaf or a closed group)
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "(":                       # a new inner node opens
            parent.append(stack[-1] if stack else None)
            name.append(None)
            stack.append(len(parent) - 1)
            current = None
            i += 1
        elif c in ",);":
            if c == ")":                   # the inner node closes
                current = stack.pop()
            else:
                current = None
            i += 1
        elif c == ":":                     # a branch length: skip it
            i += 1
            while i < n and text[i] not in ",);":
                i += 1
        else:                              # a label: of a leaf, or of the node just closed
            label, i = read_label(text, i)
            if current is None:            # a leaf
                parent.append(stack[-1] if stack else None)
                name.append(label)
                current = len(parent) - 1
    return parent, name, 0


# Read one label starting at position i (quoted or plain). Returns (label, next position).
def read_label(text, i):
    if text[i] == "'":
        j = text.index("'", i + 1)
        return text[i + 1:j], j + 1
    j = i
    while j < len(text) and text[j] not in ",):;:":
        j += 1
    return text[i:j].strip(), j


# The tree restricted to the chosen leaves, as Newick text (topology only).
# `rename` maps a chosen leaf name to the name written in the result.
def restrict(text, chosen, rename):
    parent, name, root = read_structure(text)
    children = {}
    for node, leaf in enumerate(name):
        if leaf in chosen:                 # walk up and record the path from this leaf
            child = node
            up = parent[node]
            while up is not None:
                already = up in children          # an earlier leaf already recorded the path above
                children.setdefault(up, set()).add(child)
                if already:
                    break
                child, up = up, parent[up]
    missing = set(chosen) - {leaf for leaf in name if leaf in chosen}
    if missing:
        raise ValueError(f"leaves not in the tree: {sorted(missing)}")
    return write(root, children, name, rename) + ";"


# Write a node: leaves by their new name; a node with one kept child is skipped.
def write(node, children, name, rename):
    kids = sorted(children.get(node, ()))
    while len(kids) == 1 and name[node] is None:
        node = kids[0]
        kids = sorted(children.get(node, ()))
    if not kids:
        return rename[name[node]]
    return "(" + ",".join(write(k, children, name, rename) for k in kids) + ")"
