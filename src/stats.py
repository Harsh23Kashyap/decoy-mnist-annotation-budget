"""Paired comparison of two classifiers on the same images."""
import math

from scipy.stats import binomtest

Z95 = 1.959963984540054


def paired(correct_a, correct_b):
    """Accuracy difference a minus b with a Wald interval for paired proportions and an exact McNemar test."""
    n = len(correct_a)
    if n == 0 or len(correct_b) != n:
        raise ValueError("need two equal-length, non-empty correctness vectors")
    b = int(sum(1 for x, y in zip(correct_a, correct_b) if x and not y))
    c = int(sum(1 for x, y in zip(correct_a, correct_b) if y and not x))
    diff = (b - c) / n
    var = max(((b + c) / n - diff ** 2) / n, 0.0)
    half = Z95 * math.sqrt(var)
    p = binomtest(min(b, c), b + c, 0.5).pvalue if b + c else 1.0
    return {"n": n, "accuracy_a": sum(map(bool, correct_a)) / n, "accuracy_b": sum(map(bool, correct_b)) / n,
            "difference": diff, "ci95": [diff - half, diff + half], "half_width": half,
            "a_only_correct": b, "b_only_correct": c, "discordant_fraction": (b + c) / n, "mcnemar_p": p}


def cohort_size_for(discordant_fraction, half_width, step=1000):
    """Smallest multiple of `step` images whose worst-case 95% half-width (difference 0) is at most half_width."""
    need = discordant_fraction * (Z95 / half_width) ** 2
    return int(math.ceil(need / step) * step)
