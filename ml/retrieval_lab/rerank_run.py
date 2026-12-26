"""Rerank the top of a first-stage run with a cross-encoder and write a run file in the usual format.

  python -m ml.retrieval_lab.rerank_run --system rerank_minilm \
      --first-stage ml/evaluation/data/runs/hybrid_bge_top50.json \
      --chunks ml/evaluation/data/work/chunks.jsonl --queries ml/evaluation/data/queries.jsonl \
      --depth 50 --top 10 --out ml/evaluation/data/runs/rerank_minilm.json
The first-stage run must hold at least `depth` documents per question. One untimed warm-up call runs before timing.
"""
import argparse
import json
import sys
from pathlib import Path

from ml.retrieval_lab import dense, rerank


def main(argv=None):
    from ml.retrieval_lab import encoders

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system", required=True, choices=sorted(encoders.SCORERS))
    parser.add_argument("--first-stage", required=True)
    parser.add_argument("--chunks", required=True)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--depth", type=int, default=50)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    first_stage = json.loads(Path(args.first_stage).read_text(encoding="utf-8-sig"))
    chunks = dense.read_jsonl(args.chunks)
    queries = dense.read_jsonl(args.queries)
    if not chunks:
        print("ERROR: no chunks; run export-chunks first", file=sys.stderr)
        return 1
    scorer = encoders.SCORERS[args.system]()
    print(f"Model {scorer.name}, revision {scorer.revision}", file=sys.stderr)
    scorer.score([("warm up", "warm up")], 1)
    try:
        run = rerank.rerank_run(
            args.system, first_stage, chunks, queries, scorer, args.depth, args.top, args.batch_size,
            encoders.package_versions(),
        )
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.system} run for {len(queries)} queries ({run['rerank']['pairs_scored']} pairs scored) to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
