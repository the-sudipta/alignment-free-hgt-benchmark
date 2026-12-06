"""Feature: the gene trees of one simulated genome, for AliSim's topology-unlinked partitions.

Writes gene_trees.nwk (one tree per gene, in gene order), partitions.nex (one Jukes-Cantor
partition per gene), transfers.tsv (the transferred genes) and, for the highway model,
highway.tsv (the recipient and the donor).

Usage:
  python sim/genetrees.py --species species.nwk --genes 1000 --gene-length 1000
                          --fraction 0.4 --seed 7301 --model random|highway --output genes/
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from newick import parse                                                      # noqa: E402
from random_numbers import SplitMix64                                         # noqa: E402
from transfers import chosen_genes, choose_highway, highway_transfer, random_transfer  # noqa: E402


# Make the gene trees of one genome. Returns the text of the four output files
# (highway.tsv is None for the random model).
def make(species_text, genes, gene_length, fraction, seed, model):
    species = parse(species_text)
    rng = SplitMix64(seed)
    # 1. which genes are transferred (the same draws in both models)
    chosen = set(chosen_genes(genes, fraction, rng))
    # 2. for the highway model: one recipient and one donor for the whole genome
    highway = None
    if model == "highway" and chosen:
        recipient, donor = choose_highway(species, rng)
        tree, moved, target = highway_transfer(species, recipient, donor)
        highway = (recipient, donor, tree.to_newick(), moved, target)
    # 3. one tree per gene
    species_text_out = species.to_newick()
    trees, table = [], ["gene\tmoved\tattached_above"]
    for g in range(genes):
        if g not in chosen:
            trees.append(species_text_out)
            continue
        if model == "random":
            tree, moved, target = random_transfer(species, rng)
            trees.append(tree.to_newick())
        else:
            trees.append(highway[2])
            moved, target = highway[3], highway[4]
        table.append(f"{g + 1}\t{','.join(moved)}\t{','.join(target)}")
    highway_text = f"recipient\tdonor\n{highway[0]}\t{highway[1]}\n" if highway else None
    return ("\n".join(trees) + "\n", partitions_text(genes, gene_length),
            "\n".join(table) + "\n", highway_text)


# The NEXUS partition file: gene g covers sites (g-1)*length+1 to g*length, model JC.
def partitions_text(genes, gene_length):
    lines = ["#nexus", "begin sets;"]
    for g in range(genes):
        start = g * gene_length + 1
        lines.append(f"    charset gene_{g + 1} = {start}-{start + gene_length - 1};")
    parts = ", ".join(f"JC:gene_{g}" for g in range(1, genes + 1))
    lines.append(f"    charpartition genes = {parts};")
    lines.append("end;")
    return "\n".join(lines) + "\n"


# Write the output files into a folder.
def write_outputs(folder, trees, partitions, transfers, highway):
    os.makedirs(folder, exist_ok=True)
    files = {"gene_trees.nwk": trees, "partitions.nex": partitions, "transfers.tsv": transfers,
             "highway.tsv": highway}
    for name, text in files.items():
        if text is not None:
            with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)


# Command line: read the options, make the files, write them.
def main(argv=None):
    a = argparse.ArgumentParser(description="Gene trees with horizontal gene transfer.")
    a.add_argument("--species", required=True)
    a.add_argument("--genes", type=int, required=True)
    a.add_argument("--gene-length", type=int, required=True)
    a.add_argument("--fraction", type=float, required=True)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--model", choices=("random", "highway"), required=True)
    a.add_argument("--output", required=True)
    o = a.parse_args(argv)
    if not 0.0 <= o.fraction <= 1.0 or o.genes < 1 or o.gene_length < 1:
        sys.exit("--fraction must be between 0 and 1, --genes and --gene-length at least 1")
    with open(o.species, encoding="utf-8") as f:
        species_text = f.read()
    outputs = make(species_text, o.genes, o.gene_length, o.fraction, o.seed, o.model)
    write_outputs(o.output, *outputs)
    count = outputs[2].count("\n") - 1
    print(f"{o.genes} genes of {o.gene_length} sites; {count} with a transfer "
          f"({o.model}, seed {o.seed}); written to {o.output}")


if __name__ == "__main__":
    main()
