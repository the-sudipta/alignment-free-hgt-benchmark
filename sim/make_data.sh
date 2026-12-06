#!/bin/sh
# Makes the 20 new datasets of PROTOCOL.md (Section 2) on the development laptop, with
# IQ-TREE 2.4.0 for Windows (AliSim) and sim/genetrees.py.
#
# 0. Machine check: makes the earlier dataset hgt_h000_r1 again (species tree from the earlier
#    manifest, gene trees by genetrees.py, genome by AliSim) and stops unless its SHA-256 equals
#    the earlier manifest. AliSim gives other data on other processors (earlier Amendment 10a).
# 1. The new datasets, with the seeds of PROTOCOL.md.
# 2. Manifests (committed): data/manifests/datasets.tsv (commands, seeds, SHA-256),
#    the species trees, transfer tables and highway pairs.
# 3. One archive per dataset for the branch `data` (sequences.fasta and genes/partitions.nex).
#
# Usage (Git Bash, from the repository folder):
#   sh sim/make_data.sh <iqtree2.exe> <earlier repository> <python> <output folder>
set -eu
iq=${1:?path to iqtree2.exe 2.4.0}
old=${2:?earlier repository (for its species trees and manifest)}
py=${3:?python 3}
out=${4:?output folder}
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
raw="$out/raw"
man="data/manifests"
mkdir -p "$raw" "$man/trees" "$man/transfers" "$man/highway" "$out/archives"
"$iq" --version | head -n 1

genome() { # folder genome-seed
    (cd "$1" && "$iq" --alisim genome -Q genes/partitions.nex -t genes/gene_trees.nwk \
        --out-format fasta -seed "$2" > genome.log 2>&1)
    sed 's/[[:space:]]*$//' "$1/genome.fa" > "$1/sequences.fasta"
    rm -f "$1/genome.fa" "$1/genome.phy"
}

# 0. machine check
chk="$out/check_hgt_h000_r1"
rm -rf "$chk"; mkdir -p "$chk"
cp "$old/data/manifests/simulated/trees/hgt_h000_r1.nwk" "$chk/species.treefile"
"$py" sim/genetrees.py --species "$chk/species.treefile" --genes 1000 --gene-length 1000 \
    --fraction 0 --seed 7001 --model random --output "$chk/genes" > /dev/null
genome "$chk" 57001
want=$(awk -F'\t' '$1 == "hgt_h000_r1" { print $8 }' "$old/data/manifests/simulated/hgt.tsv")
got=$(sha256sum "$chk/sequences.fasta" | cut -d' ' -f1)
echo "machine check hgt_h000_r1: expected $want, made $got"
[ "$want" = "$got" ] || { echo "AliSim gives other data on this computer: stop"; exit 1; }

# 1. the new datasets
table="$man/datasets.tsv"
printf 'dataset\tmodel\tfraction\treplicate\tspecies_source\tgene_seed\tgenome_seed\tgenes_command\tgenome_command\tsequences_sha256\tspecies_tree_sha256\ttransfers_sha256\ttransferred_genes\n' > "$table"
one() { # id model fraction replicate gene-seed species-source
    id=$1; model=$2; h=$3; r=$4; seed=$5; src=$6
    gseed=$((seed + 50000))
    dir="$raw/$id"
    rm -rf "$dir"; mkdir -p "$dir"
    case "$src" in
        earlier:*) cp "$old/data/manifests/simulated/trees/${src#earlier:}.nwk" "$dir/species.treefile" ;;
        alisim:*)  (cd "$dir" && "$iq" --alisim species -t "RANDOM{yh/30}" -rlen 0.001 0.01 0.1 -m JC \
                        --length 10 -seed "${src#alisim:}" > species.log 2>&1)
                   rm -f "$dir/species.phy" ;;
    esac
    c2="python sim/genetrees.py --species species.treefile --genes 1000 --gene-length 1000 --fraction $h --seed $seed --model $model --output genes"
    c3="iqtree2 --alisim genome -Q genes/partitions.nex -t genes/gene_trees.nwk --out-format fasta -seed $gseed"
    "$py" sim/genetrees.py --species "$dir/species.treefile" --genes 1000 --gene-length 1000 \
        --fraction "$h" --seed "$seed" --model "$model" --output "$dir/genes" > /dev/null
    genome "$dir" "$gseed"
    cp "$dir/species.treefile" "$man/trees/$id.nwk"
    cp "$dir/genes/transfers.tsv" "$man/transfers/$id.tsv"
    [ -f "$dir/genes/highway.tsv" ] && cp "$dir/genes/highway.tsv" "$man/highway/$id.tsv"
    fa=$(sha256sum "$dir/sequences.fasta" | cut -d' ' -f1)
    st=$(sha256sum "$man/trees/$id.nwk" | cut -d' ' -f1)
    tx=$(sha256sum "$man/transfers/$id.tsv" | cut -d' ' -f1)
    n=$(($(wc -l < "$man/transfers/$id.tsv") - 1))
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$model" "$h" "$r" "$src" "$seed" "$gseed" "$c2" "$c3" "$fa" "$st" "$tx" "$n" >> "$table"
    echo "$id: $model h=$h, $n transferred genes, sequences SHA-256 $fa"
}
for r in 1 2 3 4 5; do one "hgt_hw020_r$r" highway 0.2 "$r" $((7200 + r)) "earlier:hgt_h020_r$r"; done
for r in 1 2 3 4 5; do one "hgt_hw040_r$r" highway 0.4 "$r" $((7300 + r)) "earlier:hgt_h040_r$r"; done
for r in 1 2 3 4 5; do one "hgt_h060_r$r" random 0.6 "$r" $((7400 + r)) "alisim:$((7400 + r))"; done
for r in 1 2 3 4 5; do one "hgt_h080_r$r" random 0.8 "$r" $((7500 + r)) "alisim:$((7500 + r))"; done

# 3. archives for the branch `data` (logs left out: they hold the computer's name and times)
for dir in "$raw"/hgt_*; do
    id=$(basename "$dir")
    tar --force-local -czf "$out/archives/$id.tar.gz" -C "$raw" "$id/sequences.fasta" "$id/genes/partitions.nex" "$id/genes/gene_trees.nwk"
done
ls -l "$out/archives"
echo "manifest: $table"
