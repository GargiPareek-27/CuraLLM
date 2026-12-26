"""The models of the study: two embedding models and one cross-encoder. Heavy imports happen inside the classes, so the rest of the
lab (and its tests) never needs torch."""
from importlib import metadata
from pathlib import Path


def package_versions():
    names = ("torch", "transformers", "sentence-transformers", "numpy")
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def _snapshot_revision(model_id):
    """Commit hash of the locally cached snapshot (Hugging Face names the snapshot folder after it)."""
    try:
        from huggingface_hub import snapshot_download

        return Path(snapshot_download(model_id, local_files_only=True)).name
    except Exception:
        return "unknown"


class BgeSmall:
    """BAAI/bge-small-en-v1.5: cosine similarity, no query instruction prefix (fixed in the protocol)."""

    name = "bge-small-en-v1.5"
    hf_id = "BAAI/bge-small-en-v1.5"
    similarity = "cosine"

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(self.hf_id, device="cpu")
        self.revision = _snapshot_revision(self.hf_id)

    def _encode(self, texts):
        return self.model.encode(
            texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False
        )

    def encode_queries(self, texts):
        return self._encode(list(texts))

    def encode_chunks(self, pairs):
        return self._encode([f"{heading}\n{body}" for heading, body in pairs])


class MedCpt:
    """NCBI MedCPT: a query encoder and an article encoder, dot product, first-token vectors."""

    name = "medcpt"
    query_id = "ncbi/MedCPT-Query-Encoder"
    article_id = "ncbi/MedCPT-Article-Encoder"
    similarity = "dot"

    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self._torch = torch
        self.query_tokenizer = AutoTokenizer.from_pretrained(self.query_id)
        self.query_model = AutoModel.from_pretrained(self.query_id).eval()
        self.article_tokenizer = AutoTokenizer.from_pretrained(self.article_id)
        self.article_model = AutoModel.from_pretrained(self.article_id).eval()
        self.revision = f"query:{_snapshot_revision(self.query_id)}|article:{_snapshot_revision(self.article_id)}"

    def _embed(self, tokenizer, model, inputs, max_length):
        with self._torch.no_grad():
            encoded = tokenizer(
                inputs, truncation=True, padding=True, return_tensors="pt", max_length=max_length
            )
            return model(**encoded).last_hidden_state[:, 0, :].numpy()

    def encode_queries(self, texts):
        return self._embed(self.query_tokenizer, self.query_model, list(texts), 64)

    def encode_chunks(self, pairs):
        return self._embed(self.article_tokenizer, self.article_model, [[h, b] for h, b in pairs], 512)


class MiniLmCrossEncoder:
    """cross-encoder/ms-marco-MiniLM-L-6-v2: one relevance score for each (question, passage) pair.

    Plain transformers, no sentence-transformers wrapper. Passages longer than max_length tokens are cut.
    """

    name = "ms-marco-MiniLM-L-6-v2"
    hf_id = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    max_length = 512

    def __init__(self):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(self.hf_id)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.hf_id).eval()
        self.revision = _snapshot_revision(self.hf_id)

    def score(self, pairs, batch_size=32):
        scores = []
        with self._torch.no_grad():
            for start in range(0, len(pairs), batch_size):
                batch = pairs[start:start + batch_size]
                encoded = self.tokenizer(
                    [query for query, _ in batch],
                    [passage for _, passage in batch],
                    truncation="only_second",
                    padding=True,
                    max_length=self.max_length,
                    return_tensors="pt",
                )
                logits = self.model(**encoded).logits
                if logits.shape[1] != 1:
                    raise ValueError("expected a single relevance logit per pair")
                scores.extend(float(value) for value in logits[:, 0])
        return scores


ENCODERS = {"dense_bge": BgeSmall, "dense_medcpt": MedCpt}
SCORERS = {"rerank_minilm": MiniLmCrossEncoder}
