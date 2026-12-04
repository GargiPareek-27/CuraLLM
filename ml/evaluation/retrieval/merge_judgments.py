"""Merge exported judgments into qrels.jsonl and compute test-retest agreement.

  python -m ml.evaluation.retrieval.merge_judgments --judgments judgments.json --qrels qrels.jsonl
First-pass judgments are appended to qrels, and (with --queries) copied to the paraphrases of the same
group, marked "inherited_from". Second-pass (retest) judgments are never merged;
they are compared with the first pass. That is agreement of ONE annotator with themselves, not
independent inter-annotator agreement.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from ml.evaluation.retrieval import agreement
from ml.evaluation.retrieval import benchmark as bm


def merge(qrels, judgments, annotator, today=None, queries=None):
    """Return (new_rows, retest_pairs, problems). With `queries`, base-query judgments also apply to paraphrases."""
    today = today or date.today().isoformat()
    existing = {(row["query_id"], row["doc_id"]): row for row in qrels}
    others = {}
    for query in queries or []:
        if query["kind"] == "base":
            others[query["id"]] = [
                q["id"] for q in queries if q["group_id"] == query["group_id"] and q["id"] != query["id"]
            ]
    new_rows, retest_pairs, problems = [], [], []
    latest = {}
    for item in judgments:
        latest[(item["query_id"], item["doc_id"], item.get("pass", 1))] = item
    for (query_id, doc_id, pass_number), item in sorted(latest.items()):
        grade = item["grade"]
        if grade not in (0, 1, 2):
            problems.append(f"{query_id}/{doc_id}: invalid grade {grade!r}")
            continue
        key = (query_id, doc_id)
        if pass_number == 1:
            if key in existing:
                problems.append(f"{query_id}/{doc_id}: already judged, skipped")
                continue
            row = {"query_id": query_id, "doc_id": doc_id, "grade": grade,
                   "judged_by": annotator, "judged_on": today}
            existing[key] = row
            new_rows.append(row)
            for other in others.get(query_id, []):
                if (other, doc_id) not in existing:
                    inherited = dict(row, query_id=other, inherited_from=query_id)
                    existing[(other, doc_id)] = inherited
                    new_rows.append(inherited)
        else:
            if key not in existing:
                problems.append(f"{query_id}/{doc_id}: retest without a first-pass judgment")
                continue
            retest_pairs.append((existing[key]["grade"], grade))
    return new_rows, retest_pairs, problems


def agreement_report(retest_pairs):
    if not retest_pairs:
        return None
    first = [a for a, _ in retest_pairs]
    second = [b for _, b in retest_pairs]
    labels = [0, 1, 2]
    return {
        "kind": "test-retest, same annotator (not independent inter-annotator agreement)",
        "pairs": len(retest_pairs),
        "percent_agreement": agreement.percent_agreement(first, second),
        "cohen_kappa": agreement.cohen_kappa(first, second, labels=labels),
        "linear_weighted_kappa": agreement.cohen_kappa(first, second, labels=labels, weights="linear"),
        "confusion_first_vs_second": agreement.confusion(first, second, labels),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judgments", required=True)
    parser.add_argument("--qrels", required=True)
    parser.add_argument("--annotator", default="gargi")
    parser.add_argument("--queries", help="queries.jsonl; lets paraphrases inherit their base question's judgments")
    parser.add_argument("--agreement-out")
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.judgments).read_text(encoding="utf-8-sig"))
    judgments = payload["judgments"] if isinstance(payload, dict) else payload
    qrels = bm.read_jsonl(args.qrels)
    queries = bm.read_jsonl(args.queries) if args.queries else None
    new_rows, retest_pairs, problems = merge(qrels, judgments, args.annotator, queries=queries)
    for message in problems:
        print(f"WARNING: {message}", file=sys.stderr)
    if new_rows:
        bm.write_jsonl(args.qrels, qrels + new_rows)
    inherited = sum(1 for row in new_rows if "inherited_from" in row)
    print(f"Added {len(new_rows)} judgments ({inherited} inherited by paraphrases); {len(retest_pairs)} retest pairs compared.")
    report = agreement_report(retest_pairs)
    if report:
        print(json.dumps(report, indent=2))
        if args.agreement_out:
            Path(args.agreement_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
