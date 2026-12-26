"""Feature: the gene trees of one simulated genome, for AliSim's topology-unlinked partitions.

Writes gene_trees.nwk (one tree per gene, in gene order), partitions.nex (one partition per
gene, Jukes-Cantor or GTR), transfers.tsv (the transferred genes) and, for the highway model,
highway.tsv (the recipient and the donor of every highway).

Usage:
  python sim/genetrees.py --species species.nwk --genes 1000 --gene-length 1000
                          --fraction 0.4 --seed 7301 --model random|highway --output genes/
                          [--highways 3] [--dna gtr]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gene_rates import MODELS, gene_speeds, scale_tree                         # noqa: E402
from newick import parse                                                      # noqa: E402
from random_numbers import SplitMix64                                         # noqa: E402
from transfers import chosen_genes, choose_highways, highway_transfer, random_transfer  # noqa: E402


# Make the gene trees of one genome. Returns the text of the four output files
# (highway.tsv is None for the random model).
def make(species_text, genes, gene_length, fraction, seed, model, highway_count=1, dna="jc"):
    species = parse(species_text)
    rng = SplitMix64(seed)
    # 1. which genes are transferred (the same draws in both models)
    chosen = set(chosen_genes(genes, fraction, rng))
    # 2. for the highway model: the recipient and the donor of every highway of the genome
    highways = []
    if model == "highway" and chosen:
        for recipient, donor in choose_highways(species, rng, highway_count):
            tree, moved, target = highway_transfer(species, recipient, donor)
            highways.append((recipient, donor, tree.to_newick(), moved, target))
    # 3. one tree per gene; the transferred genes take the highways in turn
    transferred = 0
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
            _, _, text, moved, target = highways[transferred % len(highways)]
            trees.append(text)
        transferred += 1
        table.append(f"{g + 1}\t{','.join(moved)}\t{','.join(target)}")
    highway_text = None
    if highways:
        highway_text = "recipient\tdonor\n" + "".join(f"{h[0]}\t{h[1]}\n" for h in highways)
    # 4. the speed of every gene
    trees = [scale_tree(t, s) for t, s in zip(trees, gene_speeds(genes, seed, dna))]
    return ("\n".join(trees) + "\n", partitions_text(genes, gene_length, MODELS[dna]),
            "\n".join(table) + "\n", highway_text)


# The NEXUS partition file: gene g covers sites (g-1)*length+1 to g*length.
def partitions_text(genes, gene_length, dna_model="JC"):
    lines = ["#nexus", "begin sets;"]
    for g in range(genes):
        start = g * gene_length + 1
        lines.append(f"    charset gene_{g + 1} = {start}-{start + gene_length - 1};")
    parts = ", ".join(f"{dna_model}:gene_{g}" for g in range(1, genes + 1))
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
    a.add_argument("--highways", type=int, default=1, help="highways per genome (highway model)")
    a.add_argument("--dna", choices=sorted(MODELS), default="jc")
    a.add_argument("--output", required=True)
    o = a.parse_args(argv)
    if not 0.0 <= o.fraction <= 1.0 or o.genes < 1 or o.gene_length < 1 or o.highways < 1:
        sys.exit("--fraction must be between 0 and 1, --genes, --gene-length and --highways at least 1")
    with open(o.species, encoding="utf-8") as f:
        species_text = f.read()
    outputs = make(species_text, o.genes, o.gene_length, o.fraction, o.seed, o.model, o.highways, o.dna)
    write_outputs(o.output, *outputs)
    count = outputs[2].count("\n") - 1
    print(f"{o.genes} genes of {o.gene_length} sites; {count} with a transfer "
          f"({o.model}, seed {o.seed}); written to {o.output}")


if __name__ == "__main__":
    main()
