# M2 final results: retrieval study on CuraTrust-Retrieval v0

Status: complete for the systems registered in `docs/RETRIEVAL_STUDY.md`. This page supersedes `docs/RESULTS_M2_ROUND3.md` and the round-2 table in `docs/RESULTS_M2.md`, which are kept for the record. Every number is copied from `ml/evaluation/results/m2_final/results.md`.

## Setup

- Benchmark: 60 questions in 40 groups (18 dev, 42 test), one annotator. Grades 0, 1, 2; grade 1 or higher counts as relevant. Unjudged documents count as not relevant.
- Corpus: MedlinePlus health topics, file of 2026-11-12, 1,016 English topics, 2,879 chunks. A document is scored by its best chunk (the reranker: the best of its chunks' cross-encoder scores).
- Judging: round 1 (full-text systems), round 2 (BM25), round 3 (dense and hybrid systems, 102 pairs, 159 judgments), round 4 (the reranker, 31 pairs, 49 judgments, 18 inherited by paraphrases). Each round pooled the top 3 of its systems, at most 3 pairs per question group.
- Systems: `fts_and`, `fts_or` (PostgreSQL full text); `bm25` (k1 1.2, b 0.75); `dense_bge` (BAAI/bge-small-en-v1.5, revision 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a, cosine); `dense_medcpt` (MedCPT query encoder d83a36cc6b8e3a5c5e9d9d6ba156808c1643dcbc, article encoder d05a736da4bb84ee4057b7f7999485be6ed85465, dot product); `hybrid_bge` and `hybrid_medcpt` (reciprocal rank fusion, k = 60, top 50 of each list); `rerank_minilm` (cross-encoder/ms-marco-MiniLM-L-6-v2, revision 233902d25c440f23af6f7d6e94d2946bac0bee0a, over the top 50 of `hybrid_bge`, 11,510 chunk pairs scored for 60 questions).
- Latency: one development laptop, CPU only, lab container. Dense systems include encoding the question. Hybrid latency is the sum of the components measured separately. The reranker's latency is the first-stage latency plus the cross-encoder time.

## Results on all 60 questions

95% cluster-bootstrap intervals (whole question groups resampled).

| System | Recall@10 | nDCG@10 | MRR@10 | P@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|
| fts_and | 0.037 [0.018, 0.060] | 0.053 [0.023, 0.087] | 0.141 | 0.037 | 0.69 | 1.5 | 10.1 |
| fts_or | 0.479 [0.403, 0.559] | 0.469 [0.392, 0.548] | 0.727 | 0.413 | 0.43 | 28.4 | 47.7 |
| bm25 | 0.628 [0.572, 0.688] | 0.647 [0.598, 0.698] | 0.915 | 0.547 | 0.53 | 1.8 | 2.7 |
| dense_bge | 0.709 [0.647, 0.768] | 0.750 [0.701, 0.797] | 0.966 | 0.640 | 0.49 | 123.6 | 135.9 |
| dense_medcpt | 0.573 [0.497, 0.645] | 0.589 [0.516, 0.662] | 0.836 | 0.517 | 0.45 | 148.3 | 184.1 |
| hybrid_bge | 0.734 [0.675, 0.796] | 0.772 [0.732, 0.814] | 0.972 | 0.680 | 0.54 | 125.0 | 137.5 |
| hybrid_medcpt | 0.669 [0.601, 0.736] | 0.678 [0.617, 0.740] | 0.881 | 0.587 | 0.53 | 150.1 | 186.3 |
| rerank_minilm | 0.766 [0.710, 0.823] | 0.796 [0.757, 0.834] | 0.975 | 0.660 | 0.56 | 10012.6 | 12819.1 |

nDCG@10 by split:

| System | dev (18) | test (42) |
|---|---|---|
| fts_or | 0.481 | 0.463 |
| bm25 | 0.642 | 0.649 |
| dense_bge | 0.767 | 0.743 |
| dense_medcpt | 0.509 | 0.624 |
| hybrid_bge | 0.776 | 0.771 |
| hybrid_medcpt | 0.611 | 0.706 |
| rerank_minilm | 0.827 | 0.782 |

## Paired nDCG@10 differences (first system minus second)

| Comparison | all | dev | test |
|---|---|---|---|
| dense_bge minus bm25 | +0.103 [0.050, 0.157] | +0.124 [0.065, 0.193] | +0.094 [0.029, 0.172] |
| hybrid_bge minus bm25 | +0.125 [0.092, 0.164] | +0.134 [0.088, 0.202] | +0.121 [0.079, 0.172] |
| hybrid_bge minus dense_bge | +0.022 [-0.009, 0.053] | +0.009 [-0.021, 0.041] | +0.028 [-0.017, 0.069] |
| rerank_minilm minus hybrid_bge | +0.023 [-0.001, 0.047] | +0.051 [0.004, 0.086] | +0.012 [-0.016, 0.041] |
| rerank_minilm minus dense_bge | +0.046 [0.015, 0.073] | +0.060 [0.020, 0.096] | +0.039 [0.000, 0.076] |
| dense_bge minus dense_medcpt | +0.161 [0.093, 0.233] | +0.258 [0.134, 0.395] | +0.119 [0.051, 0.200] |
| hybrid_bge minus hybrid_medcpt | +0.095 [0.043, 0.148] | +0.165 [0.044, 0.296] | +0.065 [0.020, 0.116] |
| hybrid_medcpt minus bm25 | +0.030 [-0.023, 0.080] | -0.031 [-0.140, 0.085] | +0.056 [0.001, 0.109] |

## Adoption rule and selection

Adoption rule: paired test-split nDCG@10 against `fts_or` with the interval entirely above zero, and p95 latency under 250 ms.

| System | nDCG@10 minus fts_or, test | p95 ms | Meets the rule |
|---|---|---|---|
| bm25 | +0.186 [0.098, 0.274] | 2.7 | yes |
| dense_bge | +0.280 [0.195, 0.372] | 135.9 | yes |
| dense_medcpt | +0.160 [0.061, 0.250] | 184.1 | yes |
| hybrid_bge | +0.307 [0.229, 0.391] | 137.5 | yes |
| hybrid_medcpt | +0.242 [0.141, 0.335] | 186.3 | yes |
| rerank_minilm | +0.319 [0.247, 0.398] | 12819.1 | no, latency |

The reranker is the most accurate system on the benchmark and fails the latency rule by a factor of about 50.

Selection among the systems that qualify (rule added 2026-12-24, before round 3; dev split only, simplest system first, a more complex system replaces a simpler one only if the paired dev nDCG@10 interval is entirely above zero):

1. `dense_bge` over `bm25`: +0.124 [0.065, 0.193]. It replaces `bm25`.
2. `dense_medcpt` against `dense_bge`: lower (-0.258 [-0.395, -0.134]). It does not replace.
3. `hybrid_bge` over `dense_bge`: +0.009 [-0.021, 0.041]. The interval includes zero, so `dense_bge` stays.
4. `hybrid_medcpt` against `dense_bge`: lower (-0.155 [-0.275, -0.045]). It does not replace.

Result: `dense_bge` is the selected retrieval system.

This differs from the round-3 page, which selected `hybrid_bge` because its dev margin over `dense_bge` was +0.042 [0.003, 0.089]. The round-4 judgments (31 pairs) moved that margin to +0.009 [-0.021, 0.041], which confirms what the round-3 page warned: the lower bound of 0.003 was too thin to rely on. The protocol did not say which judging round's table the rule applies to. It is applied here to the final table, which is the one this page reports. The reranker's first stage, `hybrid_bge`, was fixed by the round-3 table as registered and was not changed.

## What the data support

- Dense retrieval with `bge-small-en-v1.5` beats BM25, and BM25 beats the PostgreSQL full-text queries, on every split, with intervals above zero.
- Fusing BM25 with `dense_bge` gives a higher mean nDCG@10 (+0.022 on all questions) but the difference is not separable from zero on any split.
- The cross-encoder over the hybrid top 50 is higher still (+0.046 over `dense_bge` on all questions, +0.039 on test with a lower bound of 0.000) but costs about 10 s per question on this laptop against about 0.12 s for `dense_bge` (median latencies), and its gain over its own first stage is separable only on the dev split.
- MedCPT is worse than `bge-small` on these lay-language questions, as a retriever and in fusion.
- Between round 3 and round 4 the scores moved by up to 0.012 nDCG@10 and 0.026 Recall@10 as new judgments were added, so differences of that size should not be read as meaningful.

## Limits

- One annotator. Same-person test-retest agreement on 31 re-judged pairs: 83.9%, Cohen's kappa 0.740 (bootstrap interval 0.531 to 0.934). This is consistency, not independent agreement.
- 60 questions in 40 groups: intervals are wide.
- Questions were written from documents, which favours lexical overlap.
- Only 43% to 69% of each system's top 10 is judged (43% to 56% for the contenders), so absolute scores are lower bounds.
- The reranker only sees documents inside the first stage's top 50.
- MedlinePlus only, English only, US-centric consumer text.
- Latency was measured on one laptop CPU; a GPU or a quantised model would change the reranker's cost.
- The pool-independent seed-topic analysis in `seed_compare.md` is exploratory and was added after pooled results were seen.

## Not done

- Embeddings stored in pgvector and a serving path for query embeddings. Nothing is adopted in the API yet.
- A second annotator.

## Reproduce

Evaluation command and run files are listed in `ml/evaluation/results/m2_final/manifest.json`. Use the `_k50` run files, `hybrid_bge.json`, and `rerank_minilm.json`. Never pass `bm25.json` together with `bm25_k50.json`, and never pass `hybrid_bge_top50.json` together with `hybrid_bge.json`: they share a ranking and would collide.
