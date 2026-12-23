import hashlib
import tempfile
import unittest

import numpy as np

from ml.retrieval_lab import dense

VOCAB = ["zebra", "fever", "stripes", "quokka", "cough"]


class FakeEncoder:
    """Counts words from a tiny vocabulary: enough to test the plumbing, not any model's quality."""

    name = "fake"
    revision = "r1"
    similarity = "cosine"

    def __init__(self):
        self.encoded = 0

    @staticmethod
    def _vector(text):
        words = text.lower().split()
        return np.array([words.count(w) for w in VOCAB], dtype=np.float32)

    def encode_queries(self, texts):
        return np.stack([self._vector(t) for t in texts])

    def encode_chunks(self, pairs):
        self.encoded += len(pairs)
        return np.stack([self._vector(f"{h} {b}") for h, b in pairs])


def make_chunks():
    def chunk(chunk_id, doc, index, text):
        return {"chunk_id": chunk_id, "doc_id": doc, "chunk_index": index, "title": f"Doc {doc}",
                "url": f"https://medlineplus.gov/{doc}.html", "meta_desc": "", "heading": f"Doc {doc}",
                "text": text, "corpus_version": "2026-01-01"}
    return [
        chunk(1, "A", 0, "zebra fever stripes"),
        chunk(2, "A", 1, "fever"),
        chunk(3, "B", 0, "quokka cough"),
    ]


class DenseTests(unittest.TestCase):
    def test_unknown_model_revision_is_a_string_not_an_error(self):
        from ml.retrieval_lab import encoders

        self.assertIsInstance(encoders._snapshot_revision("no-such-org/no-such-model"), str)

    def test_hash_formula_matches_the_api_export(self):
        self.assertEqual(dense.input_hash("A", "B"), hashlib.sha256(b"A\nB").hexdigest())

    def test_cache_reuses_vectors_and_recomputes_only_changed_text(self):
        with tempfile.TemporaryDirectory() as folder:
            chunks = make_chunks()
            encoder = FakeEncoder()
            first, _ = dense.embed_chunks(encoder, chunks, folder)
            self.assertEqual(encoder.encoded, 3)
            second, _ = dense.embed_chunks(encoder, chunks, folder)
            self.assertEqual(encoder.encoded, 3)  # nothing re-encoded
            self.assertTrue(np.array_equal(first, second))
            chunks[2] = dict(chunks[2], text="quokka cough cough")
            third, _ = dense.embed_chunks(encoder, chunks, folder)
            self.assertEqual(encoder.encoded, 4)  # only the changed chunk
            self.assertFalse(np.array_equal(first[2], third[2]))
            self.assertTrue(np.array_equal(first[0], third[0]))

    def test_a_different_revision_never_reuses_vectors(self):
        with tempfile.TemporaryDirectory() as folder:
            chunks = make_chunks()
            old, new = FakeEncoder(), FakeEncoder()
            new.revision = "r2"
            dense.embed_chunks(old, chunks, folder)
            dense.embed_chunks(new, chunks, folder)
            self.assertEqual(new.encoded, 3)

    def test_documents_are_scored_by_their_best_chunk(self):
        chunks = make_chunks()
        matrix = FakeEncoder().encode_chunks([(c["heading"], c["text"]) for c in chunks])
        scores = dense.similarity_scores(FakeEncoder().encode_queries(["fever"]), matrix, "cosine")[0]
        top = dense.top_documents(scores, chunks, k=2)
        self.assertEqual([chunks[i]["doc_id"] for i, _ in top], ["A", "B"])
        self.assertEqual(top[0][0], 1)  # chunk "fever" beats "zebra fever stripes" for the query "fever"
        self.assertEqual(len(dense.top_documents(scores, chunks, k=1)), 1)

    def test_cosine_ignores_length_and_dot_does_not(self):
        chunk_matrix = np.array([[1.0, 0.0], [10.0, 0.0]], dtype=np.float32)
        query = np.array([[1.0, 0.0]], dtype=np.float32)
        cosine = dense.similarity_scores(query, chunk_matrix, "cosine")[0]
        raw = dense.similarity_scores(query, chunk_matrix, "dot")[0]
        self.assertAlmostEqual(float(cosine[0]), float(cosine[1]))
        self.assertGreater(float(raw[1]), float(raw[0]))
        with self.assertRaises(ValueError):
            dense.similarity_scores(query, chunk_matrix, "euclid")

    def test_zero_vectors_do_not_produce_nan(self):
        scores = dense.similarity_scores(np.zeros((1, 2), dtype=np.float32), np.ones((2, 2), dtype=np.float32), "cosine")
        self.assertFalse(np.isnan(scores).any())

    def test_run_file_has_the_usual_shape(self):
        chunks = make_chunks()
        encoder = FakeEncoder()
        matrix, seconds = dense.embed_chunks(encoder, chunks, tempfile.mkdtemp())
        queries = [{"id": "q1", "text": "zebra stripes"}, {"id": "q2", "text": "quokka"}]
        run = dense.build_run("dense_fake", encoder, chunks, matrix, queries, 2, seconds, {"numpy": "x"})
        self.assertEqual(run["system"], "dense_fake")
        self.assertEqual(set(run["queries"]), {"q1", "q2"})
        self.assertEqual(set(run["latency_ms"]), {"q1", "q2"})
        self.assertEqual(run["queries"]["q1"][0]["doc_id"], "A")
        self.assertEqual(run["queries"]["q2"][0]["doc_id"], "B")
        self.assertEqual(run["corpus_version"], "2026-01-01")
        self.assertEqual(run["model_revision"], "r1")
        for key in ("doc_id", "title", "url", "meta_desc", "snippet", "score"):
            self.assertIn(key, run["queries"]["q1"][0])


if __name__ == "__main__":
    unittest.main()
