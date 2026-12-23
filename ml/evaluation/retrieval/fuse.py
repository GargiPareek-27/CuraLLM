"""Reciprocal rank fusion of run files into a new run file. Standard library only.

  python -m ml.evaluation.retrieval.fuse --runs runs/bm25_k50.json runs/dense_bge_k50.json \
      --system hybrid_bm25_bge --out runs/hybrid_bm25_bge.json

For every query each input ranking is cut to its first `depth` documents. A document scores the sum of
1 / (rrf_k + rank) over the rankings that contain it (rank starts at 1). Ties are broken by document id, so
the output is reproducible. The latency recorded for a fused query is the sum of the component latencies:
an upper bound that ignores running the components in parallel (the fusion itself costs almost nothing).
The input runs must have been made with at least `depth` results per query (run them with --k 50).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def rrf_scores(rankings, rrf_k=60):
    """{doc_id: fused score} for a list of rankings (each a list of doc ids, best first)."""
    scores = {}
    for ranking in rankings:
        seen = set()
        for rank, doc in enumerate(ranking, start=1):
            if doc in seen:
                continue
            seen.add(doc)
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (rrf_k + rank)
    return scores


def order(scores):
    """Best score first; scores equal to 12 decimals are ordered by document id."""
    return sorted(scores, key=lambda doc: (-round(scores[doc], 12), doc))


def _check(runs, depth, top):
    if len(runs) < 2:
        raise ValueError("fusion needs at least two runs")
    if top > depth:
        raise ValueError("--top cannot be larger than --depth")
    names = [run["system"] for run in runs]
    if len(set(names)) != len(names):
        raise ValueError(f"input runs must have different system names, got {names}")
    versions = {run.get("corpus_version") for run in runs}
    if len(versions) > 1:
        raise ValueError(f"runs were made on different corpus versions: {sorted(map(str, versions))}")
    query_sets = [set(run["queries"]) for run in runs]
    if any(ids != query_sets[0] for ids in query_sets[1:]):
        raise ValueError("runs cover different sets of queries")
    for run in runs:
        if (run.get("k") or 0) < depth:
            raise ValueError(f"run {run['system']} has k={run.get('k')} but depth is {depth}; rerun it with --k {depth}")


def fuse_runs(runs, system, rrf_k=60, depth=50, top=10):
    _check(runs, depth, top)
    queries, latency = {}, {}
    for query_id in runs[0]["queries"]:
        rankings, info = [], {}
        rank_of = {run["system"]: {} for run in runs}
        for run in runs:
            entries = run["queries"][query_id][:depth]
            rankings.append([entry["doc_id"] for entry in entries])
            for rank, entry in enumerate(entries, start=1):
                info.setdefault(entry["doc_id"], entry)
                rank_of[run["system"]].setdefault(entry["doc_id"], rank)
        scores = rrf_scores(rankings, rrf_k)
        fused = []
        for doc in order(scores)[:top]:
            entry = info[doc]
            fused.append({
                "doc_id": doc,
                "title": entry.get("title", ""),
                "url": entry.get("url", ""),
                "meta_desc": entry.get("meta_desc") or "",
                "snippet": entry.get("snippet") or "",
                "score": scores[doc],
                "ranks": {name: ranks[doc] for name, ranks in rank_of.items() if doc in ranks},
            })
        queries[query_id] = fused
        parts = [(run.get("latency_ms") or {}).get(query_id) for run in runs]
        if all(part is not None for part in parts):
            latency[query_id] = round(sum(parts), 2)
    return {
        "system": system,
        "k": top,
        "corpus_version": runs[0].get("corpus_version"),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fusion": {
            "method": "reciprocal rank fusion",
            "rrf_k": rrf_k,
            "depth": depth,
            "inputs": [
                {"system": run["system"], "k": run.get("k"), "model": run.get("model"),
                 "model_revision": run.get("model_revision")}
                for run in runs
            ],
        },
        "queries": queries,
        "latency_ms": latency,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--system", required=True, help="name for the fused system")
    parser.add_argument("--out", required=True)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--depth", type=int, default=50)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)

    runs = [json.loads(Path(path).read_text(encoding="utf-8-sig")) for path in args.runs]
    try:
        fused = fuse_runs(runs, args.system, args.rrf_k, args.depth, args.top)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fused, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.system} ({len(fused['queries'])} queries, RRF k={args.rrf_k}, depth {args.depth}) to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
