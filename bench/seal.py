"""Feature: seal finished run folders with SHA-256, and check the seals later.

A seal is <run folder>/files.sha256: one line "<sha256>  <file>" per file of the run. A seal is
never overwritten; `check` reports every run whose files no longer match their seal.

Usage: python3 bench/seal.py seal  <results folder>
       python3 bench/seal.py check <results folder>
"""
import hashlib
import os
import sys

SEAL = "files.sha256"


# SHA-256 of one file.
def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# Every file of a run folder (forward-slash paths, sorted), without the seal itself.
def files_of(run):
    out = []
    for folder, dirs, names in os.walk(run):
        dirs.sort()
        rel = os.path.relpath(folder, run).replace("\\", "/")
        for name in sorted(names):
            if name != SEAL:
                out.append(name if rel == "." else f"{rel}/{name}")
    return out


# The run folders below a results folder: every folder with done.txt or failed.txt.
def run_folders(results):
    for folder, dirs, names in os.walk(results):
        dirs.sort()
        if "done.txt" in names or "failed.txt" in names:
            yield folder


# Seal every run folder that has no seal yet. Returns the number sealed.
def seal_all(results):
    count = 0
    for run in run_folders(results):
        path = os.path.join(run, SEAL)
        if os.path.exists(path):
            continue
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            for name in files_of(run):
                f.write(f"{sha256_of(os.path.join(run, name))}  {name}\n")
        count += 1
    return count


# Check every seal. Returns the list of runs whose files differ from their seal.
def check_all(results):
    bad = []
    for run in run_folders(results):
        path = os.path.join(run, SEAL)
        if not os.path.isfile(path):
            bad.append(f"{run}: no seal")
            continue
        sealed = dict(line.rstrip("\n").split("  ", 1)[::-1] for line in open(path, encoding="utf-8") if line.strip())
        now = {name: sha256_of(os.path.join(run, name)) for name in files_of(run)}
        if sealed != now:
            bad.append(run)
    return bad


# Command line.
def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("seal", "check"):
        sys.exit(__doc__)
    if sys.argv[1] == "seal":
        print(f"sealed {seal_all(sys.argv[2])} runs")
    else:
        bad = check_all(sys.argv[2])
        print(f"{len(bad)} runs differ from their seal")
        for b in bad:
            print("  " + b)
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
