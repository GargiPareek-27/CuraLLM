import unittest

from ml.evaluation.retrieval import benchmark as bm


def make_query(query_id, group, text, split="dev", kind="base"):
    return {"id": query_id, "group_id": group, "text": text, "kind": kind, "seed_topic_id": "1", "split": split}


class BenchmarkTests(unittest.TestCase):
    def test_splits_keep_groups_whole_and_are_deterministic(self):
        groups = [f"g{i:03d}" for i in range(20)] * 2
        first = bm.assign_splits(groups, 0.3, seed=5)
        self.assertEqual(first, bm.assign_splits(groups, 0.3, seed=5))
        self.assertEqual(sum(1 for s in first.values() if s == "dev"), 6)
        self.assertNotEqual(first, bm.assign_splits(groups, 0.3, seed=6))

    def test_near_duplicates_only_across_groups(self):
        queries = [
            make_query("q1", "g1", "why does my stomach hurt after eating"),
            make_query("q2", "g1", "why does my stomach hurt after eating", kind="paraphrase"),
            make_query("q3", "g2", "why does my stomach hurt after I eat"),
            make_query("q4", "g3", "how to stop a nosebleed"),
        ]
        flagged = bm.near_duplicates(queries, 0.7)
        pairs = {(a, b) for a, b, _ in flagged}
        self.assertIn(("q1", "q3"), pairs)
        self.assertNotIn(("q1", "q2"), pairs)
        self.assertFalse(any("q4" in pair for pair in pairs))

    def test_title_overlap(self):
        self.assertAlmostEqual(bm.title_overlap("how to prevent high blood pressure", "How to Prevent High Blood Pressure"), 1.0)
        self.assertLess(bm.title_overlap("why do I feel dizzy when standing", "Hypertension"), 0.5)

    def test_validation_catches_problems(self):
        queries = [make_query("q1", "g1", "text one here"), make_query("q2", "g1", "text two here", split="test")]
        qrels = [{"query_id": "q1", "doc_id": "d", "grade": 2, "judged_by": "w", "judged_on": "x"}]
        problems = bm.validate(queries, qrels)
        self.assertTrue(any("more than one split" in p for p in problems))
        self.assertTrue(any("q2" in p and "no relevant" in p for p in problems))

    def test_validation_passes_a_consistent_benchmark(self):
        queries = [make_query("q1", "g1", "text one here")]
        qrels = [{"query_id": "q1", "doc_id": "d", "grade": 1, "judged_by": "w", "judged_on": "x"}]
        self.assertEqual(bm.validate(queries, qrels), [])

    def test_document_overlap_report(self):
        queries = [make_query("q1", "g1", "a b c", "dev"), make_query("q2", "g2", "d e f", "test")]
        qrels = [
            {"query_id": "q1", "doc_id": "shared", "grade": 2, "judged_by": "w", "judged_on": "x"},
            {"query_id": "q2", "doc_id": "shared", "grade": 1, "judged_by": "w", "judged_on": "x"},
            {"query_id": "q2", "doc_id": "only", "grade": 2, "judged_by": "w", "judged_on": "x"},
        ]
        self.assertEqual(bm.doc_overlap_across_splits(queries, qrels), ["shared"])


if __name__ == "__main__":
    unittest.main()
