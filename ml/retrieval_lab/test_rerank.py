import contextlib
import io
import unittest

from ml.retrieval_lab import rerank


class FakeScorer:
    """Scores a pair by how many question words the passage contains: plumbing only, not a model."""

    name = "fake"
    revision = "r1"
    max_length = 512

    def __init__(self):
        self.calls = 0
        self.pairs_seen = 0

    def score(self, pairs, batch_size=32):
        self.calls += 1
        self.pairs_seen += len(pairs)
        return [float(sum(1 for w in query.lower().split() if w in text.lower().split())) for query, text in pairs]


def chunk(chunk_id, doc, index, text, corpus="2026-01-01"):
    return {"chunk_id": chunk_id, "doc_id": doc, "chunk_index": index, "title": f"Doc {doc}",
            "url": f"https://medlineplus.gov/{doc}.html", "meta_desc": "", "heading": f"Doc {doc}",
            "text": text, "corpus_version": corpus}


CHUNKS = [
    chunk(1, "A", 0, "unrelated words"),
    chunk(2, "B", 0, "zebra fever stripes"),
    chunk(3, "B", 1, "more text"),
    chunk(4, "C", 0, "fever"),
    chunk(5, "C", 1, "zebra fever"),
    chunk(6, "D", 0, "zebra fever stripes quokka"),
]
QUERIES = [{"id": "q1", "text": "zebra fever stripes"}]


def first_stage(order, k=50, corpus="2026-01-01", latency=7.0):
    return {
        "system": "first", "k": k, "corpus_version": corpus,
        "queries": {"q1": [{"doc_id": d, "title": f"Doc {d}", "url": f"https://medlineplus.gov/{d}.html",
                            "meta_desc": "", "snippet": f"snippet {d}", "score": 1.0} for d in order]},
        "latency_ms": {"q1": latency},
    }


class RerankTests(unittest.TestCase):
    def test_documents_are_reordered_by_their_best_chunk(self):
        run = rerank.rerank_run("rr", first_stage(["A", "B", "C", "D"]), CHUNKS, QUERIES, FakeScorer(), depth=4, top=4)
        entries = run["queries"]["q1"]
        # best chunk scores: A 0, B 3 (heading "Doc B" adds nothing), C 2, D 3 -> B and D tie, first-stage order keeps B first
        self.assertEqual([e["doc_id"] for e in entries], ["B", "D", "C", "A"])
        self.assertEqual([e["first_stage_rank"] for e in entries], [2, 4, 3, 1])
        self.assertEqual(entries[0]["score"], 3.0)

    def test_depth_limits_the_candidates_and_top_limits_the_output(self):
        scorer = FakeScorer()
        run = rerank.rerank_run("rr", first_stage(["A", "B", "C", "D"]), CHUNKS, QUERIES, scorer, depth=2, top=1)
        self.assertEqual([e["doc_id"] for e in run["queries"]["q1"]], ["B"])
        self.assertEqual(scorer.pairs_seen, 3)  # A has 1 chunk, B has 2; C and D are never read
        self.assertEqual(run["rerank"]["pairs_scored"], 3)

    def test_run_file_shape_and_latency(self):
        run = rerank.rerank_run("rr", first_stage(["B", "C"]), CHUNKS, QUERIES, FakeScorer(), depth=2, top=2,
                                packages={"torch": "x"})
        self.assertEqual((run["system"], run["k"], run["corpus_version"]), ("rr", 2, "2026-01-01"))
        self.assertEqual(run["rerank"]["first_stage"], "first")
        self.assertEqual(run["rerank"]["model_revision"], "r1")
        self.assertEqual(run["packages"], {"torch": "x"})
        self.assertGreaterEqual(run["latency_ms"]["q1"], 7.0)  # first-stage time plus rerank time
        self.assertAlmostEqual(run["latency_ms"]["q1"], 7.0 + run["rerank_ms"]["q1"], places=1)
        for key in ("doc_id", "title", "url", "meta_desc", "snippet", "score"):
            self.assertIn(key, run["queries"]["q1"][0])

    def test_bad_inputs_are_rejected(self):
        scorer = FakeScorer()
        with self.assertRaises(ValueError):  # shallow first stage
            rerank.rerank_run("rr", first_stage(["A"], k=10), CHUNKS, QUERIES, scorer, depth=50)
        with self.assertRaises(ValueError):  # corpus mismatch
            rerank.rerank_run("rr", first_stage(["A"], corpus="2026-02-02"), CHUNKS, QUERIES, scorer, depth=1, top=1)
        with self.assertRaises(ValueError):  # a candidate document has no chunks
            rerank.rerank_run("rr", first_stage(["Z"]), CHUNKS, QUERIES, scorer, depth=1, top=1)
        with self.assertRaises(ValueError):  # question missing from the first stage
            rerank.rerank_run("rr", first_stage(["A"]), CHUNKS, [{"id": "q9", "text": "x"}], scorer, depth=1, top=1)
        with self.assertRaises(ValueError):
            rerank.rerank_run("rr", first_stage(["A"]), CHUNKS, QUERIES, scorer, depth=2, top=3)

    def test_wrong_number_of_scores_is_an_error(self):
        class Broken(FakeScorer):
            def score(self, pairs, batch_size=32):
                return [0.0]

        with self.assertRaises(ValueError):
            rerank.rerank_run("rr", first_stage(["B"]), CHUNKS, QUERIES, Broken(), depth=1, top=1)

    def test_document_text_is_heading_then_text(self):
        self.assertEqual(rerank.document_text(CHUNKS[1]), "Doc B\nzebra fever stripes")

    def test_command_line_needs_a_known_system(self):
        from ml.retrieval_lab import rerank_run

        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            rerank_run.main(["--system", "nope", "--first-stage", "x", "--chunks", "y", "--queries", "z", "--out", "o"])


if __name__ == "__main__":
    unittest.main()
