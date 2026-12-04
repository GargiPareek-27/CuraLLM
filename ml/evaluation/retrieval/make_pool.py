"""Build the list of (information need, document) pairs to judge, without showing which system found them.

  python -m ml.evaluation.retrieval.make_pool --queries Q --qrels R --runs run1.json run2.json --out pool.json
  python -m ml.evaluation.retrieval.make_pool ... --retest-fraction 0.2 --out pool_retest.json

Each group (a base question and its paraphrases) is ONE information need and is judged once, against the
base question; merge_judgments copies the label to the paraphrases. A group's candidates are the top documents
of every system for every query in the group, kept in order of their best rank, at most --max-per-group.
Pairs already in qrels are skipped, so adding a new system later only asks for its new documents.
"""
import argparse
import json
import random
import sys
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm


def _groups(queries):
    base_of, members = {}, {}
    for query in queries:
        members.setdefault(query["group_id"], []).append(query)
        if query["kind"] == "base":
            base_of[query["group_id"]] = query
    return base_of, members


def _item(base, entry, doc_id, pass_number, also_phrased):
    return {
        "query_id": base["id"],
        "query_text": base["text"],
        "also_phrased": also_phrased,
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


def build_pool(queries, qrels, runs, per_system=3, max_per_group=6, seed=0):
    base_of, members = _groups(queries)
    group_of = {q["id"]: q["group_id"] for q in queries}
    judged = {(row["query_id"], row["doc_id"]) for row in qrels}
    candidates = {}
    for run in runs:
        for query_id, entries in run["queries"].items():
            group = group_of.get(query_id)
            if group is None or group not in base_of:
                continue
            base = base_of[group]
            also = [q["text"] for q in members[group] if q["id"] != base["id"]]
            for rank, entry in enumerate(entries[:per_system], start=1):
                key = (base["id"], entry["doc_id"])
                if key in judged:
                    continue
                if key not in candidates:
                    candidates[key] = [rank, _item(base, entry, entry["doc_id"], 1, also)]
                else:
                    candidates[key][0] = min(candidates[key][0], rank)
    by_base = {}
    for (base_id, doc_id), (rank, item) in candidates.items():
        by_base.setdefault(base_id, []).append((rank, doc_id, item))
    items = []
    for base_id, entries in by_base.items():
        entries.sort(key=lambda t: (t[0], t[1]))
        items.extend(item for _, _, item in entries[:max_per_group])
    return _order(items, seed)


def build_retest(queries, qrels, runs, fraction, seed=0, annotator="gargi"):
    """A random share of the pairs the annotator judged from a pool, to be judged again blind."""
    base_of, members = _groups(queries)
    group_of = {q["id"]: q["group_id"] for q in queries}
    lookup = {}
    for run in runs:
        for query_id, entries in run["queries"].items():
            group = group_of.get(query_id)
            if group is None or group not in base_of:
                continue
            for entry in entries:
                lookup.setdefault((base_of[group]["id"], entry["doc_id"]), entry)
    eligible = sorted(
        (row["query_id"], row["doc_id"])
        for row in qrels
        if row["judged_by"] == annotator
        and "inherited_from" not in row
        and (row["query_id"], row["doc_id"]) in lookup
    )
    count = max(1, round(fraction * len(eligible))) if eligible else 0
    chosen = random.Random(seed).sample(eligible, count) if count else []
    queries_by_id = {q["id"]: q for q in queries}
    items = []
    for query_id, doc_id in chosen:
        base = queries_by_id[query_id]
        also = [q["text"] for q in members[base["group_id"]] if q["id"] != base["id"]]
        items.append(_item(base, lookup[(query_id, doc_id)], doc_id, 2, also))
    return _order(items, seed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--qrels", required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--per-system", type=int, default=3)
    parser.add_argument("--max-per-group", type=int, default=6)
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
        items = build_pool(queries, qrels, runs, args.per_system, args.max_per_group, args.seed)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(items)} pairs to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
