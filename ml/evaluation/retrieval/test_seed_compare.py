import json
import tempfile
import unittest
from pathlib import Path

from ml.evaluation.retrieval import seed_compare as sc

QUERIES = [
    {"id": "q1a", "group_id": "g1", "text": "a", "kind": "base", "seed_topic_id": "s1", "split": "dev"},
    {"id": "q1b", "group_id": "g1", "text": "b", "kind": "paraphrase", "seed_topic_id": "s1", "split": "dev"},
    {"id": "q2a", "group_id": "g2", "text": "c", "kind": "base", "seed_topic_id": "s2", "split": "test"},
    {"id": "q2b", "group_id": "g2", "text": "d", "kind": "paraphrase", "seed_topic_id": "s2", "split": "test"},
]


def run(system, order):
    return {"system": system, "k": 50, "corpus_version": "v",
            "queries": {q: [{"doc_id": d} for d in docs] for q, docs in order.items()}}


A = run("a", {"q1a": ["s1", "x"], "q1b": ["x", "s1"], "q2a": ["s2"], "q2b": ["x", "y", "z", "s2"]})
B = run("b", {"q1a": ["x", "s1"], "q1b": ["x", "y", "s1"], "q2a": ["s2"]})  # q2b missing: not found


class SeedCompareTests(unittest.TestCase):
    def test_ranks(self):
        self.assertEqual(sc.seed_ranks(A, QUERIES), {"q1a": 1, "q1b": 2, "q2a": 1, "q2b": 4})
        self.assertEqual(sc.seed_ranks(B, QUERIES), {"q1a": 2, "q1b": 3, "q2a": 1, "q2b": None})

    def test_hand_computed_means_and_difference(self):
        result = sc.compare(QUERIES, [A, B], n_boot=50, seed=1)
        a, b = result["systems"]["a"], result["systems"]["b"]
        self.assertAlmostEqual(a["seed@1"][0], 0.5)
        self.assertAlmostEqual(b["seed@1"][0], 0.25)
        self.assertAlmostEqual(a["seed@3"][0], 0.75)
        self.assertAlmostEqual(b["seed@3"][0], 0.75)
        self.assertAlmostEqual(a["seed_mrr@10"][0], (1 + 0.5 + 1 + 0.25) / 4)
        self.assertAlmostEqual(b["seed_mrr@10"][0], (0.5 + 1 / 3 + 1 + 0) / 4)
        self.assertAlmostEqual(result["pairs"]["a minus b"]["seed@1"][0], 0.25)
        self.assertEqual((result["queries"], result["groups"]), (4, 2))

    def test_mrr_is_cut_at_rank_ten(self):
        deep = run("deep", {q["id"]: [f"n{i}" for i in range(10)] + [q["seed_topic_id"]] for q in QUERIES})
        result = sc.compare(QUERIES, [deep], n_boot=20)
        self.assertEqual(result["systems"]["deep"]["seed_mrr@10"][0], 0.0)
        self.assertEqual(result["systems"]["deep"]["seed@10"][0], 0.0)

    def test_duplicate_system_names_are_rejected(self):
        with self.assertRaises(ValueError):
            sc.compare(QUERIES, [A, A], n_boot=10)

    def test_command_line_and_table(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "queries.jsonl").write_text("\n".join(json.dumps(q) for q in QUERIES) + "\n", encoding="utf-8")
            (root / "a.json").write_text(json.dumps(A), encoding="utf-8")
            (root / "b.json").write_text(json.dumps(B), encoding="utf-8")
            code = sc.main(["--queries", str(root / "queries.jsonl"), "--runs", str(root / "a.json"),
                            str(root / "b.json"), "--n-boot", "20", "--out", str(root / "t.md")])
            self.assertEqual(code, 0)
            text = (root / "t.md").read_text(encoding="utf-8")
            self.assertIn("| a |", text)
            self.assertIn("a minus b", text)


if __name__ == "__main__":
    unittest.main()
