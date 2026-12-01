"""Score the three conditions against the gold answers.

Reads the answerers' replies, runs the SPARQL and Cypher queries against the
stores build.py made, scores every answer against gold.json, labels each
failure, and writes output/results.md and output/results.json.

Answers (produced by the answerer agents, one JSON object per question):

    answers/csv-rag.json            a JSON array of objects, or
    answers/csv-rag/q01.json ...    one file per question (raw replies are fine:
                                    Markdown fences or text around the JSON
                                    object are stripped)
    answers/text-to-sparql.json  or  answers/text-to-sparql/qNN.json
    answers/text-to-cypher.json  or  answers/text-to-cypher/qNN.json

Optional: answers/failure-overrides.json, {"<condition>": {"qNN": "<category>"}},
to replace an automatic failure label after reading the transcript.

Scoring (see gold.json "tolerance_rules"):
  number       |answer - gold| <= the question's absolute tolerance
  null gold    correct only if the answer is null / "not reported" (A), or the
               query returns no rows or a null first cell (B, C)
  entity       name (case, punctuation, spacing ignored), UNITID or IRI matches
  entity_list  exact set match; precision and recall reported too
For B and C the score is for what the query returns when run, not for the
model's own "answer" field.

Failure labels, assigned in this order:
  query error     the query did not parse or run (B, C), or timed out
  no answer       no reply / no query for the question
  unclassified    the answer could not be parsed as the expected type
  no answer       null / empty answer or empty result when gold has a value
  invented value  a value where gold is null
  <distractor>    the answer equals a known wrong answer computed in gold.py:
                  wrong field, misread code or wrong join
  invented value  (A only) a number or institution that appears nowhere in
                  the retrieved rows, for questions whose answer is read
                  from a row rather than computed
  unclassified    none of the above; read the transcript and override
The heuristics are a first pass. Read the transcripts before publishing.

Usage:
    python run.py
    python run.py --answers-dir .work/dummy --out .work/dummy-out   (pipeline test)
"""

import argparse
import json
import multiprocessing as mp
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build import ID, WORK, build  # noqa: E402
import gold as goldmod  # noqa: E402

CONDITIONS = ["csv-rag", "text-to-sparql", "text-to-cypher"]
LABELS = {"csv-rag": "A. CSV RAG (BM25 rows in context)",
          "text-to-sparql": "B. Text-to-SPARQL (RDF graph)",
          "text-to-cypher": "C. Text-to-Cypher (property graph)"}
CATEGORIES = ["wrong join", "wrong field", "misread code", "invented value", "no answer",
              "query error", "unclassified"]
TIMEOUT_S = 30
MAX_ROWS = 1000
NULL_WORDS = {"", "null", "none", "n/a", "na", "not reported", "not available", "unknown",
              "not applicable", "no data", "missing"}


# ---------------------------------------------------------------------------
# Reading answers
# ---------------------------------------------------------------------------

def parse_obj(text):
    """A JSON object from a raw reply: tolerate fences and text around it."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.M)
    i, j = text.find("{"), text.rfind("}")
    if i >= 0 and j > i:
        return json.loads(text[i:j + 1])
    raise ValueError("no JSON object found")


def load_answers(adir, cond):
    """{qid: reply dict}, plus a list of problems. None if no answers exist."""
    out, problems = {}, []
    single, folder = adir / f"{cond}.json", adir / cond
    items = []
    if single.exists():
        data = json.loads(single.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "answers" in data:
            data = data["answers"]
        if isinstance(data, dict):
            data = [dict(v, id=k) if isinstance(v, dict) else v for k, v in data.items()]
        items = [(str(single), d) for d in data]
    elif folder.is_dir():
        for p in sorted(folder.glob("q*.*")):
            try:
                items.append((str(p), parse_obj(p.read_text(encoding="utf-8"))))
            except (ValueError, json.JSONDecodeError) as e:
                problems.append(f"{p.name}: unparseable ({e})")
                out[p.stem] = {"id": p.stem, "_unparseable": True}
    else:
        return None, []
    for src, d in items:
        if not isinstance(d, dict) or "id" not in d:
            problems.append(f"{src}: entry without an id")
            continue
        qid = str(d["id"]).lower()
        if re.fullmatch(r"q?\d{1,2}", qid):
            qid = f"q{int(qid.lstrip('q')):02d}"
        out[qid] = d
    return out, problems


# ---------------------------------------------------------------------------
# Running queries (each in a fresh process, read-only, with a timeout)
# ---------------------------------------------------------------------------

def _sparql_value(t):
    if t is None:
        return None
    cls = type(t).__name__
    if cls == "NamedNode":
        return t.value
    if cls == "BlankNode":
        return "_:" + t.value
    dt = t.datatype.value.rsplit("#", 1)[-1] if t.datatype is not None else "string"
    v = t.value
    try:
        if dt in ("integer", "int", "long", "short", "nonNegativeInteger", "positiveInteger"):
            return int(v)
        if dt in ("decimal", "double", "float"):
            return float(v)
        if dt == "boolean":
            return v == "true"
    except ValueError:
        pass
    return v


def _worker(lang, query, conn):
    try:
        rows = []
        if lang == "sparql":
            import pyoxigraph as ox
            store = ox.Store.read_only(str(WORK / "oxigraph"))
            res = store.query(query)
            if isinstance(res, bool) or type(res).__name__ == "QueryBoolean":
                rows = [[bool(res)]]
            elif type(res).__name__ == "QueryTriples":
                rows = [[_sparql_value(t.subject), _sparql_value(t.predicate), _sparql_value(t.object)]
                        for t in res][:MAX_ROWS]
            else:
                for sol in res:
                    rows.append([_sparql_value(sol[i]) for i in range(len(res.variables))])
                    if len(rows) >= MAX_ROWS:
                        break
        else:
            import kuzu
            db = kuzu.Database(str(WORK / "kuzu"), read_only=True)
            con = kuzu.Connection(db)
            con.set_query_timeout(TIMEOUT_S * 1000)
            res = con.execute(query)
            if isinstance(res, list):  # several statements: keep the last result
                res = res[-1]
            while res.has_next() and len(rows) < MAX_ROWS:
                rows.append([float(v) if type(v).__name__ == "Decimal" else v for v in res.get_next()])
        conn.send(("ok", json.loads(json.dumps(rows, default=str))))
    except Exception as e:  # any parse or runtime error is the model's query error
        conn.send(("error", f"{type(e).__name__}: {e}"))


def execute(lang, query):
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_worker, args=(lang, query, child))
    t0 = time.perf_counter()
    p.start()
    if parent.poll(TIMEOUT_S + 5):
        status, payload = parent.recv()
    else:
        status, payload = "error", f"timeout after {TIMEOUT_S} s"
    p.join(5)
    if p.is_alive():
        p.kill()
    return status, payload, round(time.perf_counter() - t0, 3)


# ---------------------------------------------------------------------------
# Normalizing and scoring
# ---------------------------------------------------------------------------

def norm_name(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


class Resolver:
    def __init__(self, institutions):
        self.by_name = {norm_name(i["name"]): i["UNITID"] for i in institutions}
        self.ids = {i["UNITID"] for i in institutions}

    def __call__(self, v):
        if v is None:
            return None
        s = str(v).strip()
        m = re.search(re.escape(ID) + r"(\d+)$", s) or re.fullmatch(r"(\d{6})", s)
        if m and m.group(1) in self.ids:
            return m.group(1)
        return self.by_name.get(norm_name(s), "?" + s)


def to_number(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return "unparseable"
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower()
    if s in NULL_WORDS:
        return None
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+", s)
    return float(m.group(0).replace(",", "")) if m else "unparseable"


def is_null(v):
    return v is None or (isinstance(v, str) and v.strip().lower() in NULL_WORDS) or v == []


def extract(cond, reply, qtype, resolve):
    """(value, note) from a reply (A) or from executed rows (B, C)."""
    if cond == "csv-rag":
        a = reply.get("answer")
        if qtype == "number":
            return (None, None) if is_null(a) else (to_number(a), None)
        if qtype == "entity":
            return (None, None) if is_null(a) else (resolve(a), None)
        if is_null(a):
            return [], None
        if isinstance(a, str):
            try:
                a = json.loads(a)
            except json.JSONDecodeError:
                a = [x for x in re.split(r"[;\n]", a) if x.strip()]
        return sorted({resolve(x) for x in (a if isinstance(a, list) else [a])}), None
    rows = reply["_rows"]
    if qtype == "number":
        if not rows or not rows[0]:
            return None, None
        note = f"{len(rows)} rows returned; first row used" if len(rows) > 1 else None
        return to_number(rows[0][0]), note
    if qtype == "entity":
        if not rows or not rows[0] or rows[0][0] is None:
            return None, None
        note = f"{len(rows)} rows returned; first row used" if len(rows) > 1 else None
        return resolve(rows[0][0]), note
    return sorted({resolve(r[0]) for r in rows if r and r[0] is not None}), None


def matches(qtype, value, target, tol):
    if target is None:
        return value is None
    if value is None or value == "unparseable":
        return False
    if qtype == "number":
        return isinstance(value, float) and abs(value - float(target)) <= tol
    if qtype == "entity":
        return value == target["unitid"]
    return set(value) == {e["unitid"] for e in target}


def context_numbers(text):
    """Numbers that appear as cell values ("column: value") in the retrieved rows."""
    vals = re.findall(r":\s*([^;|\n]*)", text)
    return [float(v) for v in (x.strip() for x in vals) if re.fullmatch(r"-?\d+(?:\.\d+)?", v)]


def categorize(cond, g, value, reply, prompt_text, names):
    qtype = g["answer_type"]
    if cond != "csv-rag" and reply.get("_status") == "error":
        return "query error", reply.get("_error")
    if cond != "csv-rag" and reply.get("_status") == "missing":
        return "no answer", "no query given"
    if value == "unparseable":
        return "unclassified", "answer could not be parsed as the expected type"
    if g["answer"] is not None and (value is None or value == []):
        return "no answer", "null or empty answer"
    if g["answer"] is None and value not in (None, []):
        return "invented value", "a value where the data has none"
    for d in g["distractors"]:
        if matches(qtype, value, d["answer"], g["tolerance"] or 0):
            return d["category"], d["why"]
    if cond == "csv-rag" and not g["computed"]:
        ctx = prompt_text.split("## Retrieved rows", 1)[-1].split("## Question", 1)[0]
        if qtype == "number" and not any(abs(n - value) <= (g["tolerance"] or 0) for n in context_numbers(ctx)):
            return "invented value", "number not in the retrieved rows"
        if qtype in ("entity", "entity_list"):
            vals = [value] if qtype == "entity" else value
            if any(v.startswith("?") for v in vals):
                return "invented value", "institution name not in the dataset"
            missing = [names[v] for v in vals if names[v] not in ctx]
            if missing:
                return "invented value", "not in retrieved rows: " + ", ".join(missing)
    return "unclassified", None


def list_pr(value, target):
    if not isinstance(value, list) or not isinstance(target, list):
        return None
    got, want = set(value), {e["unitid"] for e in target}
    tp = len(got & want)
    return {"precision": round(tp / len(got), 3) if got else None, "recall": round(tp / len(want), 3) if want else None}


# ---------------------------------------------------------------------------

def show(v, names):
    if v is None:
        return "null"
    if isinstance(v, dict):
        return v["name"]
    if isinstance(v, list):
        return "; ".join(names.get(x["unitid"] if isinstance(x, dict) else x, str(x).lstrip("?")) for x in v) or "(none)"
    if isinstance(v, str):
        return names.get(v, v.lstrip("?"))
    return f"{v:,.4g}" if abs(v) < 1000 else f"{v:,.0f}" if float(v) == int(v) else f"{v:,.2f}"


def prompts_dir():
    """The 60 prompt files. prompts/ if present (after `python prompts.py`); otherwise
    regenerate them byte for byte into .work/prompts, since they are not committed."""
    if (HERE / "prompts").is_dir():
        return HERE / "prompts"
    target = WORK / "prompts"
    if not target.is_dir():
        import prompts as promptsmod
        print("prompts/ not found; regenerating the prompts in .work/prompts")
        promptsmod.PROMPTS = target
        promptsmod.main()
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--answers-dir", default=str(HERE / "answers"))
    ap.add_argument("--out", default=str(HERE / "output"))
    ap.add_argument("--require-all", action="store_true", help="exit 1 unless all three conditions have answers")
    args = ap.parse_args()
    adir, out = Path(args.answers_dir), Path(args.out)

    # 1. the answer key still matches the data
    questions, gold_now = goldmod.compute()
    saved = json.loads((HERE / "gold.json").read_text(encoding="utf-8"))["gold"]
    if json.loads(json.dumps(gold_now)) != saved:
        sys.exit("gold.json does not match the CSVs; rerun gold.py")
    gold = {g["id"]: g for g in saved}
    qtext = {q["id"]: q for q in questions}
    prompt_dir = prompts_dir()
    rp = HERE / "output" / "retrieval.json"  # written by prompts.py
    retrieval = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {"questions": {}}

    # 2. stores exist (build them if not)
    if not (WORK / "oxigraph").exists() or not (WORK / "kuzu").exists():
        print("Stores missing; running build.py")
        build()

    import csv
    with open(HERE.parent.parent / "data" / "institutions-v1.0.csv", newline="", encoding="utf-8") as f:
        insts = list(csv.DictReader(f))
    resolve = Resolver(insts)
    names = {i["UNITID"]: i["name"] for i in insts}
    overrides_p = adir / "failure-overrides.json"
    overrides = json.loads(overrides_p.read_text(encoding="utf-8")) if overrides_p.exists() else {}

    results = {"questions": questions, "conditions": {}, "missing_conditions": []}
    for cond in CONDITIONS:
        answers, problems = load_answers(adir, cond)
        if answers is None:
            results["missing_conditions"].append(cond)
            print(f"{cond:15} no answers found in {adir}")
            continue
        rows = []
        for q in questions:
            qid, g = q["id"], gold[q["id"]]
            reply = dict(answers.get(qid) or {"_missing": True})
            prompt_text = (prompt_dir / cond / f"{qid}.md").read_text(encoding="utf-8")
            rec = {"id": qid, "type": g["type"], "gold": g["answer"]}
            if cond != "csv-rag":
                qry = reply.get("query")
                if reply.get("_missing") or reply.get("_unparseable") or not qry or not str(qry).strip():
                    reply["_status"], reply["_rows"] = "missing", []
                else:
                    status, payload, secs = execute("sparql" if cond == "text-to-sparql" else "cypher", qry)
                    reply["_status"] = status
                    reply["_rows"] = payload if status == "ok" else []
                    reply["_error"] = payload if status == "error" else None
                    rec.update(query=qry, status=status, seconds=secs, error=reply["_error"],
                               rows_returned=len(reply["_rows"]), rows_sample=reply["_rows"][:10],
                               model_answer=reply.get("answer"))
            else:
                rec["model_answer"] = reply.get("answer")
                ev = retrieval["questions"].get(qid, {})
                rec["retrieval"] = {k: ev.get(k) for k in ("evidence_needed", "evidence_retrieved")}
            value, note = extract(cond, reply, g["answer_type"], resolve) if not (
                cond == "csv-rag" and (reply.get("_missing") or reply.get("_unparseable"))) else (None, None)
            correct = matches(g["answer_type"], value, g["answer"], g["tolerance"] or 0) and not (
                cond != "csv-rag" and reply.get("_status") != "ok")
            rec.update(answer=value, correct=correct, note=note, notes=reply.get("notes"))
            if g["answer_type"] == "entity_list":
                rec["list_score"] = list_pr(value, g["answer"])
            if not correct:
                cat, why = categorize(cond, g, value, reply, prompt_text, names)
                src = "auto"
                if qid in overrides.get(cond, {}):
                    cat, why, src = overrides[cond][qid], f"override (auto: {cat})", "override"
                    assert cat in CATEGORIES, f"unknown category in overrides: {cat}"
                rec.update(failure=cat, failure_why=why, failure_source=src)
            rows.append(rec)
        by_type = {}
        for r in rows:
            t = by_type.setdefault(r["type"], {"correct": 0, "total": 0})
            t["total"] += 1
            t["correct"] += r["correct"]
        fails = {c: sum(1 for r in rows if r.get("failure") == c) for c in CATEGORIES}
        results["conditions"][cond] = {
            "label": LABELS[cond], "answered": sum(1 for q in questions if q["id"] in answers),
            "correct": sum(r["correct"] for r in rows), "total": len(rows), "by_type": by_type,
            "failures": fails, "load_problems": problems, "results": rows}
        print(f"{cond:15} {results['conditions'][cond]['correct']}/{len(rows)} correct")

    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=1, default=str) + "\n", encoding="utf-8")
    (out / "results.md").write_text(report(results, gold, qtext, names), encoding="utf-8")
    print(f"Wrote {out / 'results.md'} and {out / 'results.json'}")
    if args.require_all and results["missing_conditions"]:
        sys.exit(1)


def report(results, gold, qtext, names):
    conds = [c for c in CONDITIONS if c in results["conditions"]]
    R = results["conditions"]
    L = ["# Results: GraphRAG vs. CSV RAG, 20 questions", ""]
    if results["missing_conditions"]:
        L += ["Not yet answered: " + ", ".join(results["missing_conditions"]) + ".", ""]
    if not conds:
        return "\n".join(L + ["No answers to score yet.", ""])
    L += ["## Score", "", "| Condition | Correct | Answered |", "|---|---:|---:|"]
    L += [f"| {R[c]['label']} | {R[c]['correct']} / {R[c]['total']} | {R[c]['answered']} |" for c in conds]
    L += ["", "## By question type", "", "| Type | " + " | ".join(c for c in conds) + " |",
          "|---|" + "---:|" * len(conds)]
    for t, label in goldmod.TYPES.items():
        cells = [f"{R[c]['by_type'].get(t, {}).get('correct', 0)} / {R[c]['by_type'].get(t, {}).get('total', 0)}" for c in conds]
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    L += ["", "## Failures by category", "", "| Category | " + " | ".join(conds) + " |", "|---|" + "---:|" * len(conds)]
    for cat in CATEGORIES:
        L.append(f"| {cat} | " + " | ".join(str(R[c]["failures"][cat]) for c in conds) + " |")
    L += ["", "Failure labels are automatic unless marked (override). See run.py for the rules.", ""]
    L += ["## Per question", "", "| Q | Type | Gold | " + " | ".join(conds) + " |", "|---|---|---|" + "---|" * len(conds)]
    for qid, g in gold.items():
        cells = []
        for c in conds:
            r = next(x for x in R[c]["results"] if x["id"] == qid)
            mark = "ok" if r["correct"] else f"x ({r['failure']})"
            cells.append(f"{show(r['answer'], names)} {mark}".replace("|", "/"))
        L.append(f"| {qid} | {goldmod.TYPES[g['type']]} | {show(g['answer'], names)} | " + " | ".join(cells) + " |")
    L += ["", "## Questions", ""]
    L += [f"- **{q['id']}** ({goldmod.TYPES[q['type']]}): {q['question']}" for q in qtext.values()]
    if "csv-rag" in R:
        L += ["", "## CSV retrieval coverage (condition A)", "",
              "Rows a correct answer depends on, and how many the BM25 retriever put in the prompt "
              "(blank where the answer depends on many rows).", "", "| Q | Needed | Retrieved | A correct |", "|---|---:|---:|---|"]
        for r in R["csv-rag"]["results"]:
            ev = r.get("retrieval") or {}
            L.append(f"| {r['id']} | {ev.get('evidence_needed') or ''} | "
                     f"{ev.get('evidence_retrieved') if ev.get('evidence_needed') else ''} | {'yes' if r['correct'] else 'no'} |")
    probs = [(c, p) for c in conds for p in R[c]["load_problems"]]
    if probs:
        L += ["", "## Problems reading answers", ""] + [f"- {c}: {p}" for c, p in probs]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
