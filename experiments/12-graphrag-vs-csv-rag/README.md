# Experiment 12: GraphRAG vs. CSV RAG: A 20-Question Benchmark

> How many bachelor's degrees in Computer Science (CIP 11.0701) did the institution with the largest fall 2024 enrollment confer in 2023-24? IPEDS says 1,096, at Western Governors University.

To answer that, you need two rows: one that says which school is largest, and one that holds its CS bachelor's count. A search over CSV rows found the second and missed the first. A query over a graph found both, because it never had to pick which rows to read.

This experiment asks 20 questions with known answers about the 45 colleges in the IPEDS 2024 dataset, three ways:

- **A. CSV RAG.** A BM25 search retrieves 20 CSV rows for the question, and an LLM answers from those rows.
- **B. Text-to-SPARQL.** An LLM sees the RDF graph's schema and writes a SPARQL query. The harness runs it on Oxigraph.
- **C. Text-to-Cypher.** An LLM sees the property graph's schema and writes a Cypher query. The harness runs it on Kùzu.

Every answer is scored against a gold answer computed from the CSVs, and every miss gets a failure label.

**The answer:** the graph conditions scored 20 of 20 (SPARQL) and 19 of 20 (Cypher). CSV RAG scored 10 of 20. All three got every single-value lookup right. CSV RAG lost on the questions that need many rows (filters, counts, sums, joins), and it lost the same way every time: retrieval didn't bring the rows. The model never made a number up. In 9 of its 10 misses it said the rows weren't enough and declined to answer. The one Cypher miss was a Neo4j function that Kùzu doesn't have. This is one model, one run and 20 questions, so read it as an illustration, not a general result.

[![Scoreboard of 20 questions by type for the three conditions](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/12-graphrag-vs-csv-rag/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/12-graphrag-vs-csv-rag/viz/)** to pick any question and see the gold answer, each condition's answer, the SPARQL and Cypher the model wrote, what the query returned, the model's own notes, and for CSV RAG how many of the needed rows retrieval found. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## The three conditions

All three prompts share the same dataset notes (what year each figure covers, that rates are 0-100, that a blank means "not reported," the award-level codes) and the same column descriptions from the data dictionary. The conditions differ in what the model works with, not in how well the data is documented. One example prompt per condition is in [`output/sample/prompts/`](output/sample/prompts/) (question q09).

| Condition | What the model sees | What it returns | Prompt size |
|---|---|---|---|
| A. CSV RAG | 20 retrieved CSV rows as "column: value" text, plus the column descriptions | the answer | 47-54 KB |
| B. Text-to-SPARQL | the RDF schema (every property, its type and CSV source) and example triples | one SPARQL query | about 49 KB |
| C. Text-to-Cypher | the property graph schema and an example path | one Cypher query | about 46 KB |

**The CSV retriever** ([`retriever.py`](retriever.py)) is the plain first version most teams build: one chunk per CSV row, Okapi BM25 (k1 = 1.5, b = 0.75) written out in the file, no embeddings, no reranking, no query rewriting. It searches the 225 per-institution rows and the 8,034 program rows separately and keeps the top 8 and top 12.

**The graphs** are built by [`build.py`](build.py) from the same CSVs. The RDF graph has 112,368 triples in Oxigraph. The property graph in Kùzu has 45 `Institution` nodes, 8,034 `Offering` nodes (one per program row) and 38 `CipFamily` nodes. For B and C the model never sees the data and cannot run its query. The score is whatever the query returns when the harness runs it.

**The questions** ([`questions.json`](questions.json)) cover eight types: 3 single lookups, 2 filters, 2 aggregates, 3 multi-hop joins, 2 comparisons, 3 negation or missing-data questions (2 have no value in the data, and the right answer is null), 2 unit or percent traps, and 3 award-level or CIP-code traps. [`gold.py`](gold.py) computes the gold answers in plain Python and lists known wrong answers for some questions (for example, undergraduate online share instead of all students), so a miss can be labeled "wrong field" or "misread code."

## Results

Full tables are in [`output/results.md`](output/results.md); every answer, query, returned row and label is in [`output/results.json`](output/results.json).

| Condition | Correct |
|---|---:|
| A. CSV RAG (BM25 rows in context) | 10 / 20 |
| B. Text-to-SPARQL (RDF graph) | 20 / 20 |
| C. Text-to-Cypher (property graph) | 19 / 20 |

By question type:

| Type | CSV RAG | SPARQL | Cypher |
|---|---:|---:|---:|
| Single lookup | 3 / 3 | 3 / 3 | 3 / 3 |
| Filter | 0 / 2 | 2 / 2 | 2 / 2 |
| Aggregate | 0 / 2 | 2 / 2 | 2 / 2 |
| Multi-hop join | 0 / 3 | 3 / 3 | 3 / 3 |
| Comparison | 1 / 2 | 2 / 2 | 2 / 2 |
| Negation / missing data | 2 / 3 | 3 / 3 | 3 / 3 |
| Unit / percent trap | 2 / 2 | 2 / 2 | 1 / 2 |
| Award-level / CIP trap | 2 / 3 | 3 / 3 | 3 / 3 |

Failures by label: CSV RAG had 9 "no answer" and 1 "unclassified" (q04, a partial list). Cypher had 1 "query error." No condition produced a wrong join, a wrong field, a misread code or an invented value.

All three conditions handled both questions whose honest answer is "the data has no value" (q13, q14): CSV RAG answered null, and every graph query returned either no rows or a null value. All three halved East Los Angeles College's annual tuition for the per-semester question (q17), and all three computed Ohio State's graduate share correctly for q16, though the Cypher version never ran (see below).

## Where CSV RAG goes wrong

**Retrieval decides the score.** For each question, `gold.py` lists the CSV rows a correct answer depends on, and `prompts.py` records how many of them BM25 put in the prompt. CSV RAG was right on all 10 questions where retrieval found every needed row, and wrong on all 9 where it found only some or none.

| Q | Rows needed | Rows retrieved | CSV RAG |
|---|---:|---:|---|
| q04 Utah schools | 3 | 2 | wrong |
| q05 90%+ online | 6 | 0 | wrong |
| q07 open-admission count | 16 | 0 | wrong |
| q08 best grad rate among online CIP 51 master's | 57 | 0 | wrong |
| q09 CS bachelor's at the largest school | 2 | 1 | wrong |
| q10 most master's among religious schools | 6 | 2 | wrong |
| q11 NYU vs. USC admit rate | 2 | 0 | wrong |
| q15 4-year schools without housing | 8 | 3 | wrong |
| q18 Howard doctorates | 40 | 8 | wrong |

The tenth miss, q06, sums bachelor's degrees over 2,572 program rows. No top-20 retrieval can hold that, so no rows are listed for it. The other 10 questions (q01-q03, q12-q14, q16, q17, q19, q20) needed 1 to 12 rows, retrieval found all of them, and the model got all 10 right.

**The model said so when it didn't have the rows.** In 9 of the 10 misses it answered null and its notes named what was missing. For q09: "Row [4] gives enroll_total for only one school (Mayo Clinic, 1,439), so the retrieved rows can't show which of the 45 institutions had the largest fall 2024 total enrollment." For q18 it added up the 8 Howard doctorate rows it had (435) and still declined, because it could see the research doctorates were missing. The tenth miss, q04, listed the 2 Utah schools it was given and noted that "another Utah school in the dataset could be missing from this context." Western Governors University was. Zero answers contained a value that wasn't in the retrieved rows.

That's a better failure than a confident wrong number, but it's still a failure. A user asking "which schools are in Utah?" gets two of three.

**Some questions only look easy.** q11 asks which of two named schools had the lower admission rate. BM25 found rows for both schools, but from the wrong files (institutions, outcomes, programs) and not the admissions rows that hold the rate.

## Where the graph queries go wrong

**One Cypher query used a Neo4j function.** For q16 the model wrote:

```cypher
MATCH (i:Institution) WHERE i.name = 'Ohio State University-Main Campus'
RETURN round(toFloat(i.enrollGrad) * 100.0 / toFloat(i.enrollTotal), 1) AS grad_share_pct
```

Kùzu replied "Catalog exception: function TOFLOAT does not exist." Kùzu casts with `CAST(x AS DOUBLE)`; `toFloat()` is Neo4j's. The prompt said the engine was Kùzu 0.11, and the logic is correct, so this is dialect drift, not a modeling error. Every Cypher-family database has a slightly different function list, and the model defaults to the most common one. The SPARQL version of the same question ran and returned 23.8.

**The SPARQL prompt had a typo, and the model worked around it.** After the run, reading the transcripts showed a flaw in the harness: the RDF schema lists the 6-digit CIP code on an offering as `kgn:cipcode`, which is what the graph uses, but the example triples in the same prompt spell it `kgn:cipCode`. The two SPARQL queries that filter on a 6-digit code (q09 and q20) matched either spelling, and q09's notes say why. Both were scored correct. A model that trusted the example alone would have gotten no rows. The prompts were left as they were run; the flaw made condition B harder, not easier.

## What this does and doesn't show

**Why the graphs win here.** Most of these questions need filtering or aggregation over many rows: every school in a state, every open-admission school, every Howard doctorate row. Top-k row retrieval can't fit those rows into a prompt, and a query never has to. Queries also execute exactly, so the arithmetic is the database's, not the model's. On questions that need one or two rows that a search can find, CSV RAG was as accurate as the graphs (3 of 3 lookups for all three conditions).

**What wasn't tested.** The fair comparison for many teams is not "retrieved rows vs. graph" but "SQL or pandas over the full table vs. graph." A condition that let the model write SQL against the CSVs would likely close much of this gap, because it gets the same exact execution. That condition wasn't run. Neither were embeddings, reranking, larger top-k or retrieval tuned per question.

**What it means for content.** If you want LLMs to answer questions about your data correctly, the useful line here isn't "graph vs. CSV." It's "can the system compute over all the rows, or only read the few it retrieved?" A graph with a published schema is one way to give it the first. Clean, well-documented tables behind a query interface are another.

## Method

- **No LLM API was available.** Each of the 60 answers came from a separate, fresh Claude sub-agent (model id `claude-opus-5-5`) run on 2026-11-29. Each one was told to Read exactly one prompt file and Write its JSON reply, with no other tools. Every answerer made exactly 2 tool calls (read and write), except CSV RAG q16, which made 3. All 60 used the same model and the same instructions. The gold answers were on the same disk while the answerers ran; the tool-call counts (one read of the prompt file, one write of the answer) are the evidence that no answerer opened them.
- **One sample per question.** No question was asked twice, so there's no variance estimate. A rerun could move a borderline question either way.
- **The same model family designed the test.** Claude also wrote the questions, the gold computation and this harness in an earlier step. That could bias the result in either direction: questions that suit how the model writes queries, or traps it already knows to look for. One model, one run and 20 questions is a small sample.
- **Raw replies are in [`answers/`](answers/)**, one file per question per condition, exactly as written. Nothing was edited, and no failure label was overridden.
- **Scoring rules** are in [`gold.json`](gold.json) (`tolerance_rules`) and at the top of [`run.py`](run.py). Numbers must match within a per-question tolerance (0.5 for counts, dollars and scores; 0.05 or 0.06 for one-decimal percents). Lists must match the gold set exactly. Null gold is correct only for null, or for a query that returns no value. For B and C, the model's own `answer` field is ignored.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/12-graphrag-vs-csv-rag
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # about 1 s: RDF store and property graph in .work/, schema text in schema/
python run.py     # about 11 s: runs the 40 queries, scores all 60 answers, writes output/results.*
python viz.py     # builds viz/index.html
```

`run.py` needs the 60 prompt files to check CSV RAG answers against the retrieved rows. They're about 3 MB, so they aren't committed: `run.py` regenerates them into `.work/prompts/` if `prompts/` is missing. `python prompts.py` writes all 60 to `prompts/`, byte for byte identical to the ones the answerers read (checked by diffing before the folder was removed). It also fails if a SPARQL or Cypher prompt contains a gold value or a gold institution name outside the question. `python gold.py` recomputes the gold answers; `run.py` stops if they no longer match the CSVs.

**To rerun the answerers** with another model, run `python prompts.py`, give each file in `prompts/<condition>/` to a fresh session with no tools, files or web, and save its raw reply as `answers/<condition>/qNN.json` (Markdown fences and text around the JSON are tolerated). A single `answers/<condition>.json` array works too. Then run `python run.py --require-all`. To correct an automatic failure label after reading a transcript, add `answers/failure-overrides.json`, for example `{"text-to-cypher": {"q09": "wrong join"}}`. Allowed labels: wrong join, wrong field, misread code, invented value, no answer, query error, unclassified.

## How it works

- **`gold.py`** defines the 20 questions and computes each gold answer, its tolerance, the CSV rows it depends on and known wrong answers. It writes `questions.json` and `gold.json`.
- **`build.py`** loads the six CSVs, builds the RDF store (Oxigraph) and the property graph (Kùzu) in `.work/`, and writes the schema text the prompts embed (`schema/`).
- **`retriever.py`** is condition A's BM25 retriever.
- **`prompts.py`** writes the 60 prompts and `output/retrieval.json` (which needed rows retrieval found), and runs the leak check.
- **`run.py`** reads the answers, runs each SPARQL and Cypher query in its own read-only process with a 30 s timeout, scores everything, labels failures and writes `output/results.md` and `output/results.json`.
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Engines.** Oxigraph 0.5.13 (SPARQL 1.1) and Kùzu 0.11.3 (Cypher). Kùzu's developers stopped work on the project in October 2025, and 0.11.3 is its final release. It still installs and runs this experiment.
- **Failure labels are heuristic.** The q04 partial list is labeled "unclassified" because none of the categories fit a list that's correct but incomplete. It's a retrieval miss.
- **q03 looks wrong and isn't.** University of Phoenix-Arizona's student-to-faculty ratio is 147 in IPEDS. All three conditions returned 147.
- **Award levels** follow IPEDS AWLEVEL: 5 is bachelor's, 7 master's, 17, 18 and 19 the three doctor's levels.

## Data

NCES IPEDS, 2024 collection year, through all six CSVs of the dataset (institutions, cost-aid, admissions-enrollment, offerings, outcomes, programs). Those are built from HD2024, IC2024, COST1_2024, ADM2024, EF2024A, EF2024A_DIST, EF2024D, GR2024, GR200_24, SFA2324, C2024_A and C2024DEP. See the dataset [README](../../data/README.md) for sources, sampling and known gaps.
