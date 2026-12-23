"""Helpers for the retrieval benchmark: topic sampling and document-level retrieval runs.

Files are read and written only under the evaluation data folder, which docker-compose
mounts from ./ml/evaluation/data into the api container at /app/eval_data.
"""
import hashlib
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

from app.bm25 import Bm25Index, rank_documents
from app.ingestion.medlineplus import SOURCE_ID

SYSTEMS = ("fts_and", "fts_or", "bm25")
_WORD = re.compile(r"[A-Za-z0-9']+")


def eval_dir() -> Path:
    return Path(os.environ.get("EVAL_DIR", "/app/eval_data"))


def resolve_eval_path(value) -> Path:
    """Resolve `value` inside the evaluation folder; refuse anything that escapes it."""
    base = eval_dir().resolve()
    path = Path(value)
    resolved = (path if path.is_absolute() else base / path).resolve()
    if resolved != base and base not in resolved.parents:
        raise ValueError(f"path must be inside {base}")
    return resolved


def or_query_text(question: str) -> str:
    """Turn a natural-language question into 'w1 or w2 or ...' for websearch_to_tsquery."""
    words = [w for w in _WORD.findall(question.lower()) if w not in ("or", "and")]
    return " or ".join(words)


def query_text_for(system: str, question: str) -> str:
    if system == "fts_and":
        return question
    if system == "fts_or":
        return or_query_text(question)
    raise ValueError(f"unknown system {system!r}; choose one of {SYSTEMS}")


_DOCUMENT_SQL = text(
    """
    WITH q AS (SELECT websearch_to_tsquery('english', :q) AS query),
    ranked AS (
        SELECT d.external_id AS doc_id, d.title, d.url,
               d.metadata ->> 'meta_description' AS meta_desc, c.text AS chunk_text,
               ts_rank_cd(c.search_vector, q.query, 32) AS score,
               row_number() OVER (
                   PARTITION BY d.id
                   ORDER BY ts_rank_cd(c.search_vector, q.query, 32) DESC, c.id
               ) AS rn
        FROM chunks c JOIN documents d ON d.id = c.document_id CROSS JOIN q
        WHERE d.is_active AND d.source_id = :source AND c.search_vector @@ q.query
    )
    SELECT doc_id, title, url, meta_desc, chunk_text, score
    FROM ranked WHERE rn = 1 ORDER BY score DESC, doc_id LIMIT :k
    """
)


def search_documents(engine, system: str, question: str, k: int) -> list[dict]:
    """Rank documents (not chunks): each document is scored by its best chunk."""
    query = query_text_for(system, question)
    if not query.strip():
        return []
    with engine.connect() as connection:
        rows = connection.execute(
            _DOCUMENT_SQL, {"q": query, "source": SOURCE_ID, "k": k}
        ).mappings().all()
    return [
        {
            "doc_id": row["doc_id"],
            "title": row["title"],
            "url": row["url"],
            "meta_desc": row["meta_desc"] or "",
            "snippet": " ".join(row["chunk_text"].split())[:300],
            "score": float(row["score"]),
        }
        for row in rows
    ]


_TERMS_SQL = text(
    """
    SELECT c.id AS chunk_id, t.lexeme AS lexeme, COALESCE(array_length(t.positions, 1), 1) AS tf
    FROM chunks c JOIN documents d ON d.id = c.document_id
    CROSS JOIN LATERAL unnest(c.search_vector) AS t(lexeme, positions, weights)
    WHERE d.is_active AND d.source_id = :source
    """
)
_CHUNKS_SQL = text(
    """
    SELECT c.id AS chunk_id, d.external_id AS doc_id, d.title, d.url,
           d.metadata ->> 'meta_description' AS meta_desc, c.text AS chunk_text
    FROM chunks c JOIN documents d ON d.id = c.document_id
    WHERE d.is_active AND d.source_id = :source
    """
)
_QUERY_TERMS_SQL = text("SELECT t.lexeme FROM unnest(to_tsvector('english', :q)) AS t(lexeme, positions, weights)")


def load_bm25(engine):
    """Build an in-memory BM25 index over the active chunks, using PostgreSQL's own stemmed lexemes."""
    counts = {}
    with engine.connect() as connection:
        for row in connection.execute(_TERMS_SQL, {"source": SOURCE_ID}).mappings():
            counts.setdefault(row["chunk_id"], {})[row["lexeme"]] = row["tf"]
        info, doc_of = {}, {}
        for row in connection.execute(_CHUNKS_SQL, {"source": SOURCE_ID}).mappings():
            doc_of[row["chunk_id"]] = row["doc_id"]
            info[row["chunk_id"]] = {
                "doc_id": row["doc_id"],
                "title": row["title"],
                "url": row["url"],
                "meta_desc": row["meta_desc"] or "",
                "snippet": " ".join(row["chunk_text"].split())[:300],
            }
            counts.setdefault(row["chunk_id"], {})
    return Bm25Index(counts), doc_of, info


def search_bm25(engine, state, question: str, k: int) -> list[dict]:
    index, doc_of, info = state
    with engine.connect() as connection:
        terms = [row[0] for row in connection.execute(_QUERY_TERMS_SQL, {"q": question})]
    ranked = rank_documents(index.score(terms), doc_of, k)
    return [{**info[chunk_id], "score": float(score)} for _, chunk_id, score in ranked]


def run_system(engine, system: str, queries: list[dict], k: int) -> dict:
    """Run every query and record the ranking and the latency of each lookup."""
    results, latency, extra = {}, {}, {}
    state = None
    if system == "bm25":
        started = time.perf_counter()
        state = load_bm25(engine)
        extra["index_build_ms"] = round((time.perf_counter() - started) * 1000, 2)
    for query in queries:
        started = time.perf_counter()
        if system == "bm25":
            results[query["id"]] = search_bm25(engine, state, query["text"], k)
        else:
            results[query["id"]] = search_documents(engine, system, query["text"], k)
        latency[query["id"]] = round((time.perf_counter() - started) * 1000, 2)
    with engine.connect() as connection:
        version = connection.execute(
            text("SELECT max(corpus_version) FROM documents WHERE source_id = :s AND is_active"),
            {"s": SOURCE_ID},
        ).scalar_one()
    return {
        "system": system,
        "k": k,
        "corpus_version": version,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queries": results,
        "latency_ms": latency,
        **extra,
    }


_EXPORT_SQL = text(
    """
    SELECT c.id AS chunk_id, d.external_id AS doc_id, c.chunk_index, d.title, d.url,
           d.metadata ->> 'meta_description' AS meta_desc, c.heading, c.text, d.corpus_version
    FROM chunks c JOIN documents d ON d.id = c.document_id
    WHERE d.is_active AND d.source_id = :source
    ORDER BY d.external_id, c.chunk_index
    """
)


def chunk_hash(heading: str, body: str) -> str:
    """Hash of exactly what the embedding lab embeds (heading, a newline, then the chunk text)."""
    return hashlib.sha256(f"{heading}\n{body}".encode("utf-8")).hexdigest()


def export_chunks(engine) -> list[dict]:
    """Every active chunk with its document fields, in a stable order, for offline embedding."""
    with engine.connect() as connection:
        rows = connection.execute(_EXPORT_SQL, {"source": SOURCE_ID}).mappings().all()
    return [
        {
            "chunk_id": row["chunk_id"],
            "doc_id": row["doc_id"],
            "chunk_index": row["chunk_index"],
            "title": row["title"],
            "url": row["url"],
            "meta_desc": row["meta_desc"] or "",
            "heading": row["heading"],
            "text": row["text"],
            "corpus_version": row["corpus_version"],
            "text_sha256": chunk_hash(row["heading"], row["text"]),
        }
        for row in rows
    ]


_SAMPLE_SQL = text(
    """
    SELECT d.external_id, d.title, d.url, d.metadata ->> 'meta_description' AS meta_desc,
           (SELECT c.text FROM chunks c WHERE c.document_id = d.id AND c.chunk_index = 0) AS first_chunk
    FROM documents d
    WHERE d.source_id = :source AND d.is_active
    ORDER BY md5(d.external_id || :seed), d.external_id
    LIMIT :n
    """
)


def sample_topics(engine, n: int, seed) -> list[dict]:
    """A reproducible random sample of active topics (same seed, same corpus, same sample)."""
    with engine.connect() as connection:
        rows = connection.execute(
            _SAMPLE_SQL, {"source": SOURCE_ID, "seed": str(seed), "n": n}
        ).mappings().all()
    return [
        {
            "external_id": row["external_id"],
            "title": row["title"],
            "url": row["url"],
            "meta_desc": row["meta_desc"] or "",
            "preview": " ".join((row["first_chunk"] or "").split())[:700],
        }
        for row in rows
    ]
