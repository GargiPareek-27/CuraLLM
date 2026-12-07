# Retrieval evaluation

Values are means with 95% cluster-bootstrap intervals (resampling base questions).
Unjudged documents count as not relevant.

## Split: all

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| fts_and | 60 | 0.069 [0.029, 0.115] | 0.074 [0.031, 0.126] | 0.139 [0.063, 0.219] | 0.037 [0.017, 0.059] | 0.67 | 1.5 | 10.1 |
| fts_or | 60 | 0.681 [0.591, 0.765] | 0.554 [0.464, 0.636] | 0.718 [0.612, 0.818] | 0.347 [0.281, 0.415] | 0.34 | 28.4 | 47.7 |

## Split: dev

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| fts_and | 18 | 0.056 [0.000, 0.147] | 0.051 [0.000, 0.143] | 0.074 [0.000, 0.222] | 0.022 [0.000, 0.059] | 0.41 | 1.5 | 10.1 |
| fts_or | 18 | 0.676 [0.508, 0.844] | 0.543 [0.370, 0.736] | 0.681 [0.478, 0.889] | 0.311 [0.188, 0.456] | 0.34 | 28.4 | 47.7 |

## Split: test

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| fts_and | 42 | 0.074 [0.027, 0.130] | 0.084 [0.030, 0.148] | 0.167 [0.075, 0.267] | 0.043 [0.020, 0.070] | 0.82 | 1.5 | 10.1 |
| fts_or | 42 | 0.683 [0.570, 0.781] | 0.559 [0.456, 0.658] | 0.734 [0.605, 0.850] | 0.362 [0.286, 0.438] | 0.34 | 28.4 | 47.7 |

## Paired differences (first system minus second)

- fts_and minus fts_or, all: nDCG@10 -0.480 [-0.586, -0.368], Recall@10 -0.612 [-0.721, -0.495]
- fts_and minus fts_or, dev: nDCG@10 -0.492 [-0.693, -0.299], Recall@10 -0.620 [-0.810, -0.406]
- fts_and minus fts_or, test: nDCG@10 -0.475 [-0.601, -0.336], Recall@10 -0.608 [-0.731, -0.455]
