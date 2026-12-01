"""Experiment 8: The claim verification graph.

Reads the hand-curated claims in claims/claims.csv (taken from a one-day
crawl of 56 pages, crawl/pages.json) and the IPEDS CSVs, decides a
verification status for every claim with the rules below, and writes the
result as one JSON-LD document. Each claim is a node (schema:Claim and
kgn:Claim) linked to the institution, the page it came from, the IPEDS
field it is compared with, the IPEDS value and a status.

Statuses, decided in this order (first rule that applies wins):

  unverifiable  no IPEDS field for the property in dataset v1.0, the IPEDS
                value is blank, or the page figure is for an earlier period
                than the dataset holds
  definitional  the page states a different scope than the IPEDS field
                (claims.csv `scope` column), the page value equals IPEDS
                tuition plus fees when it says tuition, or the page name is
                the IPEDS name with a campus or location qualifier added or
                removed
  match         same value within the tolerance for its kind (see TOLERANCE)
  stale         not a match, and the page states a later period than IPEDS,
                or (names and URLs) the IPEDS web address now lands on a
                different domain
  mismatch      everything else
  missing       not a claim: an IPEDS identity fact (name, URL, street,
                city, state, ZIP) with no JSON-LD claim on the homepage

The full graph goes to .work/ (not committed). A sample goes to
output/sample/.
"""

import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
CLAIMS = HERE / "claims" / "claims.csv"
PAGES = HERE / "crawl" / "pages.json"
OUT = HERE / "output"
WORK = HERE / ".work"  # full generated graph; not committed

SCHEMA = "https://schema.org/"
KGN = "https://knowledgegraphnavigator.com/vocab/ipeds#"
ID = "https://knowledgegraphnavigator.com/id/ipeds/"

STATUSES = ["match", "mismatch", "stale", "definitional", "unverifiable", "missing"]
STATUS_TEXT = {
    "match": "The page agrees with IPEDS within the tolerance for this kind of value.",
    "mismatch": "The page and IPEDS disagree, and the page does not say its figure is newer or differently scoped.",
    "stale": "The page and IPEDS disagree, and the page figure is for a later period (or the site has moved), so it is plausibly an update IPEDS 2024 doesn't have yet.",
    "definitional": "The page measures something different from the IPEDS field (scope, period type or naming unit), so the two can't be compared as equals.",
    "unverifiable": "IPEDS dataset v1.0 has no field for this claim, or no value for this institution.",
    "missing": "IPEDS has the fact; the homepage publishes no JSON-LD claim for it.",
}

# Tolerances. Counts: 1% for exact figures, 5% for figures the page rounds
# or qualifies ("approximately", "more than", "over", "nearly", "+").
# Rates: within 0.5 percentage points (a whole-number rate is a rounding of
# the IPEDS value). Ratios: equal whole numbers. Money: within 1%.
TOLERANCE = {"count_exact": 0.01, "count_rounded": 0.05, "rate_points": 0.5, "money": 0.01}

# property -> (IPEDS file stem, column, kind, period start year, period label)
# Period start year is what a page's time_ref_year is compared with.
FIELDS = {
    "name": ("institutions", "name", "name", 2024, "IC Header 2024-25"),
    "alternateName": ("institutions", "alias", "alias", 2024, "IC Header 2024-25"),
    "url": ("institutions", "web_url", "host", 2024, "IC Header 2024-25"),
    "streetAddress": ("institutions", "address", "street", 2024, "IC Header 2024-25"),
    "addressLocality": ("institutions", "city", "text", 2024, "IC Header 2024-25"),
    "addressRegion": ("institutions", "state", "state", 2024, "IC Header 2024-25"),
    "postalCode": ("institutions", "zip", "zip", 2024, "IC Header 2024-25"),
    "studentFacultyRatio": ("admissions-enrollment", "student_faculty_ratio", "ratio", 2024, "fall 2024"),
    "enrollmentTotal": ("admissions-enrollment", "enroll_total", "count", 2024, "fall 2024 headcount"),
    "enrollmentUndergraduate": ("admissions-enrollment", "enroll_ug", "count", 2024, "fall 2024 headcount"),
    "enrollmentGraduate": ("admissions-enrollment", "enroll_grad", "count", 2024, "fall 2024 headcount"),
    "retentionRate": ("admissions-enrollment", "retention_rate_ft_pct", "rate", 2023, "fall 2023 cohort, retained to fall 2024"),
    "admitRate": ("admissions-enrollment", "admit_rate_pct", "rate", 2024, "fall 2024 first-time applicants"),
    "applicants": ("admissions-enrollment", "applicants", "count", 2024, "fall 2024 first-time applicants"),
    "tuitionInState": ("cost-aid", "ug_tuition_in_state", "money", 2024, "2024-25"),
    "perCreditUndergradInState": ("cost-aid", "ug_per_credit_in_state", "money", 2024, "2024-25"),
    "perCreditUndergrad": ("cost-aid", "ug_per_credit_in_state", "money", 2024, "2024-25"),
    "perCreditGraduate": ("cost-aid", "grad_per_credit_in_state", "money", 2024, "2024-25"),
    "studentsInHousing": ("offerings", "housing_capacity", "count", 2024, "2024-25"),
}
# Claimed properties with no IPEDS field in dataset v1.0.
NO_FIELD = {
    "telephone": "IPEDS HD has a general phone number (GENTELE), but dataset v1.0 doesn't include it.",
    "foundingDate": "IPEDS has no founding date.",
    "numberOfEmployees": "Dataset v1.0 has no staff counts.",
    "alumni": "IPEDS has no alumni counts.",
    "enrollmentStateResidents": "Dataset v1.0 has no enrollment by residence.",
    "pellRecipients": "Dataset v1.0 has Pell shares (2023-24), not a 12-month count of recipients.",
    "studyAbroadParticipants": "IPEDS only flags whether study abroad is offered.",
    "transferAdmitRate": "IPEDS admissions cover first-time students only.",
}
# Properties stated with schema.org terms (JSON-LD, and founding years in text).
SCHEMA_PROPS = {"name", "alternateName", "url", "streetAddress", "addressLocality", "addressRegion",
                "postalCode", "telephone", "foundingDate", "numberOfEmployees"}
# What a homepage's JSON-LD organization node is checked for ("missing").
CORE = ["name", "url", "streetAddress", "addressLocality", "addressRegion", "postalCode"]
NUMERIC = {"ratio", "count", "rate", "money"}

STATES = {"alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
          "colorado": "CO", "connecticut": "CT", "delaware": "DE", "district of columbia": "DC",
          "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN",
          "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
          "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
          "montana": "MT", "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ",
          "new mexico": "NM", "new york": "NY", "north carolina": "NC", "north dakota": "ND", "ohio": "OH",
          "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "puerto rico": "PR", "rhode island": "RI",
          "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
          "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV", "wisconsin": "WI",
          "wyoming": "WY"}
STREET_WORDS = {"street": "st", "avenue": "ave", "road": "rd", "boulevard": "blvd", "parkway": "pkwy",
                "drive": "dr", "north": "n", "south": "s", "east": "e", "west": "w", "suite": "ste",
                "highway": "hwy"}


# ---------------------------------------------------------------- loading

def read_csv(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return {r["UNITID"]: r for r in csv.DictReader(f)}


def load():
    ipeds = {stem: read_csv(stem) for stem in ["institutions", "admissions-enrollment", "cost-aid", "offerings"]}
    with open(DATA / "data-dictionary-v1.0.csv", newline="", encoding="utf-8") as f:
        dictionary = {(r["file"].split("-v1.0")[0], r["column"]): r for r in csv.DictReader(f)}
    with open(CLAIMS, newline="", encoding="utf-8") as f:
        claims = list(csv.DictReader(f))
    pages = json.loads(PAGES.read_text(encoding="utf-8"))
    return ipeds, dictionary, claims, pages


def field_iri(stem, col):
    return f"{ID}field/{stem}/{col}"


# ---------------------------------------------------------- normalization

def fold(s):
    s = unicodedata.normalize("NFKD", s.replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def norm_name(s):
    s = fold(s).replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def aliases(alias):
    return [a for a in (norm_name(x) for x in re.split(r"\||/|\s{2,}", alias or "")) if a]


def host(u):
    u = u if "://" in u else "http://" + u
    h = urlparse(u).hostname or ""
    return h[4:] if h.startswith("www.") else h


def norm_street(s):
    toks = re.sub(r"[^a-z0-9]+", " ", fold(s)).split()
    return " ".join(STREET_WORDS.get(t, t) for t in toks)


def norm_state(s):
    s = s.strip()
    return STATES.get(s.lower(), s.upper())


def num(s):
    return float(s) if s not in ("", None) else None


def fmt(v, kind):
    if v is None:
        return ""
    if kind == "money":
        return f"${v:,.0f}"
    if kind == "rate":
        return f"{v:g}%"
    if kind == "ratio":
        return f"{v:g}:1"
    return f"{v:,.0f}"


# ------------------------------------------------------------------ rules

def decide(c, ipeds, homepage_host):
    """Return (status, rule id, rule note, IPEDS field or None, IPEDS value)."""
    prop, val = c["property"], c["value"]
    if prop in NO_FIELD:
        return "unverifiable", "no-field", NO_FIELD[prop], None, None
    stem, col, kind, year, period = FIELDS[prop]
    raw = ipeds[stem][c["unitid"]][col]
    if raw in ("", None):
        return "unverifiable", "blank", f"IPEDS {col} is blank for this institution.", (stem, col), None
    page_year = int(c["time_ref_year"]) if c["time_ref_year"] else None
    if page_year is not None and page_year < year:
        return ("unverifiable", "earlier-period",
                f"The page figure is for {c['time_ref']}; dataset v1.0 holds {period} only.", (stem, col), raw)
    if c["scope"]:
        return ("definitional", "scope",
                f"Page scope: {c['scope']}. IPEDS {col}: {period}.", (stem, col), raw)

    later = page_year is not None and page_year > year
    when = f" The page states {c['time_ref']}; IPEDS is {period}." if c["time_ref"] else ""

    if kind in NUMERIC:
        p, i = float(val), float(raw)
        if kind == "ratio":
            ok, how = round(p) == round(i), f"{fmt(p, kind)} vs {fmt(i, kind)}"
        elif kind == "rate":
            ok, how = abs(p - i) <= TOLERANCE["rate_points"], f"{p:g}% vs {i:g}% ({p - i:+.1f} points)"
        else:
            tol = TOLERANCE["money"] if kind == "money" else (
                TOLERANCE["count_rounded"] if c["qualifier"] else TOLERANCE["count_exact"])
            diff = (p - i) / i
            ok, how = abs(diff) <= tol, f"{fmt(p, kind)} vs {fmt(i, kind)} ({diff:+.1%}; tolerance {tol:.0%})"
        if ok:
            return "match", f"{kind}-tolerance", f"Agrees: {how}.{when}", (stem, col), raw
        if kind == "money" and prop == "tuitionInState":
            tf = num(ipeds["cost-aid"][c["unitid"]]["ug_tuition_fees_in_state"])
            if tf and abs(p - tf) / tf <= TOLERANCE["money"]:
                return ("definitional", "tuition-plus-fees",
                        f"Page says tuition; the figure equals IPEDS tuition plus fees ({fmt(tf, kind)}).", (stem, col), raw)
        if later:
            return "stale", "later-period", f"Differs: {how}.{when}", (stem, col), raw
        return "mismatch", f"{kind}-tolerance", f"Differs: {how}. The page states no later period.", (stem, col), raw

    # text kinds
    inst = ipeds["institutions"][c["unitid"]]
    if kind == "name":
        p, names = norm_name(val), [norm_name(raw)] + aliases(inst["alias"])
        if p in names:
            return "match", "name-equal", f"'{val}' equals the IPEDS name or a listed alias.", (stem, col), raw
        n = norm_name(raw)
        if n.startswith(p + " "):
            return ("definitional", "name-qualifier",
                    f"Same name apart from a qualifier: IPEDS names its reporting unit '{raw}' "
                    f"(adds '{n[len(p):].strip()}'); the page names the institution.", (stem, col), raw)
        if p.startswith(n + " "):
            return ("definitional", "name-qualifier",
                    f"Same name apart from a qualifier: the page adds '{p[len(n):].strip()}' to the IPEDS "
                    f"name '{raw}'.", (stem, col), raw)
        if homepage_host and homepage_host != host(inst["web_url"]):
            return ("stale", "site-moved",
                    f"IPEDS name '{raw}'. The IPEDS web address ({inst['web_url']}) now lands on {homepage_host}, "
                    f"which uses this name: plausibly a rename after the IPEDS 2024 snapshot.", (stem, col), raw)
        return "mismatch", "name-equal", f"'{val}' is not the IPEDS name '{raw}' or a listed alias.", (stem, col), raw
    if kind == "alias":
        if norm_name(val) in aliases(raw):
            return "match", "alias-listed", f"'{val}' is a listed IPEDS alias.", (stem, col), raw
        return "mismatch", "alias-listed", f"'{val}' is not among the IPEDS aliases '{raw}'.", (stem, col), raw
    if kind == "host":
        if host(val) == host(raw):
            return "match", "same-host", f"Same host: {host(val)}.", (stem, col), raw
        if homepage_host and homepage_host != host(raw) and host(val) == homepage_host:
            return ("stale", "site-moved",
                    f"IPEDS lists {raw}, which now lands on {homepage_host}.", (stem, col), raw)
        return "mismatch", "same-host", f"{host(val)} vs IPEDS {host(raw)}.", (stem, col), raw
    if kind == "street":
        a, b = norm_street(val), norm_street(raw)
        ok = a == b
        return ("match" if ok else "mismatch", "street-normalized",
                f"Normalized '{a}' vs IPEDS '{b}'." + ("" if ok else " The page doesn't say which campus or office the address is for."),
                (stem, col), raw)
    if kind == "state":
        a, b = norm_state(val), norm_state(raw)
        return ("match" if a == b else "mismatch", "state-code", f"{a} vs IPEDS {b}.", (stem, col), raw)
    if kind == "zip":
        a, b = val.strip()[:5], raw.strip()[:5]
        return ("match" if a == b else "mismatch", "zip5", f"ZIP {a} vs IPEDS {b} (first five digits).", (stem, col), raw)
    a, b = fold(val).strip(), fold(raw).strip()
    return ("match" if a == b else "mismatch", "text-folded", f"'{val}' vs IPEDS '{raw}' (case and accents ignored).",
            (stem, col), raw)


def homepages(pages):
    return {p["unitid"]: p for p in pages if p["page"] == "home"}


def verify():
    """Statuses for every claim and missing fact, plus per-institution facts."""
    ipeds, dictionary, claims, pages = load()
    home = homepages(pages)
    rows = []
    for c in claims:
        hp = home.get(c["unitid"])
        status, rule, note, field, value = decide(c, ipeds, host(hp["u"]) if hp else None)
        kind = FIELDS[c["property"]][2] if c["property"] in FIELDS else "text"
        rows.append({**c, "status": status, "rule": rule, "rule_note": note,
                     "field": f"{field[0]}.{field[1]}" if field else "",
                     "ipeds_value": value or "",
                     "ipeds_display": fmt(num(value), kind) if (value and kind in NUMERIC) else (value or ""),
                     "kind": kind})
    # missing: identity facts with no JSON-LD claim on the homepage
    missing = []
    for u, hp in sorted(home.items()):
        have = {c["property"] for c in claims if c["unitid"] == u and c["source_kind"] == "jsonld"}
        for prop in CORE:
            stem, col = FIELDS[prop][:2]
            val = ipeds[stem][u][col]
            if prop not in have and val:
                missing.append({"unitid": u, "property": prop, "field": f"{stem}.{col}", "ipeds_value": val,
                                "checked_page": hp["u"], "status": "missing",
                                "rule_note": f"IPEDS {col} is '{val}'; the homepage JSON-LD has no {prop} for the institution."})
    insts = []
    for u, r in ipeds["institutions"].items():
        hp = home.get(u)
        org = any(c["unitid"] == u and c["source_kind"] == "jsonld" for c in claims)
        if hp is None:
            jsonld = "not crawled"
        elif org:
            jsonld = "organization node"
        elif hp["ld"] > 0:
            jsonld = "JSON-LD, no organization node"
        else:
            jsonld = "no JSON-LD"
        insts.append({"unitid": u, "name": r["name"], "web_url": r["web_url"], "crawled": hp is not None,
                      "homepage": hp["u"] if hp else "", "jsonld": jsonld,
                      "jsonld_blocks": hp["ld"] if hp else None, "schema_types": hp["ty"] if hp else [],
                      "microdata_items": hp["md"] if hp else None,
                      "pages": [p["u"] for p in pages if p["unitid"] == u]})
    return {"claims": rows, "missing": missing, "institutions": insts, "pages": pages,
            "dictionary": dictionary, "ipeds": ipeds}


# ---------------------------------------------------------------- JSON-LD

CONTEXT = {
    "schema": SCHEMA, "kgn": KGN, "ipeds": ID, "xsd": "http://www.w3.org/2001/XMLSchema#",
    "about": {"@id": "schema:about", "@type": "@id"},
    "appearance": {"@id": "schema:appearance", "@type": "@id"},
    "name": "schema:name", "description": "schema:description",
    "pageUrl": {"@id": "schema:url", "@type": "xsd:anyURI"},
    "unitid": "kgn:unitid", "crawlStatus": "kgn:crawlStatus", "homepageJsonLd": "kgn:homepageJsonLd",
    "homepage": {"@id": "kgn:homepage", "@type": "@id"},
    "pageKind": "kgn:pageKind", "jsonLdBlocks": {"@id": "kgn:jsonLdBlocks", "@type": "xsd:integer"},
    "schemaTypes": "kgn:schemaTypes", "fetched": {"@id": "kgn:fetched", "@type": "xsd:dateTime"},
    "ipedsFile": "kgn:ipedsFile", "ipedsColumn": "kgn:ipedsColumn", "ipedsVariable": "kgn:ipedsVariable",
    "surveyYear": "kgn:surveyYear",
    "sourceKind": "kgn:sourceKind", "claimedProperty": {"@id": "kgn:claimedProperty", "@type": "@id"},
    "claimedValue": "kgn:claimedValue", "claimedNumber": {"@id": "kgn:claimedNumber", "@type": "xsd:decimal"},
    "qualifier": "kgn:qualifier", "scope": "kgn:scope", "timeReference": "kgn:timeReference",
    "evidence": "kgn:evidence", "evidenceField": "kgn:evidenceField",
    "comparedField": {"@id": "kgn:comparedField", "@type": "@id"},
    "ipedsValue": "kgn:ipedsValue", "status": {"@id": "kgn:status", "@type": "@id"},
    "rule": "kgn:rule", "ruleNote": "kgn:ruleNote", "curationNote": "kgn:curationNote",
    "checkedPage": {"@id": "kgn:checkedPage", "@type": "@id"},
}


def prop_iri(p):
    return ("schema:" if p in SCHEMA_PROPS else "kgn:") + p


def literal(value, kind):
    if kind in NUMERIC:
        return {"@value": value, "@type": "xsd:decimal"}
    return value


def jsonld(v, unitids=None):
    keep = (lambda u: True) if unitids is None else (lambda u: u in unitids)
    graph = [{"@id": f"kgn:{s}", "@type": "kgn:VerificationStatus", "name": s, "description": STATUS_TEXT[s]}
             for s in STATUSES]
    for i in v["institutions"]:
        if keep(i["unitid"]):
            n = {"@id": f"ipeds:{i['unitid']}", "@type": "schema:CollegeOrUniversity", "name": i["name"],
                 "unitid": i["unitid"], "crawlStatus": "crawled" if i["crawled"] else "not crawled",
                 "homepageJsonLd": i["jsonld"]}
            if i["homepage"]:
                n["homepage"] = i["homepage"]
            graph.append(n)
    for p in v["pages"]:
        if keep(p["unitid"]):
            graph.append({"@id": p["u"], "@type": "schema:WebPage", "pageUrl": p["u"], "about": f"ipeds:{p['unitid']}",
                          "name": p["t"], "pageKind": p["page"], "jsonLdBlocks": p["ld"],
                          "schemaTypes": p["ty"], "fetched": p["fetched"]})
    fields = sorted({c["field"] for c in v["claims"] if c["field"] and keep(c["unitid"])}
                    | {m["field"] for m in v["missing"] if keep(m["unitid"])})
    for f in fields:
        stem, col = f.split(".")
        d = v["dictionary"][(stem, col)]
        graph.append({"@id": field_iri(stem, col), "@type": "kgn:IpedsField", "name": d["label"],
                      "ipedsFile": d["file"], "ipedsColumn": col, "ipedsVariable": d["ipeds_variable"],
                      "surveyYear": d["survey_year"]})
    for c in v["claims"]:
        if not keep(c["unitid"]):
            continue
        n = {"@id": f"ipeds:claim/{c['claim_id']}", "@type": ["schema:Claim", "kgn:Claim"],
             "about": f"ipeds:{c['unitid']}", "appearance": c["source_url"], "sourceKind": c["source_kind"],
             "claimedProperty": prop_iri(c["property"]), "claimedValue": c["value"],
             "evidence": c["evidence"], "evidenceField": c["evidence_field"],
             "status": f"kgn:{c['status']}", "rule": c["rule"], "ruleNote": c["rule_note"]}
        if c["kind"] in NUMERIC:
            n["claimedNumber"] = c["value"]
        for k, src in [("qualifier", "qualifier"), ("scope", "scope"), ("timeReference", "time_ref"),
                       ("curationNote", "note")]:
            if c[src]:
                n[k] = c[src]
        if c["field"]:
            n["comparedField"] = field_iri(*c["field"].split("."))
        if c["ipeds_value"]:
            n["ipedsValue"] = literal(c["ipeds_value"], c["kind"])
        graph.append(n)
    for m in v["missing"]:
        if keep(m["unitid"]):
            graph.append({"@id": f"ipeds:missing/{m['unitid']}-{m['property']}", "@type": "kgn:MissingFact",
                          "about": f"ipeds:{m['unitid']}", "claimedProperty": prop_iri(m["property"]),
                          "comparedField": field_iri(*m["field"].split(".")), "ipedsValue": m["ipeds_value"],
                          "checkedPage": m["checked_page"], "status": "kgn:missing", "ruleNote": m["rule_note"]})
    return {"@context": CONTEXT, "@graph": graph}


def write_jsonld(v):
    WORK.mkdir(exist_ok=True)
    full = WORK / "claim-graph.jsonld"
    full.write_text(json.dumps(jsonld(v), ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    sample = OUT / "sample" / "claim-graph-asu-nuc.jsonld"
    sample.write_text(json.dumps(jsonld(v, {"104151", "242972"}), ensure_ascii=False, indent=1) + "\n",
                      encoding="utf-8")
    return full, sample


def main():
    v = verify()
    full, sample = write_jsonld(v)
    counts = Counter(c["status"] for c in v["claims"]) + Counter(m["status"] for m in v["missing"])
    print(f"{len(v['claims'])} claims, {len(v['missing'])} missing facts")
    print("  " + ", ".join(f"{s} {counts[s]}" for s in STATUSES))
    print(f"Wrote {full.relative_to(HERE)} ({full.stat().st_size:,} bytes) and {sample.relative_to(HERE)}")


if __name__ == "__main__":
    main()
