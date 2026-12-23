"""Read-only summary of a run file, optionally compared with another run and the judgments.

  python -m ml.evaluation.retrieval.inspect_run --run runs/dense_bge.json --compare runs/bm25.json \
      --queries queries.jsonl --qrels qrels.jsonl
Nothing is written. The seed hits use only each writer's own topic, which was fixed before any system ran,
so they do not depend on which documents were later judged.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm
from ml.evaluation.retrieval import metrics


def _docs(run):
    return {qid: [e["doc_id"] for e in entries] for qid, entries in run["queries"].items()}


def seed_hits(run, queries, cutoffs=(1, 3, 10)):
    docs = _docs(run)
    out = {f"seed@{k}": 0 for k in cutoffs}
    reciprocal = []
    for query in queries:
        ranked = docs.get(query["id"], [])
        seed = query["seed_topic_id"]
        rank = ranked.index(seed) + 1 if seed in ranked else None
        for k in cutoffs:
            if rank is not None and rank <= k:
                out[f"seed@{k}"] += 1
        reciprocal.append(1.0 / rank if rank else 0.0)
    n = len(queries)
    result = {name: count / n for name, count in out.items()}
    result["seed_mrr"] = sum(reciprocal) / n
    return result


def overlap(run_a, run_b, k=10):
    a, b = _docs(run_a), _docs(run_b)
    common = sorted(set(a) & set(b))
    jaccard, top1, top3 = [], 0, []
    for qid in common:
        sa, sb = set(a[qid][:k]), set(b[qid][:k])
        jaccard.append(len(sa & sb) / len(sa | sb) if sa | sb else 1.0)
        top1 += 1 if a[qid][:1] == b[qid][:1] and a[qid] else 0
        top3.append(len(set(a[qid][:3]) & set(b[qid][:3])) / 3)
    n = len(common)
    return {"queries": n, f"mean_jaccard@{k}": sum(jaccard) / n, "same_top1": top1 / n, "mean_overlap@3": sum(top3) / n}


def judged_coverage(run, qrels_by_query, k):
    fractions = []
    for qid, entries in run["queries"].items():
        top = [e["doc_id"] for e in entries[:k]]
        if top:
            fractions.append(sum(1 for d in top if d in qrels_by_query.get(qid, {})) / len(top))
    return sum(fractions) / len(fractions) if fractions else None


def estimated_new_pairs(run, queries, qrels_by_query, per_system=3, max_per_group=3):
    """How many (information need, document) pairs this run alone would add to a judging pool."""
    group_of = {q["id"]: q["group_id"] for q in queries}
    base_of = {q["group_id"]: q["id"] for q in queries if q["kind"] == "base"}
    new = {}
    for qid, entries in run["queries"].items():
        group = group_of.get(qid)
        if group is None:
            continue
        base = base_of[group]
        for rank, entry in enumerate(entries[:per_system], start=1):
            if entry["doc_id"] not in qrels_by_query.get(base, {}):
                new.setdefault(group, {})[entry["doc_id"]] = min(rank, new.get(group, {}).get(entry["doc_id"], rank))
    return sum(min(len(docs), max_per_group) for docs in new.values())


def summarize(run):
    lengths = [len(v) for v in run["queries"].values()]
    latencies = list((run.get("latency_ms") or {}).values())
    top1 = [v[0]["score"] for v in run["queries"].values() if v]
    return {
        "system": run["system"],
        "model": run.get("model"),
        "model_revision": run.get("model_revision"),
        "similarity": run.get("similarity"),
        "k": run.get("k"),
        "corpus_version": run.get("corpus_version"),
        "chunks": run.get("chunks"),
        "embed_seconds": run.get("embed_seconds"),
        "packages": run.get("packages"),
        "queries": len(run["queries"]),
        "queries_with_no_results": sum(1 for n in lengths if n == 0),
        "results_per_query_min_median_max": [min(lengths), statistics.median(lengths), max(lengths)] if lengths else None,
        "latency_ms_p50_p95": [metrics.percentile(latencies, 0.5), metrics.percentile(latencies, 0.95)],
        "top1_score_min_median_max": [min(top1), statistics.median(top1), max(top1)] if top1 else None,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--compare")
    parser.add_argument("--queries", required=True)
    parser.add_argument("--qrels", required=True)
    args = parser.parse_args(argv)

    run = json.loads(Path(args.run).read_text(encoding="utf-8-sig"))
    queries = bm.read_jsonl(args.queries)
    qrels = bm.qrels_by_query(bm.read_jsonl(args.qrels))
    print(json.dumps(summarize(run), indent=2))
    print("\nSeed topic (pool-independent):", json.dumps({k: round(v, 3) for k, v in seed_hits(run, queries).items()}))
    for k in (3, 10):
        coverage = judged_coverage(run, qrels, k)
        print(f"Judged fraction of the top {k}: {coverage:.2f}")
    print("Estimated new pairs to judge from this run alone (3 per system, cap 3 per group):",
          estimated_new_pairs(run, queries, qrels))
    if args.compare:
        other = json.loads(Path(args.compare).read_text(encoding="utf-8-sig"))
        print(f"\n{other['system']} seed topic:", json.dumps({k: round(v, 3) for k, v in seed_hits(other, queries).items()}))
        print(f"Overlap with {other['system']}:", json.dumps({k: round(v, 3) if isinstance(v, float) else v for k, v in overlap(run, other).items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
