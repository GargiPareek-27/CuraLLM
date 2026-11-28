"""Retrieval metrics and cluster bootstrap confidence intervals. Standard library only.

Definitions (all computed per query, document-level):
  relevant         = judged grade >= 1; documents never judged count as grade 0.
  Recall@k         = relevant documents in the top k / all known relevant documents.
  Precision@k      = relevant documents in the top k / k.
  MRR@k            = 1 / rank of the first relevant document within k (0 if none).
  nDCG@k           = DCG with linear gain (the grade) and a log2(rank + 1) discount,
                     divided by the best possible DCG for that query.
Queries with no relevant document are undefined (None) and excluded from means.
"""
import math
import random


def _relevant(qrels):
    return {doc for doc, grade in qrels.items() if grade >= 1}


def dcg(grades):
    return sum(grade / math.log2(index + 2) for index, grade in enumerate(grades))


def ndcg_at_k(ranked, qrels, k):
    ideal = dcg(sorted(qrels.values(), reverse=True)[:k])
    if ideal == 0:
        return None
    return dcg([qrels.get(doc, 0) for doc in ranked[:k]]) / ideal


def recall_at_k(ranked, qrels, k):
    relevant = _relevant(qrels)
    if not relevant:
        return None
    return len(relevant & set(ranked[:k])) / len(relevant)


def precision_at_k(ranked, qrels, k):
    relevant = _relevant(qrels)
    if not relevant:
        return None
    return sum(1 for doc in ranked[:k] if doc in relevant) / k


def reciprocal_rank(ranked, qrels, k):
    relevant = _relevant(qrels)
    if not relevant:
        return None
    for position, doc in enumerate(ranked[:k], start=1):
        if doc in relevant:
            return 1.0 / position
    return 0.0


def judged_fraction_at_k(ranked, qrels, k):
    top = ranked[:k]
    if not top:
        return None
    return sum(1 for doc in top if doc in qrels) / len(top)


def per_query_metrics(run, qrels_by_query, ks=(1, 3, 5, 10)):
    """run: {query_id: [doc_id, ...]}; returns {query_id: {metric_name: value or None}}."""
    results = {}
    for query_id, qrels in qrels_by_query.items():
        ranked = run.get(query_id, [])
        row = {}
        for k in ks:
            row[f"recall@{k}"] = recall_at_k(ranked, qrels, k)
            row[f"precision@{k}"] = precision_at_k(ranked, qrels, k)
            row[f"mrr@{k}"] = reciprocal_rank(ranked, qrels, k)
            row[f"ndcg@{k}"] = ndcg_at_k(ranked, qrels, k)
            row[f"judged@{k}"] = judged_fraction_at_k(ranked, qrels, k)
        results[query_id] = row
    return results


def _cluster_means(values, groups, n_boot, seed):
    by_group = {}
    for query_id, value in values.items():
        if value is not None:
            by_group.setdefault(groups[query_id], []).append(value)
    keys = sorted(by_group)
    if not keys:
        return None, []
    all_values = [v for items in by_group.values() for v in items]
    point = sum(all_values) / len(all_values)
    rng = random.Random(seed)
    samples = []
    for _ in range(n_boot):
        drawn = [v for key in (rng.choice(keys) for _ in keys) for v in by_group[key]]
        samples.append(sum(drawn) / len(drawn))
    return point, sorted(samples)


def cluster_bootstrap_ci(values, groups, n_boot=2000, seed=0, alpha=0.05):
    """Mean and percentile CI, resampling whole groups (a base question and its paraphrases)."""
    point, samples = _cluster_means(values, groups, n_boot, seed)
    if point is None:
        return None, None, None
    low = samples[int((alpha / 2) * len(samples))]
    high = samples[min(len(samples) - 1, int((1 - alpha / 2) * len(samples)))]
    return point, low, high


def paired_cluster_bootstrap(values_a, values_b, groups, n_boot=2000, seed=0, alpha=0.05):
    """Mean difference (a minus b) over queries both systems have, with a cluster bootstrap CI."""
    diffs = {
        q: values_a[q] - values_b[q]
        for q in values_a
        if q in values_b and values_a[q] is not None and values_b[q] is not None
    }
    return cluster_bootstrap_ci(diffs, groups, n_boot=n_boot, seed=seed, alpha=alpha)


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))
    return ordered[index]
