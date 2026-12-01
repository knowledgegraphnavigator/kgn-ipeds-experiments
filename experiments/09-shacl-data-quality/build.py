"""Experiment 9: Red Nodes: Validating a Graph with SHACL.

Builds one RDF graph of the whole dataset, schema.org where it fits and the
kgn: vocabulary for IPEDS-specific fields:

  institution   schema:CollegeOrUniversity, with identifiers, address, codes
                and decoded labels, admissions, enrollment, outcomes and the
                IC flags (services, distance ed, award levels offered)
  prices        schema:Offer -> schema:UnitPriceSpecification, one per
                published charge in cost-aid (tuition, fees, per credit,
                room and board, books, application fees). The published
                undergraduate tuition and fees is a CompoundPriceSpecification
                whose priceComponents are average tuition and required fees.
  aid           schema:MonetaryAmount, one per average-aid amount (SFA)
  offering      schema:EducationalOccupationalProgram, one per programs row
                (UNITID x CIP code x award level), pointing to the school,
                the CIP term and the award level
  cip           schema:DefinedTerm, one per 6-digit CIP code
  award level   schema:EducationalOccupationalCredential, one per AWLEVEL

It also writes the vocabulary (ontology/kgn-ipeds.ttl). The vocabulary says,
per property, where it comes from, whether it is a percent, which student
population it describes, whether it is an outcome rate, and whether the
dataset README says its label still needs verifying. Several shapes read
those annotations, so the rules follow the vocabulary instead of a hard-coded
column list.

The mapping writes what the CSVs say. It does not fix anything: a URL without
a scheme stays without a scheme, and a blank stays absent. The full graph goes
to .work/graph.nt (not committed); one institution's slice goes to
output/sample/.
"""

import csv
import re
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"
ONTOLOGY = HERE / "ontology" / "kgn-ipeds.ttl"

SCHEMA = Namespace("https://schema.org/")
KGN = Namespace("https://knowledgegraphnavigator.com/vocab/ipeds#")
ID = "https://knowledgegraphnavigator.com/id/ipeds/"

# Institution used for the committed sample: graduate-only, religious, with
# undergraduate students and an associate's flag (see README).
SAMPLE_UNITID = "459736"

# --------------------------------------------------------------------------
# Vocabulary annotations
# --------------------------------------------------------------------------

# Columns whose labels the dataset README lists as inferred ("verify"), beyond
# the data dictionary's own "verify" notes. SLO fields are in the README list
# but not marked in the dictionary; distance_ed_available is derived from the
# DE/DES fields the README lists.
README_VERIFY = {
    "rotc": "IC SLO5 label from prior-year dictionary (README: verify)",
    "rotc_army": "IC SLO51 label from prior-year dictionary (README: verify)",
    "rotc_navy": "IC SLO52 label from prior-year dictionary (README: verify)",
    "rotc_air_force": "IC SLO53 label from prior-year dictionary (README: verify)",
    "study_abroad": "IC SLO6 label from prior-year dictionary (README: verify)",
    "weekend_evening_college": "IC SLO7 label from prior-year dictionary (README: verify)",
    "teacher_certification": "IC SLO8 label from prior-year dictionary (README: verify)",
    "distance_ed_available": "derived from the C2024DEP DE/DES fields (README: verify)",
}

# Fields that describe undergraduates. Used by the graduate-only shapes.
UG_COLUMNS = {
    "applicants", "admits", "enrolled_first_time", "enrolled_first_time_ft", "enrolled_first_time_pt",
    "admit_rate_pct", "yield_pct", "sat_submit_pct", "act_submit_pct", "sat_ebrw_25", "sat_ebrw_75",
    "sat_math_25", "sat_math_75", "act_composite_25", "act_composite_75", "enroll_ug",
    "enroll_ug_first_time", "enroll_ug_hispanic", "ug_hispanic_share_pct", "de_ug_exclusively",
    "de_ug_some", "de_ug_none", "de_ug_online_share_pct", "retention_rate_ft_pct", "retention_rate_pt_pct",
    "retention_cohort_ft_adj", "entering_ug_total", "pct_entering_in_gr_cohort",
    "ug_total_count_sfa", "pct_all_ug_grant_aid", "pct_all_ug_pell", "pct_all_ug_federal_loan",
    "pct_ftft_any_aid", "pct_ftft_grant_aid", "pct_ftft_pell", "pct_ftft_institutional_grant",
    "pct_ftft_state_local_grant", "pct_ftft_federal_loan",
}
UG_PREFIXES = ("gr4_", "gr2_", "gr200_", "grad_rate_150", "ug_", "avg_ftft_", "avg_all_ug_")

# Undergraduate outcome rates: what a graduate-only school should never carry.
OUTCOME_RATE_PREFIXES = ("gr4_rate", "gr2_rate", "gr200_", "grad_rate_150", "retention_rate_",
                         "gr4_transfer_out", "gr2_transfer_out")

# Columns written elsewhere than as plain kgn: properties on the institution.
SPECIAL = {"UNITID", "opeid", "name", "alias", "address", "city", "state", "zip", "county",
           "latitude", "longitude", "web_url", "institution_name", "cipcode", "cip_2digit",
           "cip_family", "cip_title", "awlevel_code", "award_level"}
URL_COLUMNS = {"admissions_url": "admissionsUrl", "finaid_url": "financialAidUrl",
               "netprice_url": "netPriceCalculatorUrl", "application_url": "applicationUrl",
               "veterans_url": "veteransUrl"}
# Coded columns kept raw, with no decoded label column in the dataset.
RAW_CODED = {"meal_plan_code": "mealPlan", "all_programs_distance_code": "allProgramsDistance"}

# IC2024 award-level flags (offerings) -> AWLEVEL code used by C2024_A.
FLAG_AWLEVEL = {
    "offers_certificate_lt12_weeks": 20, "offers_certificate_12_weeks_lt1_yr": 21,
    "offers_certificate_1_lt2_yrs": 2, "offers_associates": 3, "offers_certificate_2_lt4_yrs": 4,
    "offers_bachelors": 5, "offers_postbaccalaureate_certificate": 6, "offers_masters": 7,
    "offers_post_masters_certificate": 8, "offers_doctors_research_scholarship": 17,
    "offers_doctors_professional_practice": 18, "offers_doctors_other": 19,
}
# AWLEVEL -> (label, undergraduate?, degree?, rank on the HLOFFER scale 1-9)
AWLEVELS = {
    20: ("Certificate of less than 12 weeks", True, False, 1),
    21: ("Certificate of at least 12 weeks but less than 1 year", True, False, 1),
    2: ("Certificate of at least 1 but less than 2 academic years", True, False, 2),
    3: ("Associate's degree", True, True, 3),
    4: ("Certificate of at least 2 but less than 4 academic years", True, False, 4),
    5: ("Bachelor's degree", True, True, 5),
    6: ("Postbaccalaureate certificate", False, False, 6),
    7: ("Master's degree", False, True, 7),
    8: ("Post-master's certificate", False, False, 8),
    17: ("Doctor's degree - research/scholarship", False, True, 9),
    18: ("Doctor's degree - professional practice", False, True, 9),
    19: ("Doctor's degree - other", False, True, 9),
}

# cost-aid dollar columns -> (population, residency, component, unit)
def price_facets(col):
    pop = "Undergraduate" if col.startswith(("ug_", "application_fee_ug")) else \
          "Graduate" if col.startswith(("grad_", "application_fee_grad")) else "All"
    res = next((r for r in ("in_district", "in_state", "out_of_state") if col.endswith(r)), None)
    if "per_credit" in col:
        comp, unit = "tuition per credit", "credit hour"
    elif "tuition_fees" in col:
        comp, unit = "tuition and fees", "academic year"
    elif "_tuition_" in col:
        comp, unit = "tuition", "academic year"
    elif "_fees_" in col:
        comp, unit = "fees", "academic year"
    elif col.startswith("application_fee"):
        comp, unit = "application fee", "application"
    else:
        comp, unit = col.replace("_", " "), "academic year"
    return pop, res, comp, unit


def camel(col):
    """CSV column -> kgn: local name, kept close to the column (admit_rate_pct -> admitRatePct)."""
    parts = [p for p in col.split("_") if p]
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dictionary():
    """(file, column) -> dictionary row."""
    return {(r["file"].replace("-v1.0.csv", ""), r["column"]): r for r in read("data-dictionary")}


def is_pct(col):
    return col.endswith("_pct") or col.startswith("pct_")


def is_dollar(file, col):
    return file == "cost-aid" and col not in ("UNITID", "tuition_varies_by_residency", "ug_total_count_sfa") \
        and not is_pct(col)


def is_aid_amount(col):
    return col.startswith("avg_")


def population(col):
    if col in UG_COLUMNS or col.startswith(UG_PREFIXES):
        return "Undergraduate"
    if col.startswith(("grad_", "de_grad_")) or col == "enroll_grad":
        return "Graduate"
    return None


def num(s):
    s = (s or "").strip()
    if not s:
        return None
    v = float(s)
    return int(v) if v.is_integer() else v


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def lit_number(v, as_int):
    if as_int:
        return Literal(int(v), datatype=XSD.integer)
    return Literal(f"{float(v):.1f}" if isinstance(v, float) else f"{v}.0", datatype=XSD.decimal)


class Builder:
    def __init__(self):
        self.g = Graph()
        self.vocab = Graph()
        for g in (self.g, self.vocab):
            g.bind("schema", SCHEMA)
            g.bind("kgn", KGN)
            g.bind("ipeds", Namespace(ID))
            g.bind("cip", Namespace(ID + "cip/"))
            g.bind("offering", Namespace(ID + "offering/"))
            g.bind("awlevel", Namespace(ID + "awlevel/"))
        self.dict = dictionary()
        self.props = {}

    def prop(self, file, col, local=None, pct=False):
        """The kgn: property for a CSV column, declared once in the vocabulary."""
        local = local or camel(col)
        p = KGN[local]
        if p in self.props:
            return p
        self.props[p] = col
        v, d = self.vocab, self.dict.get((file, col), {})
        v.add((p, RDF.type, OWL.DatatypeProperty))
        if d.get("label"):
            v.add((p, RDFS.label, Literal(d["label"])))
        if d.get("ipeds_variable"):
            v.add((p, KGN.ipedsVariable, Literal(d["ipeds_variable"])))
            v.add((p, KGN.ipedsFile, Literal(d["ipeds_source_file"])))
        v.add((p, KGN.datasetColumn, Literal(f"{file}-v1.0.csv:{col}")))
        if pct:
            v.add((p, RDF.type, KGN.PercentProperty))
        pop = population(col)
        if pop:
            v.add((p, KGN.population, KGN[pop]))
        if col.startswith(OUTCOME_RATE_PREFIXES):
            v.add((p, RDF.type, KGN.OutcomeRate))
        note = d.get("value_coding_notes", "")
        if "verify" in note.lower():
            v.add((p, KGN.needsVerification, Literal(note)))
        elif col in README_VERIFY:
            v.add((p, KGN.needsVerification, Literal(README_VERIFY[col])))
        return p

    def build(self, only=None):
        g = self.g
        files = {n: {r["UNITID"]: r for r in read(n)}
                 for n in ("institutions", "admissions-enrollment", "outcomes", "offerings", "cost-aid")}
        # award levels and the CIP 2020 term set
        for code, (label, ug, degree, rank) in AWLEVELS.items():
            a = URIRef(f"{ID}awlevel/{code}")
            g.add((a, RDF.type, SCHEMA.EducationalOccupationalCredential))
            g.add((a, SCHEMA.name, Literal(label)))
            g.add((a, KGN.awlevelCode, Literal(code, datatype=XSD.integer)))
            g.add((a, SCHEMA.credentialCategory, Literal("degree" if degree else "certificate")))
            g.add((a, KGN.undergraduate, Literal(ug)))
            g.add((a, KGN.levelRank, Literal(rank, datatype=XSD.integer)))
        cipset = URIRef(f"{ID}cip/2020")
        g.add((cipset, RDF.type, SCHEMA.DefinedTermSet))
        g.add((cipset, SCHEMA.name, Literal("Classification of Instructional Programs (CIP) 2020")))

        for u, r in files["institutions"].items():
            if only and u not in only:
                continue
            self.institution(u, r)
            for name in ("admissions-enrollment", "outcomes", "offerings"):
                self.columns(u, name, files[name][u])
            self.cost(u, files["cost-aid"][u])
        self.programs(only)
        return g

    def institution(self, u, r):
        g, s = self.g, URIRef(ID + u)
        g.add((s, RDF.type, SCHEMA.CollegeOrUniversity))
        g.add((s, KGN.unitid, Literal(r["UNITID"])))          # text, as in the CSV
        g.add((s, KGN.opeid, Literal(r["opeid"])))             # text: leading zeros matter
        g.add((s, SCHEMA.name, Literal(r["name"])))
        if r["alias"]:
            g.add((s, SCHEMA.alternateName, Literal(r["alias"])))
        addr = URIRef(f"{ID}{u}/address")
        g.add((s, SCHEMA.address, addr))
        g.add((addr, RDF.type, SCHEMA.PostalAddress))
        for col, p in (("address", "streetAddress"), ("city", "addressLocality"),
                       ("state", "addressRegion"), ("zip", "postalCode")):
            if r[col]:
                g.add((addr, SCHEMA[p], Literal(r[col])))
        g.add((addr, SCHEMA.addressCountry, Literal("US")))
        if r["latitude"]:
            geo = URIRef(f"{ID}{u}/geo")
            g.add((s, SCHEMA.geo, geo))
            g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
            g.add((geo, SCHEMA.latitude, Literal(r["latitude"], datatype=XSD.decimal)))
            g.add((geo, SCHEMA.longitude, Literal(r["longitude"], datatype=XSD.decimal)))
        # URLs exactly as reported (IPEDS often omits the scheme)
        g.add((s, SCHEMA.url, Literal(r["web_url"], datatype=XSD.anyURI)))
        for col, local in URL_COLUMNS.items():
            if r[col]:
                g.add((s, self.prop("institutions", col, local), Literal(r[col], datatype=XSD.anyURI)))
        self.columns(u, "institutions", r)
        # Institutional accreditation would be schema:hasCredential ->
        # EducationalOccupationalCredential schema:recognizedBy <accreditor>.
        # The dataset has no accreditor yet (College Scorecard join is v1.1),
        # so nothing is written.

    def columns(self, u, file, r):
        """Every remaining column as a kgn: property on the institution."""
        g, s = self.g, URIRef(ID + u)
        for col, val in r.items():
            if col in SPECIAL or col in URL_COLUMNS or col.endswith("_url") or val in ("", None):
                continue
            if file == "outcomes" and col == "retention_rate_ft_pct":
                continue  # duplicate of admissions-enrollment
            if col in FLAG_AWLEVEL:
                if val == "Yes":
                    g.add((s, KGN.offersAwardLevel, URIRef(f"{ID}awlevel/{FLAG_AWLEVEL[col]}")))
                continue
            if col in RAW_CODED:
                g.add((s, self.prop(file, col, RAW_CODED[col] + "Code"), Literal(int(val), datatype=XSD.integer)))
                continue
            p = self.prop(file, col, pct=is_pct(col))
            if val in ("Yes", "No"):
                g.add((s, p, Literal(val == "Yes")))
            elif col.endswith("_code"):
                g.add((s, p, Literal(int(float(val)), datatype=XSD.integer)))
            elif is_pct(col):
                g.add((s, p, lit_number(num(val), False)))
            elif re.fullmatch(r"-?\d+(\.0)?", val):
                g.add((s, p, Literal(int(float(val)), datatype=XSD.integer)))
            elif re.fullmatch(r"-?\d+\.\d+", val):
                g.add((s, p, Literal(val, datatype=XSD.decimal)))
            else:
                g.add((s, p, Literal(val)))

    def cost(self, u, r):
        g, s = self.g, URIRef(ID + u)
        specs = {}
        for col, val in r.items():
            if col == "UNITID" or val == "":
                continue
            if not is_dollar("cost-aid", col):
                p = self.prop("cost-aid", col, pct=is_pct(col))
                if val in ("Yes", "No"):
                    g.add((s, p, Literal(val == "Yes")))
                elif is_pct(col):
                    g.add((s, p, lit_number(num(val), False)))
                else:
                    g.add((s, p, Literal(int(float(val)), datatype=XSD.integer)))
                continue
            d = self.dict.get(("cost-aid", col), {})
            amount = Literal(f"{float(val):.2f}", datatype=XSD.decimal)
            pop, res, comp, unit = price_facets(col)
            if is_aid_amount(col):
                m = URIRef(f"{ID}{u}/aid/{col}")
                g.add((s, KGN.averageAid, m))
                g.add((m, RDF.type, SCHEMA.MonetaryAmount))
                g.add((m, SCHEMA.name, Literal(d.get("label", col))))
                g.add((m, SCHEMA.value, amount))
                g.add((m, SCHEMA.currency, Literal("USD")))
                g.add((m, KGN.ipedsVariable, Literal(d.get("ipeds_variable", ""))))
                g.add((m, KGN.population, KGN[pop if pop != "All" else "Undergraduate"]))
                continue
            ps = URIRef(f"{ID}{u}/price/{col}")
            specs[col] = ps
            g.add((ps, RDF.type, SCHEMA.UnitPriceSpecification))
            g.add((ps, SCHEMA.name, Literal(d.get("label", col))))
            g.add((ps, SCHEMA.price, amount))
            g.add((ps, SCHEMA.priceCurrency, Literal("USD")))  # README: "Dollars are nominal USD"
            g.add((ps, SCHEMA.unitText, Literal(unit)))
            g.add((ps, KGN.ipedsVariable, Literal(d.get("ipeds_variable", ""))))
            g.add((ps, KGN.priceComponent, Literal(comp)))
            g.add((ps, KGN.population, KGN[pop]))
            if res:
                g.add((ps, KGN.residency, Literal(res.replace("_", "-"))))
        # The published undergraduate charge (CHG*AY3) becomes a compound price
        # whose components are average tuition (TUITION*) and required fees
        # (FEE*) for the same residency. Everything else is its own offer.
        components = set()
        for res in ("in_district", "in_state", "out_of_state"):
            total = specs.get(f"ug_tuition_fees_{res}")
            if total is None:
                continue
            g.remove((total, RDF.type, SCHEMA.UnitPriceSpecification))
            g.add((total, RDF.type, SCHEMA.CompoundPriceSpecification))
            for part in (f"ug_tuition_{res}", f"ug_fees_{res}"):
                if part in specs:
                    g.add((total, SCHEMA.priceComponent, specs[part]))
                    components.add(part)
        for col, ps in specs.items():
            if col in components:
                continue
            o = URIRef(f"{ID}{u}/offer/{col}")
            g.add((s, SCHEMA.makesOffer, o))
            g.add((o, RDF.type, SCHEMA.Offer))
            g.add((o, SCHEMA.name, Literal(self.dict.get(("cost-aid", col), {}).get("label", col))))
            g.add((o, SCHEMA.offeredBy, s))
            g.add((o, SCHEMA.priceSpecification, ps))

    def programs(self, only=None):
        g = self.g
        seen = set()
        for r in read("programs"):
            if only and r["UNITID"] not in only:
                continue
            u, c, lvl = r["UNITID"], r["cipcode"], int(r["awlevel_code"])
            o = URIRef(f"{ID}offering/{u}-{c}-{lvl}")
            term = URIRef(f"{ID}cip/{c}")
            g.add((o, RDF.type, SCHEMA.EducationalOccupationalProgram))
            g.add((o, SCHEMA.provider, URIRef(ID + u)))
            g.add((o, KGN.cip, term))
            g.add((o, SCHEMA.educationalCredentialAwarded, URIRef(f"{ID}awlevel/{lvl}")))
            for col in ("completions_total", "completions_men", "completions_women", "programs_offered",
                        "programs_offered_fully_distance", "programs_offered_some_distance"):
                if r[col] != "":
                    g.add((o, self.prop("programs", col), Literal(int(float(r[col])), datatype=XSD.integer)))
            if r["distance_ed_available"]:
                g.add((o, self.prop("programs", "distance_ed_available"), Literal(r["distance_ed_available"])))
            if c not in seen:
                seen.add(c)
                g.add((term, RDF.type, SCHEMA.DefinedTerm))
                g.add((term, SCHEMA.termCode, Literal(c)))
                g.add((term, SCHEMA.inDefinedTermSet, URIRef(f"{ID}cip/2020")))
                g.add((term, KGN.cipFamily, Literal(r["cip_family"])))
                if r["cip_title"]:  # blank by design in v1.0
                    g.add((term, SCHEMA.name, Literal(r["cip_title"])))


def build(only=None):
    """(data graph, vocabulary). `only` limits the data to a set of UNITIDs."""
    b = Builder()
    g = b.build(only)
    v = b.vocab
    v.add((KGN.PercentProperty, RDF.type, OWL.Class))
    v.add((KGN.PercentProperty, RDFS.comment, Literal("A property whose values are percents from 0 to 100.")))
    v.add((KGN.OutcomeRate, RDF.type, OWL.Class))
    v.add((KGN.OutcomeRate, RDFS.comment, Literal("A property holding a completion, transfer or retention rate.")))
    v.add((KGN.needsVerification, RDFS.comment, Literal(
        "The dataset README or data dictionary says this field's label was inferred and should be verified.")))
    return g, v


def sample(g, unitid):
    """One institution's slice: its own triples, prices, aid and offerings."""
    s = URIRef(ID + unitid)
    out = Graph()
    for p, n in g.namespaces():
        out.bind(p, n)
    nodes = {s} | set(g.objects(s, SCHEMA.address)) | set(g.objects(s, SCHEMA.geo)) \
        | set(g.objects(s, KGN.averageAid)) | set(g.subjects(SCHEMA.provider, s))
    for o in list(g.objects(s, SCHEMA.makesOffer)):
        nodes |= {o} | set(g.objects(o, SCHEMA.priceSpecification))
    for n in nodes:
        for t in g.triples((n, None, None)):
            out.add(t)
    return out


def write():
    WORK.mkdir(exist_ok=True)
    ONTOLOGY.parent.mkdir(exist_ok=True)
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    g, v = build()
    g.serialize(WORK / "graph.nt", format="nt", encoding="utf-8")
    v.serialize(ONTOLOGY, format="turtle", encoding="utf-8")
    sample(g, SAMPLE_UNITID).serialize(OUT / "sample" / f"graph-{SAMPLE_UNITID}.ttl", format="turtle", encoding="utf-8")
    return g, v


if __name__ == "__main__":
    import time
    t = time.time()
    g, v = write()
    print(f"{len(g):,} triples in the data graph, {len(v):,} in the vocabulary ({time.time() - t:.1f}s)")
    for cls in ("CollegeOrUniversity", "EducationalOccupationalProgram", "DefinedTerm",
                "UnitPriceSpecification", "CompoundPriceSpecification", "Offer", "MonetaryAmount", "EducationalOccupationalCredential"):
        print(f"  {cls:32} {len(set(g.subjects(RDF.type, SCHEMA[cls]))):6,}")
