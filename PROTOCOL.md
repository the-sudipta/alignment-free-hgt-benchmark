# Protocol: alignment-free species trees under directional and random gene transfer

This protocol is committed **before any of the new datasets below exists**. Its commit date in this
public repository is its registration date. Later changes are made only as dated amendments at the
end of this file, each committed before the runs it concerns.

## 1. What this study is

This is a benchmark of alignment-free methods for species trees from whole genomes when genes move
between lineages by horizontal gene transfer (HGT). It has two parts.

1. **Earlier benchmark (reused).** We reuse the finished, sealed runs of an earlier benchmark that we
   pre-registered and ran ourselves: repository `the-sudipta/q-maws`, file
   `docs/PREREGISTRATION.md` (Amendments 8 to 10d), sealed state on the branch
   `benchmark-cloud-state`, commit `fb13050f32f17d275f0a19f9034811f24e7094a4`, final analysis in
   commit `e30630c5`. We reuse only the runs of the twelve independently developed alignment-free
   methods and of the four alignment-based references listed in Section 3, on its 59 evaluation
   datasets, and its tuning outcome.
2. **New extension (registered here).** Twenty new simulated datasets with two kinds of transfer
   that the earlier benchmark did not cover: directional transfer ("highways") and random transfer
   of more than half of the genes.

**What we knew when writing this.** We have seen every result of the earlier benchmark. The
hypotheses below concern only the twenty new datasets, which do not exist at the time of this
commit. Results on the reused datasets are reported as descriptive results of the earlier
pre-registered study, not as new tests.

**Our own methods are left out.** Two methods of the earlier benchmark were developed by the authors
of this study (ML-MAWS and Q-MAWS). They are not part of this study. Their runs are not reused,
they are not run on the new datasets, and they enter no table, figure or test. This removes the
conflict of interest of benchmarking our own methods. The earlier ranks are therefore recomputed
over the twelve independent methods; this is a stated difference from the earlier analysis.

## 2. New datasets

All new datasets have 30 taxa and genomes of 1,000 genes of 1,000 sites (Jukes-Cantor), like the
earlier transfer series H5. Each gene is simulated on its own gene tree with AliSim topology-unlinked
partitions. Gene trees are made by `sim/genetrees.py`. Its random model reproduces the generator of
the earlier transfer series byte for byte (gene trees, partitions and transfer tables of all 20
earlier H5 datasets, and of fractions 0.6 and 0.8; `tests/test_genetrees.sh`).

| Dataset | Transfer model | Fraction h | Species tree | Gene seed | Genome seed |
|---|---|---|---|---|---|
| `hgt_hw020_r1`-`r5` | highway | 0.2 | that of `hgt_h020_r<r>` (earlier) | 7200 + r | 57200 + r |
| `hgt_hw040_r1`-`r5` | highway | 0.4 | that of `hgt_h040_r<r>` (earlier) | 7300 + r | 57300 + r |
| `hgt_h060_r1`-`r5` | random | 0.6 | new, AliSim seed 7400 + r | 7400 + r | 57400 + r |
| `hgt_h080_r1`-`r5` | random | 0.8 | new, AliSim seed 7500 + r | 7500 + r | 57500 + r |

- **Random transfer** (as in the earlier series): exactly round(1000 h) genes, chosen at random,
  each get their own random subtree prune-and-regraft (SPR) of the species tree. The moved subtree
  keeps its stem length and is attached at the midpoint of a random edge outside it. Moves that give
  back the species tree are drawn again.
- **Highway transfer** (new): one recipient genome and one donor genome are drawn once per dataset.
  The recipient is drawn uniformly among the leaves; the donor uniformly among the other leaves; a
  pair is drawn again until moving the recipient next to the donor changes at least two splits of
  the species tree. Every transferred gene gets this same move: the recipient leaf is cut and
  attached at the midpoint of the donor's branch. Transfer therefore gives one coherent competing
  signal, as repeated transfer between the same lineages does in nature.
- **Pairing.** Each highway dataset uses the species tree, gene seed and genome seed of the random
  dataset with the same h and replicate from the earlier series. The same genes are therefore
  transferred in both; only the kind of move differs.
- New species trees (h = 0.6 and 0.8) use the earlier command:
  `iqtree2 --alisim species -t RANDOM{yh/30} -rlen 0.001 0.01 0.1 -m JC --length 10 -seed <seed>`.
- Genomes: `iqtree2 --alisim genome -Q genes/partitions.nex -t genes/gene_trees.nwk --out-format
  fasta -seed <genome seed>`, IQ-TREE 2.4.0 for Windows (SHA-256 of the release archive
  `93f488a6cfef96ef664b23fefe5be97c2c80ebcae9cd2031c0cac92b467278be`), on the development laptop,
  because AliSim gives other data on other processors (earlier Amendment 10a). Before the new data
  are made, the script makes one earlier dataset again (`hgt_h000_r1`) and requires its SHA-256 to
  equal the earlier manifest. Every new genome, species tree and transfer table is hashed and the
  hashes are committed (`data/manifests/`) before any run.

## 3. Methods

The twelve independently developed alignment-free methods of the earlier benchmark, at the same
versions or commits and with the same commands (earlier Amendment 8b; `config/versions.tsv`):
andi, CD-MAWS, CVTree, FSWM, JolyTree, Mash, mashtree, Multi-SpaM, Peafowl, phylonium, SANS and
Skmer. Methods that return distances get a neighbour-joining tree, as before. Every method runs with
its published default. SANS also runs with its tuned setting (k = 15); the other six tunable methods
kept their defaults in the earlier tuning on six separate datasets, so they have no tuned run.
Tuning is not repeated.

Alignment-based references, on every new dataset (true alignment and gene boundaries are known):
IQ-TREE 2.4.0 with ModelFinder on the true genome alignment, CASTER-site on the same alignment, and
TREE-QMC and weighted TREE-QMC on FastTree 2 gene trees (one per gene). They are reported but never
ranked with the alignment-free methods.

## 4. Runs

GitHub-hosted Linux runners of this public repository, by the committed workflow
`.github/workflows/benchmark.yml`, with the earlier run rules: every method alone in its run
folder, a limit of 5 h 30 min per run for the alignment-free methods, every failure recorded as a
result, every finished run sealed with SHA-256 values and committed to the branch `state`. Distances
to the true species tree are computed by `scripts/treecmp.py`, which reproduces the stored
comparison of every reused run exactly (`results/treecmp_check_earlier_runs.tsv`).

## 5. Measures

- **nRF** (normalised Robinson-Foulds distance) and **nQD** (normalised quartet distance) to the true
  species tree.
- **Donor attraction** (highway datasets only): whether the recipient and the donor are sister
  leaves (a cherry) in the estimated tree. In the true species tree they are not.

## 6. Hypotheses and tests

**D1 (confirmatory).** For a given method, directional (highway) transfer gives a higher tree error
than random transfer of the same fraction of genes.
- Data: the ten pairs (highway, random) with h = 0.2 and 0.4, replicates 1 to 5.
- Test: per method (the twelve methods with their defaults), exact one-sided Wilcoxon signed-rank
  test on the paired nRF differences (highway minus random), zero differences dropped, all 2^n sign
  assignments. Holm correction across the twelve methods.
- Supported for a method if its Holm-adjusted p < 0.05 and its median difference is above 0.
- Reported with every test: n, the median difference, the Hodges-Lehmann estimate, a bootstrap 95%
  interval of the median difference (10,000 resamples of the pairs, seed 1) and every pair.
  The same analysis for nQD is reported as secondary.
- A pair in which one run failed is left out; failures are reported.

**D2 (descriptive).** Per method and per h (0.2, 0.4): the share of highway datasets with donor
attraction.

**D3 (descriptive).** Random transfer from h = 0 to 0.8: per method, the median nRF at
h = 0, 0.1, 0.2, 0.4 (earlier series), 0.6 and 0.8 (new), with bootstrap 95% intervals, and
Kendall's tau between h and nRF over the 30 datasets. No hypothesis is tested.

**Power, stated in advance.** With at most ten pairs, D1 can reach p < 0.05 after the Holm
correction only for methods whose error rises in nearly every pair. Methods with zero error in both
members of most pairs cannot be supported. Both outcomes are reported.

## 7. Reporting

Every result above is reported, whatever it shows. Any analysis not listed here is labelled
exploratory. The alignment-free methods are compared with each other; the alignment-based
references give the error reached with the true alignment or gene trees.

## Amendments

### Amendment 1 (6 December 2026; before any run and before any real genome was downloaded)

**What had been done or seen when this was written.** The 20 new simulated datasets of Section 2
were made (machine check passed: `hgt_h000_r1` was made again with SHA-256
`139fb31e...441b`, equal to the earlier manifest); their hashes are committed with this
amendment. No method has run on them. No real genome below has been chosen or downloaded.

1. **One repository.** Everything this study uses is kept in this repository, so that nothing has
   to be looked up elsewhere. The finished runs reused from our earlier benchmark (Section 1),
   their SHA-256 seals, the earlier pre-registration text, the earlier data manifests and the
   earlier simulated genomes are copied into the folder `earlier/` (and the genomes into the
   branch `data`). They are copies, not new results: they were made and sealed in our earlier,
   pre-registered study, before this protocol was written.
2. **Code in small modules.** The code is split by feature, with the same behaviour:
   `sim/` (random numbers, Newick trees, transfers, gene trees), `metrics/` (tree distances),
   `bench/` (datasets, methods, runs, seals). The tree-distance code replaces the earlier
   program's comparison command; it reproduces the stored comparison of all 741 reused evaluation
   runs exactly. The gene-tree code still reproduces the earlier generator byte for byte, and it
   gives the same files for all 20 new datasets. File names change accordingly:
   `scripts/treecmp.py` is now `metrics/compare_trees.py`, its check
   `results/treecmp_check_earlier_runs.tsv` is now `results/check_earlier_comparisons.tsv`, and
   the versions of Section 3 are those of `bench/tools/install_tools.sh` (written per runner to
   `versions/` of the branch `state`).
3. **Cloud jobs.** Instead of waves of packed jobs, there is one job per dataset and group of
   methods (Peafowl; Multi-SpaM; all other tools with the references), at most 20 at a time. The
   commands, settings and the time limit of 5 h 30 min per run do not change.
4. **Real datasets** (new; registered here before any genome is chosen or downloaded).
   - Source: GTDB release 232 (`bac120_r232.tree` and `bac120_taxonomy_r232.tsv`; their SHA-256
     values are recorded when they are downloaded).
   - Three genera known for frequent gene transfer and recombination: `g__Streptococcus`,
     `g__Staphylococcus` and `g__Neisseria`. Dataset names: `real_streptococcus`,
     `real_staphylococcus`, `real_neisseria`.
   - Candidates: the leaves of `bac120_r232.tree` (GTDB species representatives) whose GTDB genus
     is exactly that genus, and whose NCBI assembly level is "Complete Genome" (NCBI Datasets,
     queried once; the answer is recorded).
   - Choice: candidates sorted by accession; up to 30 are drawn without replacement by a
     Fisher-Yates draw with `SplitMix64(2026)` (the generator of Section 2). If there are 30 or
     fewer, all are used. A genome that cannot be downloaded is replaced by the next one drawn.
   - Genome: every sequence of the assembly (chromosomes and plasmids), the GENOME_FASTA of NCBI
     Datasets, one file per genome; SHA-256 recorded.
   - Reference tree: `bac120_r232.tree` restricted to the chosen leaves (topology only). It is an
     estimate from 120 marker proteins, not a known truth; this is stated wherever it is used.
   - Methods: the twelve alignment-free methods (and SANS with k = 15). There are no
     alignment-based references, since no true alignment exists.
   - **D4 (descriptive).** Per method and real dataset: nRF and nQD to the GTDB tree, and
     failures. No hypothesis is tested on the real data.

### Amendment 2 (6 December 2026; after the runs and before any analysis)

**What had been seen when this was written.** Both workflow runs had finished (runs 47602884392 and
47603814362). Of their 399 runs, 390 gave a tree and 9 failed. We read the outcome of every run, the
logs of the 9 failed runs, and the leaf names of three FSWM trees on simulated data (to check
point 1). No result on the real datasets was read, no results were summarised, and no analysis
was run.

1. **FSWM on the real datasets failed because of our wrapper.** FSWM writes its distance matrix in
   strict PHYLIP format, which keeps only the first 10 characters of a name. The real genomes are
   named by their NCBI accessions, such as `GCF_900187305_1`, and many of these share their first
   10 characters. Our neighbour-joining step then stopped at duplicate names (see `run.log` of
   these runs). FSWM itself had finished. The fault is in our code, not in the method. The
   simulated datasets are not affected, since their names have at most 3 characters.
   - Fix in `bench/tools/bench_tools.sh`: FSWM gets the short names s1, s2, ... in place of the
     real names, and the real names are put back into its distance matrix before neighbour
     joining. The FSWM command, its pattern weight and all other methods stay unchanged.
   - The three failed FSWM run folders and their rows of `runs.tsv` are removed from the branch
     `state`. They stay in its history (commit `182bc4f`). FSWM then runs again on the three real
     datasets, with the committed workflow.
2. **andi and phylonium on the real datasets failed; this is a result.** Both tools stopped because
   some pairs of genomes share too little sequence for their method (their messages are in
   `stderr.txt`). The earlier benchmark recorded the same failure of both tools on its most
   divergent simulated data. Under Section 4 every failure is a result, so these six runs are kept
   and reported. Nothing changes.
3. **Running the workflow again.** A job always runs every method of its group, but a run already
   in the branch `state` is never replaced (`bench/collect.py`). From now on, `bench/collect.py`
   adds to `runs.tsv` only the rows of the runs it copies, so every run keeps exactly one row.
