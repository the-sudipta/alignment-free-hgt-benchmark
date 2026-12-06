#!/bin/sh
# Feature: fetch the input of one dataset from the branch `data` and check it.
#
# Simulated datasets: archives/<dataset>.tar.gz -> data/raw/simulated/<dataset>/, and the
# SHA-256 of sequences.fasta must equal data/manifests/datasets.tsv.
# Real datasets: archives/real/<dataset>.tar.gz -> data/raw/real/<dataset>/, and the SHA-256 of
# every genome file must equal data/manifests/real/genomes.tsv.
#
# Usage (from the repository folder): sh bench/get_input.sh <dataset>
set -eu
ds=${1:?dataset}
git fetch -q --depth 1 origin data

# fetch and unpack one archive of the data branch into a folder
unpack() { # archive-path folder
    mkdir -p "$2"
    git show "FETCH_HEAD:$1" | tar -xzf - -C "$2"
}

if awk -F'\t' -v d="$ds" 'NR > 1 && $1 == d { found = 1 } END { exit !found }' data/manifests/datasets.tsv; then
    unpack "archives/$ds.tar.gz" data/raw/simulated
    want=$(awk -F'\t' -v d="$ds" '$1 == d { print $10 }' data/manifests/datasets.tsv)
    got=$(sha256sum "data/raw/simulated/$ds/sequences.fasta" | cut -d' ' -f1)
    [ "$want" = "$got" ] || { echo "SHA-256 of $ds differs from the manifest"; exit 1; }
    echo "$ds: sequences.fasta equals the manifest ($got)"
else
    unpack "archives/real/$ds.tar.gz" data/raw/real
    awk -F'\t' -v d="$ds" 'NR > 1 && $1 == d { print $4 "  data/raw/real/" d "/" $3 }' data/manifests/real/genomes.tsv \
        | sha256sum -c --quiet -
    echo "$ds: every genome equals the manifest"
fi
