# alignment-free-hgt-benchmark

A benchmark of alignment-free methods that build species trees from whole genomes, when genes
move between lineages by horizontal gene transfer: random transfer of up to 80% of the genes and
directional ("highway") transfer between fixed genomes.

**Start with [PROTOCOL.md](PROTOCOL.md).** It fixes the new datasets, methods, measures and tests,
and it was committed before any new dataset existed. It also says exactly which finished runs of
our earlier benchmark are reused, and that our own methods are not part of this study.

| Folder | What it holds |
|---|---|
| `sim/` | `genetrees.py` (gene trees with random or highway transfer) and `make_data.sh` (makes the new datasets) |
| `scripts/` | `treecmp.py` (nRF, nQD and MSD between two trees) and the benchmark scripts |
| `tests/` | Checks that the generator and the tree distances reproduce the earlier benchmark exactly |
| `results/` | Reports of those checks |
| `data/manifests/` | SHA-256 values, seeds and commands of every new dataset (added before any run) |

Only the Python 3 standard library is needed for the scripts in this repository. The data are made
with IQ-TREE 2.4.0 (AliSim).

Licence: MIT (see [LICENSE](LICENSE)).
