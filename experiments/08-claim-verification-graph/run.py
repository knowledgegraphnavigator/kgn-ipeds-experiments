"""Load the claim graph, query it, validate it, and write the results.

  1. Builds the claims and statuses (build.py) and writes the JSON-LD graph.
  2. Checks every claim's evidence against crawl/pages.json, character for
     character: no claim may come from anywhere else.
  3. Parses the JSON-LD with two engines (pyoxigraph and rdflib) and checks
     they read the same number of triples.
  4. Runs the four SPARQL queries in queries/ in Oxigraph and checks each
     answer against the same numbers computed in Python.
  5. Validates the graph with the SHACL shapes in shapes/ (pyshacl), then
     seeds one defect per shape and checks that each one is caught.

Writes output/results.md and output/results.json. Exits 0 when every check
passes.

Usage:
    python run.py
"""

import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import pyoxigraph as ox
import pyshacl
import rdflib

from build import ID, KGN, OUT, STATUSES, verify, write_jsonld

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"
SHAPES = HERE / "shapes" / "claims.shacl.ttl"
P = f"PREFIX kgn: <{KGN}> PREFIX schema: <https://schema.org/> "


def resolve(page, field):
    """The exact pages.json value an evidence_field points to (as a string)."""
    m = re.fullmatch(r"org\[(\d)\]\.(\w+)", field)
    if m:
        v = page["org"][int(m.group(1))][m.group(2)]
    else:
        m = re.fullmatch(r"c\.(\w+)\[(\d)\]", field)
        v = page["c"][m.group(1)][int(m.group(2))]
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def term(t):
    if t is None:
        return None
    v = t.value
    return v.replace(KGN, "kgn:").replace("https://schema.org/", "schema:") if isinstance(t, ox.NamedNode) else v


def select(store, path):
    res = store.query(path.read_text(encoding="utf-8"))
    names = [v.value for v in res.variables]
    return [{n: term(row[n]) for n in names} for row in res]


# Seeded defects: (shape that should catch it, description, SPARQL Update on a copy of the graph, focus node)
C1, C2 = f"{ID}claim/104151-08", f"{ID}claim/122755-08"
MUTATIONS = [
    ("ClaimShape", "A claim loses its evidence snippet",
     f"{P} DELETE WHERE {{ <{C1}> kgn:evidence ?e }}", C1),
    ("ClaimShape", "A claim gets the status 'missing', which only missing facts may have",
     f"{P} DELETE {{ <{C1}> kgn:status ?s }} INSERT {{ <{C1}> kgn:status kgn:missing }} WHERE {{ <{C1}> kgn:status ?s }}", C1),
    ("ComparedClaimShape", "A stale claim loses the IPEDS field it was compared with",
     f"{P} DELETE WHERE {{ <{C2}> kgn:comparedField ?f }}", C2),
    ("MissingFactShape", "A missing fact loses the page that was checked",
     f"{P} DELETE WHERE {{ <{ID}missing/130697-name> kgn:checkedPage ?p }}", f"{ID}missing/130697-name"),
    ("PageShape", "A page loses its fetch time",
     f"{P} DELETE WHERE {{ <https://www.asu.edu/> kgn:fetched ?t }}", "https://www.asu.edu/"),
]


def shacl(graph, shapes):
    conforms, report, _ = pyshacl.validate(graph, shacl_graph=shapes, inference="none", advanced=True)
    sh = rdflib.Namespace("http://www.w3.org/ns/shacl#")
    def node_shape(s):  # a property shape reports itself; name the node shape that holds it
        parent = next(shapes.subjects(sh.property, s), None)
        return str(parent if parent is not None else s).split("#")[-1]
    hits = [(str(report.value(r, sh.focusNode)), node_shape(report.value(r, sh.sourceShape)))
            for r in report.subjects(rdflib.RDF.type, sh.ValidationResult)]
    return conforms, hits


def main():
    t0 = time.perf_counter()
    v = verify()
    full, _ = write_jsonld(v)
    claims, missing, insts, pages = v["claims"], v["missing"], v["institutions"], v["pages"]
    checks = {}

    # 2. evidence comes from pages.json, character for character
    byurl = {p["u"]: p for p in pages}
    bad = [c["claim_id"] for c in claims
           if c["source_url"] not in byurl or byurl[c["source_url"]]["unitid"] != c["unitid"]
           or resolve(byurl[c["source_url"]], c["evidence_field"]) != c["evidence"]]
    checks["evidence_verbatim_in_pages_json"] = not bad

    # 3. two JSON-LD parsers, one graph
    text = full.read_text(encoding="utf-8")
    store = ox.Store()
    store.load(text.encode("utf-8"), format=ox.RdfFormat.JSON_LD)
    g = rdflib.Graph()
    g.parse(data=text, format="json-ld")
    triples = {"pyoxigraph": len(store), "rdflib": len(g)}
    checks["parsers_agree_on_triple_count"] = triples["pyoxigraph"] == triples["rdflib"]
    t_load = time.perf_counter()

    # 4. queries, checked against Python
    q1 = select(store, Q / "status_counts.rq")
    q2 = select(store, Q / "mismatches.rq")
    q3 = select(store, Q / "no_org_node.rq")
    q4 = select(store, Q / "status_by_property.rq")
    py_status = Counter(c["status"] for c in claims) + Counter(m["status"] for m in missing)
    sparql_status = Counter()
    for r in q1:
        sparql_status[r["status"]] += int(r["n"])
    checks["q1_status_counts_match_python"] = dict(sparql_status) == dict(py_status)
    checks["q2_mismatch_rows_match_python"] = len(q2) == py_status["mismatch"]
    py_no_org = sorted(i["name"] for i in insts if i["crawled"] and i["jsonld"] != "organization node")
    checks["q3_no_org_institutions_match_python"] = sorted(r["institution"] for r in q3) == py_no_org
    py_prop = Counter((c["property"], c["status"]) for c in claims)
    sparql_prop = Counter({(r["property"].split(":")[1], r["status"]): int(r["n"]) for r in q4})
    checks["q4_status_by_property_match_python"] = sparql_prop == py_prop
    t_query = time.perf_counter()

    # 5. SHACL on the real graph, then one seeded defect per shape
    shapes = rdflib.Graph().parse(SHAPES, format="turtle")
    conforms, hits = shacl(g, shapes)
    checks["shacl_conforms"] = conforms
    seeded = []
    for shape, what, update, focus in MUTATIONS:
        m = ox.Store()
        m.load(text.encode("utf-8"), format=ox.RdfFormat.JSON_LD)
        m.update(update)
        mg = rdflib.Graph().parse(data=m.dump(format=ox.RdfFormat.N_TRIPLES, from_graph=ox.DefaultGraph()).decode("utf-8"), format="nt")
        ok, mh = shacl(mg, shapes)
        caught = (not ok) and any(f == focus and s == shape for f, s in mh)
        seeded.append({"shape": shape, "defect": what, "focus": focus.replace(ID, "ipeds:"), "caught": caught})
    checks["every_seeded_defect_caught"] = all(s["caught"] for s in seeded)
    t_shacl = time.perf_counter()

    # summaries
    home = [p for p in pages if p["page"] == "home"]
    crawled = [i for i in insts if i["crawled"]]
    jsonld_mix = Counter(i["jsonld"] for i in insts)
    by_inst = defaultdict(Counter)
    for c in claims:
        by_inst[c["unitid"]][c["status"]] += 1
    for m in missing:
        by_inst[m["unitid"]][m["status"]] += 1
    claim_status = Counter(c["status"] for c in claims)
    by_kind = {k: dict(Counter(c["status"] for c in claims if c["source_kind"] == k)) for k in ["jsonld", "text"]}
    by_page = {k: sum(1 for c in claims if c["page_kind"] == k) for k in ["home", "facts"]}
    compared = sum(claim_status[s] for s in ["match", "mismatch", "stale", "definitional"])
    ratio = [c for c in claims if c["property"] == "studentFacultyRatio"]
    names = {i["unitid"]: i["name"] for i in insts}

    def pick(cid):
        c = next(c for c in claims if c["claim_id"] == cid)
        return {"claim_id": cid, "institution": names[c["unitid"]], "property": c["property"], "value": c["value"],
                "status": c["status"], "ipeds_field": c["field"], "ipeds_value": c["ipeds_value"],
                "rule_note": c["rule_note"], "evidence": c["evidence"], "source_url": c["source_url"]}

    notable = [pick(x) for x in ["104151-09", "242972-01", "242972-02", "123961-01", "190594-04", "190594-03",
                                 "230038-04", "230038-03", "122755-08", "123961-06", "233374-10", "223232-05",
                                 "441371-08", "113856-02", "129367-04", "454227-03"]]
    results = {
        "crawl": {"date": "2026-11-29 (US time; fetch timestamps are UTC 2026-11-30)", "pages": len(pages),
                  "homepages": len(home), "facts_pages": len(pages) - len(home),
                  "institutions_in_dataset": len(insts), "institutions_crawled": len(crawled),
                  "not_crawled": [i["name"] for i in insts if not i["crawled"]]},
        "homepage_jsonld": {k: jsonld_mix[k] for k in ["organization node", "JSON-LD, no organization node",
                                                       "no JSON-LD", "not crawled"]},
        "homepage_jsonld_institutions": {k: sorted(i["name"] for i in insts if i["jsonld"] == k)
                                         for k in ["JSON-LD, no organization node", "no JSON-LD", "not crawled"]},
        "claims": {"total": len(claims), "institutions_with_claims": len({c["unitid"] for c in claims}),
                   "by_source_kind": {k: sum(by_kind[k].values()) for k in by_kind},
                   "by_page_kind": by_page, "status": {s: claim_status[s] for s in STATUSES[:-1]},
                   "status_by_source_kind": by_kind, "compared_with_ipeds": compared},
        "missing_facts": {"total": len(missing),
                          "by_property": dict(Counter(m["property"] for m in missing)),
                          "institutions": len({m["unitid"] for m in missing})},
        "status_counts_sparql": {s: sparql_status[s] for s in STATUSES},
        "status_by_property": {p: dict(sorted(Counter(c["status"] for c in claims if c["property"] == p).items()))
                               for p in sorted({c["property"] for c in claims})},
        "student_faculty_ratio": [{"institution": names[c["unitid"]], "page": c["page_kind"], "page_value": c["value"],
                                   "ipeds_value": c["ipeds_value"], "status": c["status"]} for c in ratio],
        "mismatches": [{"institution": r["institution"], "property": r["property"], "claimed": r["claimed"],
                        "ipeds_value": r["ipedsValue"], "field": r["field"], "page": r["page"],
                        "rule_note": r["ruleNote"]} for r in q2],
        "no_org_node": [{"institution": r["institution"], "homepage": r["homepage"], "jsonld_blocks": int(r["blocks"]),
                         "missing_facts": int(r["missingFacts"])} for r in q3],
        "notable": notable,
        "by_institution": {u: {"name": names[u], **{s: by_inst[u][s] for s in STATUSES if by_inst[u][s]}}
                           for u in sorted(by_inst, key=lambda u: names[u])},
        "graph": {"triples": triples, "shacl_conforms": conforms, "shacl_results_on_real_graph": len(hits),
                  "seeded_defects": seeded},
        "claim_table": [{k: c[k] for k in ["claim_id", "unitid", "source_kind", "page_kind", "property", "value",
                                           "status", "rule", "field", "ipeds_value"]} for c in claims],
        "checks": checks,
        "skipped_evidence_mismatches": bad,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "results.md").write_text(markdown(results), encoding="utf-8")
    print(f"build+evidence {t_load - t0:.2f}s, queries {t_query - t_load:.2f}s, SHACL {t_shacl - t_query:.2f}s")
    for k, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {k}")
    print(f"Wrote {OUT / 'results.md'}")
    return 0 if all(checks.values()) else 1


def markdown(r):
    n = lambda x: f"{x:,}"
    c, cl = r["crawl"], r["claims"]
    L = ["# Results: the claim verification graph", "",
         f"Crawl: {c['pages']} pages ({c['homepages']} homepages, {c['facts_pages']} facts or about pages) for "
         f"{c['institutions_crawled']} of {c['institutions_in_dataset']} institutions, {c['date']}. "
         f"Not crawled: {', '.join(c['not_crawled'])}.", "",
         "## Homepage JSON-LD", "", "| Homepage | Institutions |", "|---|---|"]
    for k, v in r["homepage_jsonld"].items():
        L.append(f"| {k} | {v} |")
    for k, v in r["homepage_jsonld_institutions"].items():
        L += ["", f"{k}: {', '.join(v)}."]
    L += ["", "## Claims", "",
          f"{n(cl['total'])} claims about {cl['institutions_with_claims']} institutions: "
          f"{cl['by_source_kind']['jsonld']} from JSON-LD, {cl['by_source_kind']['text']} from visible text; "
          f"{cl['by_page_kind']['home']} on homepages, {cl['by_page_kind']['facts']} on facts or about pages. "
          f"{cl['compared_with_ipeds']} could be compared with an IPEDS value.", "",
          f"Missing facts (IPEDS identity facts with no homepage JSON-LD claim): {n(r['missing_facts']['total'])} "
          f"across {r['missing_facts']['institutions']} institutions.", "",
          "| Status | Claims | JSON-LD | Visible text |", "|---|---|---|---|"]
    for s, v in cl["status"].items():
        L.append(f"| {s} | {v} | {cl['status_by_source_kind']['jsonld'].get(s, 0)} | "
                 f"{cl['status_by_source_kind']['text'].get(s, 0)} |")
    L.append(f"| missing (not a claim) | {r['missing_facts']['total']} | | |")
    L += ["", "## Status by property (Q4)", "", "| Property | " + " | ".join(STATUSES[:-1]) + " |",
          "|---|" + "---|" * 5]
    for p, d in r["status_by_property"].items():
        L.append(f"| {p} | " + " | ".join(str(d.get(s, "")) for s in STATUSES[:-1]) + " |")
    L += ["", "## Student-faculty ratios", "", "| Institution | Page | Page | IPEDS | Status |", "|---|---|---|---|---|"]
    for x in r["student_faculty_ratio"]:
        L.append(f"| {x['institution']} | {x['page']} | {x['page_value']}:1 | {float(x['ipeds_value']):g}:1 | {x['status']} |")
    L += ["", "## Mismatches (Q2)", "", "| Institution | Property | Page | IPEDS | Field |", "|---|---|---|---|---|"]
    for x in r["mismatches"]:
        L.append(f"| {x['institution']} | {x['property'].split(':')[1]} | {x['claimed']} | {x['ipeds_value']} | {x['field']} |")
    L += ["", "## No JSON-LD organization node on the homepage (Q3)", "",
          "| Institution | JSON-LD blocks | Missing facts |", "|---|---|---|"]
    for x in r["no_org_node"]:
        L.append(f"| {x['institution']} | {x['jsonld_blocks']} | {x['missing_facts']} |")
    L += ["", "## Notable claims", ""]
    for x in r["notable"]:
        L.append(f"- **{x['institution']}**, {x['property']} = {x['value']}: **{x['status']}**. {x['rule_note']}")
    g = r["graph"]
    L += ["", "## Graph and checks", "",
          f"Triples: {n(g['triples']['pyoxigraph'])} (pyoxigraph), {n(g['triples']['rdflib'])} (rdflib). "
          f"SHACL conforms: {g['shacl_conforms']} ({g['shacl_results_on_real_graph']} results).", "",
          "| Seeded defect | Shape | Caught |", "|---|---|---|"]
    for s in g["seeded_defects"]:
        L.append(f"| {s['defect']} | {s['shape']} | {'yes' if s['caught'] else 'NO'} |")
    L += ["", "| Check | Result |", "|---|---|"] + [f"| {k} | {'pass' if v else 'FAIL'} |" for k, v in r["checks"].items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
