"""Dense retrieval over cached chunk embeddings. Needs numpy only; the models live in encoders.py."""
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


def read_jsonl(path):
    items = []
    with open(path, encoding="utf-8-sig") as handle:
        for line in handle:
            if line.strip():
                items.append(json.loads(line))
    return items


def input_hash(heading, body):
    """Hash of exactly what is embedded for a chunk (same formula as the API's export)."""
    return hashlib.sha256(f"{heading}\n{body}".encode("utf-8")).hexdigest()


def embed_chunks(encoder, chunks, cache_dir, batch_size=32):
    """Embed every chunk, reusing cached vectors for unchanged text.

    Returns (matrix aligned with `chunks`, seconds spent embedding). The cache file is named after the
    model and its exact revision, so a different model or revision never reuses another's vectors.
    """
    key = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{encoder.name}__{encoder.revision}")
    path = Path(cache_dir) / f"{key}.npz"
    cache = {}
    if path.exists():
        data = np.load(path, allow_pickle=False)
        cache = {h: v for h, v in zip(data["hashes"].tolist(), data["vectors"])}
    hashes = [input_hash(c["heading"], c["text"]) for c in chunks]
    first_index = {}
    for index, digest in enumerate(hashes):
        if digest not in cache:
            first_index.setdefault(digest, index)
    pending = list(first_index.items())
    started = time.perf_counter()
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        vectors = encoder.encode_chunks([(chunks[i]["heading"], chunks[i]["text"]) for _, i in batch])
        for (digest, _), vector in zip(batch, vectors):
            cache[digest] = np.asarray(vector, dtype=np.float32)
    elapsed = time.perf_counter() - started
    if pending:
        keep = {h: cache[h] for h in hashes}
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, hashes=np.array(list(keep)), vectors=np.stack(list(keep.values())))
    return np.stack([cache[h] for h in hashes]), elapsed


def _normalise(matrix):
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.maximum(norms, 1e-12)


def similarity_scores(query_vectors, chunk_matrix, similarity):
    """(queries x chunks) scores: 'cosine' normalises both sides, 'dot' uses the raw vectors."""
    if similarity == "cosine":
        return _normalise(np.asarray(query_vectors, dtype=np.float32)) @ _normalise(chunk_matrix).T
    if similarity == "dot":
        return np.asarray(query_vectors, dtype=np.float32) @ chunk_matrix.T
    raise ValueError("similarity must be 'cosine' or 'dot'")


def top_documents(chunk_scores, chunks, k):
    """Score each document by its best chunk. Ties break by chunk order (document id, chunk index)."""
    order = np.argsort(-chunk_scores, kind="stable")
    seen, result = set(), []
    for index in order:
        doc_id = chunks[index]["doc_id"]
        if doc_id in seen:
            continue
        seen.add(doc_id)
        result.append((int(index), float(chunk_scores[index])))
        if len(result) == k:
            break
    return result


def build_run(system, encoder, chunks, chunk_matrix, queries, k, embed_seconds, packages=None):
    results, latency = {}, {}
    for query in queries:
        started = time.perf_counter()
        query_vector = encoder.encode_queries([query["text"]])
        scores = similarity_scores(query_vector, chunk_matrix, encoder.similarity)[0]
        top = top_documents(scores, chunks, k)
        results[query["id"]] = [
            {
                "doc_id": chunks[i]["doc_id"],
                "title": chunks[i]["title"],
                "url": chunks[i]["url"],
                "meta_desc": chunks[i]["meta_desc"],
                "snippet": " ".join(chunks[i]["text"].split())[:300],
                "score": score,
            }
            for i, score in top
        ]
        latency[query["id"]] = round((time.perf_counter() - started) * 1000, 2)
    return {
        "system": system,
        "k": k,
        "corpus_version": max(c["corpus_version"] for c in chunks),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queries": results,
        "latency_ms": latency,
        "model": encoder.name,
        "model_revision": encoder.revision,
        "similarity": encoder.similarity,
        "chunks": len(chunks),
        "embed_seconds": round(embed_seconds, 2),
        "packages": packages or {},
    }
