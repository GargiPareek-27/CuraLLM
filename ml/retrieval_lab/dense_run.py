"""Run one dense system over the benchmark queries and write a run file in the usual format.

  python -m ml.retrieval_lab.dense_run --system dense_bge \
      --chunks ml/evaluation/data/work/chunks.jsonl --queries ml/evaluation/data/queries.jsonl \
      --k 10 --out ml/evaluation/data/runs/dense_bge.json
Chunks come from `python -m app.cli export-chunks`. Vectors are cached under ml/retrieval_lab/cache.
"""
import argparse
import json
import sys
from pathlib import Path

from ml.retrieval_lab import dense


def main(argv=None):
    from ml.retrieval_lab import encoders

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system", required=True, choices=sorted(encoders.ENCODERS))
    parser.add_argument("--chunks", required=True)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--out", required=True)
    parser.add_argument("--cache", default="ml/retrieval_lab/cache")
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args(argv)

    chunks = dense.read_jsonl(args.chunks)
    queries = dense.read_jsonl(args.queries)
    if not chunks:
        print("ERROR: no chunks; run export-chunks first", file=sys.stderr)
        return 1
    encoder = encoders.ENCODERS[args.system]()
    print(f"Model {encoder.name}, revision {encoder.revision}", file=sys.stderr)
    matrix, seconds = dense.embed_chunks(encoder, chunks, args.cache, args.batch_size)
    print(f"Embedded {len(chunks)} chunks in {seconds:.1f} s (cached vectors are reused)", file=sys.stderr)
    run = dense.build_run(
        args.system, encoder, chunks, matrix, queries, args.k, seconds, encoders.package_versions()
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.system} run for {len(queries)} queries to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
