"""Validate the graph with SHACL and report what fails, where and why.

  1. Builds the data graph and the vocabulary (build.py).
  2. Validates it once with pyshacl against every shape: the final set in
     shapes/*.ttl and the two first drafts in shapes/before-relaxing/.
  3. Reports results two ways: the final shapes, and the shapes as first
     written (before relaxing), by shape and by institution.
  4. Seeds one defect per shape that passes on the real data, in a small
     copy of the graph, and checks that each shape catches its defect.
     A shape that never fires might just be a shape that can't fire.

Writes output/results.md and output/results.json. Exits 0 when the final
shapes find no Violations, every shape marked as a documented gap still
fires (if one stops firing, the README is out of date), and every seeded
defect is caught.

Usage:
    python run.py
"""

import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import pyshacl
import rdflib
from rdflib import Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, SH

from build import ID, KGN, OUT, SCHEMA, WORK, build

HERE = Path(__file__).resolve().parent
SHAPES = HERE / "shapes"
SEVERITIES = ["Violation", "Warning", "Info"]
CLASSES = ["CollegeOrUniversity", "EducationalOccupationalProgram", "DefinedTerm", "Offer",
           "UnitPriceSpecification", "CompoundPriceSpecification", "MonetaryAmount",
           "EducationalOccupationalCredential"]

# Institutions in the small graph used for the seeded-defect tests: a large
# public (ASU), a religious private (BYU) and the two graduate-only schools.
MUTATION_UNITIDS = {"104151", "230038", "173957", "459736"}
I = ID
P = f"PREFIX schema: <https://schema.org/> PREFIX kgn: <{KGN}> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#> "
# shape -> (what the defect is, SPARQL Update, expected focus node)
MUTATIONS = {
    "InstitutionIdentifiers": ("OPE ID read as a number (00108100 -> 108100), as a type-guessing CSV reader does",
        f"DELETE {{ <{I}104151> kgn:opeid ?o }} INSERT {{ <{I}104151> kgn:opeid 108100 }} WHERE {{ <{I}104151> kgn:opeid ?o }}",
        f"{I}104151"),
    "OfferingLinks": ("Offering loses its provider",
        f"DELETE WHERE {{ <{I}offering/104151-11.0701-5> schema:provider ?p }}", f"{I}offering/104151-11.0701-5"),
    "CipCode": ("CIP code read as a number (01.0304 -> 1.0304)",
        f"DELETE {{ <{I}cip/01.0304> schema:termCode ?c }} INSERT {{ <{I}cip/01.0304> schema:termCode \"1.0304\" }} "
        f"WHERE {{ <{I}cip/01.0304> schema:termCode ?c }}", f"{I}cip/01.0304"),
    "OfferingAwardLevel": ("Offering loses its award level",
        f"DELETE WHERE {{ <{I}offering/104151-11.0701-7> schema:educationalCredentialAwarded ?a }}",
        f"{I}offering/104151-11.0701-7"),
    "CompletionsAddUp": ("Completions by men off by one",
        f"DELETE {{ ?o kgn:completionsMen ?m }} INSERT {{ ?o kgn:completionsMen ?m2 }} "
        f"WHERE {{ BIND(<{I}offering/104151-52.0801-5> AS ?o) ?o kgn:completionsMen ?m BIND(?m + 1 AS ?m2) }}",
        f"{I}104151"),
    "HighestLevelCoversPrograms": ("Highest level offered set to master's at a school with doctoral programs",
        f"DELETE {{ <{I}459736> kgn:highestLevelOfferedCode ?h }} INSERT {{ <{I}459736> kgn:highestLevelOfferedCode 7 }} "
        f"WHERE {{ <{I}459736> kgn:highestLevelOfferedCode ?h }}", f"{I}459736"),
    "PriceHasCurrency": ("Price loses its currency",
        f"DELETE WHERE {{ <{I}104151/price/books_supplies> schema:priceCurrency ?c }}", f"{I}104151/price/books_supplies"),
    "AmountHasCurrency": ("Aid amount loses its currency",
        f"DELETE WHERE {{ <{I}104151/aid/avg_ftft_pell> schema:currency ?c }}", f"{I}104151/aid/avg_ftft_pell"),
    "OfferHasPrice": ("Offer loses its price",
        f"DELETE WHERE {{ <{I}104151/offer/on_campus_room_board> schema:priceSpecification ?p }}",
        f"{I}104151/offer/on_campus_room_board"),
    "PercentInRange": ("Graduation rate of 104",
        f"DELETE {{ <{I}104151> kgn:gr4Rate150AllPct ?r }} INSERT {{ <{I}104151> kgn:gr4Rate150AllPct 104.0 }} "
        f"WHERE {{ <{I}104151> kgn:gr4Rate150AllPct ?r }}", f"{I}104151"),
    "CountsInOrder": ("More admits than applicants",
        f"DELETE {{ <{I}104151> kgn:admits ?a }} INSERT {{ <{I}104151> kgn:admits 80000 }} "
        f"WHERE {{ <{I}104151> kgn:admits ?a }}", f"{I}104151"),
    "EnrollmentAddsUp": ("Undergraduate enrollment off by one",
        f"DELETE {{ <{I}104151> kgn:enrollUg ?e }} INSERT {{ <{I}104151> kgn:enrollUg ?e2 }} "
        f"WHERE {{ <{I}104151> kgn:enrollUg ?e BIND(?e + 1 AS ?e2) }}", f"{I}104151"),
    "GraduateOnlyNoUndergradOutcomes": ("Graduate-only school given a graduation rate",
        f"INSERT DATA {{ <{I}173957> kgn:gr4Rate150AllPct 75.0 }}", f"{I}173957"),
    "ReligiousAffiliationDecoded": ("Religious affiliation label dropped (raw code only)",
        f"DELETE WHERE {{ <{I}230038> kgn:religiousAffiliation ?l }}", f"{I}230038"),
    "ReligiousControlAgrees": ("Control/affiliation says no religious affiliation, but RELAFFIL is coded",
        f"DELETE {{ <{I}230038> kgn:controlAffiliation ?c }} "
        f"INSERT {{ <{I}230038> kgn:controlAffiliation \"Private not-for-profit (no religious affiliation)\" }} "
        f"WHERE {{ <{I}230038> kgn:controlAffiliation ?c }}", f"{I}230038"),
    "VerifyFieldsConsistent": ("'None of the above' credit types set while AP credit is accepted",
        f"DELETE {{ <{I}104151> kgn:creditNoneOfAbove ?x }} INSERT {{ <{I}104151> kgn:creditNoneOfAbove true }} "
        f"WHERE {{ <{I}104151> kgn:creditNoneOfAbove ?x }}", f"{I}104151"),
}


def short(n):
    s = str(n)
    for pre, rep in ((f"{KGN}", "kgn:"), ("https://schema.org/", "schema:"), (ID, "")):
        if s.startswith(pre):
            return rep + s[len(pre):]
    return s


def load_shapes():
    """All shapes, plus which file each top-level shape came from."""
    sh, origin = Graph(), {}
    files = [SHAPES / "_prefixes.ttl"] + sorted(p for p in SHAPES.glob("*.ttl") if p.name != "_prefixes.ttl") \
        + sorted((SHAPES / "before-relaxing").glob("*.ttl"))
    for f in files:
        part = Graph().parse(f)
        for s in part.subjects(RDF.type, SH.NodeShape):
            if isinstance(s, URIRef) and (s, RDFS.label, None) in part:
                origin[s] = f.relative_to(HERE).as_posix()
        sh += part
    return sh, origin


def shape_info(sh, origin):
    info = {}
    for s, f in origin.items():
        name = s.split("#")[1]
        relaxes = sh.value(s, KGN.relaxes)
        gap = sh.value(s, KGN.knownGap)
        info[name] = {
            "id": name, "label": str(sh.value(s, RDFS.label)), "comment": str(sh.value(s, RDFS.comment) or ""),
            "file": f, "severity": short(sh.value(s, SH.severity)).split("#")[-1],
            "strict_draft": f.startswith("shapes/before-relaxing/"),
            "relaxes": relaxes.split("#")[1] if relaxes else None,
            "known_gap": str(gap) if gap else None,
            "kind": "SPARQL" if (s, SH.sparql, None) in sh else "core",
        }
    return info


def top_shape(sh, origin):
    """Map any (nested) shape node to the top-level shape it belongs to."""
    parent = {}
    for s, _, p in sh.triples((None, SH.property, None)):
        parent[p] = s
    for s, _, p in sh.triples((None, SH.sparql, None)):
        parent[p] = s

    def find(n):
        seen = set()
        while n not in origin and n in parent and n not in seen:
            seen.add(n)
            n = parent[n]
        return n.split("#")[1] if n in origin else None
    return find


def institution_of(g):
    """Map a focus node to the institution it describes (None for shared nodes)."""
    cache = {}

    def of(n):
        if n in cache:
            return cache[n]
        u = None
        if (n, RDF.type, SCHEMA.CollegeOrUniversity) in g:
            u = n
        elif (n, SCHEMA.provider, None) in g:
            u = g.value(n, SCHEMA.provider)
        elif (n, SCHEMA.offeredBy, None) in g:
            u = g.value(n, SCHEMA.offeredBy)
        else:
            for o in g.subjects(SCHEMA.priceSpecification, n):
                u = g.value(o, SCHEMA.offeredBy)
            for c in g.subjects(SCHEMA.priceComponent, n):
                u = of(c)
            for s in g.subjects(KGN.averageAid, n):
                u = s
        cache[n] = str(u)[len(ID):] if u is not None else None
        return cache[n]
    return of


def sample_report(report, of, find, info):
    """The validation results for the sample institution (final shapes), as Turtle."""
    from build import SAMPLE_UNITID
    out = Graph()
    out.bind("sh", SH)
    for p_, n in (("kgn", KGN), ("schema", SCHEMA), ("ipeds", ID)):
        out.bind(p_, n)
    for r in report.subjects(RDF.type, SH.ValidationResult):
        shape = find(report.value(r, SH.sourceShape))
        if of(report.value(r, SH.focusNode)) == SAMPLE_UNITID and not info[shape]["strict_draft"]:
            for t in report.triples((r, None, None)):
                if t[1] != SH.sourceShape:
                    out.add(t)
                if t[1] == SH.resultPath and not isinstance(t[2], URIRef):
                    out += report.cbd(t[2])
            out.add((r, SH.sourceShape, URIRef(f"https://knowledgegraphnavigator.com/shapes/ipeds#{shape}")))
    text = out.serialize(format="turtle")
    (OUT / "sample" / f"report-{SAMPLE_UNITID}.ttl").write_text(
        f"# Validation results for UNITID {SAMPLE_UNITID} (final shapes), from run.py.\n"
        "# Nested property shapes are shown as their top-level shape.\n" + text, encoding="utf-8")


def validate(g, sh):
    t = time.time()
    conforms, report, _ = pyshacl.validate(g, shacl_graph=sh, allow_warnings=True, inference="none")
    return report, time.time() - t


def results(report, find):
    out = []
    for r in report.subjects(RDF.type, SH.ValidationResult):
        v = report.value(r, SH.value)
        path = report.value(r, SH.resultPath)
        out.append({
            "shape": find(report.value(r, SH.sourceShape)),
            "severity": str(report.value(r, SH.resultSeverity)).split("#")[1],
            "focus": str(report.value(r, SH.focusNode)),
            "path": short(path) if isinstance(path, URIRef) else (
                None if path is None else "/".join(short(x) for x in Collection(report, path))),
            "value": None if v is None else (str(v) if isinstance(v, Literal) else short(v)),
            "message": str(report.value(r, SH.resultMessage) or "").replace(ID, "")
                       .replace(str(KGN), "kgn:").replace("https://schema.org/", "schema:"),
        })
    out.sort(key=lambda x: (x["shape"] or "", x["focus"], x["path"] or "", x["value"] or "", x["message"]))
    return out


def mutation_tests(sh, info, find, passing):
    """Seed one defect per passing shape into a small graph; check each is caught."""
    g, v = build(MUTATION_UNITIDS)
    g += v
    base = {(x["shape"], x["focus"]) for x in results(validate(g, sh)[0], find)}
    for name, (_, update, _) in MUTATIONS.items():
        g.update(P + update)
    got = results(validate(g, sh)[0], find)
    found = {(x["shape"], x["focus"]) for x in got}
    out = []
    for name in sorted(passing):
        if name not in MUTATIONS:
            out.append({"shape": name, "defect": None, "caught": False})
            continue
        what, _, focus = MUTATIONS[name]
        out.append({"shape": name, "defect": what, "focus": short(URIRef(focus)),
                    "caught": (name, focus) in found and (name, focus) not in base})
    extra = sorted({(s, short(URIRef(f))) for s, f in found - base
                    if not any(m["shape"] == s and m.get("focus") == short(URIRef(f)) for m in out)})
    return out, [{"shape": s, "focus": f} for s, f in extra]


# What the label-implication checks in kgnsh:VerifyFieldsConsistent had to
# work with: how many nodes each premise applies to. A check whose premise
# never occurs passes without testing anything.
EVIDENCE = [
    ("CREDITS4 'none of the above' is true", "?s kgn:creditNoneOfAbove true"),
    ("VET9 'no veteran services' is true", "?s kgn:veteranServicesNone true"),
    ("SLO5 ROTC is false", "?s kgn:rotc false"),
    ("EFDEEX1/EFDEEX2 reported", "?s kgn:deAllExclusiveInState ?x"),
    ("DISTNCED = 1", "?s kgn:allProgramsDistanceCode 1"),
    ("Offerings with DE and DES counts", "?s kgn:programsOfferedFullyDistance ?a ; kgn:programsOfferedSomeDistance ?b"),
]


def evidence(g):
    out = []
    for label, pattern in EVIDENCE:
        n = int(list(g.query(P + f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ {pattern} }}"))[0][0])
        out.append({"premise": label, "nodes": n})
    shares = g.query(P + "SELECT ?name ?share WHERE { ?s kgn:allProgramsDistanceCode 1 ; schema:name ?name ; "
                         "kgn:deAllOnlineSharePct ?share } ORDER BY ?name")
    return out, [{"name": str(n), "online_share_pct": float(v)} for n, v in shares]


def summarize(res, info, of, view):
    """Counts for one view: 'final' or 'before' (first drafts in place of relaxed shapes)."""
    in_view = {n for n, s in info.items()
               if (view == "final" and not s["strict_draft"]) or (view == "before" and not s["relaxes"])}
    rows = [r for r in res if r["shape"] in in_view]
    by_shape = {}
    for n in sorted(in_view):
        rs = [r for r in rows if r["shape"] == n]
        insts = sorted({of(URIRef(r["focus"])) for r in rs} - {None})
        by_shape[n] = {"results": len(rs), "focus_nodes": len({r["focus"] for r in rs}),
                       "institutions": len(insts), "classification": classify(info[n], len(rs))}
    sev = Counter(r["severity"] for r in rows)
    cls = Counter()
    for n, s in by_shape.items():
        cls[s["classification"]] += s["results"]
    return rows, by_shape, {k: sev.get(k, 0) for k in SEVERITIES}, dict(cls)


def classify(s, n):
    if n == 0:
        return "passes"
    if s["strict_draft"]:
        return "too strict (rejected)"
    if s["known_gap"]:
        return "documented gap"
    if s["severity"] == "Info":
        return "note"
    return "data problem"


def main():
    t0 = time.time()
    g, v = build()
    data = g + v
    sh, origin = load_shapes()
    info = shape_info(sh, origin)
    find = top_shape(sh, origin)
    report, secs = validate(data, sh)
    WORK.mkdir(exist_ok=True)
    report.serialize(WORK / "report.ttl", format="turtle")
    res = results(report, find)
    of = institution_of(g)
    sample_report(report, of, find, info)

    names = {str(s)[len(ID):]: str(g.value(s, SCHEMA.name)) for s in g.subjects(RDF.type, SCHEMA.CollegeOrUniversity)}
    final_rows, final_shapes, final_sev, final_cls = summarize(res, info, of, "final")
    before_rows, before_shapes, before_sev, before_cls = summarize(res, info, of, "before")

    passing = [n for n, s in final_shapes.items() if s["results"] == 0]
    muts, collateral = mutation_tests(sh, info, find, passing)

    def by_inst(rows):
        d = defaultdict(list)
        for r in rows:
            u = of(URIRef(r["focus"]))
            if u:
                d[u].append({k: r[k] for k in ("shape", "severity", "path", "value", "message")}
                            | {"focus": short(URIRef(r["focus"]))})
        return d

    inst_final, inst_before = by_inst(final_rows), by_inst(before_rows)
    institutions = []
    for s in sorted(g.subjects(RDF.type, SCHEMA.CollegeOrUniversity), key=lambda s: names[str(s)[len(ID):]]):
        u = str(s)[len(ID):]
        institutions.append({
            "unitid": u, "name": names[u], "stratum": str(g.value(s, KGN.stratum)),
            "sector": str(g.value(s, KGN.sector)), "instcat": int(g.value(s, KGN.institutionCategoryCode)),
            "final": inst_final.get(u, []), "before": inst_before.get(u, []),
        })

    shared = defaultdict(list)
    for r in final_rows:
        if of(URIRef(r["focus"])) is None:
            shared[r["shape"]].append(short(URIRef(r["focus"])))

    ev, distnced = evidence(g)
    counts = {c: len(set(g.subjects(RDF.type, SCHEMA[c]))) for c in CLASSES}
    gap_shapes = [n for n, s in info.items() if s["known_gap"] and not s["strict_draft"]]
    checks = {
        "final_violations": final_sev["Violation"],
        "documented_gaps_still_fire": all(final_shapes[n]["results"] > 0 for n in gap_shapes),
        "seeded_defects_caught": sum(m["caught"] for m in muts),
        "seeded_defects": len(muts),
    }
    ok = checks["final_violations"] == 0 and checks["documented_gaps_still_fire"] \
        and checks["seeded_defects_caught"] == checks["seeded_defects"]

    out = {
        "engine": {"pyshacl": pyshacl.__version__, "rdflib": rdflib.__version__},
        "graph": {"triples": len(g), "vocabulary_triples": len(v), "nodes_by_class": counts,
                  "percent_properties": len(set(v.subjects(RDF.type, KGN.PercentProperty))),
                  "outcome_rate_properties": len(set(v.subjects(RDF.type, KGN.OutcomeRate))),
                  "verify_properties": len(set(v.subjects(KGN.needsVerification, None)))},
        "shapes": [info[n] | {"final": final_shapes.get(n), "before": before_shapes.get(n)} for n in sorted(info)],
        "totals": {"final": {"by_severity": final_sev, "by_classification": final_cls, "results": len(final_rows)},
                   "before": {"by_severity": before_sev, "by_classification": before_cls,
                              "results": len(before_rows)}},
        "institutions": institutions,
        "shared_nodes": {k: {"count": len(v_), "sample": sorted(v_)[:6]} for k, v_ in sorted(shared.items())},
        "verify_properties": sorted(shared.get("FieldLabelVerified", [])),
        "verify_evidence": ev, "distnced_1": distnced,
        "mutations": muts, "mutation_collateral": collateral,
        "checks": checks | {"ok": ok},
    }
    (OUT / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    md = write_report(out)
    print(md)
    print(f"Validation of the full graph: {secs:.1f}s; total run: {time.time() - t0:.1f}s")
    return ok


def write_report(o):
    s = {x["id"]: x for x in o["shapes"]}
    g = o["graph"]
    L = ["# Results: red nodes", "",
         f"pyshacl {o['engine']['pyshacl']}, rdflib {o['engine']['rdflib']}. "
         f"Data graph: {g['triples']:,} triples; vocabulary: {g['vocabulary_triples']:,} triples "
         f"({g['percent_properties']} percent properties, {g['outcome_rate_properties']} outcome-rate properties, "
         f"{g['verify_properties']} properties marked 'verify').", "",
         "| Class | Nodes |", "|---|---|"]
    L += [f"| schema:{c} | {n:,} |" for c, n in g["nodes_by_class"].items()]
    for view, title in (("final", "Final shapes"), ("before", "Before relaxing (first drafts)")):
        t = o["totals"][view]
        L += ["", f"## {title}", "",
              f"{t['results']:,} results: " + ", ".join(f"{t['by_severity'][k]:,} {k}" for k in SEVERITIES) + ".",
              "By classification: " + ", ".join(f"{v:,} {k}" for k, v in sorted(t["by_classification"].items())) + ".",
              "", "| Shape | Severity | Kind | Results | Focus nodes | Institutions | Classification |",
              "|---|---|---|---|---|---|---|"]
        for x in o["shapes"]:
            c = x[view]
            if c is None:
                continue
            L.append(f"| {x['label']} (`{x['id']}`) | {x['severity']} | {x['kind']} | {c['results']:,} | "
                     f"{c['focus_nodes']:,} | {c['institutions']} | {c['classification']} |")
    L += ["", "## Results by institution (final shapes)", "",
          "Every institution gets the same three documented-gap Warnings (no accreditor, raw meal-plan code, "
          "raw all-programs-distance code); the last column lists results beyond those.", "",
          "| Institution | Violation | Warning | Info | Shapes (beyond the universal gaps) |", "|---|---|---|---|---|"]
    universal = {"InstitutionalAccreditor", "MealPlanDecoded", "DistanceCodeDecoded"}
    for i in sorted(o["institutions"], key=lambda i: (-len([r for r in i["final"] if r["shape"] not in universal]), i["name"])):
        c = Counter(r["severity"] for r in i["final"])
        extra = Counter(r["shape"] for r in i["final"] if r["shape"] not in universal)
        L.append(f"| {i['name']} | {c['Violation']} | {c['Warning']} | {c['Info']} | "
                 + ", ".join(f"{k} ({v})" for k, v in sorted(extra.items())) + " |")
    L += ["", "## Results on shared nodes (not tied to one institution)", ""]
    for k, v in o["shared_nodes"].items():
        L.append(f"- `{k}`: {v['count']:,} nodes, e.g. {', '.join(v['sample'][:4])}")
    L += ["", "## Notable results (final shapes)", ""]
    skip = universal | {"HomepageUrlAbsolute", "OfficeUrlsAbsolute"}
    for i in o["institutions"]:
        for r in i["final"]:
            if r["shape"] not in skip:
                L.append(f"- {i['name']}: [{r['severity']}] `{r['shape']}`: {r['message']}")
    L += ["", "## What the 'verify' consistency checks had to work with", "",
          "| Premise | Nodes |", "|---|---|"]
    L += [f"| {e['premise']} | {e['nodes']:,} |" for e in o["verify_evidence"]]
    L += ["", "DISTNCED = 1: " + "; ".join(f"{d['name']} ({d['online_share_pct']}% exclusively online)"
                                           for d in o["distnced_1"]) + "."]
    L += ["", "## Seeded defects", "",
          f"{o['checks']['seeded_defects_caught']} of {o['checks']['seeded_defects']} shapes that pass on the real data "
          "caught a defect seeded into a 4-school copy of the graph.", "",
          "| Shape | Seeded defect | Focus node | Caught |", "|---|---|---|---|"]
    for m in o["mutations"]:
        L.append(f"| `{m['shape']}` | {m['defect']} | {m.get('focus', '')} | {'✓' if m['caught'] else '✗'} |")
    if o["mutation_collateral"]:
        L += ["", "Other new results caused by the seeded defects: "
              + "; ".join(f"`{c['shape']}` on {c['focus']}" for c in o["mutation_collateral"]) + "."]
    c = o["checks"]
    L += ["", "## Checks", "",
          f"- Violations under the final shapes: {c['final_violations']}",
          f"- Every documented-gap shape still fires: {'yes' if c['documented_gaps_still_fire'] else 'NO'}",
          f"- Seeded defects caught: {c['seeded_defects_caught']} of {c['seeded_defects']}",
          f"- Overall: {'pass' if c['ok'] else 'FAIL'}", ""]
    md = "\n".join(L)
    (OUT / "results.md").write_text(md, encoding="utf-8")
    return md


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
