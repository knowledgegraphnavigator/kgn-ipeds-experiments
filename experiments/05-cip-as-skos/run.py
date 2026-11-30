"""Load the SKOS schemes and the 8,034 offerings, check the schemes, join the
dataset to CIP 2020, and compare SKOS with a subClassOf model.

  1. Integrity checks on the CIP 2020 scheme (SPARQL, queries/integrity/) and
     on the source file itself (actions, cross-references, moves).
  2. The join: every dataset CIP code looked up in CIP 2020, completions
     rolled up by family and series through skos:broader, and the synopsis's
     numbers checked against the CSV.
  3. skos:broader+ from family 51 (queries/family-51-*.rq).
  4. The same hierarchy as rdfs:subClassOf, with the CIP 2010 to 2020 moves as
     owl:equivalentClass, run through an OWL 2 RL reasoner (owlrl), next to
     the SKOS version run through the same reasoner with the SKOS axioms.

Engines: rdflib builds the graphs, Oxigraph answers the SPARQL, owlrl reasons.
Writes output/results.json and output/results.md. Exits 0 when the scheme
passes its structural checks, every dataset code is found, the SKOS roll-ups
match the CSV and the SKOS model keeps every offering in one family.

Usage:
    python run.py
"""

import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import owlrl
import pyoxigraph as ox
import rdflib
from rdflib.namespace import RDF

from build import (ACTIVE, CIP, OFFERING, OUT, RETIRED_ACTIONS, build, class_model, edition_links, level,
                   parse_crossrefs, parse_replacement, skos_edition_model, strip_period)

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"
ERROR = rdflib.URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")  # where owlrl records inconsistencies

INTEGRITY = [  # (query file, label, must be zero for the run to pass)
    ("preflabel-count", "Concepts without exactly one skos:prefLabel", True),
    ("pref-alt-clash", "Same text as prefLabel and altLabel (S13)", True),
    ("broader-cycle", "Concepts that are their own ancestor", True),
    ("broader-missing", "skos:broader pointing outside the scheme", True),
    ("broader-count", "Series or codes without exactly one broader; families with one", True),
    ("notation-duplicate", "Duplicate notations", True),
    ("related-self", "Concepts cross-referenced to themselves", True),
    ("related-hierarchy-clash", "Cross-references to an ancestor or descendant (S27)", False),
    ("empty-groups", "Families or series with no narrower concepts", False),
    ("preflabel-shared", "Pairs of concepts that share a prefLabel", False),
]


def store_from(*graphs):
    s = ox.Store()
    for g in graphs:
        if isinstance(g, Path):
            s.bulk_load(path=str(g), format=ox.RdfFormat.TURTLE)
        else:
            # owlrl's closure includes generalized triples with literal subjects
            # (e.g. "168" a rdfs:Literal), which plain RDF can't hold: drop them
            clean = rdflib.Graph()
            for t in g:
                if not isinstance(t[0], rdflib.Literal):
                    clean.add(t)
            s.bulk_load(clean.serialize(format="nt", encoding="utf-8"), format=ox.RdfFormat.N_TRIPLES)
    return s


def val(term):
    if term is None:
        return None
    if isinstance(term, ox.Literal):
        if term.datatype == ox.NamedNode("http://www.w3.org/2001/XMLSchema#integer"):
            return int(term.value)
        return term.value
    s = term.value
    return s.rsplit("/", 1)[1] if "/id/ipeds/" in s else s


def select(store, name):
    q = (Q / f"{name}.rq").read_text()
    res = store.query(q)
    cols = [v.value for v in res.variables]
    return [dict(zip(cols, (val(x) for x in sol))) for sol in res]


def source_checks(cip_rows):
    """Checks on the NCES file itself, before any RDF."""
    by = {r["code"]: r for r in cip_rows}
    active = {c for c, r in by.items() if r["action"] in ACTIVE}
    actions = Counter(r["action"] for r in cip_rows)
    levels = Counter((level(r["code"]), "active" if r["action"] in ACTIVE else "retired") for r in cip_rows)
    refs, to_missing, to_retired, title_differs, self_refs = [], [], [], [], []
    for r in cip_rows:
        for code, title in parse_crossrefs(r["crossrefs"]):
            refs.append((r["code"], code))
            if code not in by:
                to_missing.append({"from": r["code"], "to": code, "text": title})
            elif code not in active:
                to_retired.append({"from": r["code"], "to": code, "text": title, "action": by[code]["action"]})
            elif strip_period(by[code]["title"]) != title:
                title_differs.append({"from": r["code"], "to": code, "text": title,
                                      "title": strip_period(by[code]["title"])})
            if code == r["code"]:
                self_refs.append(code)
    unparsed = sum(1 for r in cip_rows if r["crossrefs"] and not parse_crossrefs(r["crossrefs"]))
    pairs = set(refs)
    reciprocal = sum(1 for a, b in pairs if (b, a) in pairs) // 2
    refs_from_retired = sum(1 for a, _ in refs if a not in active)
    # Moves and deletions
    moved_from = [r for r in cip_rows if r["action"] == "Moved from"]
    deleted = [r for r in cip_rows if r["action"] == "Deleted"]
    moved_to = {r["code"] for r in cip_rows if r["action"] == "Moved to"}
    targets = Counter(parse_replacement(r["definition"]) for r in moved_from)
    bad_move = [r["code"] for r in moved_from if parse_replacement(r["definition"]) not in moved_to]
    bad_delete = [r["code"] for r in deleted if parse_replacement(r["definition"]) not in active]
    links = edition_links(cip_rows)
    cross_family = [e for e in links if e["old"][:2] != e["new"][:2]]
    return {
        "actions": dict(actions.most_common()),
        "concepts": {"active": {k[0]: v for k, v in levels.items() if k[1] == "active"},
                     "retired": {k[0]: v for k, v in levels.items() if k[1] == "retired"}},
        "crossrefs": {"rows_with_refs": sum(1 for r in cip_rows if r["crossrefs"]), "rows_unparsed": unparsed,
                      "refs": len(refs), "refs_from_retired_rows": refs_from_retired,
                      "to_codes_not_in_file": to_missing, "to_retired_codes": to_retired,
                      "title_text_differs": len(title_differs), "title_text_differs_examples": title_differs[:5],
                      "self": self_refs, "reciprocal_pairs": reciprocal,
                      "linked_as_skos_related": sum(1 for a, b in refs if a in active and b in active)},
        "moves": {"moved_from": len(moved_from), "moved_to": len(moved_to), "deleted": len(deleted),
                  "move_targets_not_marked_moved_to": bad_move,
                  "move_targets_hit_twice": [k for k, v in targets.items() if v > 1],
                  "delete_targets_not_active": bad_delete,
                  "mapping": dict(Counter(e["kind"] + "Match" for e in links)),
                  "cross_family": len(cross_family),
                  "cross_family_by_route": dict(Counter(f"{e['old'][:2]} -> {e['new'][:2]}" for e in cross_family))},
    }


def join(programs, cip_rows, fam_check):
    """Dataset CIP codes against CIP 2020, plus the synopsis's numbers."""
    by = {r["code"]: r for r in cip_rows}
    codes = sorted({r["cipcode"] for r in programs})
    found = [c for c in codes if c in by and by[c]["action"] in ACTIVE]
    retired = [c for c in codes if c in by and by[c]["action"] in RETIRED_ACTIONS]
    missing = [c for c in codes if c not in by]
    fam_titles = [(r["cip2"], r["family"]) for r in programs]
    fam_mismatch = sorted({(c, t) for c, t in fam_titles
                           if strip_period(by[c]["title"]).lower() != t.lower()})
    h = [r for r in programs if r["cip2"] == "51"]
    synopsis = {
        "distinct_codes": {"claim": 1065, "actual": len(codes)},
        "offerings": {"claim": 8034, "actual": len(programs)},
        "health_professions_979": {"claim": 979, "actual_offerings": len(h),
                                   "actual_distinct_codes": len({r["cipcode"] for r in h}),
                                   "actual_school_code_pairs": len({(r["unitid"], r["cipcode"]) for r in h}),
                                   "actual_schools": len({r["unitid"] for r in h}),
                                   "completions": sum(r["completions"] for r in h),
                                   "share_of_offerings_pct": round(100 * len(h) / len(programs), 1)},
        "award_levels": {"claim": 12, "actual": len({r["level"] for r in programs})},
    }
    return {"codes": len(codes), "found_active": len(found), "retired": retired, "missing": missing,
            "series_used": len({c[:5] for c in codes}), "families_used": len({c[:2] for c in codes}),
            "family_title_mismatch": [list(x) for x in fam_mismatch], "family_display_labels": fam_check,
            "zero_completion_offerings": sum(1 for r in programs if r["completions"] == 0),
            "completions_total": sum(r["completions"] for r in programs),
            "synopsis": synopsis}


def rollups(store, programs, titles):
    """Family and series totals through skos:broader, checked against the CSV."""
    fam = {r["notation"]: r for r in select(store, "rollup-by-family")}
    ser = {r["notation"]: r for r in select(store, "rollup-by-series")}
    csv_fam, csv_ser = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for r in programs:
        for d, k in ((csv_fam, r["cip2"]), (csv_ser, r["cipcode"][:5])):
            d[k][0] += 1
            d[k][1] += r["completions"]
    fam_ok = {k: [v["offerings"], v["completions"]] for k, v in fam.items()} == {k: v for k, v in csv_fam.items()}
    ser_ok = {k: [v["offerings"], v["completions"]] for k, v in ser.items()} == {k: v for k, v in csv_ser.items()}
    total = sum(r["completions"] for r in programs)
    fams = sorted(({"code": k, "title": titles[k], **{x: v[x] for x in ("offerings", "codes", "completions")},
                    "share_pct": round(100 * v["completions"] / total, 1)} for k, v in fam.items()),
                  key=lambda x: -x["completions"])
    by_code = defaultdict(lambda: [0, 0])
    for r in programs:
        by_code[r["cipcode"]][0] += 1
        by_code[r["cipcode"]][1] += r["completions"]
    top_series = sorted(({"code": k, "title": titles[k], **{x: v[x] for x in ("offerings", "codes", "completions")}}
                         for k, v in ser.items()), key=lambda x: -x["completions"])[:10]
    top_codes = sorted(({"code": k, "title": titles[k], "offerings": v[0], "completions": v[1]}
                        for k, v in by_code.items()), key=lambda x: -x["completions"])[:10]
    return {"families": fams, "top_series": top_series, "top_codes": top_codes,
            "series_with_completions": len(ser), "matches_csv": {"family": fam_ok, "series": ser_ok}}


def reason(g):
    t = time.time()
    before = len(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    errors = sorted({str(o) for o in g.objects(None, ERROR)})
    print(f"  OWL RL closure: {before:,} -> {len(g):,} triples in {time.time() - t:.0f} s", file=sys.stderr)
    return {"triples_before": before, "triples_after": len(g)}, errors


def owl_vs_skos(cip_rows, programs, titles):
    """The same edition mapping in both models, through the same reasoner."""
    names = {f"{r['unitid']}-{r['cipcode']}-{r['level']}": r for r in programs}

    def describe(rows):
        out = []
        for r in rows:
            p = names[r["o"]]
            out.append({"offering": r["o"], "school": p["name"], "cip": p["cipcode"], "title": titles[p["cipcode"]],
                        "award_level": p["award_level"], "completions": p["completions"],
                        "families": sorted(r["families"].split())})
        return sorted(out, key=lambda x: (-x["completions"], x["offering"]))

    # Class model without disjointness: what the reasoner concludes
    owl = class_model(cip_rows, programs, disjoint_families=False)
    owl_stats, owl_errors = reason(owl)
    s = store_from(owl)
    owl51 = select(s, "owl-family-51")[0]
    owl_two = describe(select(s, "owl-two-families"))
    example = "204796-01.8001-18"
    ex_types = sorted(str(t).rsplit("/", 1)[1] for t in owl.objects(OFFERING[example], RDF.type)
                      if str(t).startswith(str(CIP)))
    nursing = max((r for r in programs if r["cipcode"] == "51.3801"), key=lambda r: r["completions"])
    n_id = f"{nursing['unitid']}-51.3801-{nursing['level']}"
    n_types = sorted(str(t).rsplit("/", 1)[1] for t in owl.objects(OFFERING[n_id], RDF.type) if str(t).startswith(str(CIP)))
    # Class model with the families declared disjoint
    owl_d = class_model(cip_rows, programs, disjoint_families=True)
    d_stats, d_errors = reason(owl_d)
    # SKOS model
    sk = skos_edition_model(cip_rows, programs)
    sk_stats, sk_errors = reason(sk)
    s2 = store_from(sk)
    sk_two = describe(select(s2, "skos-two-families"))
    sk51 = s2.query("""PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        PREFIX kgn: <https://knowledgegraphnavigator.com/vocab/ipeds#>
        PREFIX cip: <https://knowledgegraphnavigator.com/id/ipeds/cip/>
        SELECT (COUNT(?o) AS ?offerings) (SUM(?n) AS ?completions)
        WHERE { ?o kgn:cip ?c ; kgn:completions ?n . ?c skos:broaderTransitive cip:51 . }""")
    sk51 = {k.value: int(v.value) for sol in sk51 for k, v in zip(sk51.variables, sol)}
    links = edition_links(cip_rows)
    return {
        "edition_links": {"exact_as_equivalentClass": sum(1 for e in links if e["kind"] == "exact"),
                          "close_skipped_in_class_model": sum(1 for e in links if e["kind"] == "close"),
                          "deleted_as_subClassOf": sum(1 for e in links if e["kind"] == "broad")},
        "class_model": {"reasoning": owl_stats, "family_51": owl51, "offerings_in_two_families": owl_two,
                        "example": {"offering": example, "types": ex_types},
                        "nursing_example": {"offering": n_id, "school": nursing["name"],
                                            "award_level": nursing["award_level"],
                                            "completions": nursing["completions"], "types": n_types}},
        "class_model_disjoint": {"reasoning": d_stats, "inconsistencies": len(d_errors),
                                 "messages": [m.replace(str(CIP), "cip:").replace(str(OFFERING), "offering:")
                                              for m in d_errors[:10]]},
        "skos_model": {"reasoning": sk_stats, "family_51": sk51, "offerings_in_two_families": sk_two,
                       "errors": len(sk_errors)},
    }


def main():
    t0 = time.time()
    b = build()
    cip_rows, programs = b["cip_rows"], b["programs"]
    titles = {r["code"]: strip_period(r["title"]) for r in cip_rows}
    store = store_from(b["paths"]["cip"], b["paths"]["awlevel"], b["paths"]["offerings"])

    integrity = []
    for name, label, must in INTEGRITY:
        rows = select(store, f"integrity/{name}")
        integrity.append({"check": name, "label": label, "count": len(rows), "must_be_zero": must,
                          "ok": (len(rows) == 0) if must else None, "examples": rows[:8]})
    shared = next(i for i in integrity if i["check"] == "preflabel-shared")
    all_shared = select(store, "integrity/preflabel-shared")
    kinds = Counter()
    unrelated = []
    for r in all_shared:
        if r["l"].lower() == "reserved":
            kinds["reserved_placeholder"] += 1
        elif r["b"].startswith(r["a"]) or r["a"].startswith(r["b"]):
            kinds["ancestor_descendant"] += 1
        else:
            kinds["unrelated"] += 1
            unrelated.append(r)
    shared["breakdown"] = dict(kinds)
    shared["unrelated"] = unrelated
    shared["reserved_concepts"] = sum(1 for r in cip_rows if r["action"] in ACTIVE
                                      and strip_period(r["title"]).lower() == "reserved")

    scheme_counts = {
        "triples": len(b["graphs"]["cip"]),
        "concepts_cip2020": sum(1 for r in cip_rows if r["action"] in ACTIVE),
        "concepts_retired": sum(1 for r in cip_rows if r["action"] in RETIRED_ACTIONS),
        "top_concepts": sum(1 for r in cip_rows if level(r["code"]) == "family" and r["action"] in ACTIVE),
        "skos_related": sum(1 for _ in b["graphs"]["cip"].triples((None, rdflib.SKOS.related, None))),
        "skos_example": sum(1 for _ in b["graphs"]["cip"].triples((None, rdflib.SKOS.example, None))),
        "skos_definition": sum(1 for _ in b["graphs"]["cip"].triples((None, rdflib.SKOS.definition, None))),
        "awlevel_concepts": len(set(b["graphs"]["awlevel"].subjects(RDF.type, rdflib.SKOS.Concept))),
        "awlevel_triples": len(b["graphs"]["awlevel"]),
        "offering_triples": len(b["graphs"]["offerings"]),
    }
    awl_unmatched = [r["o"] for r in store.query("""PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        PREFIX kgn: <https://knowledgegraphnavigator.com/vocab/ipeds#>
        SELECT ?o WHERE { ?o kgn:awardLevel ?a FILTER NOT EXISTS { ?a skos:prefLabel ?l } }""")]
    cip_unmatched = [r["o"] for r in store.query("""PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        PREFIX kgn: <https://knowledgegraphnavigator.com/vocab/ipeds#>
        PREFIX scheme: <https://knowledgegraphnavigator.com/id/ipeds/scheme/>
        SELECT ?o WHERE { ?o kgn:cip ?c FILTER NOT EXISTS { ?c skos:inScheme scheme:cip2020 } }""")]

    f51 = {r["level"]: r["concepts"] for r in select(store, "family-51-concepts")}
    f51_off = select(store, "family-51-offerings")[0]
    j = join(programs, cip_rows, b["family_label_check"])
    h = j["synopsis"]["health_professions_979"]
    sparql51 = {"concepts_under_51": f51, "offerings": f51_off,
                "matches_csv": f51_off["offerings"] == h["actual_offerings"]
                and f51_off["codes"] == h["actual_distinct_codes"] and f51_off["completions"] == h["completions"]}

    results = {
        "source": b["meta"],
        "scheme": scheme_counts,
        "source_checks": source_checks(cip_rows),
        "integrity": integrity,
        "join": {**j, "offerings_without_cip2020_concept": len(cip_unmatched),
                 "offerings_without_award_level_concept": len(awl_unmatched)},
        "rollups": rollups(store, programs, titles),
        "family_51_sparql": sparql51,
        "owl_vs_skos": owl_vs_skos(cip_rows, programs, titles),
        "engines": {"rdflib": rdflib.__version__, "pyoxigraph": ox.__version__,
                    "owlrl": getattr(owlrl, "__version__", "unknown")},
    }
    ok = (all(i["ok"] for i in integrity if i["must_be_zero"]) and b["meta"]["sha256_ok"]
          and j["found_active"] == j["codes"] and not cip_unmatched and not awl_unmatched
          and all(results["rollups"]["matches_csv"].values()) and sparql51["matches_csv"]
          and not results["owl_vs_skos"]["skos_model"]["offerings_in_two_families"])
    results["all_checks_pass"] = ok
    (OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = write_report(results)
    print(report)
    print(f"({time.time() - t0:.0f} s)")
    return ok


def n(x):
    return f"{x:,}"


def write_report(res):
    s, sc, j, r = res["scheme"], res["source_checks"], res["join"], res["rollups"]
    syn, ov = j["synopsis"], res["owl_vs_skos"]
    cr, mv = sc["crossrefs"], sc["moves"]
    L = ["# Results: CIP 2020 as SKOS", "",
         f"Source: {res['source']['url']} ({n(res['source']['bytes'])} bytes, {n(res['source']['rows'])} rows, "
         f"SHA-256 {'matches' if res['source']['sha256_ok'] else 'DOES NOT MATCH'} "
         f"{res['source']['sha256'][:12]}...). {n(res['source']['excel_quoted_values'])} Excel-quoted values unwrapped.", "",
         "## The schemes", "",
         f"- CIP 2020: {n(s['concepts_cip2020'])} concepts ({n(sc['concepts']['active']['family'])} families as top concepts, "
         f"{n(sc['concepts']['active']['series'])} series, {n(sc['concepts']['active']['code'])} six-digit codes), "
         f"{n(s['triples'])} triples including the retired codes. {n(s['skos_definition'])} definitions, "
         f"{n(s['skos_example'])} skos:example values, {n(s['skos_related'])} skos:related links.",
         f"- Retired CIP 2010 codes (own scheme, owl:deprecated): {n(s['concepts_retired'])}. "
         f"Mappings: " + ", ".join(f"{v} {k}" for k, v in mv["mapping"].items()) + ".",
         f"- Award levels: {s['awlevel_concepts']} concepts, {s['awlevel_triples']} triples.", "",
         "## Source file checks", "",
         "| Action | Rows |", "|---|---|"] + [f"| {k} | {n(v)} |" for k, v in sc["actions"].items()] + [
         "",
         f"- Cross-references: {n(cr['refs'])} in {n(cr['rows_with_refs'])} rows; {cr['rows_unparsed']} rows unparsed. "
         f"{len(cr['to_codes_not_in_file'])} point to codes not in the file; {len(cr['to_retired_codes'])} point to retired codes; "
         f"{cr['refs_from_retired_rows']} come from retired rows; {len(cr['self'])} self-references; "
         f"{cr['title_text_differs']} quote a title that differs from the target's title; "
         f"{cr['reciprocal_pairs']} pairs are stated in both directions. {n(cr['linked_as_skos_related'])} became skos:related.",
         f"- Moves: {mv['moved_from']} 'Moved from' rows, {mv['moved_to']} 'Moved to' rows, {mv['deleted']} 'Deleted'. "
         f"Move targets not marked 'Moved to': {len(mv['move_targets_not_marked_moved_to'])}. "
         f"Deleted codes whose replacement is not live: {len(mv['delete_targets_not_active'])}. "
         f"{mv['cross_family']} moves or deletions change family: "
         + ", ".join(f"{k} ({v})" for k, v in mv["cross_family_by_route"].items()) + ".", "",
         "## SKOS integrity checks (CIP 2020 scheme)", "",
         "| Check | Count | Result |", "|---|---|---|"]
    for i in res["integrity"]:
        L.append(f"| {i['label']} | {n(i['count'])} | {'pass' if i['ok'] else 'FAIL' if i['ok'] is False else 'reported'} |")
    sh = next(i for i in res["integrity"] if i["check"] == "preflabel-shared")
    L += ["", f"Shared prefLabels: {n(sh['breakdown'].get('reserved_placeholder', 0))} pairs among the "
          f"{sh['reserved_concepts']} concepts titled 'Reserved', {n(sh['breakdown'].get('ancestor_descendant', 0))} "
          f"between a concept and its own ancestor or descendant, {sh['breakdown'].get('unrelated', 0)} between unrelated "
          f"concepts: " + "; ".join(f"{u['a']} and {u['b']} ('{u['l']}')" for u in sh["unrelated"]) + "."]
    L += ["", "## Join to programs-v1.0.csv", "",
          f"- {n(j['codes'])} distinct CIP codes; {n(j['found_active'])} found in CIP 2020, {len(j['retired'])} retired, "
          f"{len(j['missing'])} missing. They sit in {j['series_used']} series and {j['families_used']} families.",
          f"- Offerings with no CIP 2020 concept: {j['offerings_without_cip2020_concept']}; with no award-level concept: "
          f"{j['offerings_without_award_level_concept']}. Offerings with zero completions: {n(j['zero_completion_offerings'])}.",
          f"- Dataset cip_family labels that disagree with CIP 2020 family titles (ignoring case): {len(j['family_title_mismatch'])}. "
          f"Generated display labels matching the dataset's: {j['family_display_labels']['match_dataset']} of "
          f"{j['family_display_labels']['in_dataset']}.", "",
          "| Synopsis claim | Claimed | Actual |", "|---|---|---|",
          f"| Distinct CIP codes | {n(syn['distinct_codes']['claim'])} | {n(syn['distinct_codes']['actual'])} |",
          f"| Offerings (school x CIP x award level rows) | {n(syn['offerings']['claim'])} | {n(syn['offerings']['actual'])} |",
          f"| Health Professions (51) \"979\" | {syn['health_professions_979']['claim']} | "
          f"{n(syn['health_professions_979']['actual_offerings'])} offerings ({syn['health_professions_979']['share_of_offerings_pct']}%); "
          f"{syn['health_professions_979']['actual_distinct_codes']} codes, {syn['health_professions_979']['actual_school_code_pairs']} school-code pairs, "
          f"{syn['health_professions_979']['actual_schools']} schools, {n(syn['health_professions_979']['completions'])} completions |",
          f"| Award levels | {syn['award_levels']['claim']} | {syn['award_levels']['actual']} |", "",
          f"## Completions by family (2023-24, {n(j['completions_total'])} total)", "",
          f"Rolled up through skos:broader in SPARQL; matches the CSV: family {r['matches_csv']['family']}, series {r['matches_csv']['series']}.", "",
          "| Family | Title | Offerings | Codes | Completions | Share |", "|---|---|---|---|---|---|"]
    for f in r["families"]:
        L.append(f"| {f['code']} | {f['title']} | {n(f['offerings'])} | {f['codes']} | {n(f['completions'])} | {f['share_pct']}% |")
    L += ["", "| Top series | Title | Offerings | Completions |", "|---|---|---|---|"]
    L += [f"| {x['code']} | {x['title']} | {n(x['offerings'])} | {n(x['completions'])} |" for x in r["top_series"]]
    L += ["", "| Top codes | Title | Offerings | Completions |", "|---|---|---|---|"]
    L += [f"| {x['code']} | {x['title']} | {n(x['offerings'])} | {n(x['completions'])} |" for x in r["top_codes"]]
    f = res["family_51_sparql"]
    L += ["", "## skos:broader+ from family 51", "",
          f"Concepts under cip:51: " + ", ".join(f"{v} {k}" for k, v in sorted(f["concepts_under_51"].items())) + ". "
          f"Offerings: {n(f['offerings']['offerings'])} in {f['offerings']['codes']} codes, "
          f"{n(f['offerings']['completions'])} completions. Matches the CSV: {f['matches_csv']}.", "",
          "## subClassOf vs SKOS, with the CIP 2010 moves", "",
          f"Moves written as owl:equivalentClass in the class model: {ov['edition_links']['exact_as_equivalentClass']} "
          f"(title unchanged; {ov['edition_links']['close_skipped_in_class_model']} retitled moves left out). "
          f"Deleted codes as rdfs:subClassOf their replacement: {ov['edition_links']['deleted_as_subClassOf']}.", "",
          "| Model | Triples before / after OWL RL | Offerings under 51 | Completions under 51 | Offerings in two families | Inconsistencies |",
          "|---|---|---|---|---|---|"]
    cm, cd, sm = ov["class_model"], ov["class_model_disjoint"], ov["skos_model"]
    L.append(f"| rdfs:subClassOf + owl:equivalentClass | {n(cm['reasoning']['triples_before'])} / {n(cm['reasoning']['triples_after'])} | "
             f"{n(cm['family_51']['offerings'])} | {n(cm['family_51']['completions'])} | {len(cm['offerings_in_two_families'])} | not checked |")
    L.append(f"| same, families declared disjoint | {n(cd['reasoning']['triples_before'])} / {n(cd['reasoning']['triples_after'])} | | | | {cd['inconsistencies']} |")
    L.append(f"| skos:broader + skos:exactMatch (SKOS axioms) | {n(sm['reasoning']['triples_before'])} / {n(sm['reasoning']['triples_after'])} | "
             f"{n(sm['family_51']['offerings'])} | {n(sm['family_51']['completions'])} | {len(sm['offerings_in_two_families'])} | {sm['errors']} |")
    L += ["", "Offerings the class model puts in two families:", "",
          "| Offering | School | CIP | Award level | Completions | Families |", "|---|---|---|---|---|---|"]
    L += [f"| {x['offering']} | {x['school']} | {x['cip']} {x['title']} | {x['award_level']} | {n(x['completions'])} | {', '.join(x['families'])} |"
          for x in cm["offerings_in_two_families"]]
    L += ["", f"Inferred CIP types of offering:{cm['example']['offering']}: {', '.join(cm['example']['types'])}.",
          f"Inferred CIP types of offering:{cm['nursing_example']['offering']} ({cm['nursing_example']['school']}): "
          f"{', '.join(cm['nursing_example']['types'])}.", ""]
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
