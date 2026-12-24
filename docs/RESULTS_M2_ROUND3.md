# M2 round 3: first-stage retrieval results

Status: first-stage systems only. The rerankers named in `docs/RETRIEVAL_STUDY.md` have not been run yet. This page supersedes the table in `docs/RESULTS_M2.md`, whose judging pool did not contain any dense or hybrid system. Every number below is copied from `ml/evaluation/results/m2_round3/results.md`.

## Setup

- Benchmark: CuraTrust-Retrieval v0, 60 questions in 40 groups (18 dev, 42 test), written and judged by one annotator. Relevance grades 0, 1, 2; grade 1 or higher counts as relevant. Unjudged documents count as not relevant.
- Corpus: MedlinePlus health topics, file of 2026-11-12, 1,016 English topics, 2,879 chunks. A document is scored by its best chunk.
- Round 3 pool: the top 3 of each of the seven systems below, at most 3 pairs per question group (the pre-registered cap), pairs already judged skipped. 102 pairs were judged, which with paraphrase inheritance added 159 judgments (57 inherited).
- Systems: `fts_and` and `fts_or` (PostgreSQL full text); `bm25` (k1 1.2, b 0.75, over the stemmed lexemes); `dense_bge` (BAAI/bge-small-en-v1.5, revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a, cosine); `dense_medcpt` (MedCPT query encoder d83a36cc6b8e3a5c5e9d9d6ba156808c1643dcbc, article encoder d05a736da4bb84ee4057b7f7999485be6ed85465, dot product); `hybrid_bge` and `hybrid_medcpt` (reciprocal rank fusion, k = 60, top 50 of `bm25` and of the dense system).
- Latency: one development laptop, CPU only. Dense systems include encoding the query in the lab container. Hybrid latency is the sum of the component latencies measured separately, an upper bound.

## Results on all 60 questions

95% cluster-bootstrap intervals (whole question groups resampled).

| System | Recall@10 | nDCG@10 | MRR@10 | P@5 | judged@10 | p95 ms |
|---|---|---|---|---|---|---|
| fts_and | 0.040 [0.019, 0.064] | 0.055 [0.025, 0.089] | 0.141 | 0.037 | 0.69 | 10.1 |
| fts_or | 0.499 [0.425, 0.575] | 0.480 [0.402, 0.559] | 0.727 | 0.413 | 0.43 | 47.7 |
| bm25 | 0.647 [0.594, 0.703] | 0.659 [0.611, 0.709] | 0.915 | 0.540 | 0.50 | 2.7 |
| dense_bge | 0.710 [0.646, 0.773] | 0.749 [0.695, 0.799] | 0.961 | 0.617 | 0.46 | 135.9 |
| dense_medcpt | 0.587 [0.513, 0.662] | 0.598 [0.524, 0.670] | 0.836 | 0.513 | 0.43 | 184.1 |
| hybrid_bge | 0.747 [0.687, 0.807] | 0.781 [0.741, 0.822] | 0.972 | 0.667 | 0.50 | 137.5 |
| hybrid_medcpt | 0.695 [0.627, 0.761] | 0.690 [0.628, 0.753] | 0.881 | 0.577 | 0.51 | 186.3 |

nDCG@10 by split:

| System | dev (18) | test (42) |
|---|---|---|
| bm25 | 0.662 | 0.658 |
| dense_bge | 0.755 | 0.746 |
| dense_medcpt | 0.511 | 0.635 |
| hybrid_bge | 0.797 | 0.774 |
| hybrid_medcpt | 0.634 | 0.713 |
| fts_or | 0.488 | 0.476 |

## Paired nDCG@10 differences (first system minus second)

| Comparison | all | dev | test |
|---|---|---|---|
| dense_bge minus bm25 | +0.090 [0.036, 0.148] | +0.093 [0.030, 0.169] | +0.088 [0.019, 0.171] |
| hybrid_bge minus bm25 | +0.122 [0.086, 0.162] | +0.135 [0.087, 0.205] | +0.116 [0.073, 0.169] |
| hybrid_bge minus dense_bge | +0.033 [-0.002, 0.068] | +0.042 [0.003, 0.089] | +0.029 [-0.018, 0.073] |
| dense_bge minus dense_medcpt | +0.151 [0.081, 0.224] | +0.244 [0.118, 0.386] | +0.111 [0.038, 0.192] |
| hybrid_bge minus hybrid_medcpt | +0.091 [0.037, 0.146] | +0.163 [0.043, 0.295] | +0.061 [0.012, 0.114] |
| hybrid_medcpt minus bm25 | +0.031 [-0.023, 0.082] | -0.027 [-0.138, 0.091] | +0.056 [-0.001, 0.109] |

## Adoption rule and selection

The adoption rule (paired test-split nDCG@10 against `fts_or` with the interval entirely above zero, and p95 under 250 ms) is met by every system except `fts_and`:

| System | nDCG@10 minus fts_or, test | p95 ms |
|---|---|---|
| bm25 | +0.182 [0.095, 0.270] | 2.7 |
| dense_bge | +0.270 [0.181, 0.367] | 135.9 |
| dense_medcpt | +0.159 [0.058, 0.250] | 184.1 |
| hybrid_bge | +0.298 [0.220, 0.385] | 137.5 |
| hybrid_medcpt | +0.237 [0.135, 0.332] | 186.3 |

The selection rule added to the protocol on 2026-12-24, before any round-3 judgment, compares the qualifying systems on the dev split only. `hybrid_bge` has the highest mean dev nDCG@10 (0.797) and beats each simpler qualifying system with a dev interval entirely above zero: over `bm25` +0.135 [0.087, 0.205], over `dense_bge` +0.042 [0.003, 0.089], over `dense_medcpt` +0.286 [0.151, 0.429]. By the rule, `hybrid_bge` is the selected first-stage system and the input to the reranker.

Read this selection with care. The margin over `dense_bge` is thin: the dev interval's lower bound is 0.003, and the all-question (+0.033 [-0.002, 0.068]) and test (+0.029 [-0.018, 0.073]) intervals include zero. The data do not show that fusing BM25 with dense retrieval beats dense retrieval alone outside the dev split. What they do show is that dense and hybrid retrieval beat BM25, and that BM25 beats the PostgreSQL full-text baselines.

## What changed since the preliminary tables

Before the dense systems were pooled, `dense_bge` scored nDCG@10 0.708 and `bm25` 0.693 (round 2), which looked like parity. After the extension, `dense_bge` is 0.749 and `bm25` 0.659. The parity was an artefact of judging only documents that BM25 and the full-text systems had retrieved. The preliminary figures should not be quoted.

An exploratory check that does not depend on pooling points the same way: the share of questions whose source topic (the topic the question was written from) is ranked first is 0.417 for `bm25` and 0.633 for `dense_bge` (`seed_compare.md` gives intervals; this analysis was added after the pooled results were seen and is not part of the protocol).

## Limits

- One annotator. Same-person test-retest agreement on 31 re-judged pairs was 83.9% (Cohen's kappa 0.740, bootstrap interval 0.531 to 0.934). This measures consistency, not independent agreement.
- Small benchmark: 60 questions in 40 groups, so intervals are wide and small differences stay unresolved.
- Questions were written from documents, which favours lexical overlap, so the dense advantage appears despite that bias and absolute levels are probably higher than on real user questions.
- Only about half of each system's top 10 has a judgment (`judged@10` 0.43 to 0.51 for the contenders). Absolute scores are lower bounds. Rerankers will surface unjudged documents and need another judging round.
- MedlinePlus only, English only, US-centric consumer text.
- `dense_medcpt` was weaker than `dense_bge`. MedCPT was trained on PubMed search logs for professional queries; whether that explains the gap on lay questions was not tested.
- Latency was measured on one laptop CPU in the lab container. Serving dense retrieval in the API needs a model runtime and an embedding index, which are not built yet, so the adoption rule is satisfied on latency but nothing is adopted in the API.

## Not done yet

- Rerankers over the top 50 of `hybrid_bge` (a further judging round).
- Embedding storage in pgvector and a serving path for query embeddings.
- A second annotator.

## Reproduce

```
python -m ml.evaluation.retrieval.evaluate --queries ml/evaluation/data/queries.jsonl --qrels ml/evaluation/data/qrels.jsonl --runs ml/evaluation/data/runs/fts_and.json ml/evaluation/data/runs/fts_or.json ml/evaluation/data/runs/bm25_k50.json ml/evaluation/data/runs/dense_bge_k50.json ml/evaluation/data/runs/dense_medcpt_k50.json ml/evaluation/data/runs/hybrid_bge.json ml/evaluation/data/runs/hybrid_medcpt.json --out-dir ml/evaluation/results/m2_round3
```

`bm25.json` (depth 10) is the round-2 run. `bm25_k50.json` is the same ranking at depth 50, with an identical top 10 for all 60 questions (checked); use the `_k50` files and never both, because they share a system name.
