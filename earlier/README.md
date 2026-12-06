# earlier

Copies of the material this study reuses from our earlier benchmark (PROTOCOL.md, Section 1 and
Amendment 1). Nothing here was made by this study; everything was made and sealed in our earlier,
pre-registered study and is copied unchanged, so that this repository holds everything it needs.

| Item | What it is |
|---|---|
| `PREREGISTRATION.md` | The earlier pre-registration with all its dated amendments, as committed then |
| `runs/<dataset>.tar.gz` | The finished run folders of the twelve independent methods, SANS tuned, the IQ-TREE reference and the alignment-based references on each of the 59 earlier datasets; each run folder keeps its original seal `files.sha256` |
| `runs/tuning.tar.gz`, `runs/speed.tar.gz` | The tuning runs and speed runs of the twelve methods |
| `runs/runs.tsv`, `runs/hosts.tsv` | Their rows of the earlier run tables (time, memory, computer) |
| `runs/tuning_chosen.tsv` | The tuned settings chosen on the six tuning datasets |
| `data/manifests/` | Seeds, commands and SHA-256 of the earlier simulated datasets, their species trees and transfer tables |
| `data/references/` | The reference trees of the AFproject datasets, with their source (`SOURCE.md`) |
| `data/input_check.tsv` | The SHA-256 check of every earlier input before it was used |
| `copy_earlier.py` | The script that made these copies |

The earlier simulated genomes are on the branch `data` (folder `earlier/`). The AFproject
genomes are published by AFproject (Zielezinski et al., Genome Biology 2019); their SHA-256
values are in `data/input_check.tsv`.

Runs of the authors' own methods (Q-MAWS and ML-MAWS) are not copied and are not part of this
study.

Check: `python tests/check_earlier_comparisons.py` unpacks every archive, checks every seal and
recomputes every stored tree comparison (`results/check_earlier_comparisons.tsv`).
