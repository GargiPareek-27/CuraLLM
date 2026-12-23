"""Where does each system rank the topic a question was written from? Standard library only.

  python -m ml.evaluation.retrieval.seed_compare --queries queries.jsonl --runs runs/bm25.json runs/dense_bge.json

Each question was written from one topic (its seed topic), and that topic was judged relevant when the question
was written, before any system ran. These numbers therefore do not depend on which documents were pooled for
judging. They only measure whether a system finds the writer's source page, which is easier than the full task
because questions were written from documents. Intervals resample question groups (a question and its paraphrase
stay together); differences are paired. Seed MRR here is cut at rank 10, so runs of different depth compare fairly.
A query missing from a run counts as not found.
"""
import argparse
import json
import sys
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm
from ml.evaluation.retrieval import metrics

NAMES = ("seed@1", "seed@3", "seed@10", "seed_mrr@10")


def seed_ranks(run, queries):
    """{query_id: 1-based rank of the seed topic in the run, or None}."""
    ranks = {}
    for query in queries:
        ranked = [entry["doc_id"] for entry in run["queries"].get(query["id"], [])]
        seed = str(query["seed_topic_id"])
        ranks[query["id"]] = ranked.index(seed) + 1 if seed in ranked else None
    return ranks


def per_query_values(ranks):
    values = {name: {} for name in NAMES}
    for query_id, rank in ranks.items():
        for name, cutoff in (("seed@1", 1), ("seed@3", 3), ("seed@10", 10)):
            values[name][query_id] = 1.0 if rank is not None and rank <= cutoff else 0.0
        values["seed_mrr@10"][query_id] = 1.0 / rank if rank is not None and rank <= 10 else 0.0
    return values


def compare(queries, runs, n_boot=2000, seed=0):
    names = [run["system"] for run in runs]
    if len(set(names)) != len(names):
        raise ValueError(f"runs must have different system names, got {names}")
    groups = {query["id"]: query["group_id"] for query in queries}
    values = {run["system"]: per_query_values(seed_ranks(run, queries)) for run in runs}
    result = {"queries": len(queries), "groups": len(set(groups.values())), "systems": {}, "pairs": {}}
    for system, table in values.items():
        result["systems"][system] = {
            name: metrics.cluster_bootstrap_ci(table[name], groups, n_boot, seed) for name in NAMES
        }
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            result["pairs"][f"{first} minus {second}"] = {
                name: metrics.paired_cluster_bootstrap(values[first][name], values[second][name], groups, n_boot, seed)
                for name in NAMES
            }
    return result


def _fmt(cell):
    mean, low, high = cell
    return "n/a" if mean is None else f"{mean:.3f} [{low:.3f}, {high:.3f}]"


def to_markdown(result):
    lines = ["# Seed-topic comparison (pool-independent)", "",
             f"{result['queries']} queries in {result['groups']} groups; 95% cluster-bootstrap intervals.", "",
             "| System | " + " | ".join(NAMES) + " |", "|---|" + "---|" * len(NAMES)]
    for system, cells in result["systems"].items():
        lines.append(f"| {system} | " + " | ".join(_fmt(cells[name]) for name in NAMES) + " |")
    if result["pairs"]:
        lines += ["", "## Paired differences (first system minus second)", ""]
        for pair, cells in result["pairs"].items():
            lines.append(f"- {pair}: " + ", ".join(f"{name} {_fmt(cells[name])}" for name in NAMES))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", help="optional path for the Markdown table")
    args = parser.parse_args(argv)

    queries = bm.read_jsonl(args.queries)
    runs = [json.loads(Path(path).read_text(encoding="utf-8-sig")) for path in args.runs]
    try:
        result = compare(queries, runs, args.n_boot, args.seed)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    text = to_markdown(result)
    print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
