"""Feature: make the real datasets of PROTOCOL.md (Amendment 1), from GTDB and NCBI.

For each genus: the GTDB species representatives of that genus -> keep complete genomes ->
seeded draw of up to 30 -> download each genome from NCBI -> the GTDB tree restricted to them.

Writes (committed): data/manifests/real/gtdb_files.tsv, candidates_<dataset>.tsv,
datasets.tsv, genomes.tsv, trees/<dataset>.nwk; and (branch data) archives/real/<dataset>.tar.gz.

Usage: python real/make_real_data.py <work folder>
"""
import csv
import os
import sys
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtdb                                                     # noqa: E402
from choose import SIZE, draw_order                             # noqa: E402
from ncbi import assembly_levels, download_genome, ncbi_accession  # noqa: E402
from prune import read_structure, restrict                      # noqa: E402

GENERA = {"real_streptococcus": "g__Streptococcus",
          "real_staphylococcus": "g__Staphylococcus",
          "real_neisseria": "g__Neisseria"}
MANIFESTS = os.path.join(REPO, "data", "manifests", "real")


# Write a TSV table (list of dicts) with the given columns.
def write_table(path, columns, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# The leaf name used for a genome: its NCBI accession with '.' replaced by '_' (several tools
# would read '.2' as a file extension).
def leaf_name(gtdb_name):
    return ncbi_accession(gtdb_name).replace(".", "_")


# Count the records and letters of a FASTA file.
def fasta_size(path):
    records = letters = 0
    for line in open(path, encoding="ascii"):
        if line.startswith(">"):
            records += 1
        else:
            letters += len(line.strip())
    return records, letters


# Make one real dataset. Returns (dataset row, genome rows).
def make_dataset(dataset, genus, representatives, genus_of, tree_text, work):
    # 1. candidates: species representatives of the genus with a complete genome
    members = sorted(g for g in representatives if genus_of.get(g) == genus)
    levels = assembly_levels([ncbi_accession(g) for g in members])
    rows = [{"gtdb_name": g, "accession": ncbi_accession(g),
             "assembly_level": levels.get(ncbi_accession(g), "not found"),
             "candidate": "yes" if levels.get(ncbi_accession(g)) == "Complete Genome" else "no"} for g in members]
    candidates = [r["gtdb_name"] for r in rows if r["candidate"] == "yes"]
    # 2. seeded draw; download genomes in draw order until SIZE are in
    folder = os.path.join(work, "raw", dataset)
    chosen, genomes = [], []
    order = draw_order(candidates)
    for rank, g in enumerate(order, 1):
        if len(chosen) == SIZE:
            break
        path = os.path.join(folder, leaf_name(g) + ".fasta")
        try:
            download_genome(ncbi_accession(g), path)
        except (OSError, ValueError) as e:
            print(f"  {g}: not downloaded ({e}); the next genome is used", flush=True)
            continue
        records, letters = fasta_size(path)
        chosen.append(g)
        genomes.append({"dataset": dataset, "gtdb_name": g, "file": leaf_name(g) + ".fasta",
                        "sha256": gtdb.sha256_of(path), "records": records, "letters": letters,
                        "draw_rank": rank})
        print(f"  {dataset}: {len(chosen)}/{SIZE} {g} ({records} records, {letters} letters)", flush=True)
    for r in rows:
        r["draw_rank"] = order.index(r["gtdb_name"]) + 1 if r["gtdb_name"] in order else ""
        r["chosen"] = "yes" if r["gtdb_name"] in chosen else "no"
    write_table(os.path.join(MANIFESTS, f"candidates_{dataset}.tsv"),
                ["gtdb_name", "accession", "assembly_level", "candidate", "draw_rank", "chosen"], rows)
    # 3. the reference tree: the GTDB tree restricted to the chosen genomes
    tree_path = os.path.join(MANIFESTS, "trees", dataset + ".nwk")
    os.makedirs(os.path.dirname(tree_path), exist_ok=True)
    with open(tree_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(restrict(tree_text, set(chosen), {g: leaf_name(g) for g in chosen}) + "\n")
    # 4. one archive for the branch data
    archive = os.path.join(work, "archives", "real", dataset + ".tar.gz")
    os.makedirs(os.path.dirname(archive), exist_ok=True)
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(folder, arcname=dataset)
    row = {"dataset": dataset, "genus": genus, "representatives": len(members),
           "complete_genomes": len(candidates), "genomes": len(chosen),
           "tree_sha256": gtdb.sha256_of(tree_path)}
    return row, genomes


# Make all real datasets.
def main():
    work = sys.argv[1]
    files = [gtdb.download(name, os.path.join(work, "gtdb")) for name in gtdb.FILES]
    write_table(os.path.join(MANIFESTS, "gtdb_files.tsv"), ["file", "url", "sha256"],
                [{"file": os.path.basename(p), "url": gtdb.BASE + os.path.basename(p), "sha256": gtdb.sha256_of(p)}
                 for p in files])
    tree_text = gtdb.tree_text(files[0])
    _, names, _ = read_structure(tree_text)
    representatives = [n for n in names if n]
    genus_of = gtdb.genus_of_genomes(files[1])
    print(f"GTDB tree: {len(representatives)} species representatives", flush=True)
    dataset_rows, genome_rows = [], []
    for dataset, genus in GENERA.items():
        row, genomes = make_dataset(dataset, genus, representatives, genus_of, tree_text, work)
        dataset_rows.append(row)
        genome_rows.extend(genomes)
        print(row, flush=True)
    write_table(os.path.join(MANIFESTS, "datasets.tsv"),
                ["dataset", "genus", "representatives", "complete_genomes", "genomes", "tree_sha256"], dataset_rows)
    write_table(os.path.join(MANIFESTS, "genomes.tsv"),
                ["dataset", "gtdb_name", "file", "sha256", "records", "letters", "draw_rank"], genome_rows)


if __name__ == "__main__":
    main()
