"""Evaluate retrieval runs on the benchmark and write JSON, CSV-free Markdown and a manifest.

  python -m ml.evaluation.retrieval.evaluate --queries Q --qrels R --runs fts_and.json fts_or.json --out-dir OUT
Unjudged documents count as not relevant; the report shows how much of each top-10 was judged.
"""
import argparse
import json
import sys
from pathlib import Path

from ml.common.manifest import build_manifest, write_manifest
from ml.evaluation.retrieval import benchmark as bm
from ml.evaluation.retrieval import metrics

HEADLINE = ("recall@10", "ndcg@10", "mrr@10", "precision@5")


def evaluate_runs(queries, qrels, runs, ks=(1, 3, 5, 10), n_boot=2000, seed=0):
    by_query = bm.qrels_by_query(qrels)
    groups = {q["id"]: q["group_id"] for q in queries}
    result = {"systems": {}, "comparisons": {}}
    per_system = {}
    for run in runs:
        system = run["system"]
        ranking = {qid: [e["doc_id"] for e in entries] for qid, entries in run["queries"].items()}
        latencies = list((run.get("latency_ms") or {}).values())
        result["systems"][system] = {}
        per_system[system] = {}
        for split in ("all", "dev", "test"):
            ids = [q["id"] for q in queries if split == "all" or q["split"] == split]
            table = metrics.per_query_metrics(ranking, {q: by_query.get(q, {}) for q in ids}, ks)
            per_system[system][split] = table
            names = sorted({name for row in table.values() for name in row})
            summary = {}
            for name in names:
                values = {q: row[name] for q, row in table.items()}
                mean, low, high = metrics.cluster_bootstrap_ci(values, groups, n_boot, seed)
                summary[name] = {"mean": mean, "lo": low, "hi": high}
            result["systems"][system][split] = {
                "queries": len(ids),
                "groups": len({groups[q] for q in ids}),
                "queries_without_relevant_doc": sum(
                    1 for q in ids if not any(g >= 1 for g in by_query.get(q, {}).values())
                ),
                "metrics": summary,
                "latency_ms_p50": metrics.percentile(latencies, 0.5),
                "latency_ms_p95": metrics.percentile(latencies, 0.95),
            }
    names = sorted(per_system)
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            key = f"{first} minus {second}"
            result["comparisons"][key] = {}
            for split in ("all", "dev", "test"):
                result["comparisons"][key][split] = {}
                for metric in ("ndcg@10", "recall@10"):
                    a = {q: row.get(metric) for q, row in per_system[first][split].items()}
                    b = {q: row.get(metric) for q, row in per_system[second][split].items()}
                    mean, low, high = metrics.paired_cluster_bootstrap(a, b, groups, n_boot, seed)
                    result["comparisons"][key][split][metric] = {"mean": mean, "lo": low, "hi": high}
    return result


def _fmt(cell):
    if cell is None or cell["mean"] is None:
        return "n/a"
    return f"{cell['mean']:.3f} [{cell['lo']:.3f}, {cell['hi']:.3f}]"


def to_markdown(result):
    lines = ["# Retrieval evaluation", "",
             "Values are means with 95% cluster-bootstrap intervals (resampling base questions).",
             "Unjudged documents count as not relevant.", ""]
    for split in ("all", "dev", "test"):
        lines += [f"## Split: {split}", "",
                  "| System | Queries | " + " | ".join(HEADLINE) + " | judged@10 | p50 ms | p95 ms |",
                  "|---|---|" + "---|" * (len(HEADLINE) + 3)]
        for system, splits in sorted(result["systems"].items()):
            block = splits[split]
            cells = [_fmt(block["metrics"].get(name)) for name in HEADLINE]
            judged = block["metrics"].get("judged@10")
            judged_text = "n/a" if not judged or judged["mean"] is None else f"{judged['mean']:.2f}"
            p50, p95 = block["latency_ms_p50"], block["latency_ms_p95"]
            lines.append(
                f"| {system} | {block['queries']} | " + " | ".join(cells)
                + f" | {judged_text} | {'n/a' if p50 is None else f'{p50:.1f}'}"
                + f" | {'n/a' if p95 is None else f'{p95:.1f}'} |"
            )
        lines.append("")
    if result["comparisons"]:
        lines += ["## Paired differences (first system minus second)", ""]
        for key, splits in result["comparisons"].items():
            for split in ("all", "dev", "test"):
                row = splits[split]
                lines.append(f"- {key}, {split}: nDCG@10 {_fmt(row['ndcg@10'])}, Recall@10 {_fmt(row['recall@10'])}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--qrels", required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    queries = bm.read_jsonl(args.queries)
    qrels = bm.read_jsonl(args.qrels)
    runs = [json.loads(Path(p).read_text(encoding="utf-8-sig")) for p in args.runs]
    result = evaluate_runs(queries, qrels, runs, n_boot=args.n_boot, seed=args.seed)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out / "results.md").write_text(to_markdown(result), encoding="utf-8")
    manifest = build_manifest(
        "retrieval-evaluation",
        {"runs": [r["system"] for r in runs], "n_boot": args.n_boot, "queries": len(queries),
         "judgments": len(qrels)},
        seed=args.seed,
        dataset_versions={r["system"]: r.get("corpus_version") for r in runs},
    )
    write_manifest(manifest, out)
    print(to_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
