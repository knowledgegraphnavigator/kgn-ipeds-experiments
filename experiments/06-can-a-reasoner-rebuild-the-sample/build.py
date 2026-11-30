"""Experiment 6: Can a Reasoner Rebuild the Sample?

The dataset's 45 institutions were picked with 26 written stratum rules
(S01-S26, data/README.md "Sample method" and "Sample composition"). This
script turns each rule into an OWL 2 defined class (owl:equivalentClass with
hasValue and datatype restrictions) and loads the facts those rules depend on
as individuals. run.py then asks a DL reasoner which institutions belong to
which class and compares the answer with the stratum each school was
actually assigned.

What lives where:

  STRATA            the 26 rules, as data: one condition list per stratum
  ELIGIBILITY       the sample-wide eligibility filter, as far as the CSVs carry it
  load()            one dict of typed facts per institution, read from ../../data
  build_world()     an owlready2 World with the vocabulary, the defined classes
                    and the 45 individuals (variants: functional or not,
                    "ordered" complement classes, one-per-region axioms)
  manchester()      the same class definitions in Manchester syntax (for reading)
  sparql_filter()   the same conditions as a SPARQL graph pattern

Writes ontology/strata.ttl (classes only), output/sample/facts-sample.ttl
(two institutions' facts), queries/eligibility.rq, and the full graph with
all 45 institutions to .work/facts.ttl.
"""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"  # full generated graphs; not committed

KGN = "https://knowledgegraphnavigator.com/vocab/ipeds#"
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
STRATUM_NS = KGN  # stratum classes are kgn:S01 ... kgn:S26
XSD = "http://www.w3.org/2001/XMLSchema#"

# 50 states + DC (data/README.md: "50 states + DC only" for the HSI proxy)
STATES_DC = sorted("""AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ
NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC""".split())

# Data properties: name -> (CSV file, column, kind). kind: int, dec, str, bool.
# Only the facts that the stratum rules and the eligibility filter use.
PROPS = {
    "sectorCode": ("institutions", "sector_code", "int"),
    "controlCode": ("institutions", "control_code", "int"),
    "levelCode": ("institutions", "level_code", "int"),
    "institutionCategoryCode": ("institutions", "institution_category_code", "int"),
    "carnegieBasic2021Code": ("institutions", "carnegie_basic_2021_code", "int"),
    "hbcuCode": ("institutions", "hbcu_code", "int"),
    "tribalCode": ("institutions", "tribal_code", "int"),
    "localeCode": ("institutions", "locale_code", "int"),
    "regionCode": ("institutions", "region_code", "int"),
    "religiousAffiliationCode": ("institutions", "religious_affiliation_code", "int"),
    "stateAbbr": ("institutions", "state", "str"),
    "webAddress": ("institutions", "web_url", "str"),
    "enrollmentTotal": ("admissions-enrollment", "enroll_total", "int"),
    "exclusivelyDistanceSharePct": ("admissions-enrollment", "de_all_online_share_pct", "dec"),
    "ugHispanicSharePct": ("admissions-enrollment", "ug_hispanic_share_pct", "dec"),
    "applicants": ("admissions-enrollment", "applicants", "int"),
    "openAdmission": ("admissions-enrollment", "open_admission", "bool"),
    "ugTuitionFeesInState": ("cost-aid", "ug_tuition_fees_in_state", "int"),
    "programReporterTuitionFees": ("cost-aid", "program_reporter_tuition_fees_largest_program", "int"),
    "gr4AdjustedCohort": ("outcomes", "gr4_cohort_all", "int"),
    "gr2AdjustedCohort": ("outcomes", "gr2_cohort", "int"),
}

# A condition is one of:
#   ("eq", prop, value)         hasValue
#   ("in", prop, [v1, v2])      union of hasValue
#   ("range", prop, lo, hi)     some xsd:integer[>= lo, <= hi]
#   ("lt" | "ge" | "gt", prop, x)   some datatype[< x] etc.
#   ("exists", prop)            some datatype (the value is present)
#   ("oneof", prop, [...])      some {"a" "b" ...}
# "select" holds the parts of each rule that are not class membership:
#   N, and whether picks must come from distinct regions or affiliations.
# The README doesn't say which strata are marked "distinct regions". Every
# asserted stratum with more than one member does have distinct regions, so
# the selection run applies the constraint to every stratum with N > 1
# (run.py also runs it with the constraint off to show where it matters).
STRATA = [
    ("S01", "Public 4yr R1 (Carnegie 15)", 4, [("eq", "sectorCode", 1), ("eq", "carnegieBasic2021Code", 15)], {}),
    ("S02", "Public 4yr R2 (Carnegie 16)", 2, [("eq", "sectorCode", 1), ("eq", "carnegieBasic2021Code", 16)], {}),
    ("S03", "Public regional/master's (Carnegie 18-20, <50% exclusively distance)", 3,
     [("eq", "sectorCode", 1), ("range", "carnegieBasic2021Code", 18, 20), ("lt", "exclusivelyDistanceSharePct", 50)], {}),
    ("S04", "Private nonprofit R1 (Carnegie 15)", 2, [("eq", "controlCode", 2), ("eq", "carnegieBasic2021Code", 15)], {}),
    ("S05", "Private nonprofit large doctoral/prof or master's (Carnegie 17-18)", 2,
     [("eq", "controlCode", 2), ("range", "carnegieBasic2021Code", 17, 18)], {}),
    ("S06", "Private nonprofit liberal arts (Carnegie 21)", 3, [("eq", "controlCode", 2), ("eq", "carnegieBasic2021Code", 21)], {}),
    ("S07", "Private nonprofit small baccalaureate diverse (Carnegie 22, <5,000)", 2,
     [("eq", "controlCode", 2), ("eq", "carnegieBasic2021Code", 22), ("lt", "enrollmentTotal", 5000)], {}),
    ("S08", "Religious-affiliated private nonprofit, campus-based (RELAFFIL coded, <50% exclusively distance, distinct affiliations)", 3,
     [("eq", "controlCode", 2), ("exists", "religiousAffiliationCode"), ("lt", "exclusivelyDistanceSharePct", 50)],
     {"distinct_affiliation": True}),
    ("S09", "Faith-related special focus (Carnegie 24)", 1, [("eq", "carnegieBasic2021Code", 24)], {}),
    ("S10", "For-profit 4yr, online-heavy (>=80% exclusively distance)", 2,
     [("eq", "sectorCode", 3), ("ge", "exclusivelyDistanceSharePct", 80)], {}),
    ("S11", "For-profit 4yr, campus-based (<50% exclusively distance)", 1,
     [("eq", "sectorCode", 3), ("lt", "exclusivelyDistanceSharePct", 50)], {}),
    ("S12", "For-profit 2yr", 1, [("eq", "sectorCode", 6)], {}),
    ("S13", "Public 2yr community college", 4, [("eq", "sectorCode", 4)], {}),
    ("S14", "Private nonprofit 2yr", 1, [("eq", "sectorCode", 5)], {}),
    ("S15", "HBCU - public 4yr", 1, [("eq", "hbcuCode", 1), ("eq", "sectorCode", 1)], {}),
    ("S16", "HBCU - private nonprofit", 1, [("eq", "hbcuCode", 1), ("eq", "controlCode", 2)], {}),
    ("S17", "Tribal college (TRIBAL=1)", 1, [("eq", "tribalCode", 1)], {}),
    ("S18", "HSI proxy - public 4yr regional (Carnegie 17-20, >=25% Hispanic UG headcount, 50 states)", 1,
     [("eq", "sectorCode", 1), ("range", "carnegieBasic2021Code", 17, 20), ("ge", "ugHispanicSharePct", 25),
      ("oneof", "stateAbbr", STATES_DC)], {}),
    ("S19", "HSI proxy - public 2yr (>=25% Hispanic UG headcount, 50 states)", 1,
     [("eq", "sectorCode", 4), ("ge", "ugHispanicSharePct", 25), ("oneof", "stateAbbr", STATES_DC)], {}),
    ("S20", "Graduate-only (INSTCAT=1)", 2, [("eq", "institutionCategoryCode", 1)], {}),
    ("S21", "Predominantly online nonprofit/public (>=80% exclusively distance)", 2,
     [("in", "controlCode", [1, 2]), ("ge", "exclusivelyDistanceSharePct", 80)], {}),
    ("S22", "Nursing/health special focus 4yr (Carnegie 26)", 1, [("eq", "carnegieBasic2021Code", 26), ("eq", "levelCode", 1)], {}),
    ("S23", "Health special focus 2yr (Carnegie 10)", 1, [("eq", "carnegieBasic2021Code", 10), ("eq", "levelCode", 2)], {}),
    ("S24", "Engineering/technology special focus (Carnegie 28)", 1, [("eq", "carnegieBasic2021Code", 28)], {}),
    ("S25", "Arts/music/design special focus (Carnegie 30)", 1, [("eq", "carnegieBasic2021Code", 30)], {}),
    ("S26", "Rural public 2yr (LOCALE 41-43)", 1, [("eq", "sectorCode", 4), ("range", "localeCode", 41, 43)], {}),
]
for _sid, _label, _n, _conds, _sel in STRATA:
    _sel.setdefault("distinct_region", _n > 1)

# Eligibility (data/README.md "Sample method"), as far as the CSVs carry it.
# Not in the dataset at all: CYACTIVE=1 and PSET4FLG=1.
ELIGIBILITY = {
    "all": [("exists", "webAddress"), ("range", "sectorCode", 1, 6), ("gt", "enrollmentTotal", 0)],
    "any_charge": [("exists", "ugTuitionFeesInState"), ("exists", "programReporterTuitionFees")],
    "graduate_only": ("eq", "institutionCategoryCode", 1),
    "any_cohort": [("gt", "gr4AdjustedCohort", 0), ("gt", "gr2AdjustedCohort", 0)],
    "any_admissions": [("exists", "applicants"), ("eq", "openAdmission", True)],
}

ORDER = [s[0] for s in STRATA]
SPEC = {s[0]: {"id": s[0], "label": s[1], "n": s[2], "conds": s[3], "select": s[4]} for s in STRATA}


# ---------------------------------------------------------------- data

def _read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return {r["UNITID"]: r for r in csv.DictReader(f)}


def _typed(raw, kind):
    if raw == "":
        return None  # blank in the CSV: no triple at all
    if kind == "int":
        return int(float(raw))
    if kind == "dec":
        return float(raw)
    if kind == "bool":
        return {"Yes": True, "No": False}[raw]
    return raw


def load():
    """One dict per institution, in CSV order, with typed facts (None = blank)."""
    tables = {t: _read(t) for t in ("institutions", "admissions-enrollment", "cost-aid", "outcomes")}
    rows = []
    for uid, inst in tables["institutions"].items():
        facts = {p: _typed(tables[t][uid][col], kind) for p, (t, col, kind) in PROPS.items()}
        rows.append({"unitid": uid, "name": inst["name"], "region": inst["region"],
                     "asserted": inst["stratum_id"], "control_affiliation": inst["control_affiliation"],
                     "facts": facts})
    return rows


# ---------------------------------------------------------------- OWL

def _restriction(o, cond):
    from owlready2 import ConstrainedDatatype, OneOf, Or
    kind, prop = cond[0], getattr(o, cond[1])
    py = int if PROPS[cond[1]][2] == "int" else float
    if kind == "eq":
        return prop.value(cond[2])
    if kind == "in":
        return Or([prop.value(v) for v in cond[2]])
    if kind == "range":
        return prop.some(ConstrainedDatatype(int, min_inclusive=cond[2], max_inclusive=cond[3]))
    if kind == "lt":
        return prop.some(ConstrainedDatatype(py, max_exclusive=py(cond[2])))
    if kind == "ge":
        return prop.some(ConstrainedDatatype(py, min_inclusive=py(cond[2])))
    if kind == "gt":
        return prop.some(ConstrainedDatatype(py, min_exclusive=py(cond[2])))
    if kind == "exists":
        return prop.some({"int": int, "dec": float, "str": str, "bool": bool}[PROPS[cond[1]][2]])
    if kind == "oneof":
        return prop.some(OneOf(list(cond[2])))
    raise ValueError(kind)


def says_no_affiliation(row):
    """CNTLAFFI states "no religious affiliation" outright for these rows."""
    return row["control_affiliation"].endswith("(no religious affiliation)")


def build_world(rows, functional=True, ordered=False, one_per_region=None, all_different=False,
                closed_affiliation=False):
    """An owlready2 World holding the vocabulary, defined classes and facts.

    functional      declare every data property functional (each CSV cell is
                    one value). Without it, the reasoner can never prove that a
                    school *lacks* a value, so complements can't fire.
    ordered         add kgn:Ordered_Sxx = Sxx and not S01 and ... not S(xx-1):
                    the closest OWL gets to "not already chosen by an earlier
                    stratum" without knowing which schools were chosen.
    one_per_region  list of stratum ids that get the axiom
                    kgn:Region SubClassOf: inverse(kgn:inRegion) max 1 kgn:Sxx
    all_different   assert owl:AllDifferent over the 45 institutions
                    (OWL makes no unique-name assumption by default)
    closed_affiliation  for schools whose control_affiliation says "no religious
                    affiliation", assert kgn:religiousAffiliationCode max 0, so
                    the blank RELAFFIL cell becomes a fact the reasoner can use
    """
    from owlready2 import (AllDifferent, DataProperty, FunctionalProperty, Inverse, Not,
                           ObjectProperty, Thing, World, types)
    world = World()
    o = world.get_ontology(KGN.rstrip("#"))
    ids = o.get_namespace(ID)
    rng = {"int": int, "dec": float, "str": str, "bool": bool}
    with o:
        Institution = types.new_class("Institution", (Thing,))
        Region = types.new_class("Region", (Thing,))
        bases = (DataProperty, FunctionalProperty) if functional else (DataProperty,)
        for p, (_, _, kind) in PROPS.items():
            prop = types.new_class(p, bases)
            prop.domain = [Institution]
            prop.range = [rng[kind]]
        in_region = types.new_class("inRegion", (ObjectProperty, FunctionalProperty))
        in_region.domain, in_region.range = [Institution], [Region]

        e = ELIGIBILITY
        elig = types.new_class("EligibleInstitution", (Thing,))
        elig.equivalent_to = [
            Institution
            & _all(o, e["all"])
            & _any(o, e["any_charge"])
            & (_restriction(o, e["graduate_only"]) | (_any(o, e["any_cohort"]) & _any(o, e["any_admissions"])))
        ]
        classes = {}
        for sid in ORDER:
            c = types.new_class(sid, (Thing,))
            c.equivalent_to = [elig & _all(o, SPEC[sid]["conds"])]
            c.label = [f"{sid}: {SPEC[sid]['label']}"]
            classes[sid] = c
        if ordered:
            for k, sid in enumerate(ORDER):
                c = types.new_class(f"Ordered_{sid}", (Thing,))
                expr = classes[sid]
                for earlier in ORDER[:k]:
                    expr = expr & Not(classes[earlier])
                c.equivalent_to = [expr]
        for sid in one_per_region or []:
            Region.is_a.append(Inverse(in_region).max(1, classes[sid]))

        regions = {}
        inds = []
        for r in rows:
            ind = Institution(r["unitid"], namespace=ids)
            ind.label = [r["name"]]
            for p, v in r["facts"].items():
                if v is None:
                    continue
                setattr(ind, p, v if functional else [v])
            code = r["facts"]["regionCode"]
            if code not in regions:
                regions[code] = Region(f"region/{code}", namespace=ids)
                regions[code].label = [r["region"]]
            ind.inRegion = regions[code]
            if closed_affiliation and says_no_affiliation(r):
                ind.is_a.append(o.religiousAffiliationCode.max(0))
            inds.append(ind)
        if all_different:
            AllDifferent(inds)
    return world, o


def _all(o, conds):
    from owlready2 import And
    rs = [_restriction(o, c) for c in conds]
    return rs[0] if len(rs) == 1 else And(rs)


def _any(o, conds):
    from owlready2 import Or
    return Or([_restriction(o, c) for c in conds])


# ---------------------------------------------------------------- readable forms

def manchester_cond(c):
    kind, p = c[0], f"kgn:{c[1]}"
    dt = {"int": "xsd:integer", "dec": "xsd:decimal", "str": "xsd:string", "bool": "xsd:boolean"}[PROPS[c[1]][2]]
    if kind == "eq":
        v = c[2]
        return f"{p} value {'true' if v is True else 'false' if v is False else v}"
    if kind == "in":
        return "(" + " or ".join(f"{p} value {v}" for v in c[2]) + ")"
    if kind == "range":
        return f"{p} some {dt}[>= {c[2]}, <= {c[3]}]"
    if kind in ("lt", "ge", "gt"):
        op = {"lt": "<", "ge": ">=", "gt": ">"}[kind]
        v = f"{float(c[2]):.1f}" if dt == "xsd:decimal" else str(c[2])
        return f"{p} some {dt}[{op} {v}]"
    if kind == "exists":
        return f"{p} some {dt}"
    if kind == "oneof":
        vals = list(c[2])
        shown = " ".join(f'"{v}"' for v in vals[:4]) + f" ... ({len(vals)} values)"
        return f"{p} some {{{shown}}}"
    raise ValueError(kind)


def manchester(sid):
    s = SPEC[sid]
    body = "\n        and ".join(["kgn:EligibleInstitution"] + [manchester_cond(c) for c in s["conds"]])
    return f"Class: kgn:{sid}\n    EquivalentTo: {body}"


def sparql_cond(c, var="?i"):
    kind, p = c[0], f"kgn:{c[1]}"
    v = f"?{c[1]}"
    if kind == "eq":
        val = "true" if c[2] is True else "false" if c[2] is False else c[2]
        return f"{var} {p} {val} ."
    if kind == "in":
        return f"{var} {p} {v} . FILTER({v} IN ({', '.join(map(str, c[2]))}))"
    if kind == "range":
        return f"{var} {p} {v} . FILTER({v} >= {c[2]} && {v} <= {c[3]})"
    if kind in ("lt", "ge", "gt"):
        op = {"lt": "<", "ge": ">=", "gt": ">"}[kind]
        return f"{var} {p} {v} . FILTER({v} {op} {c[2]})"
    if kind == "exists":
        return f"{var} {p} [] ."
    if kind == "oneof":
        # STR(): owlready2 writes "CA"^^xsd:string, and rdflib doesn't treat that as equal to "CA"
        return f"{var} {p} {v} . FILTER(STR({v}) IN ({', '.join(chr(34) + s + chr(34) for s in c[2])}))"
    raise ValueError(kind)


def sparql_filter(sid):
    return "\n    ".join(sparql_cond(c) for c in SPEC[sid]["conds"])


def write_eligibility_query():
    """queries/eligibility.rq: the 26 class definitions as one closed-world SPARQL query."""
    parts = []
    for sid in ORDER:
        parts.append(f"  {{ # {sid}: {SPEC[sid]['label']}\n    BIND(kgn:{sid} AS ?stratum)\n    "
                     + sparql_filter(sid) + "\n  }")
    q = ("# Generated by build.py from STRATA: each stratum's conditions as a SPARQL pattern.\n"
         "# Closed world: a blank CSV cell is simply an absent triple, so it never matches.\n"
         "# The sample-wide eligibility filter is left out here; run.py checks it separately.\n"
         f"PREFIX kgn: <{KGN}>\n\nSELECT ?stratum ?i WHERE {{\n  ?i a kgn:Institution .\n"
         + "\n  UNION\n".join(parts) + "\n}\n")
    path = HERE / "queries" / "eligibility.rq"
    path.parent.mkdir(exist_ok=True)
    path.write_text(q, encoding="utf-8")
    return path


# ---------------------------------------------------------------- Turtle files

def to_turtle(world, path, keep=None):
    """Serialize an owlready2 world as Turtle with readable prefixes (via rdflib)."""
    import rdflib
    nt = WORK / "_tmp.nt"
    WORK.mkdir(exist_ok=True)
    world.save(str(nt), format="ntriples")
    g = rdflib.Graph()
    g.parse(nt, format="nt")
    nt.unlink()
    h = rdflib.Graph()
    for t in g:
        if str(t[0]) != "http://anonymous" and (keep is None or keep(g, t)):
            h.add(t)
    g = h
    g.bind("kgn", KGN)
    g.bind("ipeds", ID)
    g.bind("owl", "http://www.w3.org/2002/07/owl#")
    g.bind("xsd", XSD)
    path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(path, format="turtle")
    return g


def write_files(rows):
    world, _ = build_world(rows)
    full = to_turtle(world, WORK / "facts.ttl")
    # Classes and properties only (no institutions)
    tbox = to_turtle(world, HERE / "ontology" / "strata.ttl",
                     keep=lambda g, t: not str(t[0]).startswith(ID))
    # Two institutions' facts: San Jose State (S18) and Mayo Clinic (blank online share)
    sample = {ID + "122755", ID + "173957"}
    to_turtle(world, OUT / "sample" / "facts-sample.ttl", keep=lambda g, t: str(t[0]) in sample)
    write_eligibility_query()
    return full, tbox


def main():
    rows = load()
    full, tbox = write_files(rows)
    print(f"{len(rows)} institutions, {len(STRATA)} stratum classes")
    print(f".work/facts.ttl: {len(full):,} triples; ontology/strata.ttl: {len(tbox):,} triples")


if __name__ == "__main__":
    main()
