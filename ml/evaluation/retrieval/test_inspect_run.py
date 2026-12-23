import unittest

from ml.evaluation.retrieval import inspect_run


def run(system, order, latency=5.0):
    return {"system": system, "k": 10, "corpus_version": "v", "latency_ms": {q: latency for q in order},
            "queries": {q: [{"doc_id": d, "score": 1.0 / (i + 1)} for i, d in enumerate(docs)] for q, docs in order.items()}}


QUERIES = [
    {"id": "q1a", "group_id": "g1", "kind": "base", "seed_topic_id": "A"},
    {"id": "q1b", "group_id": "g1", "kind": "paraphrase", "seed_topic_id": "A"},
    {"id": "q2a", "group_id": "g2", "kind": "base", "seed_topic_id": "B"},
]


class InspectTests(unittest.TestCase):
    def test_seed_hits(self):
        r = run("x", {"q1a": ["A", "C"], "q1b": ["C", "A"], "q2a": ["C", "D"]})
        hits = inspect_run.seed_hits(r, QUERIES)
        self.assertAlmostEqual(hits["seed@1"], 1 / 3)
        self.assertAlmostEqual(hits["seed@3"], 2 / 3)
        self.assertAlmostEqual(hits["seed_mrr"], (1 + 0.5 + 0) / 3)

    def test_overlap(self):
        a = run("a", {"q1a": ["A", "B", "C"], "q1b": ["A", "B", "C"], "q2a": ["X", "Y", "Z"]})
        b = run("b", {"q1a": ["A", "B", "C"], "q1b": ["C", "B", "A"], "q2a": ["P", "Q", "R"]})
        o = inspect_run.overlap(a, b, k=3)
        self.assertEqual(o["queries"], 3)
        self.assertAlmostEqual(o["same_top1"], 1 / 3)
        self.assertAlmostEqual(o["mean_jaccard@3"], (1 + 1 + 0) / 3)

    def test_coverage_and_new_pair_estimate(self):
        r = run("x", {"q1a": ["A", "N1", "N2"], "q1b": ["A", "N3", "N1"], "q2a": ["B", "J"]})
        qrels = {"q1a": {"A": 2}, "q1b": {"A": 2}, "q2a": {"B": 2, "J": 1}}
        self.assertAlmostEqual(inspect_run.judged_coverage(r, qrels, 3), (1 / 3 + 1 / 3 + 1.0) / 3)
        # group g1 has new docs N1, N2, N3 (cap 3 -> 3); group g2 has none
        self.assertEqual(inspect_run.estimated_new_pairs(r, QUERIES, qrels), 3)
        self.assertEqual(inspect_run.estimated_new_pairs(r, QUERIES, qrels, max_per_group=2), 2)

    def test_summary_counts_empty_results(self):
        r = run("x", {"q1a": [], "q1b": ["A"], "q2a": ["B"]})
        s = inspect_run.summarize(r)
        self.assertEqual(s["queries_with_no_results"], 1)
        self.assertEqual(s["queries"], 3)


if __name__ == "__main__":
    unittest.main()
