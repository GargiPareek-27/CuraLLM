"""BM25 over precomputed term counts. Standard library only.

score(term) = idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / average_length))
idf         = ln(1 + (N - df + 0.5) / (df + 0.5))
Terms are the PostgreSQL lexemes of each chunk, so stemming and stop words match the full-text systems.
"""
import math
from collections import defaultdict


class Bm25Index:
    def __init__(self, chunks, k1=1.2, b=0.75):
        """chunks: {chunk_id: {term: count}}"""
        self.k1, self.b = k1, b
        self.length = {chunk_id: sum(counts.values()) for chunk_id, counts in chunks.items()}
        self.n = len(chunks)
        self.average_length = sum(self.length.values()) / self.n if self.n else 0.0
        self.postings = defaultdict(list)
        for chunk_id, counts in chunks.items():
            for term, count in counts.items():
                self.postings[term].append((chunk_id, count))

    def idf(self, term):
        df = len(self.postings.get(term, ()))
        return math.log(1 + (self.n - df + 0.5) / (df + 0.5))

    def score(self, terms):
        """Return {chunk_id: score} for every chunk containing at least one query term."""
        scores = {}
        for term in set(terms):
            postings = self.postings.get(term)
            if not postings:
                continue
            idf = self.idf(term)
            for chunk_id, count in postings:
                ratio = self.length[chunk_id] / self.average_length if self.average_length else 1.0
                norm = count + self.k1 * (1 - self.b + self.b * ratio)
                scores[chunk_id] = scores.get(chunk_id, 0.0) + idf * count * (self.k1 + 1) / norm
        return scores


def rank_documents(chunk_scores, doc_of, k):
    """Score each document by its best chunk; return [(doc_id, chunk_id, score)] best first, ties by id."""
    best = {}
    for chunk_id, score in chunk_scores.items():
        doc_id = doc_of[chunk_id]
        current = best.get(doc_id)
        if current is None or (score, -chunk_id) > (current[1], -current[0]):
            best[doc_id] = (chunk_id, score)
    ranked = sorted(best.items(), key=lambda item: (-item[1][1], item[0]))
    return [(doc_id, chunk_id, score) for doc_id, (chunk_id, score) in ranked[:k]]
