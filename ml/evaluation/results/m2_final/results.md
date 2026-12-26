# Retrieval evaluation

Values are means with 95% cluster-bootstrap intervals (resampling base questions).
Unjudged documents count as not relevant.

## Split: all

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 60 | 0.628 [0.572, 0.688] | 0.647 [0.598, 0.698] | 0.915 [0.852, 0.966] | 0.547 [0.482, 0.610] | 0.53 | 1.8 | 2.7 |
| dense_bge | 60 | 0.709 [0.647, 0.768] | 0.750 [0.701, 0.797] | 0.966 [0.923, 1.000] | 0.640 [0.569, 0.711] | 0.49 | 123.6 | 135.9 |
| dense_medcpt | 60 | 0.573 [0.497, 0.645] | 0.589 [0.516, 0.662] | 0.836 [0.741, 0.920] | 0.517 [0.443, 0.590] | 0.45 | 148.3 | 184.1 |
| fts_and | 60 | 0.037 [0.018, 0.060] | 0.053 [0.023, 0.087] | 0.141 [0.066, 0.222] | 0.037 [0.017, 0.059] | 0.69 | 1.5 | 10.1 |
| fts_or | 60 | 0.479 [0.403, 0.559] | 0.469 [0.392, 0.548] | 0.727 [0.627, 0.824] | 0.413 [0.342, 0.490] | 0.43 | 28.4 | 47.7 |
| hybrid_bge | 60 | 0.734 [0.675, 0.796] | 0.772 [0.732, 0.814] | 0.972 [0.940, 1.000] | 0.680 [0.610, 0.748] | 0.54 | 125.0 | 137.5 |
| hybrid_medcpt | 60 | 0.669 [0.601, 0.736] | 0.678 [0.617, 0.740] | 0.881 [0.802, 0.950] | 0.587 [0.515, 0.658] | 0.53 | 150.1 | 186.3 |
| rerank_minilm | 60 | 0.766 [0.710, 0.823] | 0.796 [0.757, 0.834] | 0.975 [0.945, 1.000] | 0.660 [0.590, 0.722] | 0.56 | 10012.6 | 12819.1 |

## Split: dev

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 18 | 0.664 [0.554, 0.791] | 0.642 [0.553, 0.739] | 0.838 [0.708, 0.947] | 0.511 [0.411, 0.622] | 0.53 | 1.8 | 2.7 |
| dense_bge | 18 | 0.779 [0.698, 0.871] | 0.767 [0.708, 0.841] | 0.972 [0.906, 1.000] | 0.611 [0.480, 0.750] | 0.49 | 123.6 | 135.9 |
| dense_medcpt | 18 | 0.500 [0.344, 0.674] | 0.509 [0.348, 0.670] | 0.694 [0.476, 0.903] | 0.422 [0.278, 0.558] | 0.38 | 148.3 | 184.1 |
| fts_and | 18 | 0.056 [0.000, 0.133] | 0.051 [0.000, 0.142] | 0.082 [0.000, 0.230] | 0.022 [0.000, 0.059] | 0.43 | 1.5 | 10.1 |
| fts_or | 18 | 0.506 [0.351, 0.677] | 0.481 [0.323, 0.657] | 0.682 [0.481, 0.889] | 0.344 [0.211, 0.489] | 0.42 | 28.4 | 47.7 |
| hybrid_bge | 18 | 0.735 [0.649, 0.844] | 0.776 [0.712, 0.860] | 0.972 [0.912, 1.000] | 0.611 [0.495, 0.718] | 0.48 | 125.0 | 137.5 |
| hybrid_medcpt | 18 | 0.616 [0.514, 0.746] | 0.611 [0.479, 0.756] | 0.782 [0.615, 0.947] | 0.489 [0.353, 0.625] | 0.47 | 150.1 | 186.3 |
| rerank_minilm | 18 | 0.818 [0.751, 0.891] | 0.827 [0.777, 0.881] | 0.972 [0.912, 1.000] | 0.700 [0.575, 0.812] | 0.56 | 10012.6 | 12819.1 |

## Split: test

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 42 | 0.612 [0.546, 0.680] | 0.649 [0.587, 0.711] | 0.948 [0.882, 1.000] | 0.562 [0.480, 0.636] | 0.53 | 1.8 | 2.7 |
| dense_bge | 42 | 0.679 [0.605, 0.756] | 0.743 [0.681, 0.804] | 0.963 [0.908, 1.000] | 0.652 [0.576, 0.727] | 0.49 | 123.6 | 135.9 |
| dense_medcpt | 42 | 0.604 [0.529, 0.679] | 0.624 [0.553, 0.691] | 0.897 [0.824, 0.964] | 0.557 [0.477, 0.640] | 0.47 | 148.3 | 184.1 |
| fts_and | 42 | 0.029 [0.013, 0.047] | 0.053 [0.022, 0.089] | 0.167 [0.075, 0.267] | 0.043 [0.020, 0.070] | 0.84 | 1.5 | 10.1 |
| fts_or | 42 | 0.468 [0.385, 0.562] | 0.463 [0.378, 0.553] | 0.746 [0.628, 0.854] | 0.443 [0.355, 0.532] | 0.44 | 28.4 | 47.7 |
| hybrid_bge | 42 | 0.733 [0.658, 0.810] | 0.771 [0.719, 0.822] | 0.972 [0.931, 1.000] | 0.710 [0.620, 0.795] | 0.56 | 125.0 | 137.5 |
| hybrid_medcpt | 42 | 0.692 [0.618, 0.766] | 0.706 [0.644, 0.767] | 0.923 [0.851, 0.979] | 0.629 [0.549, 0.707] | 0.55 | 150.1 | 186.3 |
| rerank_minilm | 42 | 0.743 [0.674, 0.816] | 0.782 [0.733, 0.835] | 0.976 [0.943, 1.000] | 0.643 [0.571, 0.716] | 0.57 | 10012.6 | 12819.1 |

## Paired differences (first system minus second)

- bm25 minus dense_bge, all: nDCG@10 -0.103 [-0.157, -0.050], Recall@10 -0.081 [-0.139, -0.026]
- bm25 minus dense_bge, dev: nDCG@10 -0.124 [-0.193, -0.065], Recall@10 -0.115 [-0.199, -0.025]
- bm25 minus dense_bge, test: nDCG@10 -0.094 [-0.172, -0.029], Recall@10 -0.067 [-0.145, -0.002]
- bm25 minus dense_medcpt, all: nDCG@10 0.058 [-0.004, 0.121], Recall@10 0.055 [-0.014, 0.122]
- bm25 minus dense_medcpt, dev: nDCG@10 0.134 [0.008, 0.264], Recall@10 0.164 [0.011, 0.336]
- bm25 minus dense_medcpt, test: nDCG@10 0.026 [-0.043, 0.097], Recall@10 0.008 [-0.062, 0.070]
- bm25 minus fts_and, all: nDCG@10 0.595 [0.533, 0.656], Recall@10 0.591 [0.533, 0.651]
- bm25 minus fts_and, dev: nDCG@10 0.591 [0.494, 0.681], Recall@10 0.608 [0.510, 0.724]
- bm25 minus fts_and, test: nDCG@10 0.596 [0.515, 0.677], Recall@10 0.583 [0.510, 0.657]
- bm25 minus fts_or, all: nDCG@10 0.179 [0.103, 0.251], Recall@10 0.148 [0.073, 0.220]
- bm25 minus fts_or, dev: nDCG@10 0.161 [0.012, 0.301], Recall@10 0.158 [0.038, 0.288]
- bm25 minus fts_or, test: nDCG@10 0.186 [0.098, 0.274], Recall@10 0.144 [0.047, 0.227]
- bm25 minus hybrid_bge, all: nDCG@10 -0.125 [-0.164, -0.092], Recall@10 -0.106 [-0.148, -0.064]
- bm25 minus hybrid_bge, dev: nDCG@10 -0.134 [-0.202, -0.088], Recall@10 -0.071 [-0.125, -0.012]
- bm25 minus hybrid_bge, test: nDCG@10 -0.121 [-0.172, -0.079], Recall@10 -0.121 [-0.176, -0.067]
- bm25 minus hybrid_medcpt, all: nDCG@10 -0.030 [-0.080, 0.023], Recall@10 -0.041 [-0.089, 0.007]
- bm25 minus hybrid_medcpt, dev: nDCG@10 0.031 [-0.085, 0.140], Recall@10 0.048 [-0.053, 0.160]
- bm25 minus hybrid_medcpt, test: nDCG@10 -0.056 [-0.109, -0.001], Recall@10 -0.080 [-0.130, -0.034]
- bm25 minus rerank_minilm, all: nDCG@10 -0.148 [-0.193, -0.108], Recall@10 -0.138 [-0.190, -0.087]
- bm25 minus rerank_minilm, dev: nDCG@10 -0.184 [-0.248, -0.121], Recall@10 -0.154 [-0.232, -0.073]
- bm25 minus rerank_minilm, test: nDCG@10 -0.133 [-0.194, -0.085], Recall@10 -0.131 [-0.202, -0.068]
- dense_bge minus dense_medcpt, all: nDCG@10 0.161 [0.093, 0.233], Recall@10 0.136 [0.073, 0.205]
- dense_bge minus dense_medcpt, dev: nDCG@10 0.258 [0.134, 0.395], Recall@10 0.279 [0.156, 0.410]
- dense_bge minus dense_medcpt, test: nDCG@10 0.119 [0.051, 0.200], Recall@10 0.075 [0.012, 0.144]
- dense_bge minus fts_and, all: nDCG@10 0.698 [0.629, 0.758], Recall@10 0.672 [0.608, 0.733]
- dense_bge minus fts_and, dev: nDCG@10 0.716 [0.637, 0.791], Recall@10 0.723 [0.641, 0.823]
- dense_bge minus fts_and, test: nDCG@10 0.690 [0.606, 0.771], Recall@10 0.649 [0.571, 0.733]
- dense_bge minus fts_or, all: nDCG@10 0.281 [0.207, 0.356], Recall@10 0.229 [0.150, 0.312]
- dense_bge minus fts_or, dev: nDCG@10 0.286 [0.126, 0.443], Recall@10 0.273 [0.107, 0.448]
- dense_bge minus fts_or, test: nDCG@10 0.280 [0.195, 0.372], Recall@10 0.211 [0.124, 0.301]
- dense_bge minus hybrid_bge, all: nDCG@10 -0.022 [-0.053, 0.009], Recall@10 -0.025 [-0.069, 0.026]
- dense_bge minus hybrid_bge, dev: nDCG@10 -0.009 [-0.041, 0.021], Recall@10 0.044 [-0.019, 0.102]
- dense_bge minus hybrid_bge, test: nDCG@10 -0.028 [-0.069, 0.017], Recall@10 -0.055 [-0.108, 0.013]
- dense_bge minus hybrid_medcpt, all: nDCG@10 0.073 [0.009, 0.137], Recall@10 0.040 [-0.019, 0.103]
- dense_bge minus hybrid_medcpt, dev: nDCG@10 0.155 [0.045, 0.275], Recall@10 0.163 [0.083, 0.244]
- dense_bge minus hybrid_medcpt, test: nDCG@10 0.037 [-0.033, 0.112], Recall@10 -0.013 [-0.077, 0.063]
- dense_bge minus rerank_minilm, all: nDCG@10 -0.046 [-0.073, -0.015], Recall@10 -0.057 [-0.091, -0.023]
- dense_bge minus rerank_minilm, dev: nDCG@10 -0.060 [-0.096, -0.020], Recall@10 -0.039 [-0.092, 0.010]
- dense_bge minus rerank_minilm, test: nDCG@10 -0.039 [-0.076, 0.000], Recall@10 -0.065 [-0.107, -0.019]
- dense_medcpt minus fts_and, all: nDCG@10 0.537 [0.458, 0.616], Recall@10 0.536 [0.456, 0.613]
- dense_medcpt minus fts_and, dev: nDCG@10 0.458 [0.296, 0.616], Recall@10 0.444 [0.291, 0.608]
- dense_medcpt minus fts_and, test: nDCG@10 0.571 [0.485, 0.652], Recall@10 0.575 [0.494, 0.655]
- dense_medcpt minus fts_or, all: nDCG@10 0.120 [0.023, 0.213], Recall@10 0.093 [0.004, 0.183]
- dense_medcpt minus fts_or, dev: nDCG@10 0.028 [-0.209, 0.236], Recall@10 -0.006 [-0.218, 0.192]
- dense_medcpt minus fts_or, test: nDCG@10 0.160 [0.061, 0.250], Recall@10 0.136 [0.046, 0.224]
- dense_medcpt minus hybrid_bge, all: nDCG@10 -0.183 [-0.247, -0.119], Recall@10 -0.161 [-0.230, -0.096]
- dense_medcpt minus hybrid_bge, dev: nDCG@10 -0.268 [-0.419, -0.129], Recall@10 -0.235 [-0.405, -0.094]
- dense_medcpt minus hybrid_bge, test: nDCG@10 -0.147 [-0.213, -0.084], Recall@10 -0.129 [-0.199, -0.061]
- dense_medcpt minus hybrid_medcpt, all: nDCG@10 -0.088 [-0.116, -0.060], Recall@10 -0.096 [-0.140, -0.054]
- dense_medcpt minus hybrid_medcpt, dev: nDCG@10 -0.103 [-0.157, -0.054], Recall@10 -0.116 [-0.191, -0.048]
- dense_medcpt minus hybrid_medcpt, test: nDCG@10 -0.082 [-0.115, -0.048], Recall@10 -0.088 [-0.141, -0.034]
- dense_medcpt minus rerank_minilm, all: nDCG@10 -0.206 [-0.275, -0.140], Recall@10 -0.193 [-0.266, -0.123]
- dense_medcpt minus rerank_minilm, dev: nDCG@10 -0.318 [-0.459, -0.179], Recall@10 -0.318 [-0.482, -0.161]
- dense_medcpt minus rerank_minilm, test: nDCG@10 -0.159 [-0.226, -0.097], Recall@10 -0.139 [-0.202, -0.074]
- fts_and minus fts_or, all: nDCG@10 -0.416 [-0.502, -0.329], Recall@10 -0.442 [-0.524, -0.363]
- fts_and minus fts_or, dev: nDCG@10 -0.430 [-0.602, -0.264], Recall@10 -0.450 [-0.619, -0.292]
- fts_and minus fts_or, test: nDCG@10 -0.410 [-0.510, -0.310], Recall@10 -0.439 [-0.535, -0.349]
- fts_and minus hybrid_bge, all: nDCG@10 -0.720 [-0.776, -0.662], Recall@10 -0.697 [-0.762, -0.633]
- fts_and minus hybrid_bge, dev: nDCG@10 -0.725 [-0.810, -0.639], Recall@10 -0.679 [-0.789, -0.589]
- fts_and minus hybrid_bge, test: nDCG@10 -0.718 [-0.789, -0.643], Recall@10 -0.704 [-0.787, -0.623]
- fts_and minus hybrid_medcpt, all: nDCG@10 -0.625 [-0.695, -0.555], Recall@10 -0.632 [-0.703, -0.562]
- fts_and minus hybrid_medcpt, dev: nDCG@10 -0.560 [-0.693, -0.430], Recall@10 -0.560 [-0.681, -0.456]
- fts_and minus hybrid_medcpt, test: nDCG@10 -0.653 [-0.729, -0.572], Recall@10 -0.663 [-0.744, -0.579]
- fts_and minus rerank_minilm, all: nDCG@10 -0.743 [-0.796, -0.685], Recall@10 -0.728 [-0.787, -0.665]
- fts_and minus rerank_minilm, dev: nDCG@10 -0.776 [-0.843, -0.701], Recall@10 -0.762 [-0.843, -0.689]
- fts_and minus rerank_minilm, test: nDCG@10 -0.729 [-0.797, -0.654], Recall@10 -0.714 [-0.790, -0.637]
- fts_or minus hybrid_bge, all: nDCG@10 -0.304 [-0.375, -0.233], Recall@10 -0.254 [-0.329, -0.178]
- fts_or minus hybrid_bge, dev: nDCG@10 -0.295 [-0.445, -0.142], Recall@10 -0.229 [-0.377, -0.104]
- fts_or minus hybrid_bge, test: nDCG@10 -0.307 [-0.391, -0.229], Recall@10 -0.265 [-0.352, -0.172]
- fts_or minus hybrid_medcpt, all: nDCG@10 -0.209 [-0.301, -0.115], Recall@10 -0.190 [-0.274, -0.100]
- fts_or minus hybrid_medcpt, dev: nDCG@10 -0.130 [-0.325, 0.082], Recall@10 -0.110 [-0.269, 0.050]
- fts_or minus hybrid_medcpt, test: nDCG@10 -0.242 [-0.335, -0.141], Recall@10 -0.224 [-0.316, -0.120]
- fts_or minus rerank_minilm, all: nDCG@10 -0.327 [-0.397, -0.260], Recall@10 -0.286 [-0.356, -0.218]
- fts_or minus rerank_minilm, dev: nDCG@10 -0.346 [-0.495, -0.178], Recall@10 -0.312 [-0.470, -0.160]
- fts_or minus rerank_minilm, test: nDCG@10 -0.319 [-0.398, -0.247], Recall@10 -0.275 [-0.350, -0.200]
- hybrid_bge minus hybrid_medcpt, all: nDCG@10 0.095 [0.043, 0.148], Recall@10 0.065 [0.024, 0.107]
- hybrid_bge minus hybrid_medcpt, dev: nDCG@10 0.165 [0.044, 0.296], Recall@10 0.119 [0.031, 0.223]
- hybrid_bge minus hybrid_medcpt, test: nDCG@10 0.065 [0.020, 0.116], Recall@10 0.041 [0.001, 0.085]
- hybrid_bge minus rerank_minilm, all: nDCG@10 -0.023 [-0.047, 0.001], Recall@10 -0.032 [-0.072, 0.005]
- hybrid_bge minus rerank_minilm, dev: nDCG@10 -0.051 [-0.086, -0.004], Recall@10 -0.083 [-0.136, -0.023]
- hybrid_bge minus rerank_minilm, test: nDCG@10 -0.012 [-0.041, 0.016], Recall@10 -0.010 [-0.063, 0.034]
- hybrid_medcpt minus rerank_minilm, all: nDCG@10 -0.118 [-0.177, -0.061], Recall@10 -0.097 [-0.156, -0.038]
- hybrid_medcpt minus rerank_minilm, dev: nDCG@10 -0.215 [-0.333, -0.093], Recall@10 -0.202 [-0.306, -0.092]
- hybrid_medcpt minus rerank_minilm, test: nDCG@10 -0.077 [-0.139, -0.025], Recall@10 -0.051 [-0.119, 0.008]
