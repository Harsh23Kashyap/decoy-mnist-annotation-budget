# src

- rrr_study.py: MNIST loading with sha256 checks against SOURCES.md (`load_mnist`, folder from `RRR_MNIST_DIR`), the decoy (`make_decoy`), the re-shading control (`randomize_swatch`), the annotated rows (`annotated_rows`), training (`train`), predictions, the corner weight measure (`corner_weight_norm`) and the three autograd 1.8.0 import aliases the upstream files need (`install_upstream_aliases`).
- stats.py: `paired` (discordant counts, the paired difference and its interval) and `cohort_size_for` (the cohort size rule).
- upstream_rrr/: two files copied unchanged from the authors' repository, with their MIT license.

These modules are imported by scripts/ and tests/ and have no command of their own. Tests: tests/README.md.
