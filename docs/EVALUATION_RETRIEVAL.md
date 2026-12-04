# CuraTrust-Retrieval benchmark (M1)

Purpose: a fixed yardstick for retrieval, built **before** choosing a retrieval method. Documents are MedlinePlus health topics; relevance is judged per topic (document level), so it stays valid if chunking changes later.

## Honest scope of v0

- **One annotator.** There is no independent second judge, so inter-annotator agreement cannot be reported. Instead, a random 20% of judged pairs are re-judged blind after a delay and compared with the first pass (**test-retest agreement of the same person, not independent agreement**). A second annotator is needed before any strong claim.
- **Small.** About 40 questions (about 60 with paraphrases) gives wide confidence intervals. Differences between systems will often be inconclusive, and the report says so.
- **Questions are written from documents** (each starts from a sampled topic), which makes them easier than real user questions and biases toward lexical overlap. The writing rules try to limit this.
- **Pooled judging from two lexical systems** (`fts_and`, `fts_or`). Documents that a future dense or hybrid system finds will be unjudged and counted as not relevant until the pool is extended. `make_pool` only asks for pairs not yet judged, so extending is cheap. The report shows how much of each top 10 was judged.
- **Who wrote the questions matters.** If an AI assistant drafted any of them, say so here before reporting results; drafted questions tend to be tidier and easier than real patient messages.
- **Each information need is judged once.** A base question and its paraphrases are one group; the paraphrases inherit the labels, so they are not independent evidence.
- MedlinePlus only, English only, US-centric consumer text.

## Grades

- **2**: the topic's main subject answers the question.
- **1**: related, or answers part of it, but is not the main answer.
- **0**: different subject, or only shares words.

If you would not send a friend to this page for this question, choose 0. Judge the page, not how it was ranked.

## Writing rules

- Write the question a worried layperson might ask, in everyday words. Do not copy the topic title (the tool warns when you do).
- One concrete question per topic. Add a paraphrase for about half of the topics: same need, different words, not a rewording of a few terms.
- Skip a sampled topic that does not suit a question (for example a resource list). Do not pick topics yourself.

## Time plan (about 3 hours)

| Step | Time |
|---|---|
| Write 40 questions (about 20 paraphrases) | 60 min |
| Judge the pool (at most 6 pairs per question, about 240) | 60 min |
| Re-judge 20% after at least 3 days | 15 min |
| Commands, checks, reading the report | 30 min |

## Commands (Windows PowerShell, repo root, stack running and corpus ingested)

1. Sample topics (reproducible; same seed gives the same sample on the same corpus):

```
docker compose exec api python -m app.cli sample-topics --n 40 --seed 20261118 --out work/topics_sample.json
```

The file appears in `ml\evaluation\data\work\` on your computer.

2. Open `ml\evaluation\retrieval\annotate.html` in Chrome (double-click). In **Write questions**, load `topics_sample.json`, write your questions, then **Export queries_raw.json**. Move the downloaded file into `ml\evaluation\data\work\`.

3. Build the benchmark files and check them:

```
python -m ml.evaluation.retrieval.build_queries --raw ml\evaluation\data\work\queries_raw.json --topics ml\evaluation\data\work\topics_sample.json --out-dir ml\evaluation\data
```

4. Run both systems:

```
docker compose exec api python -m app.cli retrieval-run --queries queries.jsonl --system fts_and --k 10 --out runs/fts_and.json
docker compose exec api python -m app.cli retrieval-run --queries queries.jsonl --system fts_or --k 10 --out runs/fts_or.json
```

5. Build the judging pool:

```
python -m ml.evaluation.retrieval.make_pool --queries ml\evaluation\data\queries.jsonl --qrels ml\evaluation\data\qrels.jsonl --runs ml\evaluation\data\runs\fts_and.json ml\evaluation\data\runs\fts_or.json --per-system 3 --max-per-group 6 --out ml\evaluation\data\work\pool.json
```

6. In the tool, open **Judge results**, load `pool.json`, press 0, 1 or 2 for each pair, then **Export judgments.json** into `ml\evaluation\data\work\`. Merge:

```
python -m ml.evaluation.retrieval.merge_judgments --judgments ml\evaluation\data\work\judgments.json --qrels ml\evaluation\data\qrels.jsonl --queries ml\evaluation\data\queries.jsonl
```

7. Baseline report:

```
python -m ml.evaluation.retrieval.evaluate --queries ml\evaluation\data\queries.jsonl --qrels ml\evaluation\data\qrels.jsonl --runs ml\evaluation\data\runs\fts_and.json ml\evaluation\data\runs\fts_or.json --out-dir ml\evaluation\results\fts_baseline
```

8. At least 3 days later, re-judge 20% blind, then merge to get test-retest agreement:

```
python -m ml.evaluation.retrieval.make_pool --queries ml\evaluation\data\queries.jsonl --qrels ml\evaluation\data\qrels.jsonl --runs ml\evaluation\data\runs\fts_and.json ml\evaluation\data\runs\fts_or.json --retest-fraction 0.2 --out ml\evaluation\data\work\pool_retest.json
```

Judge `pool_retest.json` in the tool, export to `judgments_retest.json`, and run `merge_judgments` on it with `--agreement-out ml\evaluation\data\agreement.json`.

## Metrics

Per query, document level: Recall@k, Precision@k, MRR@k, nDCG@k (linear gain, log2 discount), judged fraction, and latency. Means carry 95% **cluster bootstrap** intervals that resample whole base questions (a question and its paraphrase stay together). System comparisons use a paired cluster bootstrap. Queries with no relevant document are excluded from metric means.

## Splits and leakage checks

Whole question groups go to dev or test, deterministically from a seed, so paraphrases never straddle the split. `build_queries` stops on structural problems and warns about near-duplicate questions across groups, paraphrases that barely differ, and questions that copy the topic title. Relevant documents shared by dev and test are reported as an informational leakage indicator.
