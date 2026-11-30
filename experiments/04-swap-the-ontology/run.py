"""Ask six competency questions of all three models and grade every answer.

  CQ1  Published out-of-state undergraduate tuition and fees, 2024-25
  CQ2  Six-year (150%) graduation rate of the 2018 bachelor's-seeking cohort
  CQ3  Schools that admitted fewer than half of their fall 2024 applicants
  CQ4  Out-of-state minus in-state undergraduate tuition and fees, 2024-25
  CQ5  For every figure: which IPEDS survey file and variable, and which year
  CQ6  2018 bachelor's-seeking cohort: size and 4-, 5- and 6-year rates

Each question is asked of all 45 institutions at once, and the answer is
compared row by row with the CSVs. Some questions also have a "shortcut"
query: the shorter query a reader would try first. Oxigraph (pyoxigraph) runs every query;
rdflib is used only to parse each query and count its triple patterns.

Usage:
    python run.py      (exit 0 when every main query for a question the model
                        claims to answer matches the CSV exactly)
"""

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import pyoxigraph as ox
from rdflib.plugins.sparql import prepareQuery

from build import EXAMPLE, ID, M, MODELS, ONTOLOGY, OUT, load, load_graph, write_graphs

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"

CQS = [
    ("cq1", "Out-of-state undergraduate tuition and fees, 2024-25"),
    ("cq2", "Six-year graduation rate, 2018 bachelor's-seeking cohort"),
    ("cq3", "Admit rate below 50%, fall 2024"),
    ("cq4", "Out-of-state minus in-state undergraduate tuition and fees"),
    ("cq5", "Survey file, variable and year behind every figure"),
    ("cq6", "2018 bachelor's cohort: size and 4-, 5-, 6-year rates"),
]

# How each model gets at the answer. This is a judgment about the query, not
# a measurement; the notes say why.
#   direct      every condition matches a term the vocabulary defines
#   convention  relies on strings or codes the vocabulary doesn't define
#   text        relies on words in human-readable names or descriptions
#   partial     part of the question can't be answered from the graph
HOW = {
    "cq1": {"schema": ("convention", "Residency and level are not schema.org concepts. The query relies on this markup's choices: category \"Undergraduate\" and ineligibleRegion for out-of-state."),
            "wikibase": ("direct", "Qualifiers for student group, residency and academic year."),
            "owl": ("direct", "TuitionCharge has residency and student level by definition.")},
    "cq2": {"schema": ("text", "No slot for cohort, student group or timeframe. The query matches \"bachelor\" and \"150%\" in the name and \"2018\" in the description."),
            "wikibase": ("direct", "Qualifiers for cohort, start year and timeframe."),
            "owl": ("direct", "The rate points to a Cohort with a type and an entry year.")},
    "cq3": {"schema": ("convention", "No admit-rate property. Found by an IPEDS code in propertyID."),
            "wikibase": ("direct", "One admission-rate statement per school with a point in time."),
            "owl": ("direct", "Observation of the admit-rate measure for the Fall 2024 term.")},
    "cq4": {"schema": ("convention", "Pairs two offers using the same eligibleRegion / ineligibleRegion convention as CQ1."),
            "wikibase": ("direct", "Two statements, matched on qualifiers."),
            "owl": ("direct", "Two TuitionCharge observations.")},
    "cq5": {"schema": ("partial", "File and variable only by splitting this markup's propertyID string. The year is prose in description. Tuition offers carry no source at all."),
            "wikibase": ("direct", "Every statement has a reference (stated in) and time qualifiers. The year needs a three-way COALESCE over qualifiers."),
            "owl": ("direct", "fromSurvey on every observation; year from the cohort or the period.")},
    "cq6": {"schema": ("convention", "Nothing links a rate to its cohort. Four IPEDS codes in propertyID; only the shared \"8\" in them says they describe one cohort."),
            "wikibase": ("direct", "No cohort node: four statements are matched by repeating the same qualifiers on each."),
            "owl": ("direct", "The count and the three rates share one Cohort node.")},
}

SHORTCUTS = {"cq1": ["schema", "wikibase"], "cq2": ["schema", "wikibase"], "cq3": ["wikibase"]}


def cell(m, col):
    return m["values"].get(col)


def truth(insts):
    """Expected answer rows per question, straight from the CSVs."""
    t = {k: set() for k, _ in CQS}
    for i in insts:
        u, v = i["unitid"], i["values"]
        if "ug_tuition_fees_out_of_state" in v:
            t["cq1"].add((u, num(v["ug_tuition_fees_out_of_state"])))
        if "gr4_rate_150_bach_pct" in v:
            t["cq2"].add((u, num(v["gr4_rate_150_bach_pct"])))
        if "admit_rate_pct" in v and v["admit_rate_pct"] < 50:
            t["cq3"].add((u, num(v["admit_rate_pct"])))
        if "ug_tuition_fees_out_of_state" in v and "ug_tuition_fees_in_state" in v:
            t["cq4"].add((u, num(v["ug_tuition_fees_out_of_state"] - v["ug_tuition_fees_in_state"])))
        for m in M:
            if m["col"] in v:
                t["cq5"].add((u, m["source"], m["variable"], m["year"]))
        cols = ["gr4_cohort_bach", "gr4_rate_100_bach_pct", "gr4_rate_125_bach_pct", "gr4_rate_150_bach_pct"]
        if all(c in v for c in cols):
            t["cq6"].add((u, *(num(v[c]) for c in cols)))
    return t


def num(x):
    return round(float(x), 4)


XSD = "http://www.w3.org/2001/XMLSchema#"
NUMERIC = {XSD + t for t in ("integer", "decimal", "double", "float")}


def norm(term):
    """A pyoxigraph result term as a comparable Python value."""
    if term is None:
        return None
    if isinstance(term, ox.NamedNode):
        return term.value[len(ID):] if term.value.startswith(ID) else term.value
    if isinstance(term, ox.Literal):
        return num(term.value) if term.datatype.value in NUMERIC else term.value
    return str(term)


def norm_row(cq, row):
    vals = [norm(x) for x in row]
    if cq == "cq5":
        u, f, var, year = vals
        year = int(year) if isinstance(year, float) and year.is_integer() else None
        return (u, f, var, year)
    return tuple(vals)


def query_stats(text):
    """Lines, triple patterns and string tests in one SPARQL query."""
    body = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith(("#", "PREFIX"))]
    patterns = 0

    def walk(node):
        nonlocal patterns
        if isinstance(node, dict):
            if getattr(node, "name", None) == "BGP":
                patterns += len(node["triples"])
            for v in node.values():
                walk(v)
        elif isinstance(node, (list, tuple)):
            for v in node:
                walk(v)

    walk(prepareQuery(text).algebra)
    strings = len(re.findall(r"\b(CONTAINS|REGEX|STRSTARTS|STRBEFORE|STRAFTER|LCASE|SUBSTR)\s*\(", text))
    strings += len(re.findall(r'schema:(category|propertyID)\s+"', text))
    return {"lines": len(body), "patterns": patterns, "string_tests": strings,
            "filters": len(re.findall(r"\bFILTER\b", text))}


def grade(cq, rows, expected):
    got = [norm_row(cq, r) for r in rows]
    gset = set(got)
    per_school = defaultdict(set)
    for r in got:
        per_school[r[0]].add(r[1:])
    out = {"rows": len(got), "expected": len(expected), "correct": len(gset & expected),
           "missing": len(expected - gset), "extra": len(gset - expected),
           "schools_with_several_answers": 0 if cq == "cq5" else sum(1 for s in per_school.values() if len(s) > 1)}
    if cq == "cq5":  # file and variable right, ignoring the year
        exp3 = {r[:3] for r in expected}
        out["file_and_variable_correct"] = len({r[:3] for r in gset} & exp3)
        out["year_as_data"] = sum(1 for r in gset if r[3] is not None)
    out["exact"] = out["correct"] == out["expected"] and out["extra"] == 0 and out["rows"] == out["expected"]
    return out, per_school


def cardinality_checks(g):
    """Closed-world check of the ontology's cardinality restrictions against
    the instance data. OWL itself is open-world: a reasoner would not flag a
    missing value, so this is a SPARQL count, not OWL reasoning."""
    q = """
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?cls ?prop ?kind ?n WHERE {
      ?cls rdfs:subClassOf ?r .
      ?r a owl:Restriction ; owl:onProperty ?prop ; ?kind ?n .
      FILTER(?kind IN (owl:cardinality, owl:maxCardinality))
    }"""
    checks, violations = 0, 0
    for cls, prop, kind, n in g.query(q):
        cls, prop, kind, n = cls.value, prop.value, kind.value, int(n.value)
        count_q = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?x (COUNT(?v) AS ?c) WHERE {{
          ?x a/rdfs:subClassOf* <{cls}> .
          OPTIONAL {{ ?x <{prop}> ?v }}
        }} GROUP BY ?x"""
        for x, c in g.query(count_q):
            checks += 1
            c = int(c.value)
            if (kind.endswith("#cardinality") and c != n) or (kind.endswith("maxCardinality") and c > n):
                violations += 1
    return {"instance_checks": checks, "violations": violations}


def sizes(insts, paths, graphs):
    """Triples per model: full graph, one institution, and breakdowns."""
    out = {}
    onto = ox.Store()
    onto.load(path=str(ONTOLOGY), format=ox.RdfFormat.TURTLE)
    values = sum(len(i["values"]) for i in insts)
    for m in MODELS:
        g = graphs[m]
        sample = OUT / "sample" / {"schema": f"{EXAMPLE}.schema.jsonld", "wikibase": f"{EXAMPLE}.wikibase.ttl",
                                   "owl": f"{EXAMPLE}.owl-data.ttl"}[m]
        sg = ox.Store()
        sg.load(path=str(sample), format=ox.RdfFormat.JSON_LD if m == "schema" else ox.RdfFormat.TURTLE)
        out[m] = {"triples": len(g), "file_bytes": paths[m].stat().st_size, "example_triples": len(sg),
                  "values": values}
        if m == "owl":
            out[m]["ontology_triples"] = len(onto)
            out[m]["data_triples"] = len(g) - len(onto)
        if m == "wikibase":
            q = lambda s: int(next(iter(g.query(s)))[0].value)
            W = "https://knowledgegraphnavigator.com/wikibase/"
            out[m]["statements"] = q("SELECT (COUNT(*) AS ?n) WHERE { ?s a <http://wikiba.se/ontology#Statement> }")
            out[m]["truthy"] = q(f'SELECT (COUNT(*) AS ?n) WHERE {{ ?s ?p ?o FILTER(STRSTARTS(STR(?p), "{W}prop/direct/")) }}')
            out[m]["qualifier_triples"] = q(f'SELECT (COUNT(*) AS ?n) WHERE {{ ?s ?p ?o FILTER(STRSTARTS(STR(?p), "{W}prop/qualifier/")) }}')
            out[m]["property_declaration_triples"] = q(
                'SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o . ?s a <http://wikiba.se/ontology#Property> }')
    return out


def main():
    t0 = time.time()
    insts = load()
    paths = write_graphs(insts)
    expected = truth(insts)
    graphs = {m: load_graph(m, paths) for m in MODELS}
    size = sizes(insts, paths, graphs)
    res = {"engine": f"pyoxigraph {ox.__version__}", "institutions": len(insts), "measures": len(M),
           "values": sum(len(i["values"]) for i in insts), "sizes": size, "cqs": [], "answers": {}}
    ok = True
    for cq, title in CQS:
        entry = {"id": cq, "title": title, "expected": len(expected[cq]), "models": {}, "shortcuts": {}}
        for m in MODELS:
            text = (Q / cq / f"{m}.rq").read_text()
            rows = [list(sol) for sol in graphs[m].query(text)]
            g, per_school = grade(cq, rows, expected[cq])
            how, note = HOW[cq][m]
            entry["models"][m] = {"how": how, "note": note, **g, **query_stats(text)}
            if how != "partial" and not g["exact"]:
                ok = False
            # per-school answers for the visualization
            for i in insts:
                u = i["unitid"]
                exp_u = {r[1:] for r in expected[cq] if r[0] == u}
                got_u = per_school.get(u, set())
                a = res["answers"].setdefault(u, {}).setdefault(cq, {})
                if cq == "cq5":
                    a[m] = {"correct": len(got_u & exp_u), "expected": len(exp_u),
                            "file_ok": len({r[:2] for r in got_u} & {r[:2] for r in exp_u})}
                else:
                    a[m] = {"got": sorted(got_u), "expected": sorted(exp_u), "ok": got_u == exp_u}
        for m in SHORTCUTS.get(cq, []):
            text = (Q / cq / f"{m}-shortcut.rq").read_text()
            rows = [list(sol) for sol in graphs[m].query(text)]
            g, per_school = grade(cq, rows, expected[cq])
            vals = [len(v) for v in per_school.values()]
            entry["shortcuts"][m] = {**g, **query_stats(text), "max_answers_per_school": max(vals) if vals else 0}
            for i in insts:
                res["answers"][i["unitid"]][cq][m + "-shortcut"] = {"got": sorted(per_school.get(i["unitid"], set()))}
        res["cqs"].append(entry)
    res["owl_cardinality"] = cardinality_checks(graphs["owl"])
    if res["owl_cardinality"]["violations"]:
        ok = False
    (OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    report = write_report(res)
    print(report)
    print(f"{time.time() - t0:.1f} s")
    return ok


def write_report(res):
    S = res["sizes"]
    L = ["# Results: same data, three worldviews", "",
         f"{res['institutions']} institutions, {res['measures']} measures, {res['values']:,} non-blank values. "
         f"Engine: {res['engine']}.", "",
         "## Size", "",
         "| Model | Triples | Triples per value | One institution (ASU) | File |", "|---|---|---|---|---|"]
    names = {"schema": "schema.org JSON-LD", "wikibase": "Wikibase-style statements", "owl": "Custom OWL ontology + data"}
    for m in MODELS:
        s = S[m]
        L.append(f"| {names[m]} | {s['triples']:,} | {s['triples'] / s['values']:.1f} | {s['example_triples']:,} | "
                 f"{s['file_bytes'] / 1000:,.0f} KB |")
    w, o = S["wikibase"], S["owl"]
    L += ["", f"Wikibase: {w['statements']:,} statements, {w['truthy']:,} truthy wdt: triples, "
              f"{w['qualifier_triples']:,} qualifier triples, {w['property_declaration_triples']:,} triples declaring properties.",
          f"OWL: {o['ontology_triples']:,} ontology triples + {o['data_triples']:,} data triples. "
          f"Closed-world cardinality check: {res['owl_cardinality']['instance_checks']:,} instance checks, "
          f"{res['owl_cardinality']['violations']} violations.", "",
          "## Competency questions", "",
          "Correct = answer rows that match the CSV exactly. Patterns = triple patterns in the query. "
          "Strings = string functions or string-valued codes the query depends on.", "",
          "| CQ | Question | Model | How | Correct | Extra | Lines | Patterns | Strings |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c in res["cqs"]:
        for m in MODELS:
            v = c["models"][m]
            corr = f"{v['correct']}/{v['expected']}"
            if c["id"] == "cq5":
                corr += f" (file+variable {v['file_and_variable_correct']}/{v['expected']})"
            L.append(f"| {c['id'].upper()} | {c['title']} | {m} | {v['how']} | {corr} | {v['extra']} | "
                     f"{v['lines']} | {v['patterns']} | {v['string_tests']} |")
    L += ["", "## Shortcut queries", "",
          "| CQ | Model | Query | Correct | Extra rows | Schools with several answers | Max answers per school |",
          "|---|---|---|---|---|---|---|"]
    for c in res["cqs"]:
        for m, v in c["shortcuts"].items():
            L.append(f"| {c['id'].upper()} | {m} | `{c['id']}/{m}-shortcut.rq` | {v['correct']}/{v['expected']} | "
                     f"{v['extra']} | {v['schools_with_several_answers']} | {v['max_answers_per_school']} |")
    L.append("")
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
