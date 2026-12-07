# tests

Unit tests for the runner's refusals (no seal, changed file, existing results or output), the annotated rows, the re-shading control, the cohort rules, the statistics, the outcome classification, the upstream import aliases, the per-arm training sets and the analysis end to end.

Run from environment/: `PYTHONWARNINGS=ignore::SyntaxWarning .venv/bin/python -m pytest -q -p no:cacheprovider ../tests` (13 tests).
