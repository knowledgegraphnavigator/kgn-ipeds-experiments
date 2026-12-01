"""Experiment 13: Putting the Graph on a Map.

Adds a spatial layer for the 45 institutions and models it two ways on the
same campus node:

  schema.org   the campus is a schema:Place with schema:geo (GeoCoordinates:
               latitude and longitude as numbers), a PostalAddress and
               schema:containedInPlace links to its county and state.
               This *describes* where the campus is.
  GeoSPARQL    the same campus node is a geo:Feature with geo:hasGeometry and
               a geo:asWKT literal, "<CRS84> POINT(longitude latitude)".
               States and BEA regions are features with polygon geometries,
               so a query can *reason* about the location: distance,
               containment.

The graph also carries the program rows (for fully online programs), the
distance-education enrollment counts and the NCES locale and BEA region codes.
States come from reference/us-states-simplified.geojson (see fetch_states.py).
BEA regions are unions of their states' polygons.

Full graphs go to .work/ (not committed); one campus in each model goes to
output/sample/.

Usage:
    python build.py
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

from rdflib import RDF, Graph, Literal, Namespace, URIRef
from rdflib.namespace import XSD
from shapely.geometry import shape
from shapely.ops import unary_union

from geof import CRS84, GEO

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"
STATES_FILE = HERE / "reference" / "us-states-simplified.geojson"

SCHEMA = Namespace("https://schema.org/")
KGN = Namespace("https://knowledgegraphnavigator.com/vocab/ipeds#")
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
GEOID = "https://knowledgegraphnavigator.com/id/geo/"
IPEDS = Namespace(ID)
STATE = Namespace(GEOID + "state/")
REGION = Namespace(GEOID + "bea-region/")
COUNTY = Namespace(GEOID + "county/")
OFFERING = Namespace(ID + "offering/")
SF = Namespace("http://www.opengis.net/ont/sf#")

# BEA regions as IPEDS codes them (OBEREG). The CSV only has the region for the
# 25 states and territories in the sample; load() checks that it agrees with this table.
BEA = {
    1: ("New England", "CT ME MA NH RI VT"),
    2: ("Mid East", "DE DC MD NJ NY PA"),
    3: ("Great Lakes", "IL IN MI OH WI"),
    4: ("Plains", "IA KS MN MO NE ND SD"),
    5: ("Southeast", "AL AR FL GA KY LA MS NC SC TN VA WV"),
    6: ("Southwest", "AZ NM OK TX"),
    7: ("Rocky Mountains", "CO ID MT UT WY"),
    8: ("Far West", "AK CA HI NV OR WA"),
    9: ("Outlying areas", "PR"),
}
STATE_REGION = {s: code for code, (_, states) in BEA.items() for s in states.split()}

LOCALE_CATEGORY = {1: "City", 2: "Suburb", 3: "Town", 4: "Rural"}

# The campus used in output/sample/: the one rural institution in the sample.
SAMPLE_UNITID = "113193"


def num(v):
    return None if v in ("", None) else int(float(v))


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s.lower()).strip("-").replace("--", "-")


def load():
    """Institutions (with enrollment and program counts), programs and states."""
    with open(DATA / "institutions-v1.0.csv", newline="", encoding="utf-8") as f:
        inst = {r["UNITID"]: r for r in csv.DictReader(f)}
    with open(DATA / "admissions-enrollment-v1.0.csv", newline="", encoding="utf-8") as f:
        adm = {r["UNITID"]: r for r in csv.DictReader(f)}
    with open(DATA / "programs-v1.0.csv", newline="", encoding="utf-8") as f:
        programs = [{"unitid": r["UNITID"], "cipcode": r["cipcode"], "level": int(r["awlevel_code"]),
                     "award_level": r["award_level"], "offered": num(r["programs_offered"]) or 0,
                     "fully": num(r["programs_offered_fully_distance"]) or 0} for r in csv.DictReader(f)]
    fully = defaultdict(int)
    for p in programs:
        fully[p["unitid"]] += p["fully"]
    schools = []
    for u, r in inst.items():
        code = int(r["locale_code"])
        a = adm[u]
        s = {"unitid": u, "name": r["name"], "address": r["address"], "city": r["city"], "state": r["state"],
             "zip": r["zip"], "county": r["county"], "lat": r["latitude"], "lon": r["longitude"],
             "locale_code": code, "locale": r["locale"], "locale_category": LOCALE_CATEGORY[code // 10],
             "region_code": int(r["region_code"]), "region": r["region"], "sector": r["sector"],
             "web": r["web_url"],
             "de_exclusive": num(a["de_all_exclusively"]), "de_in_state": num(a["de_all_exclusive_in_state"]),
             "de_out_of_state": num(a["de_all_exclusive_out_of_state"]), "enroll_total": num(a["enroll_total"]),
             "fully_distance_programs": fully[u]}
        if STATE_REGION[s["state"]] != s["region_code"] or BEA[s["region_code"]][0] != s["region"]:
            raise SystemExit(f"BEA table disagrees with the CSV for {s['name']} ({s['state']}, {s['region']})")
        schools.append(s)
    states = json.loads(STATES_FILE.read_text(encoding="utf-8"))
    return schools, programs, states


def wkt_literal(text):
    return Literal(f"{CRS84} {text}", datatype=GEO.wktLiteral)


def point(lon, lat):
    return wkt_literal(f"POINT({lon} {lat})")


def new_graph():
    g = Graph()
    for p, ns in [("schema", SCHEMA), ("kgn", KGN), ("ipeds", IPEDS), ("geo", GEO), ("sf", SF),
                  ("state", STATE), ("region", REGION), ("county", COUNTY), ("offering", OFFERING),
                  ("xsd", XSD)]:
        g.bind(p, ns)
    return g


def campus(u):
    return URIRef(f"{ID}{u}/campus")


def add_schema_place(g, s):
    """schema.org: describe the location."""
    u, c = IPEDS[s["unitid"]], campus(s["unitid"])
    geo, addr = URIRef(f"{ID}{s['unitid']}/geo"), URIRef(f"{ID}{s['unitid']}/address")
    county = COUNTY[f"{s['state']}/{slug(s['county'])}"]
    g.add((u, RDF.type, SCHEMA.CollegeOrUniversity))
    g.add((u, SCHEMA.name, Literal(s["name"])))
    g.add((u, SCHEMA.location, c))
    g.add((c, RDF.type, SCHEMA.Place))
    g.add((c, SCHEMA.geo, geo))
    g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
    g.add((geo, SCHEMA.latitude, Literal(s["lat"], datatype=XSD.decimal)))
    g.add((geo, SCHEMA.longitude, Literal(s["lon"], datatype=XSD.decimal)))
    g.add((c, SCHEMA.address, addr))
    g.add((addr, RDF.type, SCHEMA.PostalAddress))
    g.add((addr, SCHEMA.streetAddress, Literal(s["address"])))
    g.add((addr, SCHEMA.addressLocality, Literal(s["city"])))
    g.add((addr, SCHEMA.addressRegion, Literal(s["state"])))
    g.add((addr, SCHEMA.postalCode, Literal(s["zip"])))
    g.add((addr, SCHEMA.addressCountry, Literal("US")))
    g.add((c, SCHEMA.containedInPlace, county))
    g.add((county, RDF.type, SCHEMA.AdministrativeArea))
    g.add((county, SCHEMA.name, Literal(s["county"])))
    g.add((county, SCHEMA.containedInPlace, STATE[s["state"]]))
    # IPEDS context that is not geometry: NCES locale and BEA region, as plain codes
    g.add((u, KGN.localeCode, Literal(s["locale_code"])))
    g.add((u, KGN.locale, Literal(s["locale"])))
    g.add((u, KGN.localeCategory, Literal(s["locale_category"])))
    g.add((u, KGN.beaRegion, REGION[str(s["region_code"])]))


def add_geosparql_feature(g, s, swap=False):
    """GeoSPARQL: give the same campus node a geometry a query can compute with."""
    c, geom = campus(s["unitid"]), URIRef(f"{ID}{s['unitid']}/geometry")
    g.add((c, RDF.type, GEO.Feature))
    g.add((c, GEO.hasGeometry, geom))
    g.add((geom, RDF.type, SF.Point))
    # WKT under CRS84 is longitude first. swap=True writes the common slip: latitude first.
    g.add((geom, GEO.asWKT, point(s["lat"], s["lon"]) if swap else point(s["lon"], s["lat"])))


def add_areas(g, states):
    """States and BEA regions as GeoSPARQL features with polygon geometries."""
    by_region = defaultdict(list)
    for f in states["features"]:
        code, name = f["properties"]["code"], f["properties"]["name"]
        shp = shape(f["geometry"])
        by_region[STATE_REGION[code]].append(shp)
        st, geom = STATE[code], URIRef(f"{GEOID}state/{code}/geometry")
        g.add((st, RDF.type, SCHEMA.AdministrativeArea))
        g.add((st, RDF.type, GEO.Feature))
        g.add((st, SCHEMA.name, Literal(name)))
        g.add((st, SCHEMA.identifier, Literal(code)))
        g.add((st, KGN.beaRegion, REGION[str(STATE_REGION[code])]))
        g.add((st, GEO.hasGeometry, geom))
        g.add((geom, GEO.asWKT, wkt_literal(shp.wkt)))
    for code, (name, _) in BEA.items():
        rg, geom = REGION[str(code)], URIRef(f"{GEOID}bea-region/{code}/geometry")
        g.add((rg, RDF.type, KGN.BeaRegion))
        g.add((rg, RDF.type, GEO.Feature))
        g.add((rg, SCHEMA.name, Literal(name)))
        g.add((rg, GEO.hasGeometry, geom))
        g.add((geom, GEO.asWKT, wkt_literal(unary_union(by_region[code]).wkt)))


def add_facts(g, schools, programs):
    """Program rows and distance-education enrollment, as in Experiments 2 and 3."""
    for p in programs:
        o = OFFERING[f"{p['unitid']}-{p['cipcode']}-{p['level']}"]
        g.add((o, RDF.type, SCHEMA.EducationalOccupationalProgram))
        g.add((o, SCHEMA.provider, IPEDS[p["unitid"]]))
        g.add((o, KGN.cip, Literal(p["cipcode"])))
        g.add((o, KGN.awardLevelCode, Literal(p["level"])))
        g.add((o, KGN.programsOffered, Literal(p["offered"])))
        g.add((o, KGN.programsOfferedFullyDistance, Literal(p["fully"])))
    for s in schools:
        u = IPEDS[s["unitid"]]
        for key, prop in [("de_exclusive", KGN.distanceExclusive), ("de_in_state", KGN.distanceExclusiveInState),
                          ("de_out_of_state", KGN.distanceExclusiveOutOfState)]:
            if s[key] is not None:
                g.add((u, prop, Literal(s[key])))


def build(schools, programs, states, swap=False):
    """The full graph: both location models, the areas and the facts."""
    g = new_graph()
    for s in schools:
        add_schema_place(g, s)
        add_geosparql_feature(g, s, swap=swap)
    add_areas(g, states)
    add_facts(g, schools, programs)
    return g


def model_graphs(schools, states):
    """Each location model on its own, to count what it costs."""
    sg, gg = new_graph(), new_graph()
    for s in schools:
        add_schema_place(sg, s)
        add_geosparql_feature(gg, s)
    add_areas(gg, states)
    return sg, gg


def samples(schools, unitid=SAMPLE_UNITID):
    """One campus written in each model, for reading."""
    s = next(x for x in schools if x["unitid"] == unitid)
    sg, gg = new_graph(), new_graph()
    add_schema_place(sg, s)
    add_geosparql_feature(gg, s)
    jsonld = {
        "@context": "https://schema.org",
        "@type": "CollegeOrUniversity",
        "@id": f"{ID}{s['unitid']}",
        "name": s["name"],
        "url": s["web"] if s["web"].startswith("http") else f"https://{s['web']}",
        "location": {
            "@type": "Place",
            "geo": {"@type": "GeoCoordinates", "latitude": float(s["lat"]), "longitude": float(s["lon"])},
            "address": {"@type": "PostalAddress", "streetAddress": s["address"], "addressLocality": s["city"],
                        "addressRegion": s["state"], "postalCode": s["zip"], "addressCountry": "US"},
            "containedInPlace": {"@type": "AdministrativeArea", "name": s["county"]},
        },
    }
    return (sg.serialize(format="turtle"), gg.serialize(format="turtle"),
            json.dumps(jsonld, indent=2, ensure_ascii=False) + "\n")


def write_all():
    schools, programs, states = load()
    WORK.mkdir(exist_ok=True)
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    g = build(schools, programs, states)
    g.serialize(WORK / "geography.ttl", format="turtle")
    sg, gg = model_graphs(schools, states)
    schema_ttl, geo_ttl, jsonld = samples(schools)
    (OUT / "sample" / "schema-place.ttl").write_text(schema_ttl, encoding="utf-8")
    (OUT / "sample" / "geosparql.ttl").write_text(geo_ttl, encoding="utf-8")
    (OUT / "sample" / "schema-place.jsonld").write_text(jsonld, encoding="utf-8")
    return {"full": len(g), "schema_place": len(sg), "geosparql": len(gg)}


if __name__ == "__main__":
    sizes = write_all()
    print(f"Full graph: {sizes['full']:,} triples (.work/geography.ttl)")
    print(f"schema.org location layer: {sizes['schema_place']:,} triples; "
          f"GeoSPARQL layer incl. states and regions: {sizes['geosparql']:,} triples")
