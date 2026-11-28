"""Build the list of (query, document) pairs to judge, without showing which system found them.

  python -m ml.evaluation.retrieval.make_pool --queries Q --qrels R --runs run1.json run2.json --out pool.json
  python -m ml.evaluation.retrieval.make_pool ... --retest-fraction 0.2 --out pool_retest.json
Pairs already in qrels are skipped, so adding a new system later only asks for its new documents.
"""
import argparse
import json
import random
import sys
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm


def _doc_lookup(runs):
    lookup = {}
    for run in runs:
        for query_id, entries in run["queries"].items():
            for entry in entries:
                lookup.setdefault((query_id, entry["doc_id"]), entry)
    return lookup


def _item(query, entry, doc_id, pass_number):
    return {
        "query_id": query["id"],
        "query_text": query["text"],
        "doc_id": doc_id,
        "title": entry.get("title", ""),
        "url": entry.get("url", ""),
        "meta_desc": entry.get("meta_desc") or "",
        "snippet": entry.get("snippet") or "",
        "pass": pass_number,
    }


def _order(items, seed):
    """Keep each query's pairs together; shuffle the query order and the pairs within each query."""
    rng = random.Random(seed)
    by_query = {}
    for item in items:
        by_query.setdefault(item["query_id"], []).append(item)
    query_ids = sorted(by_query)
    rng.shuffle(query_ids)
    ordered = []
    for query_id in query_ids:
        group = by_query[query_id]
        rng.shuffle(group)
        ordered.extend(group)
    return ordered


def build_pool(queries, qrels, runs, per_system=4, seed=0):
    queries_by_id = {q["id"]: q for q in queries}
    judged = {(row["query_id"], row["doc_id"]) for row in qrels}
    candidates = {}
    for run in runs:
        for query_id, entries in run["queries"].items():
            if query_id not in queries_by_id:
                continue
            for entry in entries[:per_system]:
                key = (query_id, entry["doc_id"])
                if key not in judged and key not in candidates:
                    candidates[key] = _item(queries_by_id[query_id], entry, entry["doc_id"], 1)
    return _order(list(candidates.values()), seed)


def build_retest(queries, qrels, runs, fraction, seed=0, annotator="gargi"):
    """A random share of the pairs the annotator judged from a pool, to be judged again blind."""
    queries_by_id = {q["id"]: q for q in queries}
    lookup = _doc_lookup(runs)
    eligible = sorted(
        (row["query_id"], row["doc_id"])
        for row in qrels
        if row["judged_by"] == annotator and (row["query_id"], row["doc_id"]) in lookup
    )
    count = max(1, round(fraction * len(eligible))) if eligible else 0
    chosen = random.Random(seed).sample(eligible, count) if count else []
    items = [
        _item(queries_by_id[q], lookup[(q, d)], d, 2) for q, d in chosen if q in queries_by_id
    ]
    return _order(items, seed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--qrels", required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--per-system", type=int, default=4)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--retest-fraction", type=float, default=0.0)
    parser.add_argument("--annotator", default="gargi")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    queries = bm.read_jsonl(args.queries)
    qrels = bm.read_jsonl(args.qrels)
    runs = [json.loads(Path(p).read_text(encoding="utf-8-sig")) for p in args.runs]
    if args.retest_fraction > 0:
        items = build_retest(queries, qrels, runs, args.retest_fraction, args.seed, args.annotator)
    else:
        items = build_pool(queries, qrels, runs, args.per_system, args.seed)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(items)} pairs to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
