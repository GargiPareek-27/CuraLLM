"""Command line entry points.

  python -m app.cli healthcheck
  python -m app.cli ingest-medlineplus --date 2026-11-03
  python -m app.cli ingest-medlineplus --xml-file tests/fixtures/mplus_sample.xml --corpus-version 2026-01-01
  python -m app.cli search "high blood pressure"
  python -m app.cli corpus-stats
  python -m app.cli sample-topics --n 40 --seed 20261118 --out work/topics_sample.json
  python -m app.cli export-chunks --out work/chunks.jsonl
  python -m app.cli retrieval-run --queries queries.jsonl --system fts_or --k 10 --out runs/fts_or.json
"""
import argparse
import asyncio
import itertools
import json
import re
import sys
import tempfile
from dataclasses import asdict
from datetime import date
from pathlib import Path

from app.config import get_settings
from app.db import check_database
from app.inference_client import InferenceClient

_FILE_DATE = re.compile(r"mplus_topics_(\d{4}-\d{2}-\d{2})\.xml")


def cmd_healthcheck() -> int:
    settings = get_settings()
    database = check_database()

    async def probe_inference() -> bool:
        client = InferenceClient(
            base_url=settings.inference_url,
            connect_timeout=settings.inference_connect_timeout,
            read_timeout=settings.inference_read_timeout,
            max_retries=0,
            max_concurrency=1,
        )
        try:
            return await client.health()
        finally:
            await client.aclose()

    inference_ok = asyncio.run(probe_inference())
    report = {**database, "inference": "ok" if inference_ok else "unavailable"}
    print(json.dumps(report, indent=2))
    return 0 if database.get("database") == "ok" and inference_ok else 1


def cmd_ingest_medlineplus(args) -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.db import get_engine
    from app.ingestion.medlineplus import ParseReport, build_xml_url, download_xml, parse_topics
    from app.ingestion.store import ingest_topics

    corpus_version = args.corpus_version
    if args.xml_file and not corpus_version:
        match = _FILE_DATE.search(Path(args.xml_file).name)
        corpus_version = match.group(1) if match else None
    if args.date:
        corpus_version = corpus_version or args.date
    try:
        if not corpus_version:
            raise ValueError("cannot infer the corpus version; pass --corpus-version YYYY-MM-DD")
        date.fromisoformat(corpus_version)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    parse_report = ParseReport()
    try:
        with tempfile.TemporaryDirectory() as scratch:
            if args.date:
                path = Path(scratch) / "topics.xml"
                size = download_xml(build_xml_url(args.date), path)
                print(f"Downloaded {size} bytes from medlineplus.gov", file=sys.stderr)
            else:
                path = Path(args.xml_file)
            topics = parse_topics(path, args.language, parse_report)
            if args.max_topics:
                topics = itertools.islice(topics, args.max_topics)
            report = ingest_topics(
                get_engine(), topics, corpus_version, full_run=not args.max_topics
            )
    except (OSError, ValueError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError as error:
        print(
            f"ERROR: database problem ({type(error).__name__}). "
            "Have the migrations been applied (scripts/migrate)?",
            file=sys.stderr,
        )
        return 1

    print(
        json.dumps(
            {
                "ingest": asdict(report),
                "parse": {"parsed": parse_report.parsed, "skipped": dict(parse_report.skipped)},
            },
            indent=2,
        )
    )
    return 0


def cmd_search(args) -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.search import search_chunks

    try:
        rows = search_chunks(args.query, args.limit)
    except SQLAlchemyError as error:
        print(f"ERROR: database problem ({type(error).__name__}).", file=sys.stderr)
        return 1
    if not rows:
        print("No passages found.")
        return 0
    for number, row in enumerate(rows, start=1):
        passage_id = f"{row['source_id']}:{row['external_id']}:{row['chunk_index']}"
        snippet = " ".join(row["text"].split())[:160]
        print(f"{number}. [{row['score']:.3f}] {row['title']} ({passage_id})")
        print(f"   {row['url']}")
        print(f"   {snippet}")
    return 0


def cmd_corpus_stats() -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.corpus import corpus_stats

    try:
        stats = corpus_stats()
    except SQLAlchemyError as error:
        print(f"ERROR: database problem ({type(error).__name__}).", file=sys.stderr)
        return 1
    print(json.dumps(stats, indent=2, default=str))
    return 0


def cmd_sample_topics(args) -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.db import get_engine
    from app.retrieval_eval import resolve_eval_path, sample_topics

    try:
        out = resolve_eval_path(args.out)
        topics = sample_topics(get_engine(), args.n, args.seed)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    except SQLAlchemyError as error:
        print(f"ERROR: database problem ({type(error).__name__}).", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(topics, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(topics)} topics to {out}")
    return 0


def cmd_export_chunks(args) -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.db import get_engine
    from app.retrieval_eval import export_chunks, resolve_eval_path

    try:
        out = resolve_eval_path(args.out)
        chunks = export_chunks(get_engine())
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    except SQLAlchemyError as error:
        print(f"ERROR: database problem ({type(error).__name__}).", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"Wrote {len(chunks)} chunks to {out}")
    return 0


def cmd_retrieval_run(args) -> int:
    from sqlalchemy.exc import SQLAlchemyError

    from app.db import get_engine
    from app.retrieval_eval import SYSTEMS, resolve_eval_path, run_system

    if args.system not in SYSTEMS:
        print(f"ERROR: --system must be one of {SYSTEMS}", file=sys.stderr)
        return 2
    try:
        queries_path = resolve_eval_path(args.queries)
        out = resolve_eval_path(args.out)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    try:
        lines = queries_path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as error:
        print(f"ERROR: cannot read {queries_path}: {error}", file=sys.stderr)
        return 1
    queries = [json.loads(line) for line in lines if line.strip()]
    try:
        run = run_system(get_engine(), args.system, queries, args.k)
    except SQLAlchemyError as error:
        print(f"ERROR: database problem ({type(error).__name__}).", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.system} run for {len(queries)} queries to {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("healthcheck", help="Check database and inference reachability.")

    ingest = sub.add_parser("ingest-medlineplus", help="Ingest MedlinePlus health topic summaries.")
    source = ingest.add_mutually_exclusive_group(required=True)
    source.add_argument("--xml-file", help="Path to a health topic XML file.")
    source.add_argument("--date", help="Download the file published on YYYY-MM-DD (Tuesday to Saturday).")
    ingest.add_argument("--corpus-version", help="YYYY-MM-DD; inferred from the file name or --date.")
    ingest.add_argument("--language", default="English", choices=["English", "Spanish"])
    ingest.add_argument("--max-topics", type=int, help="Ingest only the first N topics (testing).")

    search = sub.add_parser("search", help="Keyword search over ingested passages.")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=5)

    sub.add_parser("corpus-stats", help="Print counts and chunk-size statistics of the corpus.")

    sample = sub.add_parser("sample-topics", help="Sample topics for writing benchmark questions.")
    sample.add_argument("--n", type=int, default=40)
    sample.add_argument("--seed", default="20261118")
    sample.add_argument("--out", required=True)

    export = sub.add_parser("export-chunks", help="Write every active chunk to JSON lines for the embedding lab.")
    export.add_argument("--out", required=True)

    run = sub.add_parser("retrieval-run", help="Rank documents for every benchmark query.")
    run.add_argument("--queries", required=True)
    run.add_argument("--system", required=True)
    run.add_argument("--k", type=int, default=10)
    run.add_argument("--out", required=True)

    args = parser.parse_args(argv)
    if args.command == "healthcheck":
        return cmd_healthcheck()
    if args.command == "ingest-medlineplus":
        return cmd_ingest_medlineplus(args)
    if args.command == "search":
        return cmd_search(args)
    if args.command == "corpus-stats":
        return cmd_corpus_stats()
    if args.command == "sample-topics":
        return cmd_sample_topics(args)
    if args.command == "export-chunks":
        return cmd_export_chunks(args)
    if args.command == "retrieval-run":
        return cmd_retrieval_run(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
