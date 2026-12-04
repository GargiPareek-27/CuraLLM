import json
import tempfile
import unittest
from pathlib import Path

from ml.evaluation.retrieval import benchmark as bm
from ml.evaluation.retrieval import build_queries, evaluate, make_pool, merge_judgments

TOPICS = {str(i): {"external_id": str(i), "title": f"Topic Number {i}"} for i in range(1, 9)}


def raw_items():
    return {"items": [
        {"topic_id": str(i), "base": f"What should I know about problem number {i} please",
         "paraphrase": f"Can you explain trouble {i} to me in simple words", "seed_grade": 2}
        for i in range(1, 7)
    ] + [{"topic_id": "7", "base": "", "paraphrase": ""}]}


def fake_run(system, order):
    """order: {query_id: [doc ids]}; every entry carries display fields."""
    return {
        "system": system, "k": 10, "corpus_version": "2026-11-12",
        "queries": {q: [{"doc_id": d, "title": f"T{d}", "url": f"https://medlineplus.gov/{d}.html",
                         "meta_desc": "", "snippet": f"snippet {d}", "score": 1.0 / (i + 1)}
                        for i, d in enumerate(docs)] for q, docs in order.items()},
        "latency_ms": {q: 5.0 + i for i, q in enumerate(order)},
    }


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.queries, self.qrels, self.warnings = build_queries.build(
            raw_items(), TOPICS, seed=3, dev_fraction=0.34, annotator="tester", today="2026-11-18")

    def test_build_queries(self):
        self.assertEqual(len(self.queries), 12)  # 6 groups x (base + paraphrase); blank item skipped
        self.assertEqual(len({q["group_id"] for q in self.queries}), 6)
        self.assertEqual(bm.validate(self.queries, self.qrels), [])
        self.assertTrue(all(r["judged_by"] == "tester-writer" for r in self.qrels))
        for group in {q["group_id"] for q in self.queries}:
            self.assertEqual(len({q["split"] for q in self.queries if q["group_id"] == group}), 1)

    def test_build_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            build_queries.build({"items": []}, TOPICS)
        with self.assertRaises(ValueError):
            build_queries.build({"items": [{"topic_id": "1", "base": "too short"}]}, TOPICS)
        duplicate = {"items": [{"topic_id": "1", "base": "a long enough question here"}] * 2}
        with self.assertRaises(ValueError):
            build_queries.build(duplicate, TOPICS)

    def _runs(self):
        order = {q["id"]: [q["seed_topic_id"], "8", "7"] for q in self.queries}
        order2 = {q["id"]: ["8", q["seed_topic_id"], "5"] for q in self.queries}
        return [fake_run("sys_a", order), fake_run("sys_b", order2)]

    def test_pool_is_per_information_need_and_hides_systems(self):
        pool = make_pool.build_pool(self.queries, self.qrels, self._runs(), per_system=3, seed=1)
        judged = {(r["query_id"], r["doc_id"]) for r in self.qrels}
        self.assertTrue(pool)
        self.assertTrue(all((p["query_id"], p["doc_id"]) not in judged for p in pool))
        self.assertTrue(all(p["query_id"].endswith("a") for p in pool))  # only base questions are judged
        self.assertTrue(all(p["also_phrased"] for p in pool))  # the paraphrase is shown as context
        self.assertTrue(all("system" not in p and "score" not in p for p in pool))
        self.assertEqual(pool, make_pool.build_pool(self.queries, self.qrels, self._runs(), per_system=3, seed=1))
        order = [p["query_id"] for p in pool]
        self.assertEqual(order, sorted(order, key=order.index))  # each query's pairs are contiguous
        seen, last = set(), None
        for query_id in order:
            if query_id != last:
                self.assertNotIn(query_id, seen)
                seen.add(query_id)
                last = query_id

    def test_pool_cap_keeps_the_best_ranked_documents(self):
        pool = make_pool.build_pool(self.queries, self.qrels, self._runs(), per_system=3, max_per_group=2, seed=1)
        by_query = {}
        for item in pool:
            by_query.setdefault(item["query_id"], set()).add(item["doc_id"])
        for query_id, docs in by_query.items():
            seed_doc = next(q["seed_topic_id"] for q in self.queries if q["id"] == query_id)
            # "8" is ranked first by one system; the next best are "5" and "7" (a tie, broken by id),
            # and the writer's seed topic is already judged so it is never pooled.
            self.assertEqual(docs, {"8", sorted({"5", "7"} - {seed_doc})[0]}, (query_id, docs))

    def test_merge_inherits_labels_for_paraphrases_and_retest_skips_them(self):
        runs = self._runs()
        pool = make_pool.build_pool(self.queries, self.qrels, runs, per_system=3, seed=1)
        first_pass = [{"query_id": p["query_id"], "doc_id": p["doc_id"], "grade": i % 3, "pass": 1}
                      for i, p in enumerate(pool)]
        rows, pairs, problems = merge_judgments.merge(self.qrels, first_pass, "tester", "2026-11-18", queries=self.queries)
        self.assertEqual((pairs, problems), ([], []))
        self.assertEqual(len(rows), 2 * len(pool))
        inherited = [r for r in rows if "inherited_from" in r]
        self.assertEqual(len(inherited), len(pool))
        self.assertTrue(all(r["query_id"].endswith("b") and r["inherited_from"].endswith("a") for r in inherited))
        merged = self.qrels + rows
        self.assertEqual(bm.validate(self.queries, merged), [])
        retest_pool = make_pool.build_retest(self.queries, merged, runs, 0.5, seed=2, annotator="tester")
        self.assertTrue(retest_pool and all(item["pass"] == 2 for item in retest_pool))
        self.assertTrue(all(item["query_id"].endswith("a") for item in retest_pool))
        self.assertTrue(all(not item["doc_id"] == next(q["seed_topic_id"] for q in self.queries if q["id"] == item["query_id"])
                            for item in retest_pool))  # writer seeds are never retested
        second_pass = [{"query_id": p["query_id"], "doc_id": p["doc_id"], "grade": 0, "pass": 2} for p in retest_pool]
        rows2, pairs2, problems2 = merge_judgments.merge(merged, second_pass, "tester", "2026-11-19", queries=self.queries)
        self.assertEqual(rows2, [])
        self.assertEqual(len(pairs2), len(retest_pool))
        report = merge_judgments.agreement_report(pairs2)
        self.assertIn("same annotator", report["kind"])
        self.assertEqual(report["pairs"], len(retest_pool))

    def test_double_pass_one_is_rejected(self):
        item = {"query_id": "q001a", "doc_id": "1", "grade": 1, "pass": 1}
        rows, _, problems = merge_judgments.merge(self.qrels, [item], "tester")
        self.assertEqual(rows, [])
        self.assertTrue(any("already judged" in p for p in problems))

    def test_evaluate_ranks_the_better_system_higher(self):
        good = fake_run("good", {q["id"]: [q["seed_topic_id"], "8"] for q in self.queries})
        bad = fake_run("bad", {q["id"]: ["8", "7", q["seed_topic_id"]] for q in self.queries})
        result = evaluate.evaluate_runs(self.queries, self.qrels, [good, bad], n_boot=200, seed=1)
        good_all = result["systems"]["good"]["all"]
        bad_all = result["systems"]["bad"]["all"]
        self.assertAlmostEqual(good_all["metrics"]["recall@1"]["mean"], 1.0)
        self.assertAlmostEqual(bad_all["metrics"]["recall@1"]["mean"], 0.0)
        self.assertAlmostEqual(bad_all["metrics"]["recall@3"]["mean"], 1.0)
        self.assertAlmostEqual(good_all["metrics"]["mrr@10"]["mean"], 1.0)
        self.assertAlmostEqual(bad_all["metrics"]["mrr@10"]["mean"], 1 / 3)
        diff = result["comparisons"]["bad minus good"]["all"]["ndcg@10"]
        self.assertLess(diff["hi"], 0.0)
        self.assertEqual(good_all["queries"], 12)
        self.assertIsNotNone(good_all["latency_ms_p95"])
        self.assertIn("| good |", evaluate.to_markdown(result))

    def test_command_line_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "raw.json").write_text(json.dumps(raw_items()), encoding="utf-8")
            (root / "topics.json").write_text(json.dumps(list(TOPICS.values())), encoding="utf-8")
            self.assertEqual(build_queries.main(
                ["--raw", str(root / "raw.json"), "--topics", str(root / "topics.json"),
                 "--out-dir", str(root), "--seed", "3"]), 0)
            queries = bm.read_jsonl(root / "queries.jsonl")
            run = fake_run("sys_a", {q["id"]: [q["seed_topic_id"]] for q in queries})
            (root / "run.json").write_text(json.dumps(run), encoding="utf-8")
            self.assertEqual(evaluate.main(
                ["--queries", str(root / "queries.jsonl"), "--qrels", str(root / "qrels.jsonl"),
                 "--runs", str(root / "run.json"), "--out-dir", str(root / "out"), "--n-boot", "50"]), 0)
            self.assertTrue((root / "out" / "results.md").exists())
            manifest = json.loads((root / "out" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "retrieval-evaluation")


if __name__ == "__main__":
    unittest.main()
