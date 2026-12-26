"""Cross-encoder reranking of a first-stage run. Needs no torch: the model lives in encoders.py.

For each question the first `depth` documents of the first-stage run are taken. Every chunk of those documents is
scored by the cross-encoder as a (question, heading + newline + chunk text) pair, a document's score is the highest
score among its chunks, and the documents are ordered by that score. Ties keep the first-stage order.
"""
import time
from datetime import datetime, timezone


def document_text(chunk):
    """Exactly what the cross-encoder reads for a chunk (the same heading-plus-text form the embedders use)."""
    return f"{chunk['heading']}\n{chunk['text']}"


def _check(first_stage, chunks, queries, depth, top):
    if top > depth:
        raise ValueError("--top cannot be larger than --depth")
    if (first_stage.get("k") or 0) < depth:
        raise ValueError(
            f"the first-stage run has k={first_stage.get('k')} but depth is {depth}; make it with --top {depth}"
        )
    versions = {chunk["corpus_version"] for chunk in chunks}
    if len(versions) != 1 or first_stage.get("corpus_version") not in versions:
        raise ValueError(
            f"chunks (corpus {sorted(versions)}) and the first-stage run (corpus {first_stage.get('corpus_version')}) differ"
        )
    missing = [query["id"] for query in queries if query["id"] not in first_stage["queries"]]
    if missing:
        raise ValueError(f"the first-stage run has no results for queries such as {missing[:3]}")


def rerank_run(system, first_stage, chunks, queries, scorer, depth=50, top=10, batch_size=32, packages=None):
    """Return a run file (the usual format) with the first-stage candidates reordered by `scorer`."""
    _check(first_stage, chunks, queries, depth, top)
    chunks_by_doc = {}
    for chunk in chunks:
        chunks_by_doc.setdefault(chunk["doc_id"], []).append(chunk)
    results, latency, rerank_ms, pairs_scored = {}, {}, {}, 0
    for query in queries:
        candidates = first_stage["queries"][query["id"]][:depth]
        pairs, owner = [], []
        for entry in candidates:
            doc_chunks = chunks_by_doc.get(entry["doc_id"])
            if not doc_chunks:
                raise ValueError(f"document {entry['doc_id']} of the first-stage run is not in the chunk file")
            for chunk in doc_chunks:
                pairs.append((query["text"], document_text(chunk)))
                owner.append(entry["doc_id"])
        started = time.perf_counter()
        scores = scorer.score(pairs, batch_size)
        elapsed_ms = (time.perf_counter() - started) * 1000
        if len(scores) != len(pairs):
            raise ValueError("the scorer returned a different number of scores than pairs")
        pairs_scored += len(pairs)
        best = {}
        for doc_id, score in zip(owner, scores):
            if doc_id not in best or score > best[doc_id]:
                best[doc_id] = float(score)
        ranked = sorted(range(len(candidates)), key=lambda i: (-best[candidates[i]["doc_id"]], i))[:top]
        results[query["id"]] = [
            {
                "doc_id": candidates[i]["doc_id"],
                "title": candidates[i].get("title", ""),
                "url": candidates[i].get("url", ""),
                "meta_desc": candidates[i].get("meta_desc") or "",
                "snippet": candidates[i].get("snippet") or "",
                "score": best[candidates[i]["doc_id"]],
                "first_stage_rank": i + 1,
            }
            for i in ranked
        ]
        rerank_ms[query["id"]] = round(elapsed_ms, 2)
        first_stage_ms = (first_stage.get("latency_ms") or {}).get(query["id"])
        latency[query["id"]] = round(elapsed_ms + (first_stage_ms or 0.0), 2)
    return {
        "system": system,
        "k": top,
        "corpus_version": first_stage["corpus_version"],
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queries": results,
        "latency_ms": latency,
        "rerank_ms": rerank_ms,
        "rerank": {
            "first_stage": first_stage["system"],
            "depth": depth,
            "scorer": scorer.name,
            "model_revision": scorer.revision,
            "max_length": getattr(scorer, "max_length", None),
            "document_score": "highest cross-encoder score among the document's chunks",
            "pairs_scored": pairs_scored,
            "latency_includes": "first-stage latency plus cross-encoder time",
        },
        "packages": packages or {},
    }
