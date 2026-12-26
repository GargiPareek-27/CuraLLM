# Retrieval lab (research only)

Embedding experiments for the retrieval study (`docs/RETRIEVAL_STUDY.md`). It runs in its own Docker image
(compose profile `lab`), so the API image and CI never install PyTorch. Nothing here is used by the running app.

From the repository root, with the stack running and the corpus ingested:

```
docker compose exec api python -m app.cli export-chunks --out work/chunks.jsonl
docker compose --profile lab build lab
docker compose --profile lab run --rm lab python -m ml.retrieval_lab.dense_run --system dense_bge --chunks ml/evaluation/data/work/chunks.jsonl --queries ml/evaluation/data/queries.jsonl --k 10 --out ml/evaluation/data/runs/dense_bge.json
docker compose --profile lab run --rm lab python -m ml.retrieval_lab.dense_run --system dense_medcpt --chunks ml/evaluation/data/work/chunks.jsonl --queries ml/evaluation/data/queries.jsonl --k 10 --out ml/evaluation/data/runs/dense_medcpt.json
```

- The first run of each model downloads it into a Docker volume (`hf_cache`) and embeds the chunks on the CPU.
- Vectors are cached in `ml/retrieval_lab/cache/` (not committed), named after the model and its revision, and recomputed only for chunks whose text changed.
- Each run file records the model revision, package versions and embedding time.
- The run files have the same format as the other systems, so `make_pool` and `evaluate` take them unchanged.

## Reranking

`rerank_run` reorders the top 50 documents of a first-stage run with a cross-encoder
(`cross-encoder/ms-marco-MiniLM-L-6-v2`). Every chunk of each candidate document is scored as a (question, heading
plus chunk text) pair, and a document takes the highest score among its chunks. The first-stage run must hold 50
documents per question, so fuse with `--top 50`:

```
python -m ml.evaluation.retrieval.fuse --runs ml/evaluation/data/runs/bm25_k50.json ml/evaluation/data/runs/dense_bge_k50.json --system hybrid_bge_top50 --top 50 --out ml/evaluation/data/runs/hybrid_bge_top50.json
docker compose --profile lab run --rm lab python -m ml.retrieval_lab.rerank_run --system rerank_minilm --first-stage ml/evaluation/data/runs/hybrid_bge_top50.json --chunks ml/evaluation/data/work/chunks.jsonl --queries ml/evaluation/data/queries.jsonl --depth 50 --top 10 --out ml/evaluation/data/runs/rerank_minilm.json
```

The run file records the model revision, the number of pairs scored and the rerank time per question. The recorded
latency is the first-stage latency plus the cross-encoder time.
