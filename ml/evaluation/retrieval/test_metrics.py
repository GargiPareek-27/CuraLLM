import math
import unittest

from ml.evaluation.retrieval import metrics

QRELS = {"a": 2, "b": 1, "c": 0}


class MetricTests(unittest.TestCase):
    def test_hand_computed_example(self):
        ranked = ["b", "x", "a"]
        self.assertAlmostEqual(metrics.recall_at_k(ranked, QRELS, 3), 1.0)
        self.assertAlmostEqual(metrics.precision_at_k(ranked, QRELS, 3), 2 / 3)
        self.assertAlmostEqual(metrics.reciprocal_rank(ranked, QRELS, 3), 1.0)
        # gains [1, 0, 2]: DCG = 1 + 0 + 2/log2(4) = 2; ideal [2, 1]: 2 + 1/log2(3)
        self.assertAlmostEqual(metrics.ndcg_at_k(ranked, QRELS, 3), 2 / (2 + 1 / math.log2(3)))
        self.assertAlmostEqual(metrics.judged_fraction_at_k(ranked, QRELS, 3), 2 / 3)

    def test_ranking_cutoffs(self):
        ranked = ["x", "y", "b", "a"]
        self.assertAlmostEqual(metrics.recall_at_k(ranked, QRELS, 2), 0.0)
        self.assertAlmostEqual(metrics.recall_at_k(ranked, QRELS, 3), 0.5)
        self.assertAlmostEqual(metrics.reciprocal_rank(ranked, QRELS, 2), 0.0)
        self.assertAlmostEqual(metrics.reciprocal_rank(ranked, QRELS, 4), 1 / 3)

    def test_perfect_ranking_has_ndcg_one(self):
        self.assertAlmostEqual(metrics.ndcg_at_k(["a", "b"], QRELS, 5), 1.0)

    def test_query_without_relevant_documents_is_undefined(self):
        empty = {"c": 0}
        for function in (metrics.recall_at_k, metrics.precision_at_k, metrics.reciprocal_rank, metrics.ndcg_at_k):
            self.assertIsNone(function(["c", "d"], empty, 3))

    def test_per_query_metrics_shape(self):
        table = metrics.per_query_metrics({"q1": ["a"]}, {"q1": QRELS, "q2": QRELS}, ks=(1,))
        self.assertAlmostEqual(table["q1"]["recall@1"], 0.5)
        self.assertAlmostEqual(table["q2"]["recall@1"], 0.0)  # query with no run counts as nothing retrieved


class BootstrapTests(unittest.TestCase):
    def test_constant_values_give_a_degenerate_interval(self):
        values = {"q1": 0.5, "q2": 0.5, "q3": 0.5}
        groups = {"q1": "g1", "q2": "g1", "q3": "g2"}
        mean, low, high = metrics.cluster_bootstrap_ci(values, groups, n_boot=200, seed=1)
        self.assertEqual((mean, low, high), (0.5, 0.5, 0.5))

    def test_interval_contains_the_mean_and_is_reproducible(self):
        values = {f"q{i}": float(i % 2) for i in range(20)}
        groups = {f"q{i}": f"g{i}" for i in range(20)}
        first = metrics.cluster_bootstrap_ci(values, groups, n_boot=500, seed=7)
        second = metrics.cluster_bootstrap_ci(values, groups, n_boot=500, seed=7)
        self.assertEqual(first, second)
        mean, low, high = first
        self.assertAlmostEqual(mean, 0.5)
        self.assertLessEqual(low, mean)
        self.assertGreaterEqual(high, mean)
        self.assertLess(low, high)

    def test_groups_are_resampled_together(self):
        values = {"a1": 1.0, "a2": 1.0, "b1": 0.0, "b2": 0.0}
        groups = {"a1": "A", "a2": "A", "b1": "B", "b2": "B"}
        _, low, high = metrics.cluster_bootstrap_ci(values, groups, n_boot=500, seed=3)
        self.assertEqual((low, high), (0.0, 1.0))  # an all-A or all-B sample is possible

    def test_none_values_are_ignored(self):
        mean, _, _ = metrics.cluster_bootstrap_ci({"q1": None, "q2": 1.0}, {"q1": "g1", "q2": "g2"}, 50, 0)
        self.assertEqual(mean, 1.0)
        self.assertEqual(metrics.cluster_bootstrap_ci({"q1": None}, {"q1": "g1"}, 50, 0), (None, None, None))

    def test_paired_difference(self):
        groups = {f"q{i}": f"g{i}" for i in range(10)}
        same = {f"q{i}": 0.3 for i in range(10)}
        self.assertEqual(metrics.paired_cluster_bootstrap(same, dict(same), groups, 100, 1), (0.0, 0.0, 0.0))
        better = {f"q{i}": 0.8 for i in range(10)}
        mean, low, high = metrics.paired_cluster_bootstrap(better, same, groups, 100, 1)
        self.assertAlmostEqual(mean, 0.5)
        self.assertGreater(low, 0.0)

    def test_percentile(self):
        self.assertEqual(metrics.percentile([5, 1, 3, 2, 4], 0.5), 3)
        self.assertEqual(metrics.percentile([5, 1, 3, 2, 4], 0.95), 5)
        self.assertIsNone(metrics.percentile([], 0.5))


if __name__ == "__main__":
    unittest.main()
