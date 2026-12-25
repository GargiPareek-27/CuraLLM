# Retrieval study (M2): protocol

Written before any M2 result exists, so choices cannot be made after seeing the numbers.

## Question

On CuraTrust-Retrieval v0, do BM25, dense retrieval, hybrid fusion and reranking find more of the known relevant MedlinePlus topics than the PostgreSQL full-text baselines, and at what cost in latency and complexity?

## Systems and fixed settings

| System id | What it is | Status |
|---|---|---|
| `fts_and` | PostgreSQL full-text, every word must match | measured |
| `fts_or` | PostgreSQL full-text, any word may match | measured |
| `bm25` | BM25 (k1 = 1.2, b = 0.75) over the same stemmed lexemes as the full-text index, document scored by its best chunk | written, not yet run |
| `dense_bge` | `BAAI/bge-small-en-v1.5`, cosine similarity, best chunk per document | planned |
| `dense_medcpt` | MedCPT query and article encoders, same scoring | planned |
| `hybrid_*` | reciprocal rank fusion (k = 60) of `bm25` with each dense system, top 50 of each list | planned |
| `rerank_*` | cross-encoder over the top 50 of the best first-stage system | planned |

Settings are fixed now and are not tuned: BM25 parameters as above; chunks as ingested (220 approximate tokens, 40 overlap); chunk text embedded as heading plus text; queries embedded without an instruction prefix; no query rewriting.

## Metrics and comparisons

- Primary: nDCG@10. Secondary: Recall@10, MRR@10, Precision@5, judged fraction of the top 10, latency (p50 and p95).
- Every number comes with a 95% cluster-bootstrap interval that resamples whole question groups. Systems are compared with the paired version of the same bootstrap.
- Any choice between variants of one system is made on the dev split only. The test split is reported once for the chosen configuration, together with every fixed system above.

## Judging rounds

After each new system is run, `make_pool` lists only the topics nobody has judged yet (at most 3 per question group), judged blind to the system that found them. The final tables are computed after all rounds, so every system is scored against the same relevance judgments, and the judged fraction is reported next to each system.

## Reporting

- All systems are reported, including ones that do not beat the baseline. A null or mixed result is a result.
- Statements about relevance are limited to what the benchmark supports: one annotator, a pool built from the systems studied, long questions written from documents, a small sample. See `docs/RESULTS_RETRIEVAL.md`.

## Adoption rule for the API

A system replaces the current `/api/v1/search` behaviour only if its paired nDCG@10 difference against `fts_or` on the test split has an interval entirely above zero and its p95 latency stays under 250 ms on the development laptop. If it does not, the simpler system stays.

## Dense retrieval details (fixed before any dense result)

- Each chunk is embedded as its heading and text: joined by a newline for `bge`, and as a title and text pair for MedCPT, as its model card shows.
- `dense_bge`: cosine similarity (vectors normalised), no query instruction prefix.
- `dense_medcpt`: dot product, query encoder for questions (cut at 64 tokens) and article encoder for chunks (cut at 512), taking each model's first-token vector as its model card does.
- A document is scored by its best chunk. Ties break by chunk order, which is document id then chunk index.
- Each run file records the model revision, the package versions and the time to embed the corpus, so a result can be traced to an exact environment.

## Environment

Embedding and reranking experiments run in a separate Docker image (`ml/retrieval_lab/`, opt-in compose profile `lab`), not in the API image. Vectors are cached by model revision, corpus version and chunk content hash, and are not committed.

## Selection among qualifying systems (added 2026-12-24, before the round-3 judgments)

Added after preliminary tables were printed (the evaluation tool prints every split, including test) and before any round-3 judgment was made. No choice was made from those tables.

- Systems that meet the adoption rule above are compared on the dev split only. The best is the one with the highest mean dev nDCG@10.
- A more complex system replaces a simpler qualifying one only if their paired dev nDCG@10 difference has an interval entirely above zero. Otherwise the simpler system stays. Complexity, simplest first: bm25, dense_bge, dense_medcpt, hybrid_bge, hybrid_medcpt, then any reranker.
- The first-stage system whose top 50 the reranker reorders is the one with the highest mean dev nDCG@10 after round 3.

## Reranker (registered 2026-12-25, before any reranker result)

- Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`, run as published, maximum input 512 tokens (longer passages are cut), CPU, no tuning. One reranker only.
- First stage: `hybrid_bge` (selected by the dev-split rule above), top 50 documents per question.
- Input: every chunk of each candidate document, as the question plus the chunk's heading and text. A document's score is the highest score among its chunks. Ties keep the first-stage order. Output: the top 10.
- Latency: the first-stage latency plus the cross-encoder time, measured on the same laptop.
- Judging: one round for the new system only (its top 3 per question, at most 3 pairs per question group, pairs already judged skipped). The final table then reports all systems together, test split once.
- The adoption rule and the selection rule above apply to the reranker unchanged.
