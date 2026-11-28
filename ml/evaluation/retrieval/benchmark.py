"""Benchmark files, splits and integrity checks. Standard library only.

queries.jsonl : {"id", "group_id", "text", "kind": "base"|"paraphrase", "seed_topic_id", "split"}
qrels.jsonl   : {"query_id", "doc_id", "grade": 0|1|2, "judged_by", "judged_on"}
Documents are MedlinePlus health topics, identified by their external id.
"""
import hashlib
import json
import math
import re
from pathlib import Path

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "how",
    "i", "if", "in", "is", "it", "my", "of", "on", "or", "the", "to", "what", "when", "why",
    "with", "you", "your", "me", "get", "have", "has",
}
_WORD = re.compile(r"[a-z0-9']+")


def read_jsonl(path):
    items = []
    with open(path, encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def write_jsonl(path, items):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for item in items:
            handle.write(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n")


def _stem(word):
    """Very light suffix stripping, only for comparing questions (not used for search)."""
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokens(text):
    return [_stem(t) for t in _WORD.findall(text.lower()) if t not in STOPWORDS]


def jaccard(first, second):
    a, b = set(tokens(first)), set(tokens(second))
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def title_overlap(question, title):
    """Share of the topic title's content words that also appear in the question."""
    title_words = set(tokens(title))
    if not title_words:
        return 0.0
    return len(title_words & set(tokens(question))) / len(title_words)


def assign_splits(group_ids, dev_fraction=0.3, seed=0):
    """Deterministically assign whole groups to dev or test."""
    unique = sorted(set(group_ids))
    ranked = sorted(unique, key=lambda g: hashlib.sha256(f"{seed}:{g}".encode()).hexdigest())
    dev_count = math.ceil(dev_fraction * len(ranked)) if ranked else 0
    dev = set(ranked[:dev_count])
    return {g: ("dev" if g in dev else "test") for g in unique}


def near_duplicates(queries, threshold=0.7):
    """Pairs of queries from different groups whose word sets overlap at least `threshold`."""
    flagged = []
    for i, first in enumerate(queries):
        for second in queries[i + 1:]:
            if first["group_id"] != second["group_id"]:
                score = jaccard(first["text"], second["text"])
                if score >= threshold:
                    flagged.append((first["id"], second["id"], round(score, 3)))
    return flagged


def qrels_by_query(qrels):
    table = {}
    for row in qrels:
        table.setdefault(row["query_id"], {})[row["doc_id"]] = row["grade"]
    return table


def validate(queries, qrels):
    """Return a list of problems (empty means the benchmark is internally consistent)."""
    problems = []
    ids = [q["id"] for q in queries]
    if len(ids) != len(set(ids)):
        problems.append("duplicate query ids")
    group_splits = {}
    for q in queries:
        if q["kind"] not in ("base", "paraphrase"):
            problems.append(f"{q['id']}: kind must be base or paraphrase")
        if q["split"] not in ("dev", "test"):
            problems.append(f"{q['id']}: split must be dev or test")
        group_splits.setdefault(q["group_id"], set()).add(q["split"])
    for group, splits in group_splits.items():
        if len(splits) > 1:
            problems.append(f"group {group} appears in more than one split")
    seen = set()
    for row in qrels:
        key = (row["query_id"], row["doc_id"])
        if key in seen:
            problems.append(f"duplicate judgment for {key}")
        seen.add(key)
        if row["grade"] not in (0, 1, 2):
            problems.append(f"{key}: grade must be 0, 1 or 2")
        if row["query_id"] not in set(ids):
            problems.append(f"{key}: unknown query id")
    by_query = qrels_by_query(qrels)
    for q in queries:
        if not any(g >= 1 for g in by_query.get(q["id"], {}).values()):
            problems.append(f"{q['id']}: no relevant document is recorded")
    return problems


def doc_overlap_across_splits(queries, qrels):
    """Relevant documents shared by dev and test queries (informational leakage indicator)."""
    split_of = {q["id"]: q["split"] for q in queries}
    docs = {"dev": set(), "test": set()}
    for row in qrels:
        if row["grade"] >= 1 and row["query_id"] in split_of:
            docs[split_of[row["query_id"]]].add(row["doc_id"])
    return sorted(docs["dev"] & docs["test"])
