#!/bin/sh
# Makes the 70 datasets of PROTOCOL_FOLLOWUP.md on the development laptop, with IQ-TREE 2.4.0 for
# Windows (AliSim) and sim/genetrees.py. Run it only after the protocol is registered.
#
# 0. Machine check: makes hgt_h000_r1 of the earlier benchmark again and stops unless its SHA-256
#    equals the earlier manifest.
# 1. The datasets, with the seeds of the protocol. Several are made at the same time.
# 2. Manifests: rows added to <manifests>/datasets.tsv, species trees, transfers, highway pairs.
# 3. One archive per dataset for the branch `data`.
#
# Usage (Git Bash, from the repository folder):
#   sh sim/make_followup_data.sh <iqtree2.exe> <python> <output folder> <manifests folder>
# For a test with other seeds (never the registered ones): SEED_SHIFT=900000 REPLICATES="1" sh ...
set -eu
iq=${1:?path to iqtree2.exe 2.4.0}
py=${2:?python 3}
out=${3:?output folder}
man=${4:?manifests folder (data/manifests for the real data)}
shift_by=${SEED_SHIFT:-0}
replicates=${REPLICATES:-1 2 3 4 5 6 7 8 9 10}
jobs=${JOBS:-4}
cd "$(dirname "$0")/.."
raw="$out/raw"
mkdir -p "$raw" "$out/rows" "$out/archives" "$man/trees" "$man/transfers" "$man/highway"
if [ -f "$man/datasets.tsv" ] && grep -q '^e[12]_' "$man/datasets.tsv"; then
    echo "$man/datasets.tsv already holds follow-up datasets: stop"; exit 1
fi

# the genome of one dataset folder (genes/ is already there)
genome() { # folder genome-seed
    (cd "$1" && "$iq" --alisim genome -Q genes/partitions.nex -t genes/gene_trees.nwk \
        --out-format fasta -seed "$2" > genome.log 2>&1)
    sed 's/[[:space:]]*$//' "$1/genome.fa" > "$1/sequences.fasta"
    rm -f "$1/genome.fa" "$1/genome.phy"
}

# one dataset: files, manifest copies, table row (kept in its own file) and archive
one() { # id model-name fraction replicate species-and-gene-seed genetrees-options
    id=$1; name=$2; h=$3; r=$4; seed=$5; options=$6
    gseed=$((seed + 50000))
    dir="$raw/$id"
    rm -rf "$dir"; mkdir -p "$dir"
    (cd "$dir" && "$iq" --alisim species -t "RANDOM{yh/30}" -rlen 0.001 0.01 0.1 -m JC \
        --length 10 -seed "$seed" > species.log 2>&1)
    rm -f "$dir/species.phy"
    c2="python sim/genetrees.py --species species.treefile --genes 1000 --gene-length 1000 --fraction $h --seed $seed $options --output genes"
    c3="iqtree2 --alisim genome -Q genes/partitions.nex -t genes/gene_trees.nwk --out-format fasta -seed $gseed"
    # shellcheck disable=SC2086   # the options are several words
    "$py" sim/genetrees.py --species "$dir/species.treefile" --genes 1000 --gene-length 1000 \
        --fraction "$h" --seed "$seed" $options --output "$dir/genes" > /dev/null
    genome "$dir" "$gseed"
    cp "$dir/species.treefile" "$man/trees/$id.nwk"
    cp "$dir/genes/transfers.tsv" "$man/transfers/$id.tsv"
    if [ -f "$dir/genes/highway.tsv" ]; then cp "$dir/genes/highway.tsv" "$man/highway/$id.tsv"; fi
    fa=$(sha256sum "$dir/sequences.fasta" | cut -d' ' -f1)
    st=$(sha256sum "$man/trees/$id.nwk" | cut -d' ' -f1)
    tx=$(sha256sum "$man/transfers/$id.tsv" | cut -d' ' -f1)
    n=$(($(wc -l < "$man/transfers/$id.tsv") - 1))
    tar --force-local -czf "$out/archives/$id.tar.gz" -C "$raw" "$id/sequences.fasta" "$id/genes/partitions.nex" "$id/genes/gene_trees.nwk"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$name" "$h" "$r" "alisim:$seed" "$seed" "$gseed" "$c2" "$c3" "$fa" "$st" "$tx" "$n" > "$out/rows/$id.tsv"
    echo "$id: $name h=$h, $n transferred genes, sequences SHA-256 $fa"
}

# the list of datasets: id|model|h|replicate|seed|options of genetrees.py
list() {
    for r in $replicates; do
        a=$((8200 + r + shift_by)); b=$((8400 + r + shift_by))
        echo "e1_rd020_r$r|random|0.2|$r|$a|--model random"
        echo "e1_hw020_r$r|highway|0.2|$r|$a|--model highway"
        echo "e1_rd040_r$r|random|0.4|$r|$b|--model random"
        echo "e1_hw040_r$r|highway|0.4|$r|$b|--model highway"
        echo "e2_hw3x040_r$r|highway3|0.4|$r|$b|--model highway --highways 3"
        echo "e2_gtrrd040_r$r|random-gtr|0.4|$r|$b|--model random --dna gtr"
        echo "e2_gtrhw040_r$r|highway-gtr|0.4|$r|$b|--model highway --dna gtr"
    done
}

# 0. machine check
chk="$out/check_hgt_h000_r1"
rm -rf "$chk"; mkdir -p "$chk"
cp earlier/data/manifests/trees/hgt_h000_r1.nwk "$chk/species.treefile"
"$py" sim/genetrees.py --species "$chk/species.treefile" --genes 1000 --gene-length 1000 \
    --fraction 0 --seed 7001 --model random --output "$chk/genes" > /dev/null
genome "$chk" 57001
want=$(awk -F'\t' '$1 == "hgt_h000_r1" { print $8 }' earlier/data/manifests/hgt.tsv)
got=$(sha256sum "$chk/sequences.fasta" | cut -d' ' -f1)
echo "machine check hgt_h000_r1: expected $want, made $got"
[ "$want" = "$got" ] || { echo "AliSim gives other data on this computer: stop"; exit 1; }

# 1. the datasets, $jobs at a time
rm -f "$out/rows"/*.tsv
running=0
list > "$out/list.txt"
while IFS='|' read -r id name h r seed options; do
    one "$id" "$name" "$h" "$r" "$seed" "$options" &
    running=$((running + 1))
    if [ "$running" -ge "$jobs" ]; then wait; running=0; fi
done < "$out/list.txt"
wait

# 2. the table, in the order of the list; every dataset must be there
while IFS='|' read -r id rest; do
    [ -s "$out/rows/$id.tsv" ] || { echo "$id was not made: stop"; exit 1; }
done < "$out/list.txt"
if [ ! -f "$man/datasets.tsv" ]; then head -n 1 data/manifests/datasets.tsv > "$man/datasets.tsv"; fi
while IFS='|' read -r id rest; do cat "$out/rows/$id.tsv"; done < "$out/list.txt" >> "$man/datasets.tsv"
echo "manifest: $man/datasets.tsv ($(wc -l < "$out/list.txt") datasets added)"
