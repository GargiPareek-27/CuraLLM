import pytest

from app import retrieval_eval as re_eval


def test_or_query_text_joins_content_words_and_drops_operators():
    assert re_eval.or_query_text("Why do I feel dizzy, or tired?") == "why or do or i or feel or dizzy or tired"


def test_query_text_for_each_system():
    assert re_eval.query_text_for("fts_and", "high blood pressure") == "high blood pressure"
    assert re_eval.query_text_for("fts_or", "high blood pressure") == "high or blood or pressure"
    with pytest.raises(ValueError):
        re_eval.query_text_for("magic", "x")


def test_empty_or_query_has_no_words():
    assert re_eval.or_query_text("?!") == ""


def test_paths_must_stay_inside_the_evaluation_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("EVAL_DIR", str(tmp_path))
    assert re_eval.resolve_eval_path("runs/fts.json") == (tmp_path / "runs" / "fts.json").resolve()
    assert re_eval.resolve_eval_path(str(tmp_path / "queries.jsonl")) == (tmp_path / "queries.jsonl").resolve()
    for bad in ("../outside.json", "/etc/passwd", "runs/../../outside.json"):
        with pytest.raises(ValueError):
            re_eval.resolve_eval_path(bad)


def test_chunk_hash_is_stable_and_covers_heading_and_text():
    first = re_eval.chunk_hash("Title | Also called", "Body text.")
    assert first == re_eval.chunk_hash("Title | Also called", "Body text.")
    assert first != re_eval.chunk_hash("Title", "Body text.")
    assert first != re_eval.chunk_hash("Title | Also called", "Body text!")
    assert len(first) == 64
