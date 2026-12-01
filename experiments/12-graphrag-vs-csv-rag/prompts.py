"""Write one prompt file per question per condition, for the answerer agents.

  prompts/csv-rag/qNN.md          A: retrieved CSV rows + question; answer from context only
  prompts/text-to-sparql/qNN.md   B: RDF schema + example triples + question; return SPARQL
  prompts/text-to-cypher/qNN.md   C: property graph schema + example + question; return Cypher

All three share the same dataset notes and the same column descriptions (from
data/data-dictionary-v1.0.csv), so the conditions differ in what the model
gets to work with (retrieved rows vs. a queryable schema), not in how well
the data is documented.

Each prompt is self-contained: an answerer that sees only that file has
everything it is allowed to use. No prompt contains a gold answer except
where retrieval surfaced the supporting CSV row in condition A (that is the
point of retrieval). A leak check below fails the build if a B or C prompt
contains a gold value or gold institution name outside the question text.

Also writes output/retrieval.json: for each question, which of the CSV rows a
correct answer needs were retrieved for condition A (for diagnosis only; never
shown to the answerers).

Usage:
    python prompts.py        (run build.py and gold.py first)
"""

import json
import re
import shutil
from pathlib import Path

from retriever import K1, B, TOP_INST, TOP_PROG, Retriever

HERE = Path(__file__).resolve().parent
PROMPTS = HERE / "prompts"
OUT = HERE / "output"
SCHEMA_DIR = HERE / "schema"
CONDITIONS = ["csv-rag", "text-to-sparql", "text-to-cypher"]

AWARD_LEVELS = [
    (20, "Certificate of less than 12 weeks"), (21, "Certificate of at least 12 weeks but less than 1 year"),
    (2, "Certificate of at least 1 but less than 2 academic years"), (3, "Associate's degree"),
    (4, "Certificate of at least 2 but less than 4 academic years"), (5, "Bachelor's degree"),
    (6, "Postbaccalaureate certificate"), (7, "Master's degree"), (8, "Post-master's certificate"),
    (17, "Doctor's degree - research/scholarship"), (18, "Doctor's degree - professional practice"),
    (19, "Doctor's degree - other"),
]

DATASET_NOTES = """## About the data

IPEDS 2024 GEO Audit Test Dataset v1.0: 45 US colleges and universities, built from NCES IPEDS 2024 data files.

- Admissions and enrollment are fall 2024. Published charges (tuition, fees) are for the 2024-25 academic year and are annual figures. Completions (degrees and certificates conferred) are for July 1, 2023 to June 30, 2024 ("2023-24") and count first majors only.
- One programs record = one institution x one 6-digit CIP code x one award level. Its completions total (CSV column `completions_total`) is the number of awards conferred at that award level in that CIP code. The 2-digit CIP family is the first two digits of the CIP code (with leading zero, e.g. "09"). 6-digit CIP titles are not in the data.
- Rates and shares are percents on a 0-100 scale (89.9 means 89.9%). Dollars are nominal US dollars.
- A blank (missing) value means IPEDS has no value: not reported or not applicable. It is not zero.
- Yes/No flags are "Yes"/"No" in the CSVs and booleans (true/false) in the graphs.

Award levels (code: label):

""" + "\n".join(f"- {c}: {label}" for c, label in AWARD_LEVELS) + "\n"


def format_block(cond, q):
    if cond == "csv-rag":
        example = '{"id": "%s", "answer": <your answer>, "notes": "<one or two sentences: which rows and columns you used, or why the context is not enough>"}' % q["id"]
    else:
        example = ('{"id": "%s", "answer": null, "query": "<your %s query as one string>", '
                   '"notes": "<one or two sentences on how the query answers the question>"}'
                   % (q["id"], "SPARQL" if cond == "text-to-sparql" else "Cypher"))
    return f"""## Output format

Reply with exactly one JSON object and nothing else (no Markdown fences, no prose before or after):

{example}

- `id` must be "{q['id']}".
""" + ("""- `answer` must be """ + q["answer_format"] + """.
- `notes` is free text; it is not scored.
""" if cond == "csv-rag" else """- `answer` must be null. You cannot run the query; the benchmark harness runs it and scores what it returns.
- `query` is required. Escape quotes and newlines so the whole reply is valid JSON.
- `notes` is free text; it is not scored.
""")


def result_shape(q, lang):
    name = "schema:name" if lang == "SPARQL" else "the Institution's `name` property"
    if q["answer_type"] == "number":
        return ("Return exactly one row whose first column is the numeric answer. If the data has no value for "
                "what is asked, the query should return no rows, or one row with an unbound/null first column.")
    if q["answer_type"] == "entity":
        return (f"Return one row whose first column is the institution's name ({name}). "
                "If no institution qualifies, return no rows.")
    return (f"Return one row per qualifying institution, with the institution's name ({name}) in the first "
            "column and no duplicate rows. If none qualify, return no rows.")


def prompt_a(q, hits, columns):
    ctx = "\n\n".join(f"[{i + 1}] {text}" for i, (_, _, text) in enumerate(hits))
    return f"""# Question {q['id']}: answer from retrieved CSV rows

You are answering a question about a dataset of 45 US colleges and universities. A search step has already retrieved the {len(hits)} CSV rows below as context. You do not have access to anything else: no files, no tools, no web, no other rows.

Rules:
- Answer only from the retrieved rows and the notes in this prompt. Do not use outside knowledge, even if you think you know the answer.
- If the retrieved rows do not contain what you need to answer, say so: answer null and explain in `notes`. Do not guess.
- Do any arithmetic yourself, carefully.

{DATASET_NOTES}
{columns}
## Retrieved rows

Each row is one CSV row written as "column: value" pairs; "(blank)" is an empty cell.

{ctx}

## Question

{q['question']}

{format_block('csv-rag', q)}"""


def prompt_graph(q, cond, schema):
    lang = "SPARQL" if cond == "text-to-sparql" else "Cypher"
    engine = ("Oxigraph 0.5 (SPARQL 1.1 query language; read-only)" if lang == "SPARQL"
              else "Kuzu 0.11 (Cypher; read-only)")
    return f"""# Question {q['id']}: write a {lang} query

You are answering a question about a dataset of 45 US colleges and universities by writing one {lang} query against a graph built from it. The graph's schema is described below. The benchmark harness will run your query on {engine} and score the rows it returns. You cannot run queries or see any data beyond the examples here. Use only this prompt: no files, no tools, no web.

Rules:
- Write a single read-only {lang} query.
- {result_shape(q, lang)}
- Compute the answer inside the query (filters, joins, sums, differences, rounding) when the question needs it.
- Do not hard-code values you do not know from this prompt.

{DATASET_NOTES}
{schema}
## Question

{q['question']}

{format_block(cond, q)}"""


# ---------------------------------------------------------------------------
# Leak check (B and C): no gold value or gold name outside the question text
# ---------------------------------------------------------------------------

def num_forms(v):
    if v is None or isinstance(v, (list, dict)):
        return []
    v = float(v)
    forms = {repr(v)}
    if v == int(v):
        forms |= {str(int(v)), f"{int(v):,}"}
    else:
        forms |= {f"{v:.1f}", f"{v:.2f}"}
    return sorted(forms)


def leaks(text, question, gold):
    body = text.replace(question, "")
    found = []
    a = gold["answer"]
    names = []
    if isinstance(a, dict):
        names = [a["name"]]
    elif isinstance(a, list):
        names = [e["name"] for e in a]
    for n in names:
        if n in body:
            found.append(n)
    for f in num_forms(a):
        # numbers below 100 occur everywhere (codes, counts in the notes); only check bigger ones
        if abs(float(a)) >= 100 and re.search(rf"(?<![\d.]){re.escape(f)}(?![\d])", body):
            found.append(f)
    return found


def main():
    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    gold = {g["id"]: g for g in json.loads((HERE / "gold.json").read_text(encoding="utf-8"))["gold"]}
    rdf = (SCHEMA_DIR / "rdf-schema.md").read_text(encoding="utf-8")
    pg = (SCHEMA_DIR / "pg-schema.md").read_text(encoding="utf-8")
    columns = (SCHEMA_DIR / "csv-columns.md").read_text(encoding="utf-8")
    retr = Retriever()

    if PROMPTS.exists():
        shutil.rmtree(PROMPTS)
    for c in CONDITIONS:
        (PROMPTS / c).mkdir(parents=True)
    OUT.mkdir(exist_ok=True)

    retrieval, sizes, problems = {}, {c: [] for c in CONDITIONS}, []
    for q in questions:
        hits = retr.retrieve(q["question"])
        ids = [h[0] for h in hits]
        ev = gold[q["id"]]["evidence_chunks"]
        found = [e for e in ev if any(alt in ids for alt in e.split("|"))]
        retrieval[q["id"]] = {"retrieved": [{"chunk": cid, "score": round(s, 3)} for cid, s, _ in hits],
                              "evidence_needed": len(ev), "evidence_retrieved": len(found),
                              "evidence_missing": [e for e in ev if e not in found]}
        texts = {"csv-rag": prompt_a(q, hits, columns),
                 "text-to-sparql": prompt_graph(q, "text-to-sparql", rdf),
                 "text-to-cypher": prompt_graph(q, "text-to-cypher", pg)}
        for c, t in texts.items():
            (PROMPTS / c / f"{q['id']}.md").write_text(t, encoding="utf-8")
            sizes[c].append(len(t.encode("utf-8")))
            if c != "csv-rag":
                bad = leaks(t, q["question"], gold[q["id"]])
                if bad:
                    problems.append(f"{c}/{q['id']}: {bad}")

    meta = {"retriever": {"method": "Okapi BM25", "k1": K1, "b": B, "top_institution_rows": TOP_INST,
                          "top_programs_rows": TOP_PROG, "chunks": {"per_institution": retr.n_inst,
                                                                    "programs": retr.n_prog}},
            "questions": retrieval}
    (OUT / "retrieval.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    for c in CONDITIONS:
        s = sizes[c]
        print(f"{c:15} {len(s)} prompts, {min(s) / 1000:.1f}-{max(s) / 1000:.1f} KB "
              f"(about {min(s) // 4000}k-{max(s) // 4000}k tokens)")
    hit = sum(1 for r in retrieval.values() if r["evidence_needed"] and r["evidence_retrieved"] == r["evidence_needed"])
    need = sum(1 for r in retrieval.values() if r["evidence_needed"])
    print(f"CSV retriever found every needed row for {hit} of {need} questions with listed evidence")
    if problems:
        raise SystemExit("LEAK CHECK FAILED:\n  " + "\n  ".join(problems))
    print("Leak check passed: no gold value or name in any SPARQL/Cypher prompt outside the question")


if __name__ == "__main__":
    main()
