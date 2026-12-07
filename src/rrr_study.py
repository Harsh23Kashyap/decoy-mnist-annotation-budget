"""Shared pieces for the Decoy MNIST baseline and the annotation-budget extension.

The upstream files in src/upstream_rrr are verbatim copies of github.com/dtak/rrr at
d83a16ee4a989ba47ef1b1a43acc5f528a899b1f (MIT). They import three autograd paths that
autograd 1.8.0 moved, and a plotting module that the fit and score path never calls, so
install_upstream_aliases() maps those names before the upstream modules are imported.
"""
import hashlib
import json
import os
import sys
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
UPSTREAM = os.path.join(HERE, "upstream_rrr")
MNIST_DIR = os.environ.get(
    "RRR_MNIST_DIR",
    os.path.join(os.path.dirname(os.path.dirname(PACKAGE)), "cache", "datasets", "mnist"))

MNIST_SHA256 = {
    "train-images-idx3-ubyte.gz": "440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609",
    "train-labels-idx1-ubyte.gz": "3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c",
    "t10k-images-idx3-ubyte.gz": "8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6",
    "t10k-labels-idx1-ubyte.gz": "f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def install_upstream_aliases():
    import autograd.misc
    import autograd.misc.optimizers
    import autograd.scipy.special
    import autograd.util

    misc = types.ModuleType("autograd.scipy.misc")
    misc.logsumexp = autograd.scipy.special.logsumexp
    if not hasattr(autograd.util, "flatten"):
        autograd.util.flatten = autograd.misc.flatten
    plots = types.ModuleType("local_linear_explanation")
    plots.LocalLinearExplanation = None
    sys.modules.setdefault("autograd.scipy.misc", misc)
    sys.modules.setdefault("autograd.optimizers", autograd.misc.optimizers)
    sys.modules.setdefault("local_linear_explanation", plots)
    if UPSTREAM not in sys.path:
        sys.path.insert(0, UPSTREAM)


def upstream():
    install_upstream_aliases()
    import decoy_mnist
    import multilayer_perceptron
    return decoy_mnist, multilayer_perceptron


def load_mnist(mnist_dir=MNIST_DIR):
    """The four standard files, checked against the sha256 values in SOURCES.md before parsing."""
    for name, digest in MNIST_SHA256.items():
        path = os.path.join(mnist_dir, name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} is missing; the upstream download URL lists no files")
        got = sha256_file(path)
        if got != digest:
            raise ValueError(f"{name}: sha256 {got} does not match {digest}")
    decoy_mnist, _ = upstream()
    return decoy_mnist.download_mnist(mnist_dir)


def make_decoy(images, labels, seed, test_style):
    """Upstream augment() per image. Train style: shade 255 - 25*digit. Test style: shade of a random digit."""
    decoy_mnist, _ = upstream()
    np.random.seed(seed)
    all_digits = list(range(10))
    X, E = [], []
    for image, digit in zip(images, labels):
        x, e = decoy_mnist.augment(image, digit, randomize=test_style, all_digits=all_digits)
        X.append(x)
        E.append(e)
    return np.array(X), np.array(E)


def randomize_swatch(X, E, rows, seed):
    """Counterfactual copy for the augmentation control: on the given rows, the 16 swatch pixels
    get the shade of a uniformly drawn digit, the same rule upstream uses for test images."""
    rng = np.random.RandomState(seed)
    Xa = X.copy()
    for r in rows:
        Xa[r, E[r]] = 255 - 25 * rng.randint(10)
    return Xa


def annotated_rows(n, fraction, seed):
    rng = np.random.RandomState(seed)
    k = int(round(fraction * n))
    return np.sort(rng.choice(n, size=k, replace=False))


def train(X, y, A, l2_grads, seed, epochs):
    """Upstream MultilayerPerceptron.fit with its defaults (784-50-30-10, Adam 0.001, batch 256)."""
    _, mlp_mod = upstream()
    np.random.seed(seed)
    mlp = mlp_mod.MultilayerPerceptron(l2_grads=l2_grads)
    mlp.fit(X, y, A, num_epochs=epochs)
    return mlp


def predictions(mlp, X):
    return np.asarray(mlp.predict(X.astype(np.float32)), dtype=int)


def corner_weight_norm(mlp):
    """Squared norm of the first-layer weight rows for the 64 corner pixels where swatches sit."""
    W1 = np.asarray(mlp.params[0][0])
    mask = np.zeros((28, 28), dtype=bool)
    for r in (0, 1, 2, 3, 24, 25, 26, 27):
        for c in (0, 1, 2, 3, 24, 25, 26, 27):
            mask[r, c] = True
    corner = W1[mask.ravel()]
    rest = W1[~mask.ravel()]
    return float((corner ** 2).sum() / mask.sum()), float((rest ** 2).sum() / (~mask).sum())


def write_json_new(path, record):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")


def append_jsonl(path, record):
    with open(path, "a") as f:
        f.write(json.dumps(record) + "\n")
