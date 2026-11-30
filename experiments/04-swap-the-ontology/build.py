"""Experiment 4: Same Data, Three Worldviews.

The same 45 institutions and 24 IPEDS measures, written in three ontologies:

  schema     schema.org as JSON-LD: CollegeOrUniversity with PostalAddress,
             GeoCoordinates, Offer (makesOffer) for tuition and PropertyValue
             (additionalProperty) for every other measure
  wikibase   a Wikidata-style statement model in RDF, using the Wikibase RDF
             pattern (wdt: / p: / ps: / pq: / pr: and prov:wasDerivedFrom).
             Every namespace is minted locally under knowledgegraphnavigator.com.
             This is not Wikidata. Seven real Wikidata property IDs are reused
             (P31, P1771, P856, P2196, P585, P248, P625); every other property
             is minted here and named with a word, not a P-number
  owl        a small purpose-built OWL ontology (ontology/kgn-ipeds.ttl) with
             Institution, Observation, TuitionCharge, CohortRate, Cohort,
             SurveyFile and friends, plus instance data

Every value comes straight from the CSVs in ../../data. Full graphs go to
.work/ (not committed); one institution per model goes to output/sample/.
"""

import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"  # generated graphs; not committed
ONTOLOGY = HERE / "ontology" / "kgn-ipeds.ttl"

SCHEMA = "https://schema.org/"
KGN = "https://knowledgegraphnavigator.com/vocab/ipeds#"
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
WB = "https://knowledgegraphnavigator.com/wikibase/"

MODELS = ["schema", "wikibase", "owl"]
EXAMPLE = "104151"  # Arizona State University Campus Immersion

# ---------------------------------------------------------------------------
# The measures. Everything about a measure that is not its value: which CSV
# column holds it, and what the IPEDS data dictionary says it means. The
# semantic fields (level, residency, cohort, timeframe) are read off the
# dictionary label and survey_year text; build() checks that the year we
# record appears in that text.
#
#   kind      tuition | count | rate | cohort_size
#   level     which students: ug, grad, all, ftug (first-time UG)
#   residency in_district | in_state | out_of_state (tuition only)
#   cohort    (cohort type, entry year) for cohort-based measures
#   pct       timeframe as % of normal time (graduation rates)
#   year      the year the figure describes: academic-year start, fall term,
#             or cohort entry year
# ---------------------------------------------------------------------------
M = []


def measure(col, file, kind, measure_name, year, **kw):
    M.append(dict(col=col, file=file, kind=kind, measure=measure_name, year=year, **kw))


for lvl, res, col in [("ug", r, f"ug_tuition_fees_{r}") for r in ("in_district", "in_state", "out_of_state")]:
    measure(col, "cost-aid", "tuition", "tuition-and-fees", 2024, level=lvl, residency=res, ay="2024-25")
for r in ("in_district", "in_state", "out_of_state"):
    measure(f"grad_tuition_{r}", "cost-aid", "tuition", "tuition", 2024, level="grad", residency=r, ay="2024-25")
measure("applicants", "admissions-enrollment", "count", "applicants", 2024, level="ftug", term="fall")
measure("admits", "admissions-enrollment", "count", "admissions", 2024, level="ftug", term="fall")
measure("admit_rate_pct", "admissions-enrollment", "rate", "admit-rate", 2024, level="ftug", term="fall")
measure("enroll_total", "admissions-enrollment", "count", "enrollment", 2024, level="all", term="fall")
measure("enroll_ug", "admissions-enrollment", "count", "enrollment", 2024, level="ug", term="fall")
measure("enroll_grad", "admissions-enrollment", "count", "enrollment", 2024, level="grad", term="fall")
measure("retention_cohort_ft_adj", "admissions-enrollment", "cohort_size", "cohort-size", 2023, cohort=("ftft", 2023))
measure("retention_rate_ft_pct", "admissions-enrollment", "rate", "retention-rate", 2023, cohort=("ftft", 2023), status="2024")
measure("gr4_cohort_all", "outcomes", "cohort_size", "cohort-size", 2018, cohort=("all4", 2018))
measure("gr4_rate_150_all_pct", "outcomes", "rate", "graduation-rate", 2018, cohort=("all4", 2018), pct=150, status="2024-08-31")
measure("gr4_cohort_bach", "outcomes", "cohort_size", "cohort-size", 2018, cohort=("bach", 2018))
measure("gr4_rate_100_bach_pct", "outcomes", "rate", "graduation-rate", 2018, cohort=("bach", 2018), pct=100, status="2024-08-31")
measure("gr4_rate_125_bach_pct", "outcomes", "rate", "graduation-rate", 2018, cohort=("bach", 2018), pct=125, status="2024-08-31")
measure("gr4_rate_150_bach_pct", "outcomes", "rate", "graduation-rate", 2018, cohort=("bach", 2018), pct=150, status="2024-08-31")
measure("gr2_cohort", "outcomes", "cohort_size", "cohort-size", 2021, cohort=("all2", 2021))
measure("gr2_rate_150_pct", "outcomes", "rate", "graduation-rate", 2021, cohort=("all2", 2021), pct=150, status="2024-08-31")
measure("gr200_bach_rate_150_pct", "outcomes", "rate", "graduation-rate", 2016, cohort=("bach", 2016), pct=150)
measure("gr200_bach_rate_200_pct", "outcomes", "rate", "graduation-rate", 2016, cohort=("bach", 2016), pct=200)

LEVELS = {"ug": "Undergraduate", "grad": "Graduate", "all": "AllStudents", "ftug": "FirstTimeUndergraduate"}
RESIDENCY = {"in_district": "InDistrict", "in_state": "InState", "out_of_state": "OutOfState"}
COHORTS = {"ftft": ("FullTimeFirstTime", "full-time first-time (retention)"),
           "all4": ("AllDegreeSeeking4yr", "all degree/certificate-seeking, 4-year institution"),
           "bach": ("BachelorsSeeking", "bachelor's-seeking"),
           "all2": ("AllDegreeSeeking2yr", "all degree/certificate-seeking, 2-year institution")}
UNITS = {"tuition": "USD", "count": "Students", "cohort_size": "Students", "rate": "Percent"}


def read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dictionary():
    """Data dictionary rows keyed by (file stem, column)."""
    out = {}
    for r in read("data-dictionary"):
        out.setdefault((r["file"].replace("-v1.0.csv", ""), r["column"]), r)
    return out


def num(s):
    s = (s or "").strip()
    if not s:
        return None
    v = float(s)
    return int(v) if v.is_integer() else v


def load():
    """Institutions with their identity fields and a dict of measure values."""
    dd = dictionary()
    for m in M:
        d = dd[(m["file"], m["col"])]
        m["label"], m["source"], m["variable"], m["period"] = (
            d["label"], d["ipeds_source_file"], d["ipeds_variable"], d["survey_year"])
        assert str(m["year"]) in m["period"], (m["col"], m["period"])
    tables = {n: {r["UNITID"]: r for r in read(n)} for n in ("cost-aid", "admissions-enrollment", "outcomes")}
    insts = []
    for r in read("institutions"):
        u = r["UNITID"]
        vals = {}
        for m in M:
            v = num(tables[m["file"]][u][m["col"]])
            if v is not None:
                vals[m["col"]] = v
        insts.append({
            "unitid": u, "name": r["name"], "alias": r["alias"], "address": r["address"], "city": r["city"],
            "state": r["state"], "zip": r["zip"], "lat": float(r["latitude"]), "lon": float(r["longitude"]),
            "web": r["web_url"], "url": website(r["web_url"]), "sector_code": r["sector_code"],
            "sector": r["sector"], "values": vals,
        })
    return insts


def website(s):
    """HD2024 WEBADDR often omits the scheme; add https:// so it can be an IRI."""
    s = s.strip()
    return s if re.match(r"https?://", s) else "https://" + s


def lit(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def numlit(v):
    return str(v) if isinstance(v, int) else f'"{v}"^^xsd:decimal'


# ---------------------------------------------------------------------------
# 1. schema.org as JSON-LD
# ---------------------------------------------------------------------------
SCHEMA_CONTEXT = {"@vocab": SCHEMA, "ipeds": ID}


def schema_doc(insts):
    graph = []
    for i in insts:
        offers, props = [], []
        for m in M:
            v = i["values"].get(m["col"])
            if v is None:
                continue
            if m["kind"] == "tuition":
                o = {"@type": "Offer", "name": m["label"], "category": LEVELS[m["level"]].replace("AllStudents", "All students"),
                     "price": v, "priceCurrency": "USD"}
                # Residency: the nearest schema.org has is eligibleRegion /
                # ineligibleRegion. In-district has no region we can name.
                state = {"@type": "State", "name": i["state"]}
                if m["residency"] == "in_state":
                    o["eligibleRegion"] = state
                elif m["residency"] == "out_of_state":
                    o["ineligibleRegion"] = state
                offers.append(o)
            else:
                props.append({"@type": "PropertyValue", "name": m["label"],
                              "propertyID": f"{m['source']} {m['variable']}", "value": v,
                              "unitText": {"USD": "USD", "Students": "students", "Percent": "percent"}[UNITS[m["kind"]]],
                              "description": m["period"]})
        node = {"@id": f"ipeds:{i['unitid']}", "@type": "CollegeOrUniversity", "name": i["name"],
                "url": i["url"],
                "identifier": {"@type": "PropertyValue", "propertyID": "IPEDS UNITID", "value": i["unitid"]},
                "address": {"@type": "PostalAddress", "streetAddress": i["address"], "addressLocality": i["city"],
                            "addressRegion": i["state"], "postalCode": i["zip"], "addressCountry": "US"},
                "geo": {"@type": "GeoCoordinates", "latitude": i["lat"], "longitude": i["lon"]}}
        if i["alias"]:
            node["alternateName"] = i["alias"]
        node["makesOffer"] = offers
        node["additionalProperty"] = props
        graph.append(node)
    return {"@context": SCHEMA_CONTEXT, "@graph": graph}


# ---------------------------------------------------------------------------
# 2. Wikidata-style statements (Wikibase RDF pattern), minted locally
# ---------------------------------------------------------------------------
WB_PREFIXES = f"""@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix geo: <http://www.opengis.net/ont/geosparql#> .
@prefix wikibase: <http://wikiba.se/ontology#> .
@prefix ipeds: <{ID}> .
@prefix kwd: <{WB}entity/> .
@prefix wdt: <{WB}prop/direct/> .
@prefix p: <{WB}prop/> .
@prefix ps: <{WB}prop/statement/> .
@prefix pq: <{WB}prop/qualifier/> .
@prefix pr: <{WB}prop/reference/> .
@prefix kws: <{WB}statement/> .
@prefix kwr: <{WB}reference/> .

"""

# Real Wikidata property IDs reused here, with their Wikidata labels.
REUSED = {"P31": "instance of", "P1771": "Integrated Postsecondary Education Data System ID",
          "P856": "official website", "P2196": "students count", "P585": "point in time",
          "P248": "stated in", "P625": "coordinate location"}
# Properties minted here (not Wikidata). Named with words on purpose.
MINTED = {
    "tuitionAndFees": "published tuition and required fees", "tuition": "published tuition",
    "numberOfApplicants": "number of applicants", "numberOfAdmissions": "number of admitted applicants",
    "admissionRate": "admission rate", "retentionRate": "retention rate",
    "graduationRate": "graduation rate", "cohortSize": "adjusted cohort size",
    "appliesToPart": "applies to part (student group)", "residency": "residency category",
    "academicYear": "academic year", "cohortStartYear": "cohort start year",
    "normalTimePercent": "time allowed, % of normal time", "unit": "unit",
    "ipedsVariable": "IPEDS variable", "coversPeriod": "covers period",
    "streetAddress": "street address", "locatedInState": "located in state (USPS code)",
}
WB_PROP = {"tuition-and-fees": "tuitionAndFees", "tuition": "tuition", "applicants": "numberOfApplicants",
           "admissions": "numberOfAdmissions", "admit-rate": "admissionRate", "enrollment": "P2196",
           "retention-rate": "retentionRate", "graduation-rate": "graduationRate", "cohort-size": "cohortSize"}
WB_PART = {"ug": "undergraduate", "grad": "graduate", "ftug": "firstTimeUndergraduate",
           "ftft": "fullTimeFirstTimeCohort", "all4": "allDegreeSeekingCohort", "all2": "allDegreeSeekingCohort",
           "bach": "bachelorsSeekingCohort"}
WB_ITEMS = {"undergraduate": "undergraduate students", "graduate": "graduate students",
            "firstTimeUndergraduate": "first-time degree/certificate-seeking undergraduates",
            "fullTimeFirstTimeCohort": "full-time first-time retention cohort",
            "allDegreeSeekingCohort": "all degree/certificate-seeking cohort",
            "bachelorsSeekingCohort": "bachelor's-seeking cohort",
            "inDistrict": "in-district", "inState": "in-state", "outOfState": "out-of-state",
            "USD": "United States dollar", "percent": "percent", "students": "students"}


def wb_ontology():
    out = ["# Property declarations (Wikibase ontology pattern). Seven IDs reuse real Wikidata",
           "# properties; every other property is minted for this experiment.", ""]
    for pid, label in list(REUSED.items()) + list(MINTED.items()):
        reused = pid in REUSED
        out.append(f"kwd:{pid} a wikibase:Property ; rdfs:label {lit(label)} ;\n"
                   f"    wikibase:directClaim wdt:{pid} ; wikibase:claim p:{pid} ;\n"
                   f"    wikibase:statementProperty ps:{pid} ; wikibase:qualifier pq:{pid} ; wikibase:reference pr:{pid}"
                   + (f" ;\n    skos:exactMatch <http://www.wikidata.org/entity/{pid}> ." if reused
                      else " ;\n    rdfs:comment \"Minted for kgn-ipeds-experiments; not a Wikidata property.\" ."))
    for k, label in WB_ITEMS.items():
        out.append(f"kwd:{k} rdfs:label {lit(label)} .")
    return out


def wb_survey_items():
    out, seen = [], set()
    for m in M:
        if m["source"] not in seen:
            seen.add(m["source"])
            out.append(f"kwd:{m['source']} rdfs:label {lit(m['source'])} ; wdt:coversPeriod {lit(m['period'])} .")
    return out


def wikibase_ttl(insts, with_ontology=True):
    lines = (wb_ontology() + [""] if with_ontology else []) + wb_survey_items() + [""]
    sectors = {}
    for i in insts:
        sectors[i["sector_code"]] = i["sector"]
    for code, label in sectors.items():
        lines.append(f"kwd:sector-{code} rdfs:label {lit(label)} .")
    lines.append("")
    for i in insts:
        u = i["unitid"]
        s = f"ipeds:{u}"
        lines.append(f"{s} a wikibase:Item ; rdfs:label {lit(i['name'])} ;")
        # Simple statements: identity and location. Each gets a full statement
        # node too, as in a real Wikibase dump.
        simple = [("P31", f"kwd:sector-{i['sector_code']}"), ("P1771", lit(u)), ("P856", f"<{i['url']}>"),
                  ("P625", f'"Point({i["lon"]} {i["lat"]})"^^geo:wktLiteral'),
                  ("streetAddress", lit(i["address"])), ("locatedInState", lit(i["state"]))]
        stmts = []
        for pid, val in simple:
            stmts.append((pid, f"kws:{u}-{pid}", val, [], None, "NormalRank"))
        # Measure statements with qualifiers and a reference
        groups = {}
        for m in M:
            v = i["values"].get(m["col"])
            if v is None:
                continue
            pid = WB_PROP[m["measure"]]
            q = []
            if m.get("level") and m["level"] != "all":
                q.append(("appliesToPart", f"kwd:{WB_PART[m['level']]}"))
            if m.get("residency"):
                q.append(("residency", "kwd:" + {"in_district": "inDistrict", "in_state": "inState",
                                                 "out_of_state": "outOfState"}[m["residency"]]))
            if m.get("ay"):
                q.append(("academicYear", lit(m["ay"])))
            if m.get("term"):
                q.append(("P585", f'"{m["year"]}"^^xsd:gYear'))
            if m.get("cohort"):
                ctype, cyear = m["cohort"]
                q.append(("appliesToPart", f"kwd:{WB_PART[ctype]}"))
                q.append(("cohortStartYear", f'"{cyear}"^^xsd:gYear'))
            if m.get("pct"):
                q.append(("normalTimePercent", str(m["pct"])))
            if m.get("status"):
                st = m["status"]
                q.append(("P585", f'"{st}"^^xsd:date' if "-" in st else f'"{st}"^^xsd:gYear'))
            q.append(("unit", "kwd:" + {"USD": "USD", "Students": "students", "Percent": "percent"}[UNITS[m["kind"]]]))
            ref = f"kwr:{m['source']}-{re.sub(r'[^A-Za-z0-9]+', '_', m['variable']).strip('_')}"
            rank = "PreferredRank" if m["col"] == "enroll_total" else "NormalRank"
            stmts.append((pid, f"kws:{u}-{m['col']}", numlit(v), q, (ref, m), rank))
            groups.setdefault(pid, []).append(rank)
        # Truthy (wdt:) triples: best-rank statements only, as Wikibase does
        best = {}
        for pid, _, _, _, _, rank in stmts:
            best[pid] = "PreferredRank" if rank == "PreferredRank" or best.get(pid) == "PreferredRank" else "NormalRank"
        decl = []
        for pid, sid, val, q, ref, rank in stmts:
            if rank == best[pid]:
                decl.append(f"    wdt:{pid} {val}")
            decl.append(f"    p:{pid} {sid}")
        lines[-1] += "\n" + " ;\n".join(decl) + " ."
        for pid, sid, val, q, ref, rank in stmts:
            types = "wikibase:Statement" + (", wikibase:BestRank" if rank == best[pid] else "")
            body = [f"{sid} a {types} ;", f"    wikibase:rank wikibase:{rank} ;", f"    ps:{pid} {val}"]
            for qp, qv in q:
                body[-1] += " ;"
                body.append(f"    pq:{qp} {qv}")
            if ref:
                body[-1] += " ;"
                body.append(f"    prov:wasDerivedFrom {ref[0]}")
            lines.append("\n".join(body) + " .")
        lines.append("")
    # Reference nodes are shared, as Wikibase shares identical references
    seen = set()
    for m in M:
        ref = f"kwr:{m['source']}-{re.sub(r'[^A-Za-z0-9]+', '_', m['variable']).strip('_')}"
        if ref not in seen:
            seen.add(ref)
            lines.append(f"{ref} a wikibase:Reference ; pr:P248 kwd:{m['source']} ; pr:ipedsVariable {lit(m['variable'])} .")
    return WB_PREFIXES + "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 3. Purpose-built OWL ontology: instance data (the ontology itself is the
#    committed file ontology/kgn-ipeds.ttl)
# ---------------------------------------------------------------------------
OWL_PREFIXES = f"""@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix kgn: <{KGN}> .
@prefix ipeds: <{ID}> .
@prefix obs: <{ID}obs/> .
@prefix cohort: <{ID}cohort/> .
@prefix survey: <{ID}survey/> .
@prefix period: <{ID}period/> .
@prefix measure: <{ID}measure/> .

"""


def owl_ttl(insts):
    lines, seen = [], set()
    for m in M:
        if m["source"] not in seen:
            seen.add(m["source"])
            lines.append(f"survey:{m['source']} a kgn:SurveyFile ; kgn:fileName {lit(m['source'])} ; "
                         f"kgn:coverage {lit(m['period'])} .")
    for mm in sorted({m["measure"] for m in M}):
        lines.append(f"measure:{mm} a kgn:Measure ; rdfs:label {lit(mm.replace('-', ' '))} .")
    lines.append('period:AY2024-25 a kgn:AcademicYear ; rdfs:label "2024-25" ; kgn:startYear "2024"^^xsd:gYear .')
    lines.append('period:Fall2024 a kgn:Term ; rdfs:label "Fall 2024" ; kgn:startYear "2024"^^xsd:gYear .')
    lines.append("")
    for i in insts:
        u = i["unitid"]
        lines.append(f"ipeds:{u} a kgn:Institution ; rdfs:label {lit(i['name'])} ; kgn:unitid {lit(u)} ;\n"
                     f"    kgn:website <{i['url']}> ; kgn:streetAddress {lit(i['address'])} ; kgn:city {lit(i['city'])} ;\n"
                     f"    kgn:state {lit(i['state'])} ; kgn:postalCode {lit(i['zip'])} ;\n"
                     f'    kgn:latitude "{i["lat"]}"^^xsd:decimal ; kgn:longitude "{i["lon"]}"^^xsd:decimal ;\n'
                     f"    kgn:sector {lit(i['sector'])} .")
        cohorts = set()
        for m in M:
            v = i["values"].get(m["col"])
            if v is None:
                continue
            cls = {"tuition": "TuitionCharge", "rate": "CohortRate" if m.get("cohort") else "Observation",
                   "count": "Observation", "cohort_size": "CohortCount"}[m["kind"]]
            b = [f"obs:{u}-{m['col']} a kgn:{cls}", f"kgn:institution ipeds:{u}", f"kgn:measure measure:{m['measure']}",
                 f"kgn:value {numlit(v) if isinstance(v, float) else lit(v) + '^^xsd:decimal'}",
                 f"kgn:unit kgn:{UNITS[m['kind']]}", f"kgn:fromSurvey survey:{m['source']}",
                 f"kgn:ipedsVariable {lit(m['variable'])}"]
            if m.get("level"):
                b.append(f"kgn:studentLevel kgn:{LEVELS[m['level']]}")
            if m.get("residency"):
                b.append(f"kgn:residency kgn:{RESIDENCY[m['residency']]}")
            if m.get("ay"):
                b.append("kgn:period period:AY2024-25")
            if m.get("term"):
                b.append("kgn:period period:Fall2024")
            if m.get("cohort"):
                ctype, cyear = m["cohort"]
                cid = f"cohort:{u}-{ctype}-{cyear}"
                b.append(f"kgn:cohort {cid}")
                if cid not in cohorts:
                    cohorts.add(cid)
                    lines.append(f"{cid} a kgn:Cohort ; kgn:institution ipeds:{u} ; "
                                 f"kgn:cohortType kgn:{COHORTS[ctype][0]} ; kgn:entryYear \"{cyear}\"^^xsd:gYear .")
            if m.get("pct"):
                b.append(f"kgn:normalTimePercent {m['pct']}")
            if m.get("status"):
                st = m["status"]
                b.append(f'kgn:statusDate "{st}"^^xsd:date' if "-" in st else f'kgn:statusYear "{st}"^^xsd:gYear')
            lines.append(" ;\n    ".join(b) + " .")
        lines.append("")
    return OWL_PREFIXES + "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
def write_graphs(insts):
    """Full graphs to .work/, one institution per model to output/sample/."""
    WORK.mkdir(exist_ok=True)
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    ex = [i for i in insts if i["unitid"] == EXAMPLE]
    paths = {"schema": WORK / "schema.jsonld", "wikibase": WORK / "wikibase.ttl", "owl": WORK / "owl-data.ttl"}
    paths["schema"].write_text(json.dumps(schema_doc(insts), indent=1, ensure_ascii=False), encoding="utf-8")
    paths["wikibase"].write_text(wikibase_ttl(insts), encoding="utf-8")
    paths["owl"].write_text(owl_ttl(insts), encoding="utf-8")
    (OUT / "sample" / f"{EXAMPLE}.schema.jsonld").write_text(
        json.dumps(schema_doc(ex), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "sample" / f"{EXAMPLE}.wikibase.ttl").write_text(wikibase_ttl(ex, with_ontology=False), encoding="utf-8")
    (OUT / "sample" / f"{EXAMPLE}.owl-data.ttl").write_text(owl_ttl(ex), encoding="utf-8")
    return paths


def load_graph(model, paths):
    """A pyoxigraph Store for one model. The OWL model includes the ontology."""
    import pyoxigraph as ox
    store = ox.Store()
    if model == "schema":
        store.load(path=str(paths["schema"]), format=ox.RdfFormat.JSON_LD)
    elif model == "wikibase":
        store.load(path=str(paths["wikibase"]), format=ox.RdfFormat.TURTLE)
    else:
        store.load(path=str(ONTOLOGY), format=ox.RdfFormat.TURTLE)
        store.load(path=str(paths["owl"]), format=ox.RdfFormat.TURTLE)
    return store


if __name__ == "__main__":
    insts = load()
    print(f"{len(insts)} institutions, {len(M)} measures, "
          f"{sum(len(i['values']) for i in insts):,} non-blank values")
    paths = write_graphs(insts)
    for m in MODELS:
        g = load_graph(m, paths)
        print(f"{m:9} {len(g):7,} triples  {paths[m].stat().st_size / 1e6:5.2f} MB  {paths[m]}")
