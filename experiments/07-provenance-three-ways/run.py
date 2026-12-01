"""Load every approach into Oxigraph, ask the same four provenance questions of
each, and check the answers against the data dictionary.

  Q1  Where did UCF's fall 2024 admit rate come from? (value, IPEDS source
      file, IPEDS variable, survey year, dataset file, and the facts it was
      calculated from)
  Q2  Which facts came from the ADM2024 survey file?
  Q3  Which facts are derived calculations, and from what?
  Q4  Which facts describe a survey year before 2024?

The truth for every question is computed straight from the CSVs and the data
dictionary, without a graph. Q1 is also asked about three more UCF facts for
the visualization.

Usage:
    python run.py
"""

import json
import sys
import time
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import pyoxigraph as ox

from build import (APPROACHES, EXAMPLES, FILES, NS, OUT, UCF, WRITERS, build, ratio_check,
                   write_all)

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"

LABELS = {
    "bare": "Bare facts (no provenance)",
    "rdf12": "RDF 1.2 reifiers",
    "graphs": "Named graphs, one per source file",
    "graphs-per-fact": "Named graphs, one per fact (variant)",
    "prov": "PROV-O on RDF 1.2 reifiers",
}
QUESTIONS = {
    "q1": "Where did UCF's fall 2024 admit rate come from?",
    "q2": "Which facts came from ADM2024?",
    "q3": "Which facts are derived calculations, and from what?",
    "q4": "Which facts describe a survey year before 2024?",
}
Q1_FIELDS = ["value", "source", "variable", "surveyYear", "datasetFile", "inputs"]
RDF = NS["rdf"]


# ------------------------------------------------------------------- helpers

def compact(iri):
    best = max((p for p, ns in NS.items() if iri.startswith(ns)), key=lambda p: len(NS[p]), default=None)
    return f"{best}:{iri[len(NS[best]):]}" if best else f"<{iri}>"


def py(t):
    if t is None:
        return None
    if isinstance(t, ox.Literal):
        dt = t.datatype.value
        if dt.endswith("#integer"):
            return int(t.value)
        if dt.endswith("#decimal"):
            return float(t.value)
        if dt.endswith("#boolean"):
            return t.value == "true"
        return t.value
    if isinstance(t, ox.NamedNode):
        return compact(t.value)
    return str(t)


def show(t):
    """A term as it would be written in Turtle."""
    if isinstance(t, ox.Literal):
        v = py(t)
        if isinstance(v, bool):
            return "true" if v else "false"
        return f'"{v}"' if isinstance(v, str) else str(v)
    return py(t)


def sparql(store, text):
    res = store.query(text)
    names = [v.value for v in res.variables]
    return [{n: py(sol[n]) for n in names} for sol in res], names


def local(x):
    """'src:ADM2024' or 'ADM2024' -> 'ADM2024'."""
    return None if x is None else str(x).split(":")[-1].split("/")[-1]


def load_store(path):
    store = ox.Store()
    fmt = ox.RdfFormat.TRIG if path.suffix == ".trig" else ox.RdfFormat.TURTLE
    store.bulk_load(path=str(path), format=fmt)
    return store


def q1_for(text, subject, predicate):
    return text.replace("ipeds:132903", subject).replace("kgn:admitRatePct", predicate)


# --------------------------------------------------------------------- truth

def truth(dic, facts):
    by_id = {f["id"]: f for f in facts}

    def q1(subject, predicate):
        recs = [f for f in facts if f["s"] == subject and f["p"] == predicate]
        out = {"value": set(), "source": set(), "variable": set(), "surveyYear": set(),
               "datasetFile": set(), "inputs": set()}
        for f in recs:
            d = dic[(f["stem"], f["column"])]
            out["value"].add(float(f["value"]) if isinstance(f["value"], Decimal) else f["value"])
            out["source"].add(d["source_id"])
            out["variable"].add(d["variable"])
            out["surveyYear"].add(d["survey_year"])
            out["datasetFile"].add(d["file"])
            for i in f["inputs"]:
                v = by_id[i]["value"]
                out["inputs"].add((by_id[i]["p"], float(v) if isinstance(v, Decimal) else v))
            out["inputs"] |= {(u, None) for u in f["unresolved"]}
        return out

    adm = [f for f in facts if dic[(f["stem"], f["column"])]["source"] == "ADM2024"]
    q3 = defaultdict(lambda: [0, 0])
    for f in facts:
        if f["derived"]:
            k = (dic[(f["stem"], f["column"])]["file"], f["column"])
            q3[k][0] += 1
            q3[k][1] += 1 if f["inputs"] else 0
    q4 = Counter()
    for f in facts:
        d = dic[(f["stem"], f["column"])]
        if d["ref_year"] is not None and d["ref_year"] < 2024:
            q4[(d["source_id"], d["ref_year"])] += 1
    return {"q1": q1, "q2": {"facts": len(adm), "subjects": len({f["s"] for f in adm})},
            "q3": {k: tuple(v) for k, v in q3.items()}, "q4": dict(q4)}


# -------------------------------------------------------------------- answers

def grade_q1(rows, names, want):
    """Compare each Q1 field with the dictionary. A field the query can't
    return (the approach doesn't record it) is 'not recorded'."""
    got = {k: set() for k in Q1_FIELDS}
    for r in rows:
        if "value" in r and r["value"] is not None:
            got["value"].add(r["value"])
        for k in ("variable", "surveyYear", "datasetFile"):
            if r.get(k) is not None:
                got[k].add(r[k])
        if r.get("source") is not None:
            got["source"].add(local(r["source"]))
        if r.get("input") is not None:
            got["inputs"].add((r["input"], None) if r.get("inputProperty") is None
                              else (r["inputProperty"], r["inputValue"]))
    status = {}
    for k in Q1_FIELDS:
        present = k in names or (k == "inputs" and "input" in names)
        status[k] = "not recorded" if not present else ("ok" if got[k] == want[k] else "wrong")
    return got, status


def overall(status):
    vals = set(status.values())
    if "wrong" in vals:
        return "wrong"
    return "yes" if vals == {"ok"} else "partial"


def ask(approach, store, dic, facts, t):
    out = {}
    text = (Q / "q1" / f"{approach}.rq").read_text()
    rows, names = sparql(store, text)
    got, status = grade_q1(rows, names, t["q1"](f"ipeds:{UCF}", "kgn:admitRatePct"))
    out["q1"] = {"status": overall(status), "fields": status, "rows": rows}

    def answerable(q):
        txt = (Q / q / f"{approach}.rq").read_text()
        return txt if "SELECT" in txt else None

    txt = answerable("q2")
    if txt:
        r = sparql(store, txt)[0][0]
        ok = r == t["q2"]
        out["q2"] = {"status": "yes" if ok else "wrong", "answer": r}
    else:
        out["q2"] = {"status": "no"}
    txt = answerable("q3")
    if txt:
        rows = sparql(store, txt)[0]
        got = {(r["datasetFile"], r["column"]): (r["facts"], r["withInputFacts"]) for r in rows}
        ok = got == t["q3"]
        out["q3"] = {"status": "yes" if ok else "wrong",
                     "derived_facts": sum(v[0] for v in got.values()),
                     "with_input_facts": sum(v[1] for v in got.values()),
                     "columns": [{"file": k[0], "column": k[1], "facts": v[0], "with_input_facts": v[1]}
                                 for k, v in sorted(got.items())]}
    else:
        out["q3"] = {"status": "no"}
    txt = answerable("q4")
    if txt:
        rows = sparql(store, txt)[0]
        got = {(local(r["source"]), r["referenceYear"]): r["facts"] for r in rows}
        ok = got == t["q4"]
        out["q4"] = {"status": "yes" if ok else "wrong", "facts": sum(got.values()),
                     "by_source": [{"source": k[0], "year": k[1], "facts": v} for k, v in sorted(got.items())]}
    else:
        out["q4"] = {"status": "no"}
    return out


# ---------------------------------------------------------------- the trees

KIND = {"fact": "fact", "col": "column", "src": "source", "act": "activity", "agent": "agent",
        "var": "variable", "g": "graph"}
SKIP = {RDF + "type", NS["rdfs"] + "label", RDF + "reifies"}


def triple_label(t):
    return f"{show(t.subject)} {show(t.predicate)} {show(t.object)}"


def handle_label(store, term, approach):
    """The statement a fact handle stands for (reifier or one-fact graph)."""
    for q in store.quads_for_pattern(term, ox.NamedNode(RDF + "reifies"), None, ox.DefaultGraph()):
        return triple_label(q.object)
    if approach == "graphs-per-fact":
        quads = list(store.quads_for_pattern(None, None, None, term))
        if len(quads) == 1:
            return triple_label(quads[0].triple)
    return None


ORDER = ["kgn:column", "prov:wasDerivedFrom", "prov:wasGeneratedBy", "kgn:derivedFrom", "prov:used",
         "prov:wasInformedBy", "kgn:ipedsSourceFile", "kgn:ipedsVariable", "kgn:datasetFile", "kgn:surveyYear",
         "kgn:referenceYear", "kgn:isDerived", "kgn:derivationNote", "prov:wasAttributedTo", "prov:wasAssociatedWith"]
KIND_ORDER = ["literal", "column", "source", "graph", "activity", "fact", "variable", "agent", "other"]
HIDE = SKIP | {NS["kgn"] + "columnName"}


def kind_of(term):
    if isinstance(term, ox.Literal):
        return "literal"
    return KIND.get(py(term).split(":")[0], "other")


def edges(store, term):
    out = [q for q in store.quads_for_pattern(term, None, None, ox.DefaultGraph()) if q.predicate.value not in HIDE]
    rank = lambda q: (ORDER.index(py(q.predicate)) if py(q.predicate) in ORDER else len(ORDER),
                      KIND_ORDER.index(kind_of(q.object)), show(q.object))
    return sorted(out, key=rank)


def min_depths(store, starts):
    """Breadth-first: the shallowest depth at which each node appears, so a
    node shared by several paths is expanded once, where it's nearest the fact."""
    depth, frontier = {}, [(t, 1) for t in starts]
    while frontier:
        nxt = []
        for t, d in frontier:
            k = py(t)
            if k in depth or isinstance(t, ox.Literal):
                continue
            depth[k] = d
            nxt += [(q.object, d + 1) for q in edges(store, t) if not isinstance(q.object, ox.Literal)]
        frontier = nxt
    return depth


def node(store, term, approach, via, depth, ctx):
    if isinstance(term, ox.Literal):
        return {"via": via, "kind": "literal", "label": show(term)}
    name = py(term)
    kind = kind_of(term)
    n = {"via": via, "kind": kind, "label": name}
    stmt = handle_label(store, term, approach) if kind in ("fact", "other") else None
    if stmt and depth > 1:
        n["label"], n["iri"] = stmt, name
    raw = list(store.quads_for_pattern(term, None, None, ox.DefaultGraph()))
    n["types"] = sorted(py(q.object) for q in raw if q.predicate.value == RDF + "type")
    lab = [q.object.value for q in raw if q.predicate.value == NS["rdfs"] + "label"]
    if lab:
        n["sub"] = lab[0]
    if kind == "graph" or approach == "graphs-per-fact" and kind == "fact":
        n["size"] = sum(1 for _ in store.quads_for_pattern(None, None, None, term))
    if name in ctx["done"] or ctx["depth"].get(name, depth) < depth or depth >= 7:
        if edges(store, term):
            n["ref"] = True  # expanded elsewhere in the tree
        return n
    ctx["done"].add(name)
    kids, per_pred = [], Counter()
    for q in edges(store, term):
        per_pred[q.predicate.value] += 1
        if per_pred[q.predicate.value] <= 4:
            kids.append(node(store, q.object, approach, py(q.predicate), depth + 1, ctx))
    for p, c in per_pred.items():
        if c > 4:
            kids.append({"via": compact(p), "kind": "more", "label": f"+{c - 4} more"})
    if kids:
        n["children"] = kids
    return n


def tree(store, approach, s, p):
    """The fact, then everything its provenance handle leads to."""
    trip = next(iter(store.quads_for_pattern(ox.NamedNode(expand(s)), ox.NamedNode(expand(p)), None, None)))
    root = {"kind": "triple", "label": triple_label(trip.triple), "children": []}
    if approach in ("rdf12", "prov"):
        handles = [q.subject for q in store.quads_for_pattern(None, ox.NamedNode(RDF + "reifies"),
                                                              ox.Triple(*trip.triple), None)]
        via = "~ reifier"
    elif approach in ("graphs", "graphs-per-fact"):
        handles = [q.graph_name for q in store.quads_for_pattern(trip.subject, trip.predicate, trip.object, None)
                   if q.graph_name != ox.DefaultGraph()]
        via = "in graph"
    else:
        handles, via = [], None
    handles = sorted(handles, key=py)
    ctx = {"done": set(), "depth": min_depths(store, handles)}
    root["children"] = [node(store, h, approach, via, 1, ctx) for h in handles]
    return root


def expand(curie):
    p, l = curie.split(":", 1)
    return NS[p] + l


def wikidata_sketch(f, d, t1):
    """What the same fact looks like as a Wikidata statement. Conceptual:
    nothing here was fetched from or checked against Wikidata."""
    val = next(iter(t1["value"]))
    kids = [
        {"via": "ps: (main value)", "kind": "literal", "label": str(val)},
        {"via": "pq:P585 point in time (qualifier)", "kind": "literal",
         "label": str(d["ref_year"]) if d["ref_year"] else "(none in the dictionary)"},
    ]
    if f["derived"]:
        kids.append({"via": "pq:P459 determination method (qualifier)", "kind": "concept",
                     "label": d["variable"] or "(not stated)", "sub": "would have to be an item"})
    kids.append({"via": "wikibase:rank", "kind": "concept", "label": "wikibase:PreferredRank",
                 "sub": "newest survey; older years drop to normal rank"})
    kids.append({"via": "prov:wasDerivedFrom (reference)", "kind": "concept", "label": "reference node",
                 "children": [
                     {"via": "pr:P248 stated in", "kind": "source", "label": f"IPEDS {d['source']}",
                      "sub": "an item for the survey file"},
                     {"via": "pr:P854 reference URL", "kind": "concept", "label": "the NCES download page"},
                     {"via": "pr:P813 retrieved", "kind": "concept", "label": "download date (not in the dictionary)"},
                 ]})
    if f["derived"] and (f["inputs"] or f["unresolved"]):
        kids.append({"via": "inputs", "kind": "missing",
                     "label": "no standard place to point at the statements it was calculated from"})
    return {"kind": "triple", "label": f"wd:[{f['unitid']}] p:[{f['column']}] → statement node",
            "children": [{"via": "statement", "kind": "concept", "label": "wds:… (one node per statement)",
                          "children": kids}]}


def strip_prefixes(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("@prefix")).strip() + "\n"


def strip_query_header(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith(("#", "PREFIX"))).strip() + "\n"


def examples(stores, dic, facts, t):
    by_cell = {(f["stem"], f["row"], f["column"]): f for f in facts}
    by_id = {f["id"]: f for f in facts}
    names = {}
    out = []
    for u, stem, col in EXAMPLES:
        f = by_cell[(stem, u, col)]
        d = dic[(stem, col)]
        want = t["q1"](f["s"], f["p"])
        subset = [x for x in facts if x["s"] == f["s"] and x["p"] == f["p"]]
        subset = [by_id[i] for x in subset for i in x["inputs"]] + subset
        ex = {"key": f"{stem}.{col}", "unitid": u, "column": col, "label": d["label"], "file": d["file"],
              "value": float(f["value"]) if isinstance(f["value"], Decimal) else f["value"],
              "subject": f["s"], "predicate": f["p"], "derived": f["derived"],
              "truth": {k: sorted(map(list, v) if k == "inputs" else v, key=str) for k, v in want.items()},
              "approaches": {}}
        for a in APPROACHES:
            text = q1_for((Q / "q1" / f"{a}.rq").read_text(), f["s"], f["p"])
            rows, qnames = sparql(stores[a], text)
            got, status = grade_q1(rows, qnames, want)
            fn, _ = WRITERS[a]
            ex["approaches"][a] = {
                "status": overall(status), "fields": status,
                "got": {k: sorted(map(list, v) if k == "inputs" else v, key=str) for k, v in got.items()},
                "tree": tree(stores[a], a, f["s"], f["p"]),
                "code": strip_prefixes(fn(subset, dic)),
                "query": strip_query_header(text)}
        ex["wikidata"] = wikidata_sketch(f, d, want)
        out.append(ex)
    return out


# ---------------------------------------------------------------------- main

def main():
    t0 = time.time()
    dic, inputs, facts = build()
    paths = write_all(dic, facts)
    print(f"Built {len(facts):,} facts and {len(paths)} graphs in {time.time() - t0:.1f}s")
    t = truth(dic, facts)
    bare_triples = len({(f["s"], f["p"], f["o"]) for f in facts})
    src_counts = Counter(dic[(f["stem"], f["column"])]["source_id"] for f in facts)
    derived_cols = {}
    for k, v in inputs.items():
        d = dic[k]
        if d["derived"] and k[1] in {f["column"] for f in facts if f["stem"] == k[0]}:
            derived_cols[f"{k[0]}.{k[1]}"] = {"file": d["file"], "column": k[1], "source": d["source"],
                                              "variable": d["variable"], "notes": d["notes"],
                                              "input_columns": [c[1] for c in v["columns"]],
                                              "unresolved": v["unresolved"]}
    results = {
        "engine": f"pyoxigraph {ox.__version__}",
        "dataset": {"dictionary_rows": len(dic), "facts": len(facts), "bare_triples": bare_triples,
                    "repeated_triples": len(facts) - bare_triples,
                    "columns_with_facts": len({(f["stem"], f["column"]) for f in facts}),
                    "derived_facts": sum(f["derived"] for f in facts),
                    "derived_with_input_facts": sum(1 for f in facts if f["derived"] and f["inputs"]),
                    "derived_fully_traced": sum(1 for f in facts if f["derived"] and f["inputs"] and not f["unresolved"]),
                    "links_to_input_facts": sum(len(f["inputs"]) for f in facts),
                    "links_to_missing_variables": sum(len(f["unresolved"]) for f in facts),
                    "facts_by_source": dict(sorted(src_counts.items())),
                    "facts_by_file": dict(Counter(f["stem"] for f in facts)),
                    "reference_years": {s: dic_year for s, dic_year in sorted(
                        {d["source_id"]: d["ref_year"] for d in dic.values()}.items())},
                    "survey_year_labels": {s: lab for s, lab in sorted(
                        {d["source_id"]: d["survey_year"] for d in dic.values()}.items())}},
        "derivations": derived_cols,
        "ratio_check": ratio_check(facts, dic, inputs),
        "truth": {"q1": {k: sorted(map(list, v) if k == "inputs" else v, key=str)
                         for k, v in t["q1"](f"ipeds:{UCF}", "kgn:admitRatePct").items()},
                  "q2": t["q2"],
                  "q3": {"derived_facts": sum(v[0] for v in t["q3"].values()),
                         "with_input_facts": sum(v[1] for v in t["q3"].values())},
                  "q4": {"facts": sum(t["q4"].values()),
                         "by_source": [{"source": k[0], "year": k[1], "facts": v} for k, v in sorted(t["q4"].items())]}},
        "approaches": {},
    }
    stores = {}
    for a in APPROACHES:
        t1 = time.time()
        store = stores[a] = load_store(paths[a])
        total = len(store)
        default = sum(1 for _ in store.quads_for_pattern(None, None, None, ox.DefaultGraph()))
        answers = ask(a, store, dic, facts, t)
        results["approaches"][a] = {
            "label": LABELS[a], "format": paths[a].suffix[1:].replace("ttl", "Turtle").replace("trig", "TriG"),
            "file_bytes": paths[a].stat().st_size, "statements": total,
            "default_graph_triples": default, "named_graph_quads": total - default,
            "graphs": len({q.graph_name for q in store.quads_for_pattern(None, None, None, None)} - {ox.DefaultGraph()}),
            "overhead": total - bare_triples, "overhead_per_fact": round((total - bare_triples) / len(facts), 2),
            "ratio": round(total / bare_triples, 2), "answers": answers}
        print(f"{a:16} {total:>9,} statements, loaded and queried in {time.time() - t1:.1f}s")
    results["examples"] = examples(stores, dic, facts, t)
    (OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(write_report(results))
    ok = all(v["answers"][q]["status"] != "wrong" for v in results["approaches"].values() for q in QUESTIONS)
    ok &= all(e["approaches"][a]["status"] != "wrong" for e in results["examples"] for a in APPROACHES)
    ok &= results["ratio_check"]["checked"] == results["ratio_check"]["matched"]
    return ok


MARK = {"yes": "✓ yes", "partial": "◐ partial", "no": "✗ no", "wrong": "✗ WRONG"}


def write_report(res):
    ds, A, T = res["dataset"], res["approaches"], res["truth"]
    L = ["# Results: where did this fact come from?", "",
         f"Engine: {res['engine']}. {ds['facts']:,} facts (one per non-blank cell) from "
         f"{ds['columns_with_facts']} dictionary columns; {ds['bare_triples']:,} distinct triples "
         f"({ds['repeated_triples']} facts repeat a triple another dataset file already states).", "",
         "## Size", "",
         "| Approach | Format | Statements | Overhead vs bare | Per fact | x bare | File size |",
         "|---|---|---|---|---|---|---|"]
    for k, v in A.items():
        st = f"{v['statements']:,}"
        if v["named_graph_quads"]:
            st += f" ({v['named_graph_quads']:,} quads in {v['graphs']:,} graphs + {v['default_graph_triples']:,} default)"
        L.append(f"| {v['label']} | {v['format']} | {st} | {v['overhead']:,} | {v['overhead_per_fact']} | "
                 f"{v['ratio']} | {v['file_bytes'] / 1e6:.1f} MB |")
    L += ["", "## Can each approach answer?", "",
          "| Approach | Q1 UCF admit rate | Q2 from ADM2024 | Q3 derived, from what | Q4 before 2024 |",
          "|---|---|---|---|---|"]
    for k, v in A.items():
        a = v["answers"]
        miss = [f for f, s in a["q1"]["fields"].items() if s != "ok"]
        q1 = MARK[a["q1"]["status"]] + (f" (missing: {', '.join(miss)})" if miss else "")
        L.append(f"| {v['label']} | {q1} | {MARK[a['q2']['status']]} | {MARK[a['q3']['status']]} | "
                 f"{MARK[a['q4']['status']]} |")
    q1 = T["q1"]
    L += ["", "## Answers and truth", "",
          f"**Q1.** {QUESTIONS['q1']} Dictionary: value {q1['value']}, source {q1['source']}, variable "
          f"{q1['variable']}, survey year {q1['surveyYear']}, dataset file {q1['datasetFile']}, inputs {q1['inputs']}.", ""]
    for k, v in A.items():
        L.append(f"- {v['label']}: " + ", ".join(f"{f} {s}" for f, s in v["answers"]["q1"]["fields"].items()))
    L += ["", f"**Q2.** {QUESTIONS['q2']} Dictionary: {T['q2']['facts']:,} facts about {T['q2']['subjects']} schools.", ""]
    for k, v in A.items():
        a = v["answers"]["q2"]
        L.append(f"- {v['label']}: " + (f"{a['answer']['facts']:,} facts, {a['answer']['subjects']} schools ({a['status']})"
                                        if "answer" in a else "cannot answer"))
    L += ["", f"**Q3.** {QUESTIONS['q3']} Dictionary: {T['q3']['derived_facts']:,} derived facts, "
          f"{T['q3']['with_input_facts']:,} of them linkable to at least one input fact.", ""]
    for k, v in A.items():
        a = v["answers"]["q3"]
        L.append(f"- {v['label']}: " + (f"{a['derived_facts']:,} derived, {a['with_input_facts']:,} with input facts ({a['status']})"
                                        if "derived_facts" in a else "cannot answer"))
    L += ["", f"**Q4.** {QUESTIONS['q4']} Dictionary: {T['q4']['facts']:,} facts "
          f"({100 * T['q4']['facts'] / ds['facts']:.1f}% of all facts).", "",
          "| Source file | Reference year | Facts |", "|---|---|---|"]
    L += [f"| {r['source']} | {r['year']} | {r['facts']:,} |" for r in T["q4"]["by_source"]]
    L += [""]
    for k, v in A.items():
        a = v["answers"]["q4"]
        L.append(f"- {v['label']}: " + (f"{a['facts']:,} facts ({a['status']})" if "facts" in a else "cannot answer"))
    L += ["", "## Derived columns", "",
          "| Dataset column | Facts | Linked to input facts | IPEDS expression | Input columns found | Not in the dataset |",
          "|---|---|---|---|---|---|"]
    q3c = {c["file"].replace("-v1.0.csv", "") + "." + c["column"]: c for c in A["rdf12"]["answers"]["q3"]["columns"]}
    for k, v in res["derivations"].items():
        L.append(f"| {k} | {q3c[k]['facts']:,} | {q3c[k]['with_input_facts']:,} | {v['variable'] or '(none)'} | "
                 f"{', '.join(v['input_columns']) or '-'} | "
                 f"{', '.join(v['unresolved']) or '-'} |")
    rc = res["ratio_check"]
    L += ["", f"Recomputed {rc['checked']:,} plain A/B ratios from their input facts: {rc['matched']:,} match the "
          f"published value to one decimal.", "",
          f"Derived facts: {ds['derived_facts']:,}. With at least one input fact linked: "
          f"{ds['derived_with_input_facts']:,}. With every input linked: {ds['derived_fully_traced']:,}.", "",
          "## Example facts (Q1 asked of each)", "",
          "| Fact | Value | " + " | ".join(A[a]["label"] for a in APPROACHES) + " |",
          "|---|---|" + "---|" * len(APPROACHES)]
    for e in res["examples"]:
        L.append(f"| UCF {e['column']} | {e['value']} | " +
                 " | ".join(MARK[e["approaches"][a]["status"]] for a in APPROACHES) + " |")
    L.append("")
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
