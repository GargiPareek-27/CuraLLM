# M2 retrieval study: results so far

Protocol: `docs/RETRIEVAL_STUDY.md` (written before these results). Baseline v0 results stay in `docs/RESULTS_RETRIEVAL.md`. Read the limits at the end before quoting any number.

## Round 2: BM25 added

- **New system:** `bm25`, BM25 (k1 = 1.2, b = 0.75, no tuning) over the same stemmed lexemes as the full-text index, a document scored by its best chunk.
- **New judgments:** the topics in BM25's top 3 that no earlier system had surfaced were judged blind: 90 pairs, plus 56 copies to paraphrases. The relevance table now holds 458 rows (60 writer seeds, 246 judged pairs, 152 copies to paraphrases).
- **Scoring:** every system is scored against the same final judgments. Unjudged documents count as not relevant.

### All 60 queries

| System | Recall@10 | nDCG@10 | MRR@10 | Precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|
| bm25 | 0.723 [0.664, 0.782] | 0.693 [0.639, 0.747] | 0.913 [0.849, 0.966] | 0.473 [0.414, 0.532] | 0.42 | 1.7 | 2.6 |
| fts_or | 0.581 [0.504, 0.663] | 0.516 [0.432, 0.595] | 0.723 [0.620, 0.821] | 0.390 [0.318, 0.466] | 0.40 | 28.4 | 47.7 |
| fts_and | 0.048 [0.024, 0.075] | 0.062 [0.028, 0.100] | 0.141 [0.066, 0.222] | 0.037 [0.017, 0.059] | 0.68 | 1.5 | 10.1 |

### Test split (42 queries, 28 groups)

| System | Recall@10 | nDCG@10 | MRR@10 | Precision@5 | judged@10 |
|---|---|---|---|---|---|
| bm25 | 0.694 [0.621, 0.766] | 0.694 [0.624, 0.761] | 0.948 [0.882, 1.000] | 0.476 [0.404, 0.548] | 0.41 |
| fts_or | 0.585 [0.496, 0.671] | 0.521 [0.426, 0.612] | 0.740 [0.616, 0.853] | 0.414 [0.324, 0.505] | 0.41 |
| fts_and | 0.042 [0.019, 0.067] | 0.065 [0.026, 0.110] | 0.167 [0.075, 0.267] | 0.043 [0.020, 0.070] | 0.82 |

### Paired differences, `bm25` minus `fts_or`

| Split | nDCG@10 | Recall@10 |
|---|---|---|
| all | 0.177 [0.094, 0.258] | 0.142 [0.057, 0.227] |
| dev (18 queries, 12 groups) | 0.187 [0.020, 0.342] | 0.219 [0.062, 0.390] |
| test (42 queries, 28 groups) | 0.173 [0.083, 0.270] | 0.109 [0.013, 0.202] |

`bm25` minus `fts_and`, all queries: nDCG@10 0.631 [0.562, 0.699], Recall@10 0.675 [0.611, 0.741].

### How the judging round changed earlier numbers

Adding BM25's top documents to the judgments enlarged the set of known relevant topics. Systems that had not surfaced them now score lower, and BM25 higher. This is the judging pool extending, not a change in any system.

| All 60 queries | nDCG@10 before | nDCG@10 after | Recall@10 before | Recall@10 after |
|---|---|---|---|---|
| bm25 | 0.623 (only 23% of its top 10 judged) | 0.693 | 0.703 | 0.723 |
| fts_or | 0.554 | 0.516 | 0.681 | 0.581 |
| fts_and | 0.074 | 0.062 | 0.069 | 0.048 |

The paired `bm25` minus `fts_or` nDCG@10 difference was +0.068 [-0.024, 0.162] before the new judgments and is +0.177 [0.094, 0.258] after them. The size of that change is itself a warning: the answer depends on which topics have been judged.

## What this supports

- On these questions, BM25 ranking over the same stemmed words retrieves more of the known relevant topics, and ranks the first one higher (MRR@10 0.913 against 0.723), than the any-word full-text ranking. The paired nDCG@10 interval is above zero on all, dev and test.
- A likely reason is that BM25 weights rare words more strongly than the full-text rank does. That was not tested.
- Against the adoption rule in the protocol, `bm25` currently meets both conditions versus `fts_or`: a test-split paired nDCG@10 interval entirely above zero, and p95 latency far under 250 ms. No system has been adopted. Dense, hybrid and reranked systems are still to be run, and the choice is made among all of them.

## What this does not support

- **Absolute quality.** Only 42% of BM25's top 10 has been judged. Relevant topics that no system has surfaced are unknown, and dense retrieval will surface some, which will change every score again.
- **Latency comparisons.** BM25 time is in-memory scoring after a one-off index build (423 ms for 2,877 chunks) plus one small database call to normalise the query. The full-text time includes the database search. The API would also need to rebuild the index after each re-ingestion.
- **The usual limits.** One annotator whose test-retest consistency was measured (see `docs/RESULTS_RETRIEVAL.md`); long questions written from documents, whose provenance must be stated when results are quoted; a small sample, so dev intervals are wide.

## Still to run

`dense_bge`, `dense_medcpt`, hybrid fusion with BM25, and a reranker, each followed by a judging round of only the new topics.
