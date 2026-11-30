"""Build viz/index.html: one institution in three ontologies, plus the
competency-question table. Run after run.py.

For every institution, this script reads the real triples from each model and
turns two facts into a small tree: out-of-state undergraduate tuition and fees
(2024-25), and the six-year graduation rate of the 2018 bachelor's-seeking
cohort, plus the school's identity and location.
"""

import json
from pathlib import Path

import pyoxigraph as ox

from build import ID, KGN, MODELS, OUT, SCHEMA, WB, load, load_graph, write_graphs

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"
Q = HERE / "queries"

RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
PREFIXES = {
    "schema": [("schema:", SCHEMA), ("ipeds:", ID)],
    "wikibase": [("wdt:", WB + "prop/direct/"), ("ps:", WB + "prop/statement/"), ("pq:", WB + "prop/qualifier/"),
                 ("pr:", WB + "prop/reference/"), ("p:", WB + "prop/"), ("kwd:", WB + "entity/"),
                 ("kws:", WB + "statement/"), ("kwr:", WB + "reference/"), ("wikibase:", "http://wikiba.se/ontology#"),
                 ("prov:", "http://www.w3.org/ns/prov#"), ("rdfs:", "http://www.w3.org/2000/01/rdf-schema#"),
                 ("ipeds:", ID)],
    "owl": [("kgn:", KGN), ("obs:", ID + "obs/"), ("cohort:", ID + "cohort/"), ("survey:", ID + "survey/"),
            ("period:", ID + "period/"), ("measure:", ID + "measure/"), ("ipeds:", ID),
            ("rdfs:", "http://www.w3.org/2000/01/rdf-schema#")],
}
XSD = "http://www.w3.org/2001/XMLSchema#"


def qname(model, iri):
    for p, ns in PREFIXES[model]:
        if iri.startswith(ns):
            return p + iri[len(ns):]
    return iri


def literal(t):
    dt = t.datatype.value.replace(XSD, "")
    if dt in ("integer", "decimal", "double"):
        v = float(t.value)
        return f"{int(v):,}" if v.is_integer() else t.value
    if dt == "string" or dt.endswith("langString"):
        return f'"{t.value}"'
    if dt.endswith("#wktLiteral"):
        return f'"{t.value}"^^geo:wktLiteral'
    return f'"{t.value}"^^xsd:{dt}'


def out_edges(store, node):
    return [(q.predicate, q.object) for q in store.quads_for_pattern(node, None, None)]


def types(store, model, node):
    return [qname(model, o.value) for p, o in out_edges(store, node) if p.value == RDF_TYPE
            and not o.value.endswith(("#BestRank", "#NamedIndividual"))]


# Display order of edges; anything not listed goes last.
ORDER = ["schema:name", "schema:identifier", "schema:address", "schema:geo", "schema:makesOffer",
         "schema:additionalProperty", "schema:category", "schema:price", "schema:priceCurrency",
         "schema:eligibleRegion", "schema:ineligibleRegion", "schema:propertyID", "schema:value", "schema:unitText",
         "schema:description", "schema:streetAddress", "schema:addressLocality", "schema:addressRegion",
         "schema:postalCode", "schema:addressCountry", "schema:latitude", "schema:longitude",
         "rdfs:label", "wdt:P1771", "wdt:P625", "wdt:tuitionAndFees", "p:tuitionAndFees", "wdt:graduationRate",
         "p:graduationRate", "ps:", "pq:appliesToPart", "pq:residency", "pq:academicYear", "pq:cohortStartYear",
         "pq:normalTimePercent", "pq:P585", "pq:unit", "wikibase:rank", "prov:wasDerivedFrom", "pr:P248",
         "pr:ipedsVariable", "kgn:unitid", "kgn:state", "kgn:institution", "kgn:measure", "kgn:value", "kgn:unit",
         "kgn:studentLevel", "kgn:residency", "kgn:period", "kgn:cohort", "kgn:cohortType", "kgn:entryYear",
         "kgn:normalTimePercent", "kgn:statusDate", "kgn:fromSurvey", "kgn:ipedsVariable"]


def ordered(kids):
    def key(c):
        e = c["edge"]
        for i, o in enumerate(ORDER):
            if e == o or (o.endswith(":") and e.startswith(o)):
                return (i, c["node"]["label"])
        return (len(ORDER), e)
    return sorted(kids, key=key)


def tree(store, model, node, expand, skip=(), depth=0):
    """A nested dict for the visualization. expand(node) decides whether a
    resource's own triples are drawn; literals and other IRIs are leaves."""
    if isinstance(node, ox.Literal):
        return {"label": literal(node), "kind": "literal"}
    kind = "bnode" if isinstance(node, ox.BlankNode) else "iri"
    label = "_:" + (types(store, model, node) or ["node"])[0].split(":")[-1] if kind == "bnode" else qname(model, node.value)
    n = {"label": label, "kind": kind, "types": types(store, model, node) if kind == "iri" else []}
    if depth > 0 and not expand(node):
        return n
    kids = []
    for p, o in out_edges(store, node):
        if p.value == RDF_TYPE or p.value in skip:
            continue
        kids.append({"edge": qname(model, p.value), "node": tree(store, model, o, expand, skip, depth + 1)})
    n["children"] = ordered(kids)
    return n


def find(store, q):
    return [list(s) for s in store.query(q)]


def tagged_tree(store, model, root, expand, keep_edge, skip=()):
    """tree() for the root, keeping only root edges that keep_edge accepts."""
    kids = []
    for p, o in out_edges(store, root):
        if p.value == RDF_TYPE or p.value in skip or not keep_edge(p.value, o):
            continue
        kids.append({"edge": qname(model, p.value), "node": tree(store, model, o, expand, skip, 1)})
    return ordered(kids)


def view(store, model, u):
    root = ox.NamedNode(ID + u)
    n = {"label": qname(model, root.value), "kind": "iri", "root": True,
         "types": types(store, model, root)}
    if model == "schema":
        offer = {r[0] for r in find(store, f"""PREFIX schema: <{SCHEMA}>
            SELECT ?o WHERE {{ <{ID}{u}> schema:makesOffer ?o . ?o schema:category "Undergraduate" ; schema:ineligibleRegion ?r }}""")}
        pv = {r[0] for r in find(store, f"""PREFIX schema: <{SCHEMA}>
            SELECT ?pv WHERE {{ <{ID}{u}> schema:additionalProperty ?pv . ?pv schema:propertyID "GR2024 GRTYPE 9/8" }}""")}
        keep = lambda p, o: (p not in (SCHEMA + "makesOffer", SCHEMA + "additionalProperty", SCHEMA + "url",
                                       SCHEMA + "alternateName")
                             or (p == SCHEMA + "makesOffer" and o in offer)
                             or (p == SCHEMA + "additionalProperty" and o in pv))
        n["children"] = tagged_tree(store, model, root, lambda x: isinstance(x, ox.BlankNode), keep)
    elif model == "wikibase":
        W = WB + "prop/"
        sts = {ox.NamedNode(f"{WB}statement/{u}-{c}") for c in ("ug_tuition_fees_out_of_state", "gr4_rate_150_bach_pct")}
        keep = lambda p, o: (p in ("http://www.w3.org/2000/01/rdf-schema#label", W + "direct/P1771", W + "direct/P625",
                                   W + "direct/tuitionAndFees", W + "direct/graduationRate")
                             or (p in (W + "tuitionAndFees", W + "graduationRate") and o in sts))
        expand = lambda x: x in sts or x.value.startswith(WB + "reference/")
        n["children"] = tagged_tree(store, model, root, expand, keep)
    else:
        obs = [ox.NamedNode(f"{ID}obs/{u}-{c}") for c in ("ug_tuition_fees_out_of_state", "gr4_rate_150_bach_pct")]
        keep = lambda p, o: p in ("http://www.w3.org/2000/01/rdf-schema#label", KGN + "unitid", KGN + "state")
        n["children"] = tagged_tree(store, model, root, lambda x: False, keep)
        expand = lambda x: x in obs or x.value.startswith(ID + "cohort/")
        for o in obs:
            if next(store.quads_for_pattern(o, None, None), None) is None:
                continue
            t = tree(store, model, o, expand, skip={KGN + "institution"}, depth=0)
            # the cohort also points back to the institution; drop that repeat
            for c in t["children"]:
                if c["edge"] == "kgn:cohort":
                    c["node"]["children"] = [k for k in c["node"].get("children", []) if k["edge"] != "kgn:institution"]
            n["children"].append({"edge": "kgn:institution", "reverse": True, "node": t})
    return n


def strip_header(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("PREFIX")).strip() + "\n"


def main():
    insts = load()
    paths = write_graphs(insts)
    res = json.loads((OUT / "results.json").read_text())
    stores = {m: load_graph(m, paths) for m in MODELS}
    views = {i["unitid"]: {m: view(stores[m], m, i["unitid"]) for m in MODELS} for i in insts}
    queries = {}
    for c in res["cqs"]:
        queries[c["id"]] = {m: strip_header((Q / c["id"] / f"{m}.rq").read_text()) for m in MODELS}
        for m in c["shortcuts"]:
            queries[c["id"]][m + "-shortcut"] = strip_header((Q / c["id"] / f"{m}-shortcut.rq").read_text())
    data = {"institutions": [{"unitid": i["unitid"], "name": i["name"], "state": i["state"],
                              "sector": i["sector"]} for i in insts],
            "views": views, "answers": res["answers"], "cqs": res["cqs"], "sizes": res["sizes"],
            "queries": queries, "engine": res["engine"], "values": res["values"],
            "cardinality": res["owl_cardinality"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page) / 1000:,.0f} KB)")


if __name__ == "__main__":
    main()
