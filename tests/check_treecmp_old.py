"""One-off check (run once, its report is committed): recomputes the comparison table of every
finished reused run of the earlier benchmark with scripts/treecmp.py and compares it, line for
line, with the table stored in the earlier sealed state.

Usage: python tests/check_treecmp_old.py <earlier repository> <state ref> <report.tsv>
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import treecmp  # noqa: E402

old, ref, report = sys.argv[1], sys.argv[2], sys.argv[3]
METHODS = ["andi", "caster_site", "cdmaws", "cvtree", "fswm", "iqtree_true", "jolytree", "mash",
           "mashtree", "multispam", "peafowl", "phylonium", "sans", "sans_tuned", "skmer", "treeqmc",
           "wtreeqmc"]
AF = {"fish_mito", "ecoli", "ecoli_shigella_hgt", "yersinia_hgt"}


def reference(ds):
    if ds.startswith("sim_hgt_"):
        return os.path.join(old, "data", "references", "sim_hgt.nwk")
    if ds in AF:
        return os.path.join(old, "data", "references", ds + ".nwk")
    return os.path.join(old, "data", "manifests", "simulated", "trees", ds + ".nwk")


ls = subprocess.run(["git", "-C", old, "ls-tree", "-r", "--name-only", ref, "results/benchmark/"],
                    capture_output=True, text=True, check=True).stdout.split("\n")
files = set(ls)
cat = subprocess.Popen(["git", "-C", old, "cat-file", "--batch"], stdin=subprocess.PIPE,
                       stdout=subprocess.PIPE)


def show(path):
    cat.stdin.write(f"{ref}:{path}\n".encode())
    cat.stdin.flush()
    header = cat.stdout.readline().split()
    if header[-1] == b"missing":
        return None
    size = int(header[2])
    data = cat.stdout.read(size)
    cat.stdout.read(1)
    return data.decode("utf-8")


rows, same, differ = [], 0, 0
tmp = tempfile.mkdtemp()
for path in sorted(files):
    parts = path.split("/")
    if len(parts) != 5 or parts[4] != "comparison.tsv" or parts[3] not in METHODS:
        continue
    ds, method = parts[2], parts[3]
    if ds in ("smoke", "tuning", "speed"):   # installation checks and tuning: not evaluation runs
        continue
    folder = "/".join(parts[:4])
    if folder + "/done.txt" not in files:
        continue
    tree_name = "true_aln.treefile" if method == "iqtree_true" else "tree.nwk"
    tree = show(f"{folder}/{tree_name}")
    stored = show(path)
    if tree is None:
        rows.append((ds, method, "no tree file"))
        continue
    tf = os.path.join(tmp, "t.nwk")
    with open(tf, "w", encoding="utf-8") as f:
        f.write(tree)
    try:
        mine = treecmp.compare(tf, reference(ds))
    except Exception as e:  # noqa: BLE001
        rows.append((ds, method, f"error {e}"))
        differ += 1
        continue
    ok = mine == stored
    same += ok
    differ += not ok
    rows.append((ds, method, "equal" if ok else "DIFFERENT"))
with open(report, "w", encoding="utf-8", newline="\n") as f:
    f.write("dataset\tmethod\tresult\n")
    for r in rows:
        f.write("\t".join(r) + "\n")
print(f"equal {same}, different {differ}, total {len(rows)}")
