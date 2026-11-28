"""Agreement statistics for graded judgments. Standard library only."""
from collections import Counter


def percent_agreement(first, second):
    if not first or len(first) != len(second):
        raise ValueError("need two equal-length, non-empty label lists")
    return sum(1 for a, b in zip(first, second) if a == b) / len(first)


def cohen_kappa(first, second, labels=None, weights=None):
    """Cohen's kappa. weights=None for unweighted, "linear" for ordinal labels.

    Returns None when chance agreement is perfect (kappa is undefined).
    """
    if not first or len(first) != len(second):
        raise ValueError("need two equal-length, non-empty label lists")
    labels = sorted(set(labels) if labels is not None else set(first) | set(second))
    size = len(labels)
    position = {label: i for i, label in enumerate(labels)}
    n = len(first)

    def weight(i, j):
        if weights is None:
            return 1.0 if i == j else 0.0
        if weights == "linear":
            return 1.0 - abs(i - j) / (size - 1) if size > 1 else 1.0
        raise ValueError("weights must be None or 'linear'")

    observed = sum(weight(position[a], position[b]) for a, b in zip(first, second)) / n
    count_a, count_b = Counter(first), Counter(second)
    expected = sum(
        (count_a[la] / n) * (count_b[lb] / n) * weight(i, j)
        for i, la in enumerate(labels)
        for j, lb in enumerate(labels)
    )
    if expected == 1.0:
        return None
    return (observed - expected) / (1.0 - expected)


def confusion(first, second, labels):
    table = {la: {lb: 0 for lb in labels} for la in labels}
    for a, b in zip(first, second):
        table[a][b] += 1
    return table
