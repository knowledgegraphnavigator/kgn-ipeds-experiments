"""Experiment 5: Programs as a Taxonomy: CIP in SKOS.

Turns the NCES CIP 2020 list into a SKOS concept scheme and the IPEDS award
levels used in programs-v1.0.csv into a second one, then writes the 8,034
program rows as offering nodes that point into both schemes.

  CIP 2020 scheme   2-digit families (top concepts) > 4-digit series >
                    6-digit codes, linked with skos:broader / skos:narrower,
                    with skos:notation, skos:prefLabel, skos:definition,
                    skos:example and skos:related (from CrossReferences)
  retired codes     CIP 2010 codes the file marks "Moved from" or "Deleted",
                    kept in their own scheme with owl:deprecated and a mapping
                    to the 2020 code (skos:exactMatch, closeMatch or broadMatch)
  award levels      the 12 IPEDS AWLEVEL codes in programs-v1.0.csv
  offerings         one node per programs row, as in Experiment 3

Input: reference/CIPCode2020.csv.gz, a gzipped copy of the official NCES file
(https://nces.ed.gov/ipeds/cipcode/Files/CIPCode2020.csv). Values in that file
are Excel-quoted, like ="11.0701".

Full graphs go to .work/ (not committed). The award-level scheme, a sample of
the CIP scheme and a CIP title lookup for the dataset's codes go to output/.
"""

import csv
import gzip
import hashlib
import io
import re
from collections import defaultdict
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, SKOS, XSD

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
REF = HERE / "reference" / "CIPCode2020.csv.gz"
OUT = HERE / "output"
WORK = HERE / ".work"  # generated graphs; not committed

SOURCE_URL = "https://nces.ed.gov/ipeds/cipcode/Files/CIPCode2020.csv"
SOURCE_SHA256 = "6cf0882c1f5beb94981d0a1a72285ab5cf633759f45433fb909afbfb6d6b2657"

SCHEMA = Namespace("https://schema.org/")
KGN = Namespace("https://knowledgegraphnavigator.com/vocab/ipeds#")
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
CIP = Namespace(ID + "cip/")
AWL = Namespace(ID + "awlevel/")
OFFERING = Namespace(ID + "offering/")
SCHEME = Namespace(ID + "scheme/")
CIP2020 = SCHEME["cip2020"]
RETIRED = SCHEME["cip2010-retired"]
AWLEVELS = SCHEME["awlevel"]

ACTIVE = {"No substantive changes", "New", "Moved to"}  # codes valid in CIP 2020
RETIRED_ACTIONS = {"Moved from", "Deleted"}               # CIP 2010 codes, gone in 2020
CODE_RE = re.compile(r"\b\d{2}\.\d{4}\b")
SMALL = {"and", "or", "of", "the", "in", "for", "to", "with", "a", "an", "on", "by"}


def clean(v):
    """Strip Excel quoting: ="11.0701" -> 11.0701."""
    v = (v or "").strip()
    if v.startswith('="') and v.endswith('"'):
        v = v[2:-1]
    return v.strip()


def level(code):
    return {2: "family", 5: "series", 7: "code"}[len(code)]


def parent(code):
    return {5: code[:2], 7: code[:5]}.get(len(code))


def strip_period(title):
    return title[:-1] if title.endswith(".") else title


def display_title(upper):
    """A title-case display label for a family, e.g. 'HEALTH PROFESSIONS AND
    RELATED PROGRAMS' -> 'Health Professions and Related Programs'. Words
    joined by '/' or '-' are cased part by part."""
    def word(w, first):
        if not first and w.lower() in SMALL:
            return w.lower()
        return re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), w)
    return " ".join(word(w, i == 0) for i, w in enumerate(upper.split()))


def read_cip():
    """Rows from the gzipped NCES file, with Excel quoting removed."""
    raw = gzip.decompress(REF.read_bytes())
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8-sig")
    excel_quoted = 0
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        excel_quoted += sum(1 for v in r.values() if (v or "").startswith('="'))
        rows.append({
            "family": clean(r["CIPFamily"]),
            "code": clean(r["CIPCode"]),
            "action": r["Action"].strip(),
            "text_change": r["TextChange"].strip(),
            "title": " ".join(r["CIPTitle"].split()),
            "definition": " ".join(r["CIPDefinition"].split()),
            "crossrefs": r["CrossReferences"].strip(),
            "examples": r["Examples"].strip(),
        })
    meta = {"url": SOURCE_URL, "sha256": sha, "sha256_ok": sha == SOURCE_SHA256,
            "bytes": len(raw), "rows": len(rows), "excel_quoted_values": excel_quoted}
    return rows, meta


def parse_examples(s):
    """'Examples: - A, - B' -> ['A', 'B']."""
    s = re.sub(r"^Examples:\s*", "", s)
    return [p.strip().lstrip("-").strip() for p in re.split(r",\s*-\s", s) if p.strip().lstrip("-").strip()]


def parse_crossrefs(s):
    """'11.0701 - Computer Science., 40.0801 - Physics, General.' -> [(code, title), ...]."""
    out = []
    for m in re.finditer(r"(\d{2}\.\d{4}) - (.*?)(?=, \d{2}\.\d{4} - |$)", s):
        out.append((m.group(1), strip_period(" ".join(m.group(2).split()))))
    return out


def parse_replacement(definition):
    """'Moved from 51.2401 to 01.8001' or 'Deleted, Report under 51.1202' -> target code."""
    m = re.match(r"(?:Moved from \S+ to|Deleted, Report under) (\S+?)\.?$", definition)
    return m.group(1) if m else None


def load_programs():
    rows = []
    with open(DATA / "programs-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "unitid": r["UNITID"], "name": r["institution_name"], "cipcode": r["cipcode"],
                "cip2": r["cip_2digit"], "family": r["cip_family"],
                "level": int(r["awlevel_code"]), "award_level": r["award_level"],
                "completions": int(float(r["completions_total"] or 0)),
            })
    return rows


def award_levels(programs):
    """{code: label} for the award levels the dataset uses, in IPEDS code order."""
    levels = {}
    for r in programs:
        levels.setdefault(r["level"], r["award_level"])
    return dict(sorted(levels.items()))


def new_graph():
    g = Graph()
    for p, ns in [("skos", SKOS), ("dcterms", DCTERMS), ("owl", OWL), ("kgn", KGN), ("cip", CIP),
                  ("awlevel", AWL), ("scheme", SCHEME), ("offering", OFFERING), ("schema", SCHEMA)]:
        g.bind(p, ns)
    return g


def cip_graph(cip_rows, family_display):
    """The CIP 2020 scheme plus the retired-codes scheme."""
    g = new_graph()
    g.add((CIP2020, RDF.type, SKOS.ConceptScheme))
    g.add((CIP2020, SKOS.prefLabel, Literal("Classification of Instructional Programs (CIP) 2020", lang="en")))
    g.add((CIP2020, DCTERMS.source, URIRef(SOURCE_URL)))
    g.add((RETIRED, RDF.type, SKOS.ConceptScheme))
    g.add((RETIRED, SKOS.prefLabel, Literal("CIP 2010 codes moved or deleted in CIP 2020", lang="en")))
    g.add((RETIRED, DCTERMS.source, URIRef(SOURCE_URL)))
    active = {r["code"] for r in cip_rows if r["action"] in ACTIVE}
    titles = {r["code"]: strip_period(r["title"]) for r in cip_rows}
    for r in cip_rows:
        c = CIP[r["code"]]
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.notation, Literal(r["code"])))
        g.add((c, SKOS.prefLabel, Literal(strip_period(r["title"]), lang="en")))
        if r["action"] in RETIRED_ACTIONS:
            g.add((c, SKOS.inScheme, RETIRED))
            g.add((c, OWL.deprecated, Literal(True)))
            g.add((c, SKOS.historyNote, Literal(r["definition"], lang="en")))
            target = parse_replacement(r["definition"])
            if target:
                g.add((c, DCTERMS.isReplacedBy, CIP[target]))
                if r["action"] == "Deleted":
                    match = SKOS.broadMatch  # "report under" a broader 2020 code
                elif titles.get(target) == strip_period(r["title"]):
                    match = SKOS.exactMatch
                else:
                    match = SKOS.closeMatch  # moved, but the title changed
                g.add((c, match, CIP[target]))
            continue
        g.add((c, SKOS.inScheme, CIP2020))
        g.add((c, KGN.cipLevel, Literal(level(r["code"]))))
        g.add((c, KGN.cip2020Action, Literal(r["action"])))
        if r["definition"]:
            g.add((c, SKOS.definition, Literal(r["definition"], lang="en")))
        for ex in parse_examples(r["examples"]):
            g.add((c, SKOS.example, Literal(ex, lang="en")))
        if level(r["code"]) == "family":
            g.add((c, SKOS.topConceptOf, CIP2020))
            g.add((CIP2020, SKOS.hasTopConcept, c))
            if r["code"] in family_display:
                g.add((c, SKOS.altLabel, Literal(family_display[r["code"]], lang="en")))
        else:
            p = CIP[parent(r["code"])]
            g.add((c, SKOS.broader, p))
            g.add((p, SKOS.narrower, c))
        for code, _ in parse_crossrefs(r["crossrefs"]):
            # Only link to codes that are live in CIP 2020; run.py reports the rest
            if code in active:
                g.add((c, SKOS.related, CIP[code]))
    return g


def awlevel_graph(levels):
    g = new_graph()
    g.add((AWLEVELS, RDF.type, SKOS.ConceptScheme))
    g.add((AWLEVELS, SKOS.prefLabel, Literal("IPEDS award levels (AWLEVEL) used in programs-v1.0.csv", lang="en")))
    g.add((AWLEVELS, DCTERMS.source, Literal("NCES IPEDS C2024_A, AWLEVEL")))
    for code, label in levels.items():
        c = AWL[str(code)]
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.inScheme, AWLEVELS))
        g.add((c, SKOS.topConceptOf, AWLEVELS))
        g.add((AWLEVELS, SKOS.hasTopConcept, c))
        g.add((c, SKOS.notation, Literal(str(code))))
        g.add((c, SKOS.prefLabel, Literal(label, lang="en")))
    return g


def offerings_graph(programs):
    """One node per programs row, pointing at a CIP concept and an award-level concept."""
    g = new_graph()
    for r in programs:
        o = OFFERING[f"{r['unitid']}-{r['cipcode']}-{r['level']}"]
        g.add((o, RDF.type, SCHEMA.EducationalOccupationalProgram))
        g.add((o, SCHEMA.provider, URIRef(ID + r["unitid"])))
        g.add((o, KGN.cip, CIP[r["cipcode"]]))
        g.add((o, KGN.awardLevel, AWL[str(r["level"])]))
        g.add((o, KGN.completions, Literal(r["completions"], datatype=XSD.integer)))
    return g


def family_display_labels(cip_rows, programs):
    """Title-case display labels for every family, plus how they compare with
    the dataset's own cip_family labels."""
    ds = {r["cip2"]: r["family"] for r in programs}
    labels, agree, differ = {}, [], []
    for r in cip_rows:
        if level(r["code"]) == "family" and r["action"] in ACTIVE:
            labels[r["code"]] = display_title(strip_period(r["title"]))
            if r["code"] in ds:
                (agree if ds[r["code"]] == labels[r["code"]] else differ).append(r["code"])
    return labels, {"generated": len(labels), "in_dataset": len(ds), "match_dataset": len(agree),
                    "differ": [{"code": c, "generated": labels[c], "dataset": ds[c]} for c in differ]}


def sample_graph(full, root="51.38"):
    """A readable slice of the scheme: one family, one series and its codes."""
    g = new_graph()
    keep = {CIP[root[:2]], CIP[root]} | {CIP[c] for c in [str(s).rsplit("/", 1)[1] for s in full.objects(CIP[root], SKOS.narrower)]}
    for s, p, o in full:
        if s in keep and not (p in (SKOS.narrower, SKOS.related) and o not in keep):
            g.add((s, p, o))
    g.add((CIP2020, RDF.type, SKOS.ConceptScheme))
    return g


def edition_links(cip_rows):
    """For each retired CIP 2010 code: its 2010 parent (by code structure) and
    how it maps to CIP 2020. Codes keep one IRI across editions, as in
    Experiments 2 and 3 (cip:51.2401, not cip2010:51.2401)."""
    titles = {r["code"]: strip_period(r["title"]) for r in cip_rows}
    out = []
    for r in cip_rows:
        if r["action"] not in RETIRED_ACTIONS:
            continue
        target = parse_replacement(r["definition"])
        if r["action"] == "Deleted":
            kind = "broad"
        elif titles.get(target) == strip_period(r["title"]):
            kind = "exact"
        else:
            kind = "close"
        out.append({"old": r["code"], "parent": parent(r["code"]), "new": target, "kind": kind})
    return out


def class_model(cip_rows, programs, disjoint_families=True):
    """The tempting alternative: the CIP hierarchy as rdfs:subClassOf, each
    offering typed with its code, and the 2010-to-2020 moves written the way a
    class model writes "same thing": owl:equivalentClass (only for moves where
    the title did not change). Deleted codes become subclasses of the code they
    are now reported under. Optionally, the families are declared disjoint,
    since every code sits in exactly one family."""
    from rdflib import BNode
    from rdflib.collection import Collection
    from rdflib.namespace import RDFS
    g = new_graph()
    g.bind("rdfs", RDFS)
    for r in cip_rows:
        if r["action"] in ACTIVE:
            c = CIP[r["code"]]
            g.add((c, RDF.type, OWL.Class))
            g.add((c, RDFS.label, Literal(strip_period(r["title"]), lang="en")))
            if parent(r["code"]):
                g.add((c, RDFS.subClassOf, CIP[parent(r["code"])]))
    for e in edition_links(cip_rows):
        old = CIP[e["old"]]
        g.add((old, RDF.type, OWL.Class))
        if e["parent"]:
            g.add((old, RDFS.subClassOf, CIP[e["parent"]]))  # where it sat in CIP 2010
        if e["kind"] == "exact":
            g.add((old, OWL.equivalentClass, CIP[e["new"]]))
        elif e["kind"] == "broad":
            g.add((old, RDFS.subClassOf, CIP[e["new"]]))
    for r in programs:
        o = OFFERING[f"{r['unitid']}-{r['cipcode']}-{r['level']}"]
        g.add((o, RDF.type, SCHEMA.EducationalOccupationalProgram))
        g.add((o, RDF.type, CIP[r["cipcode"]]))
        g.add((o, KGN.completions, Literal(r["completions"], datatype=XSD.integer)))
    if disjoint_families:
        fams = [CIP[r["code"]] for r in cip_rows if level(r["code"]) == "family" and r["action"] in ACTIVE]
        n, members = BNode(), BNode()
        g.add((n, RDF.type, OWL.AllDisjointClasses))
        Collection(g, members, fams)
        g.add((n, OWL.members, members))
    return g


def skos_edition_model(cip_rows, programs):
    """The SKOS counterpart: the same hierarchy as skos:broader, offerings that
    point at a code with kgn:cip, the retired codes in their 2010 positions,
    and the same moves as SKOS mapping links (exactMatch / closeMatch /
    broadMatch). Loaded with the SKOS axioms in ontology/skos-axioms.ttl."""
    g = new_graph()
    g.parse(HERE / "ontology" / "skos-axioms.ttl")
    for r in cip_rows:
        if r["action"] in ACTIVE and parent(r["code"]):
            g.add((CIP[r["code"]], SKOS.broader, CIP[parent(r["code"])]))
    match = {"exact": SKOS.exactMatch, "close": SKOS.closeMatch, "broad": SKOS.broadMatch}
    for e in edition_links(cip_rows):
        if e["parent"]:
            g.add((CIP[e["old"]], SKOS.broader, CIP[e["parent"]]))
        g.add((CIP[e["old"]], match[e["kind"]], CIP[e["new"]]))
    for r in programs:
        o = OFFERING[f"{r['unitid']}-{r['cipcode']}-{r['level']}"]
        g.add((o, KGN.cip, CIP[r["cipcode"]]))
        g.add((o, KGN.completions, Literal(r["completions"], datatype=XSD.integer)))
    return g


def edition_samples(cip_rows, programs, codes=("51.2401", "01.8001", "51.24", "01.80", "51", "01"),
                    offering="204796-01.8001-18"):
    """The Veterinary Medicine slice of both models, for reading."""
    from rdflib.namespace import RDFS
    keep = {CIP[c] for c in codes} | {OFFERING[offering]}
    for name, g in [("vet-as-classes.ttl", class_model(cip_rows, programs, disjoint_families=False)),
                    ("vet-as-skos.ttl", skos_edition_model(cip_rows, programs))]:
        s = new_graph()
        s.bind("rdfs", RDFS)
        for t in g:
            if t[0] in keep and (not isinstance(t[2], URIRef) or t[2] in keep or t[1] == RDF.type):
                s.add(t)
        s.serialize(OUT / "sample" / name, format="turtle")


def build():
    cip_rows, meta = read_cip()
    programs = load_programs()
    fam_labels, fam_check = family_display_labels(cip_rows, programs)
    cip = cip_graph(cip_rows, fam_labels)
    awl = awlevel_graph(award_levels(programs))
    off = offerings_graph(programs)
    WORK.mkdir(exist_ok=True)
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    paths = {"cip": WORK / "cip2020-skos.ttl", "awlevel": OUT / "awlevel-skos.ttl", "offerings": WORK / "offerings.ttl"}
    cip.serialize(paths["cip"], format="turtle")
    awl.serialize(paths["awlevel"], format="turtle")
    off.serialize(paths["offerings"], format="turtle")
    sample_graph(cip).serialize(OUT / "sample" / "cip-51.38-skos.ttl", format="turtle")
    write_titles(cip_rows, programs)
    edition_samples(cip_rows, programs)
    return {"cip_rows": cip_rows, "meta": meta, "programs": programs, "paths": paths,
            "family_labels": fam_labels, "family_label_check": fam_check,
            "graphs": {"cip": cip, "awlevel": awl, "offerings": off}}


def write_titles(cip_rows, programs):
    """output/cip-titles.csv: a CIP 2020 title for each code in the dataset,
    the column programs-v1.0.csv leaves blank."""
    titles = {r["code"]: (strip_period(r["title"]), r["action"]) for r in cip_rows}
    codes = sorted({r["cipcode"] for r in programs})
    with open(OUT / "cip-titles.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cipcode", "cip_title", "cip2020_action"])
        for c in codes:
            t, a = titles.get(c, ("", "not in CIP 2020"))
            w.writerow([c, t, a])


if __name__ == "__main__":
    b = build()
    m = b["meta"]
    print(f"CIP file: {m['rows']:,} rows, {m['bytes']:,} bytes, SHA-256 {'matches' if m['sha256_ok'] else 'DOES NOT MATCH'}")
    for k, g in b["graphs"].items():
        print(f"{k:10} {len(g):7,} triples")
    for k, p in b["paths"].items():
        print(f"{k:10} {p.stat().st_size / 1e6:5.2f} MB  {p.relative_to(HERE)}")
