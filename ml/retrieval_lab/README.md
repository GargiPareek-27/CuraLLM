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
