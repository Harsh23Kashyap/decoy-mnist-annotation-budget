# Exposure ledger

Every read of data before the seal, in order. "Scored" means a model's predictions or any statistic were computed on those images.

| When (2026-12-02, IST) | Data | Use | Scored |
|---|---|---|---|
| 02:46 | MNIST training images 0 to 2,559 | smoke run, 10 Adam steps per model, no output kept | no |
| 02:50, baseline attempt 1 | MNIST training images 0 to 19,999 | development baseline training (3 models, seed 11) | training accuracy only |
| 02:50, baseline attempt 1 | MNIST training images 55,000 to 59,999 | development evaluation slice | yes |
| 02:52, baseline attempt 2 | MNIST training images 0 to 49,999 | development baseline training (3 models, seed 11) | training accuracy only |
| 02:52, baseline attempt 2 | MNIST training images 55,000 to 59,999 | development evaluation slice (same 5,000 images) | yes |
| every run | MNIST test file (10,000 images) | parsed into memory because the upstream loader reads all four files | no |

The evaluation cohort (5,000 test images, rule in PROTOCOL.md) was not scored by any model before the seal. The unit tests use synthetic arrays only.
