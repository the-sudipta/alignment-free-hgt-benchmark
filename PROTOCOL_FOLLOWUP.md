# Follow-up protocol: a larger test of directional against random gene transfer

This protocol is registered **before any dataset below exists**. It is registered at the Open
Science Framework (OSF) and committed in this repository. Its registration time is the time given
by OSF. Later changes are made only as dated amendments at the end of this file, each committed
before the runs or the analysis it concerns.

## 1. Why there is a follow-up

The first study (`PROTOCOL.md`, 6 December 2026) compared directional ("highway") with random
gene transfer in ten pairs of simulated datasets (its test D1). The error was higher under highway
transfer in 7 of the 10 pairs for seven methods. The test did not confirm the effect for any
method: the smallest Holm-adjusted p value was 0.094. The protocol had said in advance that ten
pairs could confirm only an effect present in nearly every pair.

**What we knew when writing this.** We have seen every result of the first study. This follow-up
was planned because of them. All its analyses use only new datasets, which do not exist at the
time of registration. The code was tested on datasets with other seeds (shifted by 900000) and on made-up
results. No method was benchmarked on them. One of them was given to IQ-TREE, to check the DNA
model.

**What does not change.** `PROTOCOL.md` and the results of D1 to D4 stay as they are. D1 is still
reported as "not confirmed", whatever this follow-up shows.

## 2. Datasets

All datasets have 30 taxa and 1,000 genes of 1,000 sites, as in the first study. Replicates r run
from 1 to 10 in every row.

| Dataset | Transfer | Fraction h | DNA model | Species tree and gene seed | Genome seed |
|---|---|---|---|---|---|
| `e1_rd020_r<r>` | random | 0.2 | JC | 8200 + r | 58200 + r |
| `e1_hw020_r<r>` | one highway | 0.2 | JC | 8200 + r | 58200 + r |
| `e1_rd040_r<r>` | random | 0.4 | JC | 8400 + r | 58400 + r |
| `e1_hw040_r<r>` | one highway | 0.4 | JC | 8400 + r | 58400 + r |
| `e2_hw3x040_r<r>` | three highways | 0.4 | JC | 8400 + r | 58400 + r |
| `e2_gtrrd040_r<r>` | random | 0.4 | GTR+G | 8400 + r | 58400 + r |
| `e2_gtrhw040_r<r>` | one highway | 0.4 | GTR+G | 8400 + r | 58400 + r |

This gives 70 datasets.

- **Species trees**, random transfer and one highway are made exactly as in `PROTOCOL.md`,
  Section 2.
- **Same genes.** Datasets with the same seed have the same species tree and the same transferred
  genes. Only the kind of move, the number of highways or the DNA model differs.
- **Three highways.** Three pairs of recipient and donor are drawn, and no genome is in two pairs.
  The first pair is the one of the matching one-highway dataset. The transferred genes, in gene
  order, take the three highways in turn.
- **GTR+G.** Every gene evolves under one GTR model with gamma-distributed rates over sites:
  exchange rates 1.0 (AC), 4.0 (AG), 0.8 (AT), 1.2 (CG), 4.5 (CT) and 1.0 (GT); base frequencies
  0.27 (A), 0.23 (C), 0.23 (G) and 0.27 (T); gamma shape 0.5 in four classes. Every gene also has
  its own speed: 0.25, 0.5, 1, 1.5 or 1.75, drawn with equal chance from the gene seed + 100000.
  All branches of its tree are multiplied by this speed. We chose these values ourselves as a
  setting less simple than JC. They are not fitted to a real genome.
- **Making the data.** `sim/make_followup_data.sh` makes them on the same laptop with IQ-TREE 2.4.0
  (AliSim). It first makes `hgt_h000_r1` again and stops unless its SHA-256 equals the earlier
  manifest. The SHA-256 of every genome, species tree and transfer table is committed in
  `data/manifests/` before any run.

## 3. Methods and runs

The methods, versions, commands, settings, references, time limit and sealing are those of
`PROTOCOL.md`, Sections 3 and 4, with its Amendments 1 and 2. These are the twelve alignment-free
methods with their defaults, SANS also with k = 15, and the four alignment-based references. The
runs are made by the workflow `.github/workflows/benchmark.yml`. A failed run is a result.
A run is repeated only when the cloud computer or our own code failed, not the method. Every such
case is reported as an amendment.

## 4. Measures

nRF and nQD to the true species tree, computed as in the first study. nRF is the main measure.

## 5. Analyses

**E1 (confirmatory).** For a given method, transfer along one highway gives a higher tree error
than random transfer of the same genes.
- Data: the 20 new pairs (`e1_hw020_r<r>`, `e1_rd020_r<r>`) and (`e1_hw040_r<r>`, `e1_rd040_r<r>`).
  No pair of the first study is used.
- Test: as D1. Per method, an exact one-sided Wilcoxon signed-rank test on the paired nRF
  differences (highway minus random), with zero differences dropped. Holm correction across the
  twelve methods.
- Supported for a method if its Holm-adjusted p < 0.05 and its median difference is above 0.
- Reported for every method: the number of pairs with a higher, equal and lower error, the median
  difference with a bootstrap 95% interval (10,000 resamples, seed 1), the Hodges-Lehmann estimate
  and every pair. The same analysis for nQD is secondary.
- A pair in which one run failed is left out; failures are reported.

The other analyses are descriptive. No hypothesis is tested in them.

- **E2, harder settings.** The highway minus random difference in nRF at h = 0.4, in three
  settings: one highway under JC (part of the E1 data), three highways under JC (against
  `e1_rd040`), and one highway under GTR+G.
- **E3, references.** The E1 difference for IQ-TREE, CASTER-site, TREE-QMC and weighted TREE-QMC.
- **E4, place of the recipient.** For every highway: whether the recipient and the donor are
  sister leaves in the estimated tree, and whether the donor joins the smallest group that holds
  the recipient. The second count leaves out highways where the donor is already in that group in
  the true tree. It was exploratory in the first study and is registered here.

No analysis in this plan uses the ten pairs of the first study. If the paper shows the earlier and
the new pairs together, it labels this exploratory.

**Power, stated in advance.** We resampled the ten pairs of the first study 1,000 times to 20
pairs, ten for each h. E1 was then supported in 98% of the draws for andi, FSWM, JolyTree,
mashtree, Peafowl, phylonium and Skmer, in 88% for SANS, in 58% for CVTree, in 27% for CD-MAWS and
in at most 2% for Mash and Multi-SpaM. This assumes that new pairs behave like the first ten, so it
is optimistic. If a method's error rises in half of all pairs and never falls, the median rule
alone limits its power to 59%.

## 6. Reporting

- Every analysis above is reported in the paper, whatever it shows.
- The sample size is final. No pair is added after the results are seen.
- If E1 is supported for a method, the paper says that the effect is confirmed for that method in
  this simulation model. If it is not, the paper says so just as clearly.
- Any other analysis is labelled exploratory.
- Our own methods (ML-MAWS and Q-MAWS) are left out, as in the first study.

The analysis code is `analysis/followup.py`. It is committed with this protocol.

## Amendments

### Amendment 1 (26 December 2026; before any method ran on the new datasets)

**What had been done or seen when this was written.** The 70 datasets were made after the
registration was public, and their hashes were committed (750c2c3). The first cloud run
(51937250526) stopped while the tools were being built. The server of JolyTree and of its helper
REQ (gitlab.pasteur.fr) was closed for maintenance. The step that runs the methods was skipped in
every job, so no method has run on the new datasets and no result exists. The run was cancelled.

1. **Building the tools.** Each group of cloud jobs (Peafowl; Multi-SpaM; all other tools with the
   references) now builds only the programs it needs. A download is tried four times. A stored
   copy of a program's repository, if there is one in `bench/tools/sources/`, is used first.
2. **Starting the runs.** The workflow can be started for chosen groups. The groups that do not
   need the closed server can then run first.

The datasets, methods, versions, commits, commands, settings, limits and analyses do not change.

### Amendment 2 (26 December 2026; before any result was looked at)

**What had been done or seen when this was written.** All 140 runs of Peafowl and Multi-SpaM on the
new datasets are finished and sealed (workflow run 51938694984). None failed. Only the number of
finished runs was checked. No tree and no error value was looked at. The server of JolyTree and REQ
is still closed.

1. **JolyTree gets its own group of cloud jobs.** It is the only method that needs the closed
   server. The other tools and the references can then run without waiting. JolyTree runs on all 70
   datasets when its pinned version can be downloaded again.

The datasets, methods, versions, commits, commands, settings, limits and analyses do not change.

### Amendment 3 (27 December 2026; before JolyTree ran on the new datasets)

**What had been done or seen when this was written.** All 1,190 runs of the other methods and of
the references on the new datasets are finished and sealed (workflow runs 51938694984 and
51969944392). None failed. Only the number of runs, their files and their seals were checked. No
tree and no error value of the new datasets was looked at. The server of JolyTree and REQ is still
closed, and we do not know when it will open.

1. **Source of JolyTree and REQ.** The registered commits (JolyTree ffbff7b9, REQ a5280404) cannot be
   downloaded. We use the release archives of the same programs instead: JolyTree 2.1 (commit
   6bdc780b) and REQ 1.3.190304ac (commit 69575d3f). They are stored in `bench/tools/sources/` with
   their origin and SHA-256. FastME, Mash and the command stay as registered. REQ only has to be
   present, because the option `-x` switches its use off.
2. **Test before use.** The commits differ, so we test the release first. The workflow
   `check-jolytree.yml` runs it on all 23 datasets of the first study that have a sealed JolyTree
   run. JolyTree uses fixed random seeds. The release is used only if the tree and the printed
   output (word length, sketch size and tree length to 12 digits) equal the sealed ones byte by byte
   in all 23 datasets. Otherwise JolyTree waits for its server.
3. **Later check.** When the server is open again, we compare the files of the release with the
   registered commits and report any difference here.

The datasets, methods, commands, settings, limits and analyses do not change.

**Outcome of the test (27 December 2026, before JolyTree ran on the new datasets).** The tree and
the printed output were equal to the sealed ones in all 23 datasets (workflow run 51998234347). The
release is therefore used for the 70 new datasets.
