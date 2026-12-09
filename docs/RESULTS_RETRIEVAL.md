# Retrieval baseline v0 (M1)

Two keyword retrieval systems measured on CuraTrust-Retrieval v0. Read the limitations before quoting any number.

## Setup

- **Corpus:** MedlinePlus health topics, English, from the 2026-11-12 file (1,016 active topics, 2,877 chunks).
- **Benchmark:** 40 information needs (one sampled topic each) written as 40 base questions plus 20 paraphrases, so 60 queries in 40 groups. Split by group: 12 groups dev (18 queries), 28 groups test (42 queries).
- **Judgments:** one annotator, grades 0 to 2 at document (topic) level. 156 pooled pairs were judged against the base questions and copied to the paraphrases (96 copies). Each query also has the writer's seed topic as a relevant document.
- **Pool:** top 3 documents of each system for every query in a group, at most 6 per group.
- **Systems:** both use PostgreSQL full-text search over chunks, with a document scored by its best chunk.
  - `fts_and`: every query word must match (the current `/api/v1/search` behaviour).
  - `fts_or`: any query word may match, ranked by the same score.
- **Metrics:** Recall@10, nDCG@10 (linear gain), MRR@10, Precision@5, judged fraction of the top 10, latency. Means with 95% cluster-bootstrap intervals that resample whole groups. Unjudged documents count as not relevant.

## Results (all 60 queries)

| System | Recall@10 | nDCG@10 | MRR@10 | Precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|
| fts_and | 0.069 [0.029, 0.115] | 0.074 [0.031, 0.126] | 0.139 [0.063, 0.219] | 0.037 [0.017, 0.059] | 0.67 | 1.5 | 10.1 |
| fts_or | 0.681 [0.591, 0.765] | 0.554 [0.464, 0.636] | 0.718 [0.612, 0.818] | 0.347 [0.281, 0.415] | 0.34 | 28.4 | 47.7 |

`fts_and` returned no document at all for 46 of the 60 queries; `fts_or` returned documents for all 60.

Paired difference, `fts_and` minus `fts_or`:

| Split | nDCG@10 | Recall@10 |
|---|---|---|
| all (60 queries) | -0.480 [-0.586, -0.368] | -0.612 [-0.721, -0.495] |
| dev (18 queries, 12 groups) | -0.492 [-0.693, -0.299] | -0.620 [-0.810, -0.406] |
| test (42 queries, 28 groups) | -0.475 [-0.601, -0.336] | -0.608 [-0.731, -0.455] |

Test split alone: `fts_and` nDCG@10 0.084 [0.030, 0.148], `fts_or` 0.559 [0.456, 0.658]. Dev split alone: `fts_and` 0.051 [0.000, 0.143], `fts_or` 0.543 [0.370, 0.736].

## What these numbers support

- On these questions, requiring every query word to match is unusable: most questions return nothing. Ranking on any matching word retrieves far more of the known relevant topics, and the gap is large compared with its interval in every split.

## What they do not support

- **Absolute quality.** Recall@10 is measured against the known relevant topics: each writer's seed topic plus the topics judged 1 or 2 from a pool built from these same two systems. Relevant topics that neither system surfaced were never judged, so they cannot be counted. Only 34% of the `fts_or` top 10 was judged, and the rest counts as not relevant, so the numbers depend on the pool.
- **Generalisation to real users.** The questions are long, written from documents, and by one author; if an AI assistant drafted any of them, that must be stated wherever results are quoted.
- **Any claim about dense, hybrid or reranked retrieval.** None was run. Adding a system means judging its new documents first (`make_pool` only asks for pairs not yet judged).
- **Inter-annotator agreement.** There is one annotator, so independent agreement cannot be reported. The same-person test-retest below measures only the annotator's own consistency.
- **Latency.** Measured once, on a laptop inside Docker, including the database round trip. It is an order of magnitude only.

## Annotation reliability (same person, not independent)

A random 20% of the pooled base pairs (31 pairs) were judged a second time, at least 3 days after the first pass and without showing the first grades. The seed labels written with the questions were not re-judged.

| Measure | Value |
|---|---|
| Pairs | 31 |
| Exact agreement | 26 of 31 (83.9%) |
| Cohen's kappa | 0.740 (bootstrap 95% interval over pairs 0.531 to 0.934) |
| Linear-weighted kappa | 0.796 (0.629 to 0.945) |

Second pass (columns) against first pass (rows):

| First \ second | 0 | 1 | 2 |
|---|---|---|---|
| 0 | 15 | 0 | 0 |
| 1 | 0 | 8 | 2 |
| 2 | 0 | 3 | 3 |

All five disagreements are between grades 1 and 2. No pair moved between "not relevant" and "relevant", so Recall, Precision and MRR (which only use relevant or not) did not change on this sample; nDCG also uses the 1-versus-2 distinction, and of the 16 pairs graded 1 or 2 on the first pass, 5 changed grade. The interval is wide because there are only 31 pairs.

This shows the annotator was consistent with themselves. It does not show agreement with another person, and it cannot reveal a consistent bias in how grades were given. A second annotator is needed before any strong claim.

## Reproduce

Commands are in `docs/EVALUATION_RETRIEVAL.md`. The report, its manifest (code version, seed, data versions) and the run files are in `ml/evaluation/results/fts_baseline/` and `ml/evaluation/data/runs/`.
