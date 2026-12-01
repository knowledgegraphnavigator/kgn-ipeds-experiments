"""Run the reconciliation, the name-only baseline and the owl:sameAs test.

  1. Checks the snapshot against the facts the lead noted when running the
     query (43 of 45 matched, the two misses, the one-to-many, USC's two
     websites, ASU's name, the single Google KG ID), plus integrity checks on
     the inputs and outputs. Exit 0 only if every check passes.
  2. Classifies every institution's match (see build.py).
  3. Scores the name-only baseline with two string-similarity scorers.
  4. Writes the linked graph (schema:sameAs) as JSON-LD and Turtle, confirms
     the two files hold the same graph, and counts links with SPARQL.
  5. Builds the alternative, owl:sameAs for every P1771 match, runs an OWL RL
     reasoner over it and asks what got merged. The same queries run over the
     schema:sameAs graph for comparison.

Usage:
    python run.py
"""

import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

from build import (KGN, OUT, REF, SCHEMA, SNAPSHOT, SNAPSHOT_DATE, STATUS_LABEL, STATUS_ORDER, THRESHOLDS,
                   WD, WORK, baseline_outcomes, build, grade, host, name_baseline, scorers, write_outputs)

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"


def sparql(g, name):
    return [[None if v is None else str(v) for v in row] for row in g.query((Q / name).read_text())]


def check_lead_facts(insts, by_unitid, rows):
    """Each fact the lead saw in the snapshot, recomputed from the TSV."""
    unitids = [i["unitid"] for i in insts]
    matched = [u for u in unitids if by_unitid.get(u)]
    unmatched = sorted(u for u in unitids if not by_unitid.get(u))
    multi = {u: [it["qid"] for it in v] for u, v in by_unitid.items() if len(v) > 1}
    usc = by_unitid.get("123961", [])
    asu_name = next(i["name"] for i in insts if i["unitid"] == "104151")
    asu_label = by_unitid["104151"][0]["label"] if by_unitid.get("104151") else None
    with_kg = [it for v in by_unitid.values() for it in v if it["kg_ids"]]
    names = {i["unitid"]: i["name"] for i in insts}
    return [
        ("43 of 45 UNITIDs match a Wikidata item via P1771", len(matched) == 43 and len(unitids) == 45,
         f"{len(matched)} of {len(unitids)}"),
        ("Unmatched: 242972 (NUC University) and 441371 (Ultimate Medical Academy)",
         unmatched == ["242972", "441371"], ", ".join(f"{u} ({names[u]})" for u in unmatched)),
        ("232946 (Northern Virginia Community College) maps to two items",
         list(multi) == ["232946"] and len(multi["232946"]) == 2,
         "; ".join(f"{u}: " + ", ".join(f"{it['qid']} ({it['label']})" for it in by_unitid[u]) for u in multi)),
        ("123961 (USC) has two official websites, .edu and .cn",
         len(usc) == 1 and sorted(host(w) for w in usc[0]["websites"]) == ["usc.cn", "usc.edu"],
         ", ".join(usc[0]["websites"]) if usc else "no item"),
        ("104151 is 'Arizona State University Campus Immersion' in IPEDS; the item is 'Arizona State University'",
         asu_name == "Arizona State University Campus Immersion" and asu_label == "Arizona State University",
         f"{asu_name} -> {asu_label}"),
        ("Only one item (UW, Q219563) has a Google KG ID, and its label is the bare QID",
         len(with_kg) == 1 and with_kg[0]["qid"] == "Q219563" and with_kg[0]["label"] == "Q219563",
         ", ".join(f"{it['qid']} label={it['label']} kg={'/'.join(it['kg_ids'])}" for it in with_kg)),
    ]


def check_inputs(insts, snapshot, by_unitid):
    rq = (REF / "wikidata-query.rq").read_text()
    values = re.findall(r'"(\d+)"', rq.split("VALUES", 1)[1].split("}", 1)[0])
    unitids = [i["unitid"] for i in insts]
    opeids = [i["opeid"] for i in insts]
    return [
        ("The query's VALUES list is exactly the 45 UNITIDs", sorted(values) == sorted(unitids),
         f"{len(values)} values"),
        ("Every snapshot UNITID is one of the 45", all(r["ipeds_unitid"] in unitids for r in snapshot),
         f"{len(snapshot)} rows"),
        ("Every OPE ID is an 8-character digit string (leading zeros kept)",
         all(len(o) == 8 and o.isdigit() for o in opeids), f"{sum(o.startswith('0') for o in opeids)} start with 0"),
        ("OPE IDs are unique", len(set(opeids)) == len(opeids), f"{len(set(opeids))} distinct"),
    ]


def owl_test(rows, linked):
    """owl:sameAs for every P1771 match, closed under OWL RL, vs. the schema:sameAs graph."""
    import owlrl
    import rdflib
    from rdflib.namespace import OWL
    S, K = rdflib.Namespace(SCHEMA), rdflib.Namespace(KGN)

    def facts_only(g):
        h = rdflib.Graph()
        for t in g:
            if t[1] not in (S.sameAs, K.heldCandidate):
                h.add(t)
        return h

    owl_g = facts_only(linked)
    owl_g.parse(WORK / "owl-sameas.ttl", format="turtle")
    base_owl = len(owl_g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(owl_g)
    schema_g = rdflib.Graph()
    for t in linked:
        schema_g.add(t)
    base_schema = len(schema_g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(schema_g)

    def summary(g):
        merged = sparql(g, "merged-items.rq")
        conflicts = sparql(g, "conflicting-facts.rq")
        return {"merged_items": [[a.rsplit("/", 1)[1], b.rsplit("/", 1)[1]] for a, b in merged],
                "conflicting": [{"unitid": i.rsplit("/", 1)[1], "name": n, "inceptions": int(c),
                                 "dates": sorted(d.split()), "labels": sorted(l.split(" | ")) if l else []}
                                for i, n, c, d, l in conflicts]}

    # What each held-back item would hand its institution under owl:sameAs.
    inherited = []
    for r in rows:
        for m in r["matches"]:
            if m["link"] != "held":
                continue
            inst = rdflib.URIRef(f"https://knowledgegraphnavigator.com/id/ipeds/{r['unitid']}")
            got = {"label": sorted(str(o) for o in owl_g.objects(inst, rdflib.RDFS.label)),
                   "inception": sorted(str(o) for o in owl_g.objects(inst, K.inception)),
                   "url": sorted(str(o) for o in owl_g.objects(inst, S.url))}
            inherited.append({"unitid": r["unitid"], "name": r["name"], "qid": m["qid"], "label": m["label"],
                              "reason": m["hold_reason"], "after_reasoning": got})
    return {"owl": {"triples_before": base_owl, "triples_after": len(owl_g), **summary(owl_g)},
            "schema": {"triples_before": base_schema, "triples_after": len(schema_g), **summary(schema_g)},
            "held_inherited": inherited}


def main():
    import owlrl
    import rapidfuzz
    import rdflib
    from rdflib.compare import isomorphic

    insts, snapshot, by_unitid, rows = build()
    jpath, tpath, n_triples = write_outputs(rows)

    # JSON-LD and Turtle must hold the same graph.
    gj, gt = rdflib.Graph(), rdflib.Graph()
    gj.parse(jpath, format="json-ld")
    gt.parse(tpath, format="turtle")
    links = sparql(gt, "links-by-status.rq")

    checks = check_lead_facts(insts, by_unitid, rows) + check_inputs(insts, snapshot, by_unitid)
    pairs = [m for r in rows for m in r["matches"]]
    n_same = sum(m["link"] == "sameAs" for m in pairs)
    n_held = sum(m["link"] == "held" for m in pairs)
    checks += [
        ("JSON-LD and Turtle files hold isomorphic graphs", isomorphic(gj, gt), f"{len(gt)} triples"),
        ("SPARQL link counts match the Python classification",
         sum(int(x[2]) for x in links) == n_same and sum(int(x[3]) for x in links) == n_held,
         f"{n_same} sameAs, {n_held} held"),
    ]

    # Name-only baseline, two scorers.
    baseline = OrderedDict()
    for sname, fn in scorers().items():
        base, n_cands = name_baseline(insts, by_unitid, fn)
        baseline[sname] = {"candidates": n_cands,
                           "outcomes": {str(t): baseline_outcomes(base, t) for t in THRESHOLDS},
                           "rows": base}

    owl = owl_test(rows, gt)

    pair_counter = lambda key: dict(Counter(m[key] or "none" for m in pairs))
    p856 = [w for v in by_unitid.values() for it in v for w in it["websites"]]
    results = {
        "snapshot": {"date": SNAPSHOT_DATE, "file": f"reference/{SNAPSHOT.name}", "query": "reference/wikidata-query.rq",
                     "endpoint": "https://query.wikidata.org/sparql", "rows": len(snapshot),
                     "unitid_item_pairs": len(pairs), "distinct_items": len({m['qid'] for m in pairs})},
        "engines": {"rdflib": rdflib.__version__, "owlrl": owlrl.__version__, "rapidfuzz": rapidfuzz.__version__},
        "checks": [{"check": c, "pass": bool(ok), "detail": d} for c, ok, d in checks],
        "status_counts": OrderedDict((s, sum(r["status"] == s for r in rows)) for s in STATUS_ORDER),
        "status_labels": STATUS_LABEL,
        "pairs": {"name_relation": pair_counter("name_relation"), "scope": pair_counter("scope"),
                  "domain": pair_counter("domain"), "link": pair_counter("link")},
        "p856": {"values": len(p856), "http": sum(w.startswith("http://") for w in p856),
                 "https": sum(w.startswith("https://") for w in p856),
                 "items_without": sum(1 for m in pairs if not m["websites"])},
        "kg_ids": [{"qid": m["qid"], "kg_id": k} for m in pairs for k in m["kg_ids"]],
        "graph": {"triples": len(gt), "sameAs": n_same, "held": n_held,
                  "links_by_status": [{"status": s, "institutions": int(i), "sameAs": int(a), "held": int(h)}
                                      for s, i, a, h in links]},
        "baseline": baseline,
        "owl_test": owl,
        "institutions": [{k: r[k] for k in ("unitid", "opeid", "name", "alias_raw", "web_url", "host", "state",
                                             "status", "flags")} |
                         {"matches": [{k: m[k] for k in ("qid", "label", "websites", "hosts", "kg_ids", "inceptions",
                                                         "name_relation", "qualifier", "scope", "domain", "link",
                                                         "hold_reason", "label_missing")} for m in r["matches"]]}
                         for r in rows],
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = write_report(results)
    print(report)
    return all(c["pass"] for c in results["checks"])


def write_report(res):
    sc, s = res["status_counts"], res["snapshot"]
    L = ["# Results: from local IDs to global entities", "",
         f"Wikidata snapshot of {s['date']} ({s['file']}): {s['rows']} rows, {s['unitid_item_pairs']} UNITID-item "
         f"pairs, {s['distinct_items']} distinct items. Engines: rdflib {res['engines']['rdflib']}, "
         f"owlrl {res['engines']['owlrl']}, rapidfuzz {res['engines']['rapidfuzz']}.", "",
         "## Checks", "", "| Check | Result | Detail |", "|---|---|---|"]
    L += [f"| {c['check']} | {'✓' if c['pass'] else '✗'} | {c['detail']} |" for c in res["checks"]]
    L += ["", "## Match status (45 institutions)", "", "| Status | Institutions |", "|---|---|"]
    L += [f"| {res['status_labels'][k]} | {v} |" for k, v in sc.items()]
    L += ["", "| Institution | UNITID | Status | Wikidata | Notes |", "|---|---|---|---|---|"]
    for r in res["institutions"]:
        if r["status"] == "clean" and not r["flags"]:
            continue
        items = ", ".join(f"{m['qid']} ({m['label']}, {m['link']})" for m in r["matches"]) or "none"
        L.append(f"| {r['name']} | {r['unitid']} | {r['status']} | {items} | {'; '.join(r['flags'])} |")
    p = res["pairs"]
    L += ["", "Rows not listed above are clean one-to-one matches with no flags.", "",
          "## Per UNITID-item pair", "",
          f"- Name vs. label: {', '.join(f'{k} {v}' for k, v in sorted(p['name_relation'].items()))}",
          f"- Scope: {', '.join(f'{k} {v}' for k, v in sorted(p['scope'].items()))}",
          f"- Website host: {', '.join(f'{k} {v}' for k, v in sorted(p['domain'].items()))}",
          f"- P856 values: {res['p856']['values']} ({res['p856']['https']} https, {res['p856']['http']} http); "
          f"items without one: {res['p856']['items_without']}",
          f"- Google KG IDs: {', '.join(k['qid'] + ' ' + k['kg_id'] for k in res['kg_ids'])}", "",
          "## Linked graph", "",
          f"{res['graph']['triples']:,} triples. {res['graph']['sameAs']} schema:sameAs links, "
          f"{res['graph']['held']} held back as kgn:heldCandidate.", "",
          "| Status | Institutions | sameAs | Held |", "|---|---|---|---|"]
    L += [f"| {x['status']} | {x['institutions']} | {x['sameAs']} | {x['held']} |" for x in res["graph"]["links_by_status"]]
    L += ["", "## Name-only baseline", ""]
    for name, b in res["baseline"].items():
        L += [f"Scorer `{name}`, best of {b['candidates']} snapshot labels per IPEDS name. "
              "Accepted when score >= threshold and not tied.", "",
              "| Threshold | Correct | Wrong | Tie | Missed | Correctly rejected |", "|---|---|---|---|---|---|"]
        L += [f"| {t} | {o['correct']} | {o['wrong']} | {o['tie']} | {o['missed']} | {o['correctly_rejected']} |"
              for t, o in b["outcomes"].items()]
        L += ["", "| IPEDS name | Best label | Score | Runner-up | Score | ID match? |", "|---|---|---|---|---|---|"]
        for r in b["rows"]:
            if r["best_is_id_match"] and not r["tie"] and r["best_score"] >= 90:
                continue
            ok = "tie" if r["tie"] else ("yes" if r["best_is_id_match"] else "no" if r["truth"] else "no item")
            L.append(f"| {r['name']} | {r['best_label']} | {r['best_score']} | {r['second_label']} | "
                     f"{r['second_score']} | {ok} |")
        L += ["", "Names not listed scored 90 or more on the right item with no tie.", ""]
    o = res["owl_test"]
    L += ["## owl:sameAs vs. schema:sameAs under OWL RL", "",
          "| Graph | Triples before | After reasoning | Wikidata items merged | Institutions with >1 inception or label |",
          "|---|---|---|---|---|"]
    for k, lab in (("owl", "owl:sameAs for every P1771 match"), ("schema", "schema:sameAs, held links kept out")):
        v = o[k]
        L.append(f"| {lab} | {v['triples_before']:,} | {v['triples_after']:,} | "
                 f"{', '.join(a + ' = ' + b for a, b in v['merged_items']) or 'none'} | "
                 f"{'; '.join(c['name'] + ' (' + ', '.join(c['dates']) + ')' for c in v['conflicting']) or 'none'} |")
    L += ["", "Held-back items and what they hand the institution under owl:sameAs:", ""]
    for h in o["held_inherited"]:
        a = h["after_reasoning"]
        L.append(f"- {h['name']} <- {h['qid']} ({h['label']}; held: {', '.join(h['reason'])}): labels "
                 f"{a['label']}, inception {a['inception']}, url {a['url']}")
    L.append("")
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
