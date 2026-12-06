"""Feature: NCBI genome assemblies - their assembly level, and their genome sequences.

Uses the public NCBI Datasets API (version 2). GTDB names a genome RS_GCF_... (RefSeq) or
GB_GCA_... (GenBank); NCBI uses the part after the prefix.
"""
import io
import json
import os
import time
import urllib.request
import zipfile

API = "https://api.ncbi.nlm.nih.gov/datasets/v2/genome/accession/"


# The NCBI accession of a GTDB genome name: RS_GCF_000006785.2 -> GCF_000006785.2.
def ncbi_accession(gtdb_name):
    return gtdb_name.split("_", 1)[1]


# Read a URL (three tries, a pause between them, at most 3 requests per second).
def fetch(url):
    for attempt in range(3):
        try:
            time.sleep(0.35)
            with urllib.request.urlopen(url, timeout=300) as r:
                return r.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(10)


# Assembly level of many accessions: {accession: level}, e.g. "Complete Genome".
def assembly_levels(accessions):
    levels = {}
    for start in range(0, len(accessions), 50):
        batch = accessions[start:start + 50]
        page_token = ""
        while True:
            url = API + ",".join(batch) + "/dataset_report?page_size=100" + (f"&page_token={page_token}" if page_token else "")
            report = json.loads(fetch(url))
            for r in report.get("reports", []):
                levels[r["accession"]] = r.get("assembly_info", {}).get("assembly_level", "")
            page_token = report.get("next_page_token", "")
            if not page_token:
                break
    return levels


# Download the genome sequences of one assembly (all records: chromosomes and plasmids) and
# write them as one FASTA file with plain upper-case sequence lines. Returns the file path.
def download_genome(accession, path):
    data = fetch(API + accession + "/download?include_annotation_type=GENOME_FASTA")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if n.endswith((".fna", ".fa", ".fasta"))]
        if not names:
            raise ValueError(f"no genome sequence in the download of {accession}")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="ascii", newline="\n") as out:
            for name in sorted(names):
                for line in z.read(name).decode("ascii").splitlines():
                    out.write(line + "\n" if line.startswith(">") else line.upper() + "\n")
    return path
