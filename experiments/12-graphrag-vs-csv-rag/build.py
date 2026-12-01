"""Experiment 12: GraphRAG vs. CSV RAG. Build the two graph stores.

Both graphs use the Experiment 2 model, widened to every column of the five
per-institution CSVs so the 20 benchmark questions can be asked of either:

  RDF (Oxigraph, SPARQL)        <ipeds:{UNITID}> a schema:CollegeOrUniversity
                                one kgn: property per CSV column
                                offering nodes (one per programs row):
                                ?o schema:provider ?school ; kgn:cipFamily ?fam
  Property graph (Kuzu, Cypher) (:Institution)-[:OFFERS]->(:Offering)-[:IN_FAMILY]->(:CipFamily)
                                same property names as the RDF graph

Column names become camelCase property names (ug_tuition_fees_in_state ->
ugTuitionFeesInState). Blank CSV cells produce no triple in RDF and NULL in
Kuzu. Yes/No columns become booleans; integer-valued columns become integers;
other numeric columns decimals; everything else strings. UNITID, opeid, zip
and CIP codes stay strings (leading zeros matter).

Generated stores go to .work/ (not committed). The schema descriptions the
text-to-SPARQL and text-to-Cypher prompts embed go to schema/.

Usage:
    python build.py
"""

import csv
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
WORK = HERE / ".work"  # generated stores; not committed
SCHEMA_DIR = HERE / "schema"

SCHEMA = "https://schema.org/"
KGN = "https://knowledgegraphnavigator.com/vocab/ipeds#"
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
XSD = "http://www.w3.org/2001/XMLSchema#"
RDF_TYPE_IRI = "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"

INST_FILES = ["institutions", "cost-aid", "admissions-enrollment", "offerings", "outcomes"]
TEXT_COLS = {"UNITID", "opeid", "zip", "cipcode", "cip_2digit"}
# programs columns stored on Offering nodes (identity columns are handled separately)
OFFERING_COLS = ["cipcode", "cip_title", "awlevel_code", "award_level", "completions_total",
                 "completions_men", "completions_women", "programs_offered",
                 "programs_offered_fully_distance", "programs_offered_some_distance",
                 "distance_ed_available"]
# names used in both graphs where the Experiment 2 model already chose one
RENAME = {"UNITID": "unitid", "awlevel_code": "awardLevelCode", "award_level": "awardLevel",
          "programs_offered_fully_distance": "fullyDistancePrograms",
          "programs_offered_some_distance": "someDistancePrograms"}

# Example entity shown in the schema descriptions. Its values are checked by
# prompts.py against every gold answer so the examples cannot leak one.
EXAMPLE_UNITID = "113193"  # Cuesta College
EXAMPLE_INST_PROPS = ["unitid", "name", "city", "state", "sectorCode", "sector",
                      "calendarSystem", "studentFacultyRatio"]


def camel(col):
    if col in RENAME:
        return RENAME[col]
    parts = col.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dictionary():
    """{(file stem, column): (label, survey_year, coding notes)} from the data dictionary."""
    out = {}
    with open(DATA / "data-dictionary-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["file"].replace("-v1.0.csv", ""), r["column"])] = (
                r["label"], r["survey_year"], r["value_coding_notes"])
    return out


def infer_type(col, values):
    vals = [v.strip() for v in values if v.strip()]
    if col in TEXT_COLS or not vals:
        return "STRING"
    if set(vals) <= {"Yes", "No"}:
        return "BOOLEAN"
    try:
        nums = [float(v) for v in vals]
    except ValueError:
        return "STRING"
    return "INT64" if all(n == int(n) for n in nums) else "DOUBLE"


def convert(value, typ):
    v = (value or "").strip()
    if v == "":
        return None
    if typ == "BOOLEAN":
        return v == "Yes"
    if typ == "INT64":
        return int(float(v))
    if typ == "DOUBLE":
        return float(v)
    return v


def load():
    """Institutions (merged across the five files), offerings, CIP families, column specs.

    A column spec is (csv file stem, csv column, property name, type).
    """
    merged, specs, seen = {}, [], set()
    for stem in INST_FILES:
        rows = read(stem)
        for col in rows[0].keys():
            if col in seen:  # UNITID repeats in every file; retention_rate_ft_pct in two (identical)
                continue
            seen.add(col)
            specs.append((stem, col, camel(col), infer_type(col, [r[col] for r in rows])))
        for r in rows:
            merged.setdefault(r["UNITID"], {}).update({k: v for k, v in r.items()})
    institutions = []
    for u, r in merged.items():
        institutions.append({p: convert(r.get(c), t) for _, c, p, t in specs})

    prows = read("programs")
    ospecs = [("programs", c, camel(c), infer_type(c, [r[c] for r in prows])) for c in OFFERING_COLS]
    offerings, families = [], {}
    for r in prows:
        o = {p: convert(r[c], t) for _, c, p, t in ospecs}
        o["id"] = f'{r["UNITID"]}-{r["cipcode"]}-{r["awlevel_code"]}'
        o["unitid"] = r["UNITID"]
        o["cip2"] = r["cip_2digit"]
        offerings.append(o)
        families[r["cip_2digit"]] = r["cip_family"]
    cip = [{"code": k, "title": v} for k, v in sorted(families.items())]
    return institutions, offerings, cip, specs, ospecs


# ---------------------------------------------------------------------------
# RDF
# ---------------------------------------------------------------------------

def lit(v, typ):
    if typ == "BOOLEAN":
        return f'"{str(v).lower()}"^^<{XSD}boolean>'
    if typ == "INT64":
        return f'"{v}"^^<{XSD}integer>'
    if typ == "DOUBLE":
        return f'"{v}"^^<{XSD}decimal>'
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"'


def ttl(v, typ):
    """Turtle shorthand literal, as a person would write it in an example."""
    if typ == "BOOLEAN":
        return str(v).lower()
    if typ in ("INT64", "DOUBLE"):
        return str(v)
    return lit(v, "STRING")


def rdf_predicate(prop):
    return f"<{SCHEMA}name>" if prop == "name" else f"<{KGN}{prop}>"


def ntriples(institutions, offerings, cip, specs, ospecs):
    out = []
    for f in cip:
        fam = f"<{ID}cip/{f['code']}>"
        out.append(f"{fam} {RDF_TYPE_IRI} <{KGN}CipFamily> .")
        out.append(f"{fam} <{KGN}cipCode> {lit(f['code'], 'STRING')} .")
        out.append(f"{fam} <{RDFS}label> {lit(f['title'], 'STRING')} .")
    for i in institutions:
        s = f"<{ID}{i['unitid']}>"
        out.append(f"{s} {RDF_TYPE_IRI} <{SCHEMA}CollegeOrUniversity> .")
        for _, _, p, t in specs:
            if i[p] is not None:  # no triple at all when IPEDS has no value
                out.append(f"{s} {rdf_predicate(p)} {lit(i[p], t)} .")
    for o in offerings:
        s = f"<{ID}{o['unitid']}/offering/{o['cipcode']}-{o['awardLevelCode']}>"
        out.append(f"{s} {RDF_TYPE_IRI} <{SCHEMA}EducationalOccupationalProgram> .")
        out.append(f"{s} <{SCHEMA}provider> <{ID}{o['unitid']}> .")
        out.append(f"{s} <{KGN}cipFamily> <{ID}cip/{o['cip2']}> .")
        for _, _, p, t in ospecs:
            if o[p] is not None:
                pred = f"<{SCHEMA}educationalCredentialAwarded>" if p == "awardLevel" else f"<{KGN}{p}>"
                out.append(f"{s} {pred} {lit(o[p], t)} .")
    return "\n".join(out) + "\n"


def rdf_store(nt_text):
    import pyoxigraph as ox
    path = WORK / "oxigraph"
    if path.exists():
        shutil.rmtree(path)
    store = ox.Store(str(path))
    store.bulk_load(input=nt_text.encode("utf-8"), format=ox.RdfFormat.N_TRIPLES)
    store.flush()
    return store


# ---------------------------------------------------------------------------
# Property graph (Kuzu)
# ---------------------------------------------------------------------------

def kuzu_db(institutions, offerings, cip, specs, ospecs):
    import kuzu
    path = WORK / "kuzu"
    if path.exists():
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    stage = WORK / "csv"
    stage.mkdir(parents=True, exist_ok=True)

    def dump(name, rows, cols):
        p = stage / f"{name}.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for r in rows:
                w.writerow(["" if r[c] is None else (str(r[c]).lower() if isinstance(r[c], bool) else r[c])
                            for c in cols])
        return p.as_posix()

    icols = [p for _, _, p, _ in specs]
    ocols = ["id"] + [p for _, _, p, _ in ospecs]
    db = kuzu.Database(str(path))
    con = kuzu.Connection(db)
    idef = ", ".join(f"{p} {t}" for _, _, p, t in specs)
    odef = ", ".join(f"{p} {t}" for _, _, p, t in ospecs)
    con.execute(f"CREATE NODE TABLE Institution({idef}, PRIMARY KEY(unitid))")
    con.execute(f"CREATE NODE TABLE Offering(id STRING, {odef}, PRIMARY KEY(id))")
    con.execute("CREATE NODE TABLE CipFamily(code STRING, title STRING, PRIMARY KEY(code))")
    con.execute("CREATE REL TABLE OFFERS(FROM Institution TO Offering)")
    con.execute("CREATE REL TABLE IN_FAMILY(FROM Offering TO CipFamily)")
    opts = "(HEADER=false, QUOTE='\"', ESCAPE='\"')"
    con.execute(f"COPY Institution FROM '{dump('institution', institutions, icols)}' {opts}")
    con.execute(f"COPY Offering FROM '{dump('offering', offerings, ocols)}' {opts}")
    con.execute(f"COPY CipFamily FROM '{dump('cip', cip, ['code', 'title'])}' {opts}")
    con.execute(f"COPY OFFERS FROM '{dump('offers', offerings, ['unitid', 'id'])}' {opts}")
    con.execute(f"COPY IN_FAMILY FROM '{dump('in_family', offerings, ['id', 'cip2'])}' {opts}")
    return db, con


# ---------------------------------------------------------------------------
# Schema descriptions (embedded in the B and C prompts)
# ---------------------------------------------------------------------------

BOILERPLATE = {"Blank = not reported / not applicable", "",
               "IPEDS missing/not-applicable codes (-1,-2,-3) and blanks output as blank."}
RDF_TYPE = {"STRING": "string", "INT64": "xsd:integer", "DOUBLE": "xsd:decimal", "BOOLEAN": "xsd:boolean"}


def describe(spec, dic, style):
    stem, col, p, t = spec
    label, year, notes = dic.get((stem, col), ("", "", ""))
    typ = RDF_TYPE[t] if style == "rdf" else t
    name = ("schema:name" if p == "name" else
            "schema:educationalCredentialAwarded" if p == "awardLevel" else f"kgn:{p}") if style == "rdf" else p
    bits = [label] + ([year] if year else []) + ([notes] if notes not in BOILERPLATE else [])
    return f"- `{name}` ({typ}; CSV `{stem}.{col}`): " + ". ".join(b.rstrip(".") for b in bits if b)


def schema_docs(institutions, offerings, cip, specs, ospecs):
    dic = dictionary()
    ex = next(i for i in institutions if i["unitid"] == EXAMPLE_UNITID)
    exo = next(o for o in offerings if o["unitid"] == EXAMPLE_UNITID and o["awardLevelCode"] == 3)
    tmap = {p: t for _, _, p, t in specs + ospecs}

    rdf = ["# RDF graph schema (SPARQL)", "",
           "Engine: Oxigraph (SPARQL 1.1/1.2). One default graph. Prefixes:", "",
           "```sparql",
           f"PREFIX schema: <{SCHEMA}>", f"PREFIX kgn:    <{KGN}>",
           f"PREFIX ipeds:  <{ID}>", f"PREFIX rdfs:   <{RDFS}>", f"PREFIX xsd:    <{XSD}>", "```", "",
           "## Classes and links", "",
           f"- `schema:CollegeOrUniversity`: one node per institution, IRI `ipeds:{{UNITID}}` ({len(institutions)} nodes).",
           f"- `schema:EducationalOccupationalProgram`: one \"offering\" node per programs row "
           f"(institution x 6-digit CIP code x award level), IRI `ipeds:{{UNITID}}/offering/{{cipcode}}-{{awardLevelCode}}` ({len(offerings)} nodes).",
           "  - `schema:provider` links the offering to its institution.",
           "  - `kgn:cipFamily` links the offering to its 2-digit CIP family node.",
           f"- `kgn:CipFamily`: IRI `ipeds:cip/{{2-digit code}}` ({len(cip)} nodes), with `kgn:cipCode` (string, two digits with leading zero, e.g. \"01\") and `rdfs:label` (family title).",
           "",
           "A blank CSV cell produces no triple: a missing value is an absent property, not a zero or empty string.",
           "", "## Institution properties", ""]
    rdf += [describe(s, dic, "rdf") for s in specs]
    rdf += ["", "## Offering properties", ""] + [describe(s, dic, "rdf") for s in ospecs]
    rdf += ["", "## Example triples (one institution, a few properties; one offering)", "", "```turtle"]
    s = f"ipeds:{EXAMPLE_UNITID}"
    for p in EXAMPLE_INST_PROPS:
        rdf.append(f"{s} {'schema:name' if p == 'name' else 'kgn:' + p} {ttl(ex[p], tmap[p])} .")
    rdf.append(f"{s} a schema:CollegeOrUniversity .")
    rdf.append(f"<{ID}{EXAMPLE_UNITID}/offering/{exo['cipcode']}-{exo['awardLevelCode']}> a schema:EducationalOccupationalProgram ;")
    rdf.append(f"    schema:provider {s} ;")
    rdf.append(f"    kgn:cipFamily <{ID}cip/{exo['cip2']}> ;")
    rdf.append(f"    kgn:cipCode {ttl(exo['cipcode'], 'STRING')} ;")
    rdf.append(f"    kgn:awardLevelCode {exo['awardLevelCode']} ;")
    rdf.append(f"    schema:educationalCredentialAwarded {ttl(exo['awardLevel'], 'STRING')} .")
    rdf += ["```", ""]

    pg = ["# Property graph schema (Cypher)", "",
          "Engine: Kuzu 0.11 (embedded, Cypher dialect). Kuzu is strongly typed: compare integers to integers, strings to strings.", "",
          "```",
          "(:Institution)-[:OFFERS]->(:Offering)-[:IN_FAMILY]->(:CipFamily)",
          "```", "",
          f"- `Institution`: one node per institution ({len(institutions)} nodes), primary key `unitid`.",
          f"- `Offering`: one node per programs row (institution x 6-digit CIP code x award level) ({len(offerings)} nodes), primary key `id` = \"{{unitid}}-{{cipcode}}-{{awardLevelCode}}\".",
          f"- `CipFamily`: one node per 2-digit CIP family ({len(cip)} nodes): `code` (STRING, two digits with leading zero, e.g. \"01\"), `title` (STRING).",
          "- `OFFERS` and `IN_FAMILY` have no properties.", "",
          "A blank CSV cell is stored as NULL.", "", "## Institution properties", ""]
    pg += [describe(s, dic, "pg") for s in specs]
    pg += ["", "## Offering properties", "", "- `id` (STRING): unitid-cipcode-awardLevelCode"]
    pg += [describe(s, dic, "pg") for s in ospecs]
    pg += ["", "## Example (one institution, a few properties; one offering)", "", "```"]
    props = ", ".join(f"{p}: {repr(ex[p]) if isinstance(ex[p], str) else ex[p]}" for p in EXAMPLE_INST_PROPS)
    pg.append(f"(:Institution {{{props}, ...}})")
    pg.append(f"  -[:OFFERS]->(:Offering {{id: '{exo['id']}', cipcode: '{exo['cipcode']}', "
              f"awardLevelCode: {exo['awardLevelCode']}, awardLevel: \"{exo['awardLevel']}\", ...}})")
    pg.append(f"  -[:IN_FAMILY]->(:CipFamily {{code: '{exo['cip2']}', title: '{next(c['title'] for c in cip if c['code'] == exo['cip2'])}'}})")
    pg += ["```", ""]

    csvdoc = ["# CSV columns", "",
              "Files and grain: institutions, cost-aid, admissions-enrollment, offerings and outcomes have one row per "
              "institution (45 rows each), joined on UNITID. programs has one row per institution x 6-digit CIP code x "
              "award level (8,034 rows, first majors).", ""]
    for stem in INST_FILES:
        csvdoc += [f"## {stem}-v1.0.csv", ""]
        csvdoc += [describe(s, dic, "pg").replace(f"`{s[2]}` ({s[3]}; CSV `{s[0]}.{s[1]}`)", f"`{s[1]}`")
                   for s in specs if s[0] == stem]
        if stem != "institutions":
            csvdoc.append("- `UNITID`: IPEDS unit ID (join key)")
        csvdoc.append("")
    csvdoc += ["## programs-v1.0.csv", ""]
    for col in ["UNITID", "institution_name", "cipcode", "cip_2digit", "cip_family", *OFFERING_COLS[1:]]:
        label, year, notes = dic.get(("programs", col), ("", "", ""))
        bits = [label] + ([year] if year else []) + ([notes] if notes not in BOILERPLATE else [])
        csvdoc.append(f"- `{col}`: " + ". ".join(b.rstrip(".") for b in bits if b))
    csvdoc.append("")
    SCHEMA_DIR.mkdir(exist_ok=True)
    (SCHEMA_DIR / "rdf-schema.md").write_text("\n".join(rdf) + "\n", encoding="utf-8")
    (SCHEMA_DIR / "pg-schema.md").write_text("\n".join(pg) + "\n", encoding="utf-8")
    (SCHEMA_DIR / "csv-columns.md").write_text("\n".join(csvdoc) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------

def sanity(store, con, institutions, offerings):
    """Spot checks that both stores hold what the CSVs hold (not benchmark answers)."""
    n_inst = int(next(iter(store.query(
        f"SELECT (COUNT(*) AS ?n) WHERE {{ ?s a <{SCHEMA}CollegeOrUniversity> }}")))[0].value)
    n_off = int(next(iter(store.query(
        f"SELECT (COUNT(*) AS ?n) WHERE {{ ?s a <{SCHEMA}EducationalOccupationalProgram> }}")))[0].value)
    assert n_inst == len(institutions) and n_off == len(offerings), (n_inst, n_off)
    k_inst = con.execute("MATCH (i:Institution) RETURN count(i)").get_next()[0]
    k_off = con.execute("MATCH (:Institution)-[:OFFERS]->(o:Offering)-[:IN_FAMILY]->(:CipFamily) RETURN count(o)").get_next()[0]
    assert k_inst == len(institutions) and k_off == len(offerings), (k_inst, k_off)
    triples = len(store)
    return {"institutions": n_inst, "offerings": n_off, "triples": triples}


def build():
    institutions, offerings, cip, specs, ospecs = load()
    WORK.mkdir(exist_ok=True)
    nt = ntriples(institutions, offerings, cip, specs, ospecs)
    (WORK / "graph.nt").write_text(nt, encoding="utf-8")
    store = rdf_store(nt)
    db, con = kuzu_db(institutions, offerings, cip, specs, ospecs)
    schema_docs(institutions, offerings, cip, specs, ospecs)
    stats = sanity(store, con, institutions, offerings)
    del store
    con.close()
    db.close()
    return stats, len(specs)


if __name__ == "__main__":
    stats, ncols = build()
    print(f"{stats['institutions']} institutions ({ncols} properties each, before blanks), "
          f"{stats['offerings']} offerings")
    print(f"RDF store: {stats['triples']:,} triples  -> .work/oxigraph")
    print("Property graph -> .work/kuzu")
    print("Schema descriptions -> schema/rdf-schema.md, schema/pg-schema.md, schema/csv-columns.md")
