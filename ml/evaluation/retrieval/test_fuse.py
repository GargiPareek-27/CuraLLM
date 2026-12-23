import json
import tempfile
import unittest
from pathlib import Path

from ml.evaluation.retrieval import fuse


def make_run(system, order, k=50, corpus="2026-11-12", latency=None, **extra):
    return {
        "system": system, "k": k, "corpus_version": corpus,
        "queries": {q: [{"doc_id": d, "title": f"T{d}", "url": f"https://medlineplus.gov/{d}.html",
                         "meta_desc": "", "snippet": f"{system} snippet {d}", "score": 1.0 / (i + 1)}
                        for i, d in enumerate(docs)] for q, docs in order.items()},
        "latency_ms": latency if latency is not None else {q: 2.0 for q in order},
        **extra,
    }


class FuseTests(unittest.TestCase):
    def test_hand_computed_scores(self):
        scores = fuse.rrf_scores([["x", "y"], ["y"]], rrf_k=60)
        self.assertAlmostEqual(scores["x"], 1 / 61)
        self.assertAlmostEqual(scores["y"], 1 / 62 + 1 / 61)
        self.assertEqual(fuse.order(scores), ["y", "x"])

    def test_ties_are_broken_by_document_id(self):
        scores = fuse.rrf_scores([["b", "a"], ["a", "b"]])
        self.assertEqual(fuse.order(scores), ["a", "b"])
        three = fuse.rrf_scores([["c", "a", "b"], ["a", "b", "c"], ["b", "c", "a"]])
        self.assertEqual(fuse.order(three), ["a", "b", "c"])  # all equal: float noise must not decide

    def test_a_document_listed_twice_in_one_ranking_counts_once(self):
        self.assertAlmostEqual(fuse.rrf_scores([["x", "x"]])["x"], 1 / 61)

    def test_fused_run_shape(self):
        a = make_run("bm25", {"q1": ["d1", "d2", "d3"]}, latency={"q1": 1.5})
        b = make_run("dense", {"q1": ["d3", "d4", "d1"]}, latency={"q1": 120.0}, model="m", model_revision="rev")
        run = fuse.fuse_runs([a, b], "hybrid", rrf_k=60, depth=3, top=2)
        self.assertEqual((run["system"], run["k"], run["corpus_version"]), ("hybrid", 2, "2026-11-12"))
        entries = run["queries"]["q1"]
        # d1: 1/61 + 1/63, d3: 1/63 + 1/61 (equal, so d1 first by id), d2: 1/62, d4: 1/62
        self.assertEqual([e["doc_id"] for e in entries], ["d1", "d3"])
        self.assertEqual(entries[0]["ranks"], {"bm25": 1, "dense": 3})
        self.assertEqual(entries[1]["snippet"], "bm25 snippet d3")  # display fields come from the first run listing it
        self.assertEqual(run["latency_ms"], {"q1": 121.5})
        self.assertEqual(run["fusion"]["inputs"][1]["model_revision"], "rev")
        self.assertEqual(run["fusion"]["rrf_k"], 60)

    def test_depth_cuts_every_input_list(self):
        a = make_run("a", {"q": ["x", "y"]})
        b = make_run("b", {"q": ["z", "y"]})
        run = fuse.fuse_runs([a, b], "h", depth=1, top=1)
        self.assertEqual([e["doc_id"] for e in run["queries"]["q"]], ["x"])
        both = fuse.fuse_runs([a, b], "h", depth=1, top=1)["queries"]["q"][0]
        self.assertEqual(both["ranks"], {"a": 1})

    def test_bad_inputs_are_rejected(self):
        a = make_run("a", {"q": ["x"]})
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a], "h")
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a, make_run("a", {"q": ["y"]})], "h")  # same system name twice
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a, make_run("b", {"q": ["y"]}, corpus="2026-01-01")], "h")
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a, make_run("b", {"other": ["y"]})], "h")
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a, make_run("b", {"q": ["y"]}, k=10)], "h", depth=50)  # too shallow
        with self.assertRaises(ValueError):
            fuse.fuse_runs([a, make_run("b", {"q": ["y"]})], "h", depth=5, top=6)

    def test_command_line_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "a.json").write_text(json.dumps(make_run("a", {"q": ["x", "y"]})), encoding="utf-8")
            (root / "b.json").write_text(json.dumps(make_run("b", {"q": ["y", "x"]})), encoding="utf-8")
            code = fuse.main(["--runs", str(root / "a.json"), str(root / "b.json"), "--system", "h",
                              "--out", str(root / "out" / "h.json"), "--top", "2"])
            self.assertEqual(code, 0)
            written = json.loads((root / "out" / "h.json").read_text(encoding="utf-8"))
            self.assertEqual([e["doc_id"] for e in written["queries"]["q"]], ["x", "y"])


if __name__ == "__main__":
    unittest.main()
