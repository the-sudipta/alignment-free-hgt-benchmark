# alignment-free-hgt-benchmark

A benchmark of alignment-free methods that build species trees from whole genomes, when genes
move between lineages by horizontal gene transfer: random transfer of up to 80% of the genes,
directional ("highway") transfer between fixed genomes, and real genomes of three bacterial
genera known for frequent transfer.

**Start with [PROTOCOL.md](PROTOCOL.md).** It fixes the datasets, methods, measures and tests,
and it was committed before any new dataset existed. Its amendments are dated and committed
before the runs they concern.

**Follow-up study: [PROTOCOL_FOLLOWUP.md](PROTOCOL_FOLLOWUP.md).** It tests directional against
random transfer again, on 20 new pairs of datasets, and adds harder settings. It is registered at
the Open Science Framework ([doi:10.17605/OSF.IO/F4KU9](https://doi.org/10.17605/OSF.IO/F4KU9), 26 December 2026). `sim/make_followup_data.sh`
makes its datasets, `analysis/followup.py` holds its analysis and `results/followup/` its results. The
first study stays as it is.

| Folder | Feature |
|---|---|
| `sim/` | Simulated data: random numbers, Newick trees, transfers, gene trees; `make_data.sh` makes the datasets |
| `metrics/` | Distances between two trees (nRF, nQD, MSD) |
| `bench/` | Cloud runs: datasets, methods, one run, one job, seals, collecting results; `tools/` holds the method commands |
| `tests/` | Checks that the code reproduces the earlier benchmark exactly |
| `results/` | Reports of those checks, tables and figures of the first study (`analysis/`, `figures/`) and of the follow-up (`followup/`) |
| `data/manifests/` | Seeds, commands and SHA-256 of every dataset |
| `earlier/` | Copies of the reused runs and records of our earlier benchmark |

Branches: `data` holds the input genomes (one archive per dataset); `state` holds the finished,
sealed runs, committed by the workflow `.github/workflows/benchmark.yml`.

Only the Python 3 standard library is needed for the code in this repository. The data are made
with IQ-TREE 2.4.0 (AliSim).

Archive: the three branches are archived at Zenodo. The DOI
[doi:10.5281/zenodo.24893321](https://doi.org/10.5281/zenodo.24893321) always leads to the newest
version and lists all others. Version 1.0.0 ([doi:10.5281/zenodo.24893322](https://doi.org/10.5281/zenodo.24893322))
holds the first study: `main` (f7bfcaa), `data` (331a615) and `state` (70ebb21). Every later
version also holds the follow-up study: `data` (d74dfd3) and `state` (87084b8).

Licence: MIT (see [LICENSE](LICENSE)).
