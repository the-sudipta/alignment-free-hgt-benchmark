"""Feature: check that the stored JolyTree release gives the trees of the first study.

Runs JolyTree again on every dataset that has a sealed JolyTree run from the first study, and
compares the tree and the printed output (word length, sketch size, tree length) byte by byte.
The rule is in PROTOCOL_FOLLOWUP.md, Amendment 3. Nothing is written into the state branch.

Usage: python3 bench/check_jolytree.py <state checkout> <output folder> <scratch folder>
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets import REPO, all_datasets   # noqa: E402
from run_method import run_tool           # noqa: E402

COMPARED = ("tree.nwk", "stdout.txt")


# The content of a file, or None when it does not exist.
def read(path):
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        return f.read()


# The datasets with a sealed JolyTree run of the first study.
def first_study(state):
    return [d for d in all_datasets() if d.startswith(("hgt_", "real_"))
            and os.path.isfile(os.path.join(state, "results", d, "jolytree", "done.txt"))]


# Run JolyTree on one dataset and compare it with the sealed run. Returns {file: equal or not}.
def check(dataset, state, out, scratch):
    subprocess.check_call(["sh", "bench/get_input.sh", dataset], cwd=REPO, stdout=subprocess.DEVNULL)
    folder = os.path.join(out, dataset)
    run_tool("jolytree", "", dataset, folder, os.cpu_count() or 1, scratch)
    sealed = os.path.join(state, "results", dataset, "jolytree")
    return {name: read(os.path.join(folder, name)) is not None
            and read(os.path.join(folder, name)) == read(os.path.join(sealed, name)) for name in COMPARED}


# Check every dataset, write check.tsv, and fail when one file differs.
def main():
    state, out, scratch = (os.path.abspath(p) for p in sys.argv[1:4])
    os.makedirs(out, exist_ok=True)
    os.makedirs(scratch, exist_ok=True)
    rows = [(d, check(d, state, out, scratch)) for d in first_study(state)]
    lines = ["\t".join(["dataset", *COMPARED])]
    lines += ["\t".join([d, *("equal" if r[n] else "differs" for n in COMPARED)]) for d, r in rows]
    with open(os.path.join(out, "check.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    equal = {n: sum(r[n] for _, r in rows) for n in COMPARED}
    summary = f"{len(rows)} datasets; " + "; ".join(f"{n} equal in {equal[n]}" for n in COMPARED)
    differs = [d for d, r in rows if not all(r.values())]
    print(f"::notice title=JolyTree check::{summary}; differs: {', '.join(differs) or 'none'}")
    sys.exit(1 if differs or not rows else 0)


if __name__ == "__main__":
    main()
