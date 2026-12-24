# Retrieval evaluation

Values are means with 95% cluster-bootstrap intervals (resampling base questions).
Unjudged documents count as not relevant.

## Split: all

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 60 | 0.647 [0.594, 0.703] | 0.659 [0.611, 0.709] | 0.915 [0.852, 0.966] | 0.540 [0.478, 0.603] | 0.50 | 1.8 | 2.7 |
| dense_bge | 60 | 0.710 [0.646, 0.773] | 0.749 [0.695, 0.799] | 0.961 [0.913, 1.000] | 0.617 [0.545, 0.688] | 0.46 | 123.6 | 135.9 |
| dense_medcpt | 60 | 0.587 [0.513, 0.662] | 0.598 [0.524, 0.670] | 0.836 [0.741, 0.920] | 0.513 [0.440, 0.587] | 0.43 | 148.3 | 184.1 |
| fts_and | 60 | 0.040 [0.019, 0.064] | 0.055 [0.025, 0.089] | 0.141 [0.066, 0.222] | 0.037 [0.017, 0.059] | 0.69 | 1.5 | 10.1 |
| fts_or | 60 | 0.499 [0.425, 0.575] | 0.480 [0.402, 0.559] | 0.727 [0.627, 0.824] | 0.413 [0.342, 0.490] | 0.43 | 28.4 | 47.7 |
| hybrid_bge | 60 | 0.747 [0.687, 0.807] | 0.781 [0.741, 0.822] | 0.972 [0.940, 1.000] | 0.667 [0.597, 0.736] | 0.50 | 125.0 | 137.5 |
| hybrid_medcpt | 60 | 0.695 [0.627, 0.761] | 0.690 [0.628, 0.753] | 0.881 [0.802, 0.950] | 0.577 [0.507, 0.649] | 0.51 | 150.1 | 186.3 |

## Split: dev

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 18 | 0.700 [0.610, 0.805] | 0.662 [0.581, 0.749] | 0.838 [0.708, 0.947] | 0.511 [0.411, 0.622] | 0.51 | 1.8 | 2.7 |
| dense_bge | 18 | 0.773 [0.677, 0.876] | 0.755 [0.678, 0.841] | 0.956 [0.850, 1.000] | 0.578 [0.450, 0.713] | 0.44 | 123.6 | 135.9 |
| dense_medcpt | 18 | 0.508 [0.346, 0.683] | 0.511 [0.348, 0.677] | 0.694 [0.476, 0.903] | 0.411 [0.267, 0.556] | 0.36 | 148.3 | 184.1 |
| fts_and | 18 | 0.060 [0.000, 0.140] | 0.054 [0.000, 0.147] | 0.082 [0.000, 0.230] | 0.022 [0.000, 0.059] | 0.43 | 1.5 | 10.1 |
| fts_or | 18 | 0.520 [0.369, 0.687] | 0.488 [0.328, 0.665] | 0.682 [0.481, 0.889] | 0.344 [0.211, 0.489] | 0.42 | 28.4 | 47.7 |
| hybrid_bge | 18 | 0.766 [0.687, 0.860] | 0.797 [0.741, 0.871] | 0.972 [0.912, 1.000] | 0.611 [0.495, 0.718] | 0.46 | 125.0 | 137.5 |
| hybrid_medcpt | 18 | 0.660 [0.555, 0.782] | 0.634 [0.497, 0.779] | 0.782 [0.615, 0.947] | 0.478 [0.350, 0.610] | 0.46 | 150.1 | 186.3 |

## Split: test

| System | Queries | recall@10 | ndcg@10 | mrr@10 | precision@5 | judged@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| bm25 | 42 | 0.625 [0.562, 0.689] | 0.658 [0.596, 0.720] | 0.948 [0.882, 1.000] | 0.552 [0.472, 0.624] | 0.50 | 1.8 | 2.7 |
| dense_bge | 42 | 0.683 [0.611, 0.761] | 0.746 [0.681, 0.808] | 0.963 [0.908, 1.000] | 0.633 [0.556, 0.714] | 0.46 | 123.6 | 135.9 |
| dense_medcpt | 42 | 0.622 [0.547, 0.698] | 0.635 [0.568, 0.701] | 0.897 [0.824, 0.964] | 0.557 [0.477, 0.640] | 0.46 | 148.3 | 184.1 |
| fts_and | 42 | 0.031 [0.014, 0.049] | 0.055 [0.022, 0.091] | 0.167 [0.075, 0.267] | 0.043 [0.020, 0.070] | 0.84 | 1.5 | 10.1 |
| fts_or | 42 | 0.490 [0.409, 0.581] | 0.476 [0.391, 0.562] | 0.746 [0.628, 0.854] | 0.443 [0.355, 0.532] | 0.44 | 28.4 | 47.7 |
| hybrid_bge | 42 | 0.739 [0.663, 0.819] | 0.774 [0.722, 0.826] | 0.972 [0.931, 1.000] | 0.690 [0.605, 0.773] | 0.52 | 125.0 | 137.5 |
| hybrid_medcpt | 42 | 0.710 [0.633, 0.786] | 0.713 [0.650, 0.774] | 0.923 [0.851, 0.979] | 0.619 [0.538, 0.700] | 0.53 | 150.1 | 186.3 |

## Paired differences (first system minus second)

- bm25 minus dense_bge, all: nDCG@10 -0.090 [-0.148, -0.036], Recall@10 -0.063 [-0.124, -0.006]
- bm25 minus dense_bge, dev: nDCG@10 -0.093 [-0.169, -0.030], Recall@10 -0.073 [-0.160, 0.009]
- bm25 minus dense_bge, test: nDCG@10 -0.088 [-0.171, -0.019], Recall@10 -0.058 [-0.140, 0.013]
- bm25 minus dense_medcpt, all: nDCG@10 0.061 [-0.001, 0.124], Recall@10 0.060 [-0.009, 0.126]
- bm25 minus dense_medcpt, dev: nDCG@10 0.151 [0.029, 0.275], Recall@10 0.192 [0.048, 0.352]
- bm25 minus dense_medcpt, test: nDCG@10 0.023 [-0.046, 0.094], Recall@10 0.003 [-0.070, 0.064]
- bm25 minus fts_and, all: nDCG@10 0.604 [0.542, 0.665], Recall@10 0.607 [0.552, 0.664]
- bm25 minus fts_and, dev: nDCG@10 0.608 [0.516, 0.691], Recall@10 0.639 [0.558, 0.736]
- bm25 minus fts_and, test: nDCG@10 0.603 [0.524, 0.683], Recall@10 0.594 [0.522, 0.668]
- bm25 minus fts_or, all: nDCG@10 0.179 [0.101, 0.254], Recall@10 0.148 [0.070, 0.221]
- bm25 minus fts_or, dev: nDCG@10 0.174 [0.016, 0.321], Recall@10 0.179 [0.047, 0.319]
- bm25 minus fts_or, test: nDCG@10 0.182 [0.095, 0.270], Recall@10 0.134 [0.035, 0.219]
- bm25 minus hybrid_bge, all: nDCG@10 -0.122 [-0.162, -0.086], Recall@10 -0.100 [-0.145, -0.054]
- bm25 minus hybrid_bge, dev: nDCG@10 -0.135 [-0.205, -0.087], Recall@10 -0.066 [-0.127, -0.002]
- bm25 minus hybrid_bge, test: nDCG@10 -0.116 [-0.169, -0.073], Recall@10 -0.115 [-0.175, -0.057]
- bm25 minus hybrid_medcpt, all: nDCG@10 -0.031 [-0.082, 0.023], Recall@10 -0.048 [-0.100, 0.004]
- bm25 minus hybrid_medcpt, dev: nDCG@10 0.027 [-0.091, 0.138], Recall@10 0.040 [-0.068, 0.157]
- bm25 minus hybrid_medcpt, test: nDCG@10 -0.056 [-0.109, 0.001], Recall@10 -0.085 [-0.142, -0.033]
- dense_bge minus dense_medcpt, all: nDCG@10 0.151 [0.081, 0.224], Recall@10 0.123 [0.055, 0.196]
- dense_bge minus dense_medcpt, dev: nDCG@10 0.244 [0.118, 0.386], Recall@10 0.265 [0.137, 0.401]
- dense_bge minus dense_medcpt, test: nDCG@10 0.111 [0.038, 0.192], Recall@10 0.061 [-0.010, 0.134]
- dense_bge minus fts_and, all: nDCG@10 0.694 [0.620, 0.757], Recall@10 0.670 [0.603, 0.737]
- dense_bge minus fts_and, dev: nDCG@10 0.701 [0.598, 0.792], Recall@10 0.713 [0.611, 0.828]
- dense_bge minus fts_and, test: nDCG@10 0.691 [0.605, 0.775], Recall@10 0.652 [0.573, 0.737]
- dense_bge minus fts_or, all: nDCG@10 0.269 [0.190, 0.349], Recall@10 0.211 [0.127, 0.298]
- dense_bge minus fts_or, dev: nDCG@10 0.268 [0.100, 0.431], Recall@10 0.253 [0.082, 0.434]
- dense_bge minus fts_or, test: nDCG@10 0.270 [0.181, 0.367], Recall@10 0.193 [0.103, 0.288]
- dense_bge minus hybrid_bge, all: nDCG@10 -0.033 [-0.068, 0.002], Recall@10 -0.037 [-0.082, 0.012]
- dense_bge minus hybrid_bge, dev: nDCG@10 -0.042 [-0.089, -0.003], Recall@10 0.007 [-0.041, 0.053]
- dense_bge minus hybrid_bge, test: nDCG@10 -0.029 [-0.073, 0.018], Recall@10 -0.056 [-0.115, 0.015]
- dense_bge minus hybrid_medcpt, all: nDCG@10 0.059 [-0.008, 0.126], Recall@10 0.015 [-0.043, 0.075]
- dense_bge minus hybrid_medcpt, dev: nDCG@10 0.121 [-0.003, 0.256], Recall@10 0.113 [0.030, 0.213]
- dense_bge minus hybrid_medcpt, test: nDCG@10 0.032 [-0.040, 0.110], Recall@10 -0.027 [-0.095, 0.051]
- dense_medcpt minus fts_and, all: nDCG@10 0.543 [0.464, 0.623], Recall@10 0.548 [0.470, 0.626]
- dense_medcpt minus fts_and, dev: nDCG@10 0.457 [0.294, 0.619], Recall@10 0.448 [0.292, 0.611]
- dense_medcpt minus fts_and, test: nDCG@10 0.580 [0.496, 0.661], Recall@10 0.591 [0.510, 0.672]
- dense_medcpt minus fts_or, all: nDCG@10 0.118 [0.020, 0.214], Recall@10 0.088 [-0.007, 0.183]
- dense_medcpt minus fts_or, dev: nDCG@10 0.024 [-0.215, 0.245], Recall@10 -0.012 [-0.225, 0.193]
- dense_medcpt minus fts_or, test: nDCG@10 0.159 [0.058, 0.250], Recall@10 0.132 [0.035, 0.225]
- dense_medcpt minus hybrid_bge, all: nDCG@10 -0.183 [-0.248, -0.120], Recall@10 -0.160 [-0.231, -0.091]
- dense_medcpt minus hybrid_bge, dev: nDCG@10 -0.286 [-0.429, -0.151], Recall@10 -0.258 [-0.413, -0.124]
- dense_medcpt minus hybrid_bge, test: nDCG@10 -0.139 [-0.203, -0.074], Recall@10 -0.118 [-0.197, -0.041]
- dense_medcpt minus hybrid_medcpt, all: nDCG@10 -0.092 [-0.120, -0.063], Recall@10 -0.107 [-0.150, -0.062]
- dense_medcpt minus hybrid_medcpt, dev: nDCG@10 -0.123 [-0.174, -0.078], Recall@10 -0.152 [-0.214, -0.084]
- dense_medcpt minus hybrid_medcpt, test: nDCG@10 -0.078 [-0.111, -0.046], Recall@10 -0.088 [-0.142, -0.033]
- fts_and minus fts_or, all: nDCG@10 -0.425 [-0.511, -0.338], Recall@10 -0.459 [-0.541, -0.379]
- fts_and minus fts_or, dev: nDCG@10 -0.434 [-0.610, -0.262], Recall@10 -0.460 [-0.626, -0.297]
- fts_and minus fts_or, test: nDCG@10 -0.421 [-0.520, -0.321], Recall@10 -0.459 [-0.554, -0.369]
- fts_and minus hybrid_bge, all: nDCG@10 -0.726 [-0.782, -0.668], Recall@10 -0.708 [-0.773, -0.644]
- fts_and minus hybrid_bge, dev: nDCG@10 -0.743 [-0.822, -0.662], Recall@10 -0.705 [-0.804, -0.618]
- fts_and minus hybrid_bge, test: nDCG@10 -0.719 [-0.792, -0.644], Recall@10 -0.708 [-0.795, -0.626]
- fts_and minus hybrid_medcpt, all: nDCG@10 -0.635 [-0.706, -0.565], Recall@10 -0.655 [-0.727, -0.583]
- fts_and minus hybrid_medcpt, dev: nDCG@10 -0.580 [-0.718, -0.440], Recall@10 -0.599 [-0.717, -0.488]
- fts_and minus hybrid_medcpt, test: nDCG@10 -0.659 [-0.736, -0.575], Recall@10 -0.679 [-0.762, -0.595]
- fts_or minus hybrid_bge, all: nDCG@10 -0.302 [-0.377, -0.228], Recall@10 -0.248 [-0.328, -0.166]
- fts_or minus hybrid_bge, dev: nDCG@10 -0.310 [-0.471, -0.144], Recall@10 -0.245 [-0.413, -0.100]
- fts_or minus hybrid_bge, test: nDCG@10 -0.298 [-0.385, -0.220], Recall@10 -0.249 [-0.339, -0.155]
- fts_or minus hybrid_medcpt, all: nDCG@10 -0.210 [-0.304, -0.113], Recall@10 -0.195 [-0.286, -0.102]
- fts_or minus hybrid_medcpt, dev: nDCG@10 -0.147 [-0.358, 0.077], Recall@10 -0.139 [-0.321, 0.046]
- fts_or minus hybrid_medcpt, test: nDCG@10 -0.237 [-0.332, -0.135], Recall@10 -0.220 [-0.317, -0.111]
- hybrid_bge minus hybrid_medcpt, all: nDCG@10 0.091 [0.037, 0.146], Recall@10 0.053 [0.008, 0.100]
- hybrid_bge minus hybrid_medcpt, dev: nDCG@10 0.163 [0.043, 0.295], Recall@10 0.106 [0.016, 0.213]
- hybrid_bge minus hybrid_medcpt, test: nDCG@10 0.061 [0.012, 0.114], Recall@10 0.030 [-0.017, 0.080]
