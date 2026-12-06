#!/bin/sh
# Checks that sim/genetrees.py (random model) reproduces the generator of the earlier transfer
# series byte for byte: the gene trees, partitions and transfer tables of the 20 earlier H5
# datasets (seeds 7001-7305), compared with the earlier program's own output and with the
# transfer tables committed in the earlier repository; and fractions 0.6 and 0.8 (seed 9999).
#
# Usage: sh tests/test_genetrees.sh <earlier generator: Q-MAWS.exe of release 1.0.0>
#                                   <earlier repository> <python>
# Writes results/genetrees_check.tsv.
set -eu
old_gen=${1:?earlier generator}
old_repo=${2:?earlier repository}
py=${3:-python}
cd "$(dirname "$0")/.."
trees="$old_repo/data/manifests/simulated/trees"
committed="$old_repo/data/manifests/simulated/transfers"
work=$(mktemp -d)
out=results/genetrees_check.tsv
mkdir -p results
printf 'dataset\tfraction\tseed\tgene_trees\tpartitions\ttransfers\tcommitted_transfers\n' > "$out"
check() { # id species fraction seed
    "$old_gen" hgt-trees --species "$2" --genes 1000 --gene-length 1000 --fraction "$3" --seed "$4" --output "$work/old_$1" > /dev/null
    "$py" sim/genetrees.py --species "$2" --genes 1000 --gene-length 1000 --fraction "$3" --seed "$4" --model random --output "$work/new_$1" > /dev/null
    row="$1\t$3\t$4"
    for f in gene_trees.nwk partitions.nex transfers.tsv; do
        if cmp -s "$work/old_$1/$f" "$work/new_$1/$f"; then row="$row\tequal"; else row="$row\tDIFFERENT"; fi
    done
    if [ -f "$committed/$1.tsv" ]; then
        if cmp -s "$committed/$1.tsv" "$work/new_$1/transfers.tsv"; then row="$row\tequal"; else row="$row\tDIFFERENT"; fi
    else
        row="$row\t-"
    fi
    printf "$row\n" >> "$out"
}
li=0
for level in "h000 0" "h010 0.1" "h020 0.2" "h040 0.4"; do
    set -- $level
    for r in 1 2 3 4 5; do
        check "hgt_$1_r$r" "$trees/hgt_$1_r$r.nwk" "$2" $((7000 + 100 * li + r))
    done
    li=$((li + 1))
done
check fraction_0.6 "$trees/hgt_h040_r1.nwk" 0.6 9999
check fraction_0.8 "$trees/hgt_h040_r1.nwk" 0.8 9999
rm -rf "$work"
cat "$out"
if grep -q DIFFERENT "$out"; then echo "some outputs differ"; exit 1; fi
echo "all outputs equal"
