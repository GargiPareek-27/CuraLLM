import math

import pytest

from app.bm25 import Bm25Index, rank_documents

# Three chunks of equal length 3, so the length normalisation term is exactly k1.
CHUNKS = {1: {"apple": 2, "pie": 1}, 2: {"apple": 1, "tart": 1, "cake": 1}, 3: {"banana": 3}}


def test_idf_matches_the_formula():
    index = Bm25Index(CHUNKS)
    assert index.idf("apple") == pytest.approx(math.log(1 + (3 - 2 + 0.5) / (2 + 0.5)))
    assert index.idf("tart") == pytest.approx(math.log(1 + (3 - 1 + 0.5) / (1 + 0.5)))


def test_hand_computed_scores():
    index = Bm25Index(CHUNKS, k1=1.2, b=0.75)
    scores = index.score(["apple"])
    idf = math.log(1.6)
    assert scores[1] == pytest.approx(idf * 2 * 2.2 / (2 + 1.2))  # 0.6463
    assert scores[2] == pytest.approx(idf * 1 * 2.2 / (1 + 1.2))  # 0.4700
    assert 3 not in scores


def test_rare_term_adds_more_than_a_common_one():
    index = Bm25Index(CHUNKS)
    scores = index.score(["tart", "apple"])
    assert scores[2] == pytest.approx(math.log(1 + 2.5 / 1.5) + math.log(1.6))
    assert scores[2] > scores[1]


def test_repeated_query_terms_count_once_and_unknown_terms_are_ignored():
    index = Bm25Index(CHUNKS)
    assert index.score(["apple", "apple", "zzz"]) == index.score(["apple"])
    assert index.score(["zzz"]) == {}


def test_longer_chunks_score_lower_for_the_same_count():
    index = Bm25Index({1: {"x": 1, "y": 1}, 2: {"x": 1, "y": 1, "z": 8}})
    scores = index.score(["x"])
    assert scores[1] > scores[2]


def test_empty_index_is_safe():
    assert Bm25Index({}).score(["a"]) == {}


def test_documents_are_ranked_by_their_best_chunk_with_stable_ties():
    chunk_scores = {1: 0.5, 2: 0.9, 3: 0.9, 4: 0.1}
    doc_of = {1: "A", 2: "B", 3: "A", 4: "C"}
    ranked = rank_documents(chunk_scores, doc_of, k=2)
    assert ranked == [("A", 3, 0.9), ("B", 2, 0.9)]  # tie on 0.9 broken by document id
    assert rank_documents(chunk_scores, doc_of, k=10)[-1] == ("C", 4, 0.1)
