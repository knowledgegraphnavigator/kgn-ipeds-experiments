"""Run the reasoners, compare with the asserted strata, then close the gap in SPARQL.

  1. Definitions only. Load the 26 defined classes and the 45 institutions,
     classify with HermiT and with Pellet, and compare each class's inferred
     members with the institutions the README assigns to that stratum.
  2. "Not already chosen", read as OWL complements. Ordered_Sxx = Sxx and not
     every earlier stratum. Run with functional data properties and without.
  3. "At most one per region", read as an OWL cardinality axiom. See what the
     reasoner does with it: merge two universities, or declare the data
     inconsistent. It never picks one.
  4. The selection procedure in SPARQL 1.1 Update, run over the reasoner's
     class memberships: ORDER BY enrollment, LIMIT 1, FILTER NOT EXISTS.
     Run as written, without the region rule, and with an undocumented
     campus-based filter on S05 that the data points to.

Writes output/results.json and output/results.md. Exits 0 when the checks at
the bottom pass (the reasoners agree, the SPARQL eligibility query agrees with
the OWL classes, and every asserted member is inferred).

Usage:
    python run.py
"""

import json
import re
import subprocess
import sys
import time
import zipfile
from itertools import combinations
from pathlib import Path

from build import ID, KGN, ORDER, OUT, SPEC, WORK, build_world, load, manchester, says_no_affiliation, write_files

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"
OWL = "http://www.w3.org/2002/07/owl#"
CAMPUS_CUTOFF = 50  # the "campus-based" threshold the README uses for S03, S08 and S11


# ---------------------------------------------------------------- reasoning

def reason(world, engine):
    from owlready2 import sync_reasoner_hermit, sync_reasoner_pellet
    t = time.perf_counter()
    if engine == "hermit":
        sync_reasoner_hermit(world, debug=0)
    else:
        sync_reasoner_pellet(world, debug=0)
    return time.perf_counter() - t


def members(o, prefix=""):
    """{stratum id: [unitid, ...]} for the classes prefix+Sxx, read after reasoning."""
    inds = [i for i in o.Institution.instances()]
    out = {}
    for sid in ORDER:
        cls = getattr(o, prefix + sid)
        out[sid] = sorted(i.name for i in inds if isinstance(i, cls))
    return out


def subsumptions(o):
    """Inferred SubClassOf between stratum classes (A, B) meaning A is a subclass of B."""
    return [(a, b) for a in ORDER for b in ORDER if a != b and issubclass(getattr(o, a), getattr(o, b))]


def owlready_dir():
    import owlready2
    return Path(owlready2.__file__).parent


def hermit_version():
    with zipfile.ZipFile(owlready_dir() / "hermit" / "HermiT.jar") as z:
        m = z.read("META-INF/MANIFEST.MF").decode()
    return re.search(r"Implementation-Version: (\S+)", m).group(1)


def pellet_version():
    jar = next((owlready_dir() / "pellet").glob("pellet-*.jar"))
    return jar.stem.split("-", 1)[1]


def java_version():
    r = subprocess.run(["java", "-version"], capture_output=True, text=True)
    line = next(l for l in r.stderr.splitlines() if "version" in l)
    return line.strip()


def hermit_entails(premise, triple_nt):
    """Ask HermiT (the jar owlready2 ships) whether premise entails one triple."""
    h = owlready_dir() / "hermit"
    concl = WORK / "conclusion.nt"
    concl.write_text(triple_nt + "\n", encoding="utf-8")
    r = subprocess.run(["java", "-cp", f"{h}:{h / 'HermiT.jar'}", "org.semanticweb.HermiT.cli.CommandLine",
                        f"--premise={premise.resolve().as_uri()}", f"--conclusion={concl.resolve().as_uri()}",
                        "--checkEntailment"], capture_output=True, text=True)
    out = [l for l in r.stdout.split() if l in ("true", "false")]
    if r.returncode or not out:
        raise RuntimeError(r.stdout + r.stderr)
    return out[-1] == "true"


# ---------------------------------------------------------------- comparison

def compare(inferred, rows, reasons=None):
    by = {r["unitid"]: r for r in rows}
    asserted = {sid: sorted(r["unitid"] for r in rows if r["asserted"] == sid) for sid in ORDER}
    out = []
    for sid in ORDER:
        a, i = set(asserted[sid]), set(inferred.get(sid, []))
        extras = sorted(i - a, key=lambda u: -by[u]["facts"]["enrollmentTotal"])
        misses = sorted(a - i, key=lambda u: -by[u]["facts"]["enrollmentTotal"])
        out.append({"id": sid, "n": SPEC[sid]["n"], "asserted": sorted(a), "inferred": sorted(i),
                    "extras": [{"unitid": u, "why": reasons(sid, u, "extra") if reasons else None} for u in extras],
                    "misses": [{"unitid": u, "why": reasons(sid, u, "miss") if reasons else None} for u in misses],
                    "exact": a == i})
    return out


def explain_defs(rows):
    """Why a school matches a stratum's definition but wasn't assigned to it."""
    by = {r["unitid"]: r for r in rows}
    asserted = {sid: [r for r in rows if r["asserted"] == sid] for sid in ORDER}

    def name(u):
        return by[u]["name"]

    def why(sid, u, kind):
        r = by[u]
        if kind == "miss":
            blanks = [c[1] for c in SPEC[sid]["conds"] if r["facts"].get(c[1]) is None]
            if blanks:
                return {"type": "open-world", "text": f"blank in the CSV: {', '.join(blanks)}; the reasoner can't assume a value"}
            return {"type": "definition", "text": "a written condition is false for this school"}
        j = r["asserted"]
        if ORDER.index(j) < ORDER.index(sid):
            return {"type": "order", "text": f"already chosen by {j}, which comes earlier"}
        picks = asserted[sid]
        enr = r["facts"]["enrollmentTotal"]
        low = min(p["facts"]["enrollmentTotal"] for p in picks)
        if enr < low:
            return {"type": "top-n", "text": f"ranks below the {SPEC[sid]['n']} pick{'s' if SPEC[sid]['n'] > 1 else ''} "
                                             f"by enrollment ({enr:,} vs. {low:,})"}
        sel = SPEC[sid]["select"]
        if sel.get("distinct_region"):
            same = [p for p in picks if p["facts"]["regionCode"] == r["facts"]["regionCode"]
                    and p["facts"]["enrollmentTotal"] > enr]
            if same:
                return {"type": "one-per-region", "text": f"{r['region']} region already taken by {same[0]['name']}"}
        if sel.get("distinct_affiliation"):
            same = [p for p in picks if p["facts"]["religiousAffiliationCode"] == r["facts"]["religiousAffiliationCode"]
                    and p["facts"]["enrollmentTotal"] > enr]
            if same:
                return {"type": "one-per-affiliation", "text": f"affiliation code {r['facts']['religiousAffiliationCode']} "
                                                               f"already taken by {same[0]['name']}"}
        return {"type": "unexplained", "text": f"not explained by the written rule: {enr:,} students would rank it "
                                               f"above {next(p['name'] for p in picks if p['facts']['enrollmentTotal'] == low)}"}
    return why


def holds(row, cond, closed_affiliation=False):
    """Three-valued check of one condition against the CSV facts: True, False or None (blank)."""
    kind, p = cond[0], cond[1]
    v = row["facts"].get(p)
    if v is None:
        if kind == "exists" and p == "religiousAffiliationCode" and closed_affiliation and says_no_affiliation(row):
            return False
        return None
    if kind == "eq":
        return v == cond[2]
    if kind == "in":
        return v in cond[2]
    if kind == "range":
        return cond[2] <= v <= cond[3]
    if kind == "lt":
        return v < cond[2]
    if kind == "ge":
        return v >= cond[2]
    if kind == "gt":
        return v > cond[2]
    if kind == "exists":
        return True
    if kind == "oneof":
        return v in cond[2]
    raise ValueError(kind)


def status(row, sid, closed_affiliation=False):
    vals = [holds(row, c, closed_affiliation) for c in SPEC[sid]["conds"]]
    return False if False in vals else None if None in vals else True


def explain_ordered(rows, functional, closed_affiliation=False):
    by = {r["unitid"]: r for r in rows}
    defs_why = explain_defs(rows)

    def why(sid, u, kind):
        r = by[u]
        earlier = ORDER[:ORDER.index(sid)]
        if kind == "extra":
            return defs_why(sid, u, "extra")  # same reasons as the plain definitions
        if not functional:
            return {"type": "open-world", "text": "without functional properties, a school with sector 2 might also "
                                                  "have sector 1, so no 'not Sxx' can be proven"}
        hit = [j for j in earlier if status(r, j, closed_affiliation) is True]
        if hit:
            return {"type": "complement", "text": f"also matches the definition of {', '.join(hit)}, so 'not {hit[0]}' "
                                                  f"removes it, though {hit[0]} never chose it"}
        unknown = [j for j in earlier if status(r, j, closed_affiliation) is None]
        blanks = sorted({c[1] for j in unknown for c in SPEC[j]["conds"] if holds(r, c, closed_affiliation) is None})
        verb = "is" if len(blanks) == 1 else "are"
        return {"type": "open-world", "text": f"can't prove it is outside {', '.join(unknown)}: "
                                              f"{' and '.join(blanks)} {verb} blank, and a blank is not a 'no'"}
    return why


def explain_selection(rows, picked):
    by = {r["unitid"]: r for r in rows}
    placed = {u: sid for sid, us in picked.items() for u in us}

    def why(sid, u, kind):
        if kind == "extra":
            return {"type": "displaced", "text": f"asserted {by[u]['asserted']}; the rule as run ranks it into {sid}"}
        if u in placed:
            return {"type": "displaced", "text": f"picked for {placed[u]} instead"}
        winners = [w for w in picked[sid] if by[w]["asserted"] != sid]
        return {"type": "outranked", "text": "not picked anywhere" + (
            f": {' and '.join(by[w]['name'] for w in winners)} took {sid}" if winners else "")}
    return why


# ---------------------------------------------------------------- SPARQL selection

def select_query(sid, distinct_region, distinct_affiliation, campus_only):
    text = (Q / "select-next.rq").read_text(encoding="utf-8")
    keep = []
    for line in text.splitlines():
        tag = re.search(r"#\?(\S+)\s*$", line)
        if tag:
            on = {"distinct-region": distinct_region, "distinct-affiliation": distinct_affiliation,
                  "campus-only": campus_only}[tag.group(1)]
            if not on:
                continue
            line = line[:tag.start()].rstrip()
        keep.append(line)
    return "\n".join(keep).replace("kgn:STRATUM", f"kgn:{sid}").replace("CUTOFF", str(CAMPUS_CUTOFF))


def run_selection(graph, region_rule=True, s05_campus=False):
    """Process S01..S26 in order, one SPARQL Update per pick. Returns {sid: [unitid]}."""
    import rdflib
    g = rdflib.Graph()
    for t in graph:
        g.add(t)
    sel = rdflib.URIRef(KGN + "selectedFor")
    picked = {}
    for sid in ORDER:
        s = SPEC[sid]
        q = select_query(sid, region_rule and s["select"]["distinct_region"],
                         s["select"].get("distinct_affiliation", False), s05_campus and sid == "S05")
        for _ in range(s["n"]):
            before = len(g)
            g.update(q)
            if len(g) == before:
                break  # nothing left that qualifies: the stratum is under-filled
        picked[sid] = sorted(str(x).rsplit("/", 1)[1] for x in g.subjects(sel, rdflib.URIRef(KGN + sid)))
    return picked


def membership_graph(rows, defs):
    """The asserted facts plus the reasoner's class memberships, as an rdflib graph."""
    import rdflib
    g = rdflib.Graph()
    g.parse(WORK / "facts.ttl", format="turtle")
    for sid, us in defs.items():
        for u in us:
            g.add((rdflib.URIRef(ID + u), rdflib.RDF.type, rdflib.URIRef(KGN + sid)))
    return g


def sparql_eligibility(graph):
    res = {sid: [] for sid in ORDER}
    for stratum, i in graph.query((Q / "eligibility.rq").read_text(encoding="utf-8")):
        res[str(stratum).rsplit("#", 1)[1]].append(str(i).rsplit("/", 1)[1])
    return {k: sorted(v) for k, v in res.items()}


def score(picked, rows):
    asserted = {r["unitid"]: r["asserted"] for r in rows}
    placed = {u: sid for sid, us in picked.items() for u in us}
    right = sorted(u for u, sid in placed.items() if asserted[u] == sid)
    wrong = sorted(u for u, sid in placed.items() if asserted[u] != sid)
    unplaced = sorted(u for u in asserted if u not in placed)
    return {"in_asserted_stratum": len(right), "in_other_stratum": wrong, "not_selected": unplaced,
            "strata_exact": sum(1 for sid in ORDER if sorted(picked[sid]) ==
                                sorted(u for u, s in asserted.items() if s == sid))}


# ---------------------------------------------------------------- main

def main():
    import owlready2
    import rdflib
    rows = load()
    by = {r["unitid"]: r for r in rows}
    write_files(rows)
    timings = {}
    results = {"engines": {"owlready2": owlready2.VERSION, "hermit": hermit_version(), "pellet": pellet_version(),
                           "java": java_version(), "rdflib": rdflib.__version__},
               "institutions": [{"unitid": r["unitid"], "name": r["name"], "asserted": r["asserted"],
                                 "region": r["region"], "enrollment": r["facts"]["enrollmentTotal"],
                                 "online": r["facts"]["exclusivelyDistanceSharePct"]} for r in rows],
               "strata": [{"id": sid, "label": SPEC[sid]["label"], "n": SPEC[sid]["n"],
                           "distinct_region": SPEC[sid]["select"]["distinct_region"],
                           "distinct_affiliation": SPEC[sid]["select"].get("distinct_affiliation", False),
                           "manchester": manchester(sid)} for sid in ORDER]}

    # 1. Definitions, HermiT and Pellet
    defs = {}
    for engine in ("hermit", "pellet"):
        world, o = build_world(rows)
        timings[f"defs-{engine}"] = reason(world, engine)
        defs[engine] = members(o)
        if engine == "hermit":
            eligible = sorted(i.name for i in o.Institution.instances() if isinstance(i, o.EligibleInstitution))
            subs = subsumptions(o)
    d = defs["hermit"]
    results["eligible"] = {"count": len(eligible), "missing": sorted(set(by) - set(eligible))}
    results["subsumptions"] = subs
    results["reasoners_agree"] = defs["hermit"] == defs["pellet"]
    results["defs"] = compare(d, rows, explain_defs(rows))

    # 2. Ordered complements. Pellet for every variant; HermiT repeats the
    #    first one as a cross-check (it takes much longer on these classes).
    results["ordered"] = {}
    ordered_runs = [("functional", dict(functional=True)),
                    ("not_functional", dict(functional=False)),
                    ("closed_affiliation", dict(functional=True, closed_affiliation=True))]
    for key, kw in ordered_runs:
        world, o = build_world(rows, ordered=True, **kw)
        timings[f"ordered-{key}-pellet"] = reason(world, "pellet")
        m = members(o, "Ordered_")
        results["ordered"][key] = compare(m, rows, explain_ordered(rows, kw["functional"],
                                                                   kw.get("closed_affiliation", False)))
        if key == "functional":
            world, o = build_world(rows, ordered=True, **kw)
            timings["ordered-functional-hermit"] = reason(world, "hermit")
            results["ordered_reasoners_agree"] = members(o, "Ordered_") == m
    results["no_affiliation_stated"] = sorted(r["unitid"] for r in rows if says_no_affiliation(r))

    # 3. "At most one per region" as a cardinality axiom, on the strata where two
    #    inferred members share a region (more strata make HermiT very slow).
    pairs = []
    for sid in ORDER:
        if SPEC[sid]["select"]["distinct_region"]:
            for a, b in combinations(d[sid], 2):
                if by[a]["facts"]["regionCode"] == by[b]["facts"]["regionCode"]:
                    pairs.append((sid, a, b))
    probe_strata = sorted({p[0] for p in pairs})
    probe = {"strata": probe_strata, "pairs": []}
    world, o = build_world(rows, functional=False, one_per_region=probe_strata)
    premise = WORK / "probe-one-per-region.owl"
    world.save(str(premise), format="rdfxml")
    control = ("S03", "230737", "110608")  # Utah Valley and CSUN: both S03, different regions
    t = time.perf_counter()
    for sid, a, b in pairs + [control]:
        same = hermit_entails(premise, f"<{ID}{a}> <{OWL}sameAs> <{ID}{b}> .")
        probe["pairs"].append({"stratum": sid, "a": a, "b": b, "region": by[a]["region"],
                               "same_region": (sid, a, b) != control, "entailed_same_as": same})
    timings["probe-entailment-hermit"] = time.perf_counter() - t
    # An inconsistent ontology entails everything, so "not entailed" for the
    # control pair also shows that this version is consistent.
    probe["consistent_without_una"] = not probe["pairs"][-1]["entailed_same_as"]
    for functional, una, key in ((True, False, "consistent_functional"), (False, True, "consistent_with_all_different")):
        world, o = build_world(rows, functional=functional, one_per_region=probe_strata, all_different=una)
        try:
            reason(world, "pellet")
            probe[key] = True
        except owlready2.OwlReadyInconsistentOntologyError:
            probe[key] = False
    results["one_per_region_probe"] = probe

    # 4. SPARQL: eligibility cross-check, then the selection procedure
    graph = membership_graph(rows, d)
    results["sparql_eligibility_matches_owl"] = sparql_eligibility(graph) == d
    t = time.perf_counter()
    variants = {
        "as_written": run_selection(graph),
        "no_region_rule": run_selection(graph, region_rule=False),
        "s05_campus": run_selection(graph, s05_campus=True),
    }
    timings["sparql-selection"] = time.perf_counter() - t
    results["selection"] = {k: {"picked": v, "score": score(v, rows), "strata": compare(v, rows, explain_selection(rows, v))}
                            for k, v in variants.items()}
    # Which cutoffs for an S05 "online share below c" filter reproduce the sample?
    s05 = [by[u] for u in d["S05"]]
    picks = [r for r in s05 if r["asserted"] == "S05"]
    low_enr = min(r["facts"]["enrollmentTotal"] for r in picks)
    lo = max(r["facts"]["exclusivelyDistanceSharePct"] for r in picks)
    blockers = [r for r in s05 if r["asserted"] != "S05" and ORDER.index(r["asserted"]) > ORDER.index("S05")
                and r["facts"]["enrollmentTotal"] > low_enr]
    hi = min(r["facts"]["exclusivelyDistanceSharePct"] for r in blockers)
    results["s05_cutoff"] = {"above": lo, "at_most": hi, "blockers": [r["unitid"] for r in blockers]}

    (OUT / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = write_report(results, by)
    print(report)
    print("Timings (s): " + ", ".join(f"{k} {v:.1f}" for k, v in timings.items()))

    checks = {
        "HermiT and Pellet agree": results["reasoners_agree"] and results["ordered_reasoners_agree"],
        "SPARQL eligibility query matches the OWL classes": results["sparql_eligibility_matches_owl"],
        "all 45 inferred eligible": results["eligible"]["count"] == 45,
        "no asserted member missed by the definitions": all(not s["misses"] for s in results["defs"]),
        "S05 campus variant reproduces the sample": results["selection"]["s05_campus"]["score"]["in_asserted_stratum"] == 45,
    }
    for k, v in checks.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(checks.values())


def write_report(res, by):
    def nm(u):
        return by[u]["name"]

    d = res["defs"]
    n_inf = sum(len(s["inferred"]) for s in d)
    n_extra = sum(len(s["extras"]) for s in d)
    n_miss = sum(len(s["misses"]) for s in d)
    exact = sum(s["exact"] for s in d)
    e = res["engines"]
    L = ["# Results: can a reasoner rebuild the sample?", "",
         f"Engines: owlready2 {e['owlready2']}, HermiT {e['hermit']}, Pellet {e['pellet']} ({e['java']}), rdflib {e['rdflib']}.", "",
         "## 1. Defined classes, classified by a DL reasoner", "",
         f"HermiT and Pellet agree on every class: {'yes' if res['reasoners_agree'] else 'NO'}. "
         f"Institutions inferred eligible: {res['eligible']['count']} of 45.", "",
         f"Inferred memberships: {n_inf} (45 asserted). Asserted members inferred: {45 - n_miss} of 45. "
         f"Extras: {n_extra}. Misses: {n_miss}. Strata where inferred = asserted: {exact} of 26.", ""]
    if res["subsumptions"]:
        L.append("Inferred subclass axioms between strata: " +
                 "; ".join(f"{a} SubClassOf {b}" for a, b in res["subsumptions"]) + ".")
        L.append("")
    L += ["| Stratum | N | Asserted | Inferred | Extras (reason) | Misses |", "|---|---|---|---|---|---|"]
    for s in d:
        ex = "; ".join(f"{nm(x['unitid'])} ({x['why']['text']})" for x in s["extras"]) or "none"
        mi = "; ".join(f"{nm(x['unitid'])} ({x['why']['text']})" for x in s["misses"]) or "none"
        L.append(f"| {s['id']} | {s['n']} | {len(s['asserted'])} | {len(s['inferred'])} | {ex} | {mi} |")
    types = {}
    for s in d:
        for x in s["extras"]:
            types[x["why"]["type"]] = types.get(x["why"]["type"], 0) + 1
    L += ["", "Extras by reason: " + ", ".join(f"{k} {v}" for k, v in sorted(types.items(), key=lambda kv: -kv[1])) + ".", ""]

    L += ["## 2. \"Not already chosen\" as OWL complements", "",
          "Ordered_Sxx = Sxx and not S01 and ... and not S(xx-1).", ""]
    labels = {"functional": "Functional data properties",
              "not_functional": "Data properties not functional",
              "closed_affiliation": "Functional, plus 'no religious affiliation' stated where CNTLAFFI says so"}
    for key, label in labels.items():
        o = res["ordered"][key]
        hit = sum(len(set(s["asserted"]) & set(s["inferred"])) for s in o)
        L.append(f"**{label}:** asserted members inferred {hit} of 45; extras {sum(len(s['extras']) for s in o)}; "
                 f"misses {sum(len(s['misses']) for s in o)}; exact strata {sum(s['exact'] for s in o)} of 26.")
        L.append("")
        for s in o if key != "not_functional" else []:
            if s["misses"]:
                L.append(f"- {s['id']} misses: " + "; ".join(f"{nm(x['unitid'])} ({x['why']['text']})" for x in s["misses"]))
        if key == "not_functional":
            L.append("- Every miss has the same reason: " + o[1]["misses"][0]["why"]["text"] + ".")
        L.append("")
    L += [f"HermiT and Pellet agree on the functional version: {'yes' if res['ordered_reasoners_agree'] else 'NO'}.", ""]

    p = res["one_per_region_probe"]
    L += ["## 3. \"At most one per region\" as a cardinality axiom", "",
          f"Axiom added for {', '.join(p['strata'])} (the strata where two inferred members share a region): "
          "kgn:Region SubClassOf inverse(kgn:inRegion) max 1 kgn:Sxx.", "",
          f"- Non-functional properties, no unique-name assumption: consistent = {p['consistent_without_una']}.",
          f"- Functional data properties: consistent = {p['consistent_functional']}.",
          f"- Non-functional, owl:AllDifferent over the 45: consistent = {p['consistent_with_all_different']}.", "",
          "| Stratum | Pair | Same region | HermiT entails owl:sameAs |", "|---|---|---|---|"]
    for x in p["pairs"]:
        L.append(f"| {x['stratum']} | {nm(x['a'])} / {nm(x['b'])} | {'yes (' + x['region'] + ')' if x['same_region'] else 'no'} | "
                 f"{'yes' if x['entailed_same_as'] else 'no'} |")
    L.append("")

    L += ["## 4. The selection procedure in SPARQL", "",
          f"SPARQL eligibility query (closed world) returns the same members as the OWL classes: "
          f"{'yes' if res['sparql_eligibility_matches_owl'] else 'NO'}.", "",
          "| Variant | In asserted stratum | Strata exact | In another stratum | Not selected |", "|---|---|---|---|---|"]
    names = {"as_written": "As written (one per region for N > 1, one per affiliation in S08)",
             "no_region_rule": "Without the one-per-region rule",
             "s05_campus": f"As written, plus S05 limited to <{CAMPUS_CUTOFF}% exclusively distance"}
    for k, v in res["selection"].items():
        sc = v["score"]
        place = {u: sid for sid, us in v["picked"].items() for u in us}
        moved = "; ".join(f"{nm(u)} ({place[u]} instead of {by[u]['asserted']})" for u in sc["in_other_stratum"])
        L.append(f"| {names[k]} | {sc['in_asserted_stratum']} of 45 | {sc['strata_exact']} of 26 | "
                 f"{moved or 'none'} | {'; '.join(nm(u) for u in sc['not_selected']) or 'none'} |")
    c = res["s05_cutoff"]
    L += ["", f"An S05 filter \"exclusively distance share < c\" reproduces the sample for any c above {c['above']} "
              f"and at most {c['at_most']} (blocked without it: {', '.join(nm(u) for u in c['blockers'])}).", ""]
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
