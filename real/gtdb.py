"""Feature: GTDB files - download them, and read the genus of every species representative.

GTDB (Genome Taxonomy Database) publishes a tree of bacterial species representatives built from
120 marker proteins, and a taxonomy table for every genome.
"""
import gzip
import hashlib
import os
import urllib.request

RELEASE = "release232/232.0"
BASE = f"https://data.gtdb.ecogenomic.org/releases/{RELEASE}/"
FILES = ("bac120_r232.tree.gz", "bac120_taxonomy_r232.tsv.gz")


# Download one GTDB file into a folder (kept if it is already there). Returns its path.
def download(name, folder):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        os.makedirs(folder, exist_ok=True)
        urllib.request.urlretrieve(BASE + name, path + ".part")
        os.replace(path + ".part", path)
    return path


# SHA-256 of a file.
def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# Read the taxonomy table: {accession: genus name}, e.g. {"RS_GCF_000006785.2": "g__Streptococcus"}.
def genus_of_genomes(taxonomy_gz):
    genus = {}
    with gzip.open(taxonomy_gz, "rt", encoding="utf-8") as f:
        for line in f:
            accession, lineage = line.rstrip("\n").split("\t")
            for rank in lineage.split(";"):
                if rank.startswith("g__"):
                    genus[accession] = rank
    return genus


# Read the tree text (one Newick tree).
def tree_text(tree_gz):
    with gzip.open(tree_gz, "rt", encoding="utf-8") as f:
        return f.read().strip()
