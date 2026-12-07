# Environment

Setup on a fresh machine (macOS or Linux, CPU only, about 150 MB):

1. Install uv (https://docs.astral.sh/uv/), version 0.11.31 was used.
2. From this folder: `uv sync --python 3.12 --frozen`. This creates `.venv` from `uv.lock`. Without uv: `python3.12 -m venv .venv && .venv/bin/pip install --require-hashes -r requirements.lock.txt`.
3. Place the four standard MNIST files (train-images-idx3-ubyte.gz, train-labels-idx1-ubyte.gz, t10k-images-idx3-ubyte.gz, t10k-labels-idx1-ubyte.gz) in one folder and set `RRR_MNIST_DIR` to it. The loader refuses files whose sha256 differs from the values in FEASIBILITY.md. The URL in the upstream code (http://yann.lecun.com/exdb/mnist/) listed no files on 2026-12-02.
4. Check: `PYTHONWARNINGS=ignore::SyntaxWarning .venv/bin/python -m pytest -q -p no:cacheprovider ../tests`.

Files:

- pyproject.toml: direct pins.
- uv.lock: full resolution, used by `uv sync --frozen`.
- requirements.lock.txt: the same pins with hashes, exported from uv.lock.
