"""Turn the question-writing tool's export into queries.jsonl and qrels.jsonl.

  python -m ml.evaluation.retrieval.build_queries --raw ml/evaluation/data/work/queries_raw.json \
      --topics ml/evaluation/data/work/topics_sample.json --out-dir ml/evaluation/data
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm


def build(raw, topics, seed=20261118, dev_fraction=0.3, annotator="gargi", today=None):
    """Return (queries, qrels, warnings). Raises ValueError for unusable input."""
    today = today or date.today().isoformat()
    items = [item for item in raw.get("items", []) if (item.get("base") or "").strip()]
    if not items:
        raise ValueError("no written questions found")
    warnings, queries, qrels, seen_topics = [], [], [], set()
    for number, item in enumerate(items, start=1):
        topic_id = str(item.get("topic_id", "")).strip()
        if not topic_id:
            raise ValueError(f"item {number} has no topic_id")
        if topic_id in seen_topics:
            raise ValueError(f"topic {topic_id} was used for more than one group")
        seen_topics.add(topic_id)
        seed_grade = item.get("seed_grade", 2)
        if seed_grade not in (1, 2):
            raise ValueError(f"item {number}: seed_grade must be 1 or 2")
        base = item["base"].strip()
        paraphrase = (item.get("paraphrase") or "").strip()
        if len(base) < 12:
            raise ValueError(f"item {number}: the question is too short to be a real query")
        title = topics.get(topic_id, {}).get("title", "")
        if title and bm.title_overlap(base, title) >= 0.8:
            warnings.append(f"g{number:03d}: question repeats most of the topic title; prefer plain words")
        group = f"g{number:03d}"
        entries = [(f"q{number:03d}a", base, "base")]
        if paraphrase:
            if bm.jaccard(base, paraphrase) >= 0.85:
                warnings.append(f"{group}: paraphrase is nearly identical to the question")
            entries.append((f"q{number:03d}b", paraphrase, "paraphrase"))
        for query_id, text, kind in entries:
            queries.append(
                {"id": query_id, "group_id": group, "text": text, "kind": kind,
                 "seed_topic_id": topic_id, "split": None}
            )
            qrels.append(
                {"query_id": query_id, "doc_id": topic_id, "grade": seed_grade,
                 "judged_by": f"{annotator}-writer", "judged_on": today}
            )
    splits = bm.assign_splits([q["group_id"] for q in queries], dev_fraction, seed)
    for query in queries:
        query["split"] = splits[query["group_id"]]
    for first, second, score in bm.near_duplicates(queries):
        warnings.append(f"queries {first} and {second} are near-duplicates (Jaccard {score})")
    problems = bm.validate(queries, qrels)
    if problems:
        raise ValueError("; ".join(problems))
    return queries, qrels, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True)
    parser.add_argument("--topics", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--seed", type=int, default=20261118)
    parser.add_argument("--dev-fraction", type=float, default=0.3)
    parser.add_argument("--annotator", default="gargi")
    args = parser.parse_args(argv)

    raw = json.loads(Path(args.raw).read_text(encoding="utf-8-sig"))
    topic_list = json.loads(Path(args.topics).read_text(encoding="utf-8-sig"))
    topics = {str(t["external_id"]): t for t in topic_list}
    try:
        queries, qrels, warnings = build(raw, topics, args.seed, args.dev_fraction, args.annotator)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    out = Path(args.out_dir)
    bm.write_jsonl(out / "queries.jsonl", queries)
    bm.write_jsonl(out / "qrels.jsonl", qrels)
    for message in warnings:
        print(f"WARNING: {message}", file=sys.stderr)
    groups = {q["group_id"] for q in queries}
    dev = {q["group_id"] for q in queries if q["split"] == "dev"}
    print(f"Wrote {len(queries)} queries in {len(groups)} groups ({len(dev)} dev, {len(groups) - len(dev)} test).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
