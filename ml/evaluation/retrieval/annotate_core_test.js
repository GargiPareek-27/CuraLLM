// Run with: node ml/evaluation/retrieval/annotate_core_test.js

const fs = require("fs");
const html = fs.readFileSync(require("path").join(__dirname, "annotate.html"), "utf8");
const code = html.match(/<script>([\s\S]*)<\/script>/)[1];
new Function(code + "\nglobalThis.__core = globalThis.curatrustCore;")();
const c = globalThis.__core;
const assert = require("assert");
// write export
const topics = [{external_id: 1}, {external_id: "2"}, {external_id: 3}];
const out = c.writeExport(topics, {"1": {base: " What is this? ", paraphrase: " alt ", seed_grade: 1}, "2": {base: "   "}}, "T");
assert.deepStrictEqual(out, {created_utc: "T", items: [{topic_id: "1", base: "What is this?", paraphrase: "alt", seed_grade: 1}]});
// judge export and progress
const pool = [{query_id: "q1", doc_id: "a", pass: 1}, {query_id: "q1", doc_id: "b"}, {query_id: "q2", doc_id: "a", pass: 2}];
const grades = {"q1|a|1": {grade: 2, ts: "t1"}, "q2|a|2": {grade: 0, ts: "t2"}, "q1|b|1": {grade: 7, ts: "bad"}};
const j = c.judgeExport(pool, grades, "me", "T");
assert.deepStrictEqual(j.judgments.map(x => [x.query_id, x.doc_id, x.grade, x.pass]), [["q1","a",2,1], ["q2","a",0,2]]);
assert.strictEqual(c.nextUnjudged(pool, {"q1|a|1": {grade: 1}}, 0), 1);
assert.strictEqual(c.nextUnjudged(pool, {"q1|a|1": {grade: 1}, "q1|b|1": {grade: 1}, "q2|a|2": {grade: 1}}, 0), -1);
assert.strictEqual(c.countJudged(pool, grades), 3);
// title copying warning and link safety
assert.ok(c.copiesTitle("how to prevent high blood pressure", "How to Prevent High Blood Pressure"));
assert.ok(!c.copiesTitle("why do I feel dizzy when I stand", "Hypertension"));
assert.strictEqual(c.safeLink("https://medlineplus.gov/x.html"), "https://medlineplus.gov/x.html");
assert.strictEqual(c.safeLink("javascript:alert(1)"), null);
assert.strictEqual(c.safeLink("https://evil.example/x"), null);
console.log("annotate.html core logic OK");
