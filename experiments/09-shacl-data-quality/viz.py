"""Build viz/index.html: every node in the graph, colored by its worst result.

Run after run.py.
"""

import json
from pathlib import Path

from rdflib.namespace import RDF

from build import ID, KGN, OUT, SCHEMA, build

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"

SHORT_NAMES = {
    "Arizona State University Campus Immersion": "Arizona State",
    "Auguste Escoffier School of Culinary Arts-Boulder": "Escoffier Boulder",
    "California State University-Fullerton": "Cal State Fullerton",
    "California State University-Northridge": "Cal State Northridge",
    "Connecticut State Community College": "CT State CC",
    "Fond du Lac Tribal and Community College": "Fond du Lac Tribal",
    "Keiser University-Ft Lauderdale": "Keiser Ft Lauderdale",
    "Mayo Clinic College of Medicine and Science": "Mayo Clinic College",
    "Midwestern Baptist Theological Seminary": "Midwestern Baptist",
    "North Carolina A & T State University": "NC A&T",
    "Northern Virginia Community College": "Northern Virginia CC",
    "Ohio State University-Main Campus": "Ohio State",
    "Rose-Hulman Institute of Technology": "Rose-Hulman",
    "Southern New Hampshire University": "SNHU",
    "St. John's University-New York": "St. John's (NY)",
    "Tarrant County College District": "Tarrant County College",
    "University of Phoenix-Arizona": "Univ. of Phoenix",
    "University of Southern California": "USC",
    "University of Washington-Seattle Campus": "UW Seattle",
    "University of Central Florida": "UCF",
    "Chamberlain University-Illinois": "Chamberlain",
    "American Public University System": "American Public Univ.",
    "Western Governors University": "WGU",
    "Touro University California": "Touro California",
    "Ultimate Medical Academy": "Ultimate Medical Acad.",
    "Ivy Tech Community College": "Ivy Tech CC",
    "Los Angeles Film School": "LA Film School",
}


def ids_of(g, *classes):
    return sorted(str(s)[len(ID):] for c in classes for s in g.subjects(RDF.type, SCHEMA[c]))


def node_groups(g, v, res):
    """Every node that isn't an institution, by class, with the results on it.

    A result marks a node when the node is the result's focus node or its
    sh:value (for example, the one offering behind an institution-level
    result). Institution-level results are in res["institutions"]; results on
    shared nodes (CIP terms, vocabulary properties) come from the shapes that
    produced them, which are the same in both views.
    """
    groups = [
        ("offering", "Program offerings", ids_of(g, "EducationalOccupationalProgram")),
        ("price", "Prices and aid amounts",
         ids_of(g, "UnitPriceSpecification", "CompoundPriceSpecification", "MonetaryAmount")),
        ("cip", "CIP terms", ids_of(g, "DefinedTerm")),
        ("vocab", "Vocabulary properties",
         sorted("kgn:" + str(s)[len(str(KGN)):] for s in v.subjects(KGN.datasetColumn, None))),
    ]
    sev = {s["id"]: s["severity"] for s in res["shapes"]}
    shared = {"cip": ("CipTitle", None), "vocab": ("FieldLabelVerified", res["verify_properties"])}
    out = []
    for key, label, ids in groups:
        index = {n: i for i, n in enumerate(ids)}
        hits = {"final": {}, "before": {}}
        for view in hits:
            for inst in res["institutions"]:
                for r in inst[view]:
                    for n in {r["focus"], r["value"]}:
                        if n in index:
                            hits[view].setdefault(index[n], []).append([r["shape"], r["severity"]])
            if key in shared:
                shape, nodes = shared[key]
                for n in (nodes if nodes is not None else ids):
                    hits[view].setdefault(index[n], []).append([shape, sev[shape]])
        names = {i: ids[i] for view in hits for i in hits[view]}
        out.append({"key": key, "label": label, "count": len(ids), "hits": hits, "names": names})
    return out


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    g, v = build()
    stratum = {str(s)[len(ID):]: str(g.value(s, KGN.stratumId)) for s in g.subjects(RDF.type, SCHEMA.CollegeOrUniversity)}
    insts = [{**i, "short": SHORT_NAMES.get(i["name"], i["name"]), "stratum_id": stratum[i["unitid"]]}
             for i in res["institutions"]]
    insts.sort(key=lambda i: (i["stratum_id"], i["name"]))
    shapes = [{k: s[k] for k in ("id", "label", "comment", "file", "severity", "kind", "strict_draft", "relaxes",
                                 "known_gap", "final", "before")} for s in res["shapes"]]
    data = {"institutions": insts, "groups": node_groups(g, v, res), "shapes": shapes, "totals": res["totals"],
            "graph": res["graph"], "mutations": res["mutations"], "engine": res["engine"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page) / 1000:.0f} KB)")


if __name__ == "__main__":
    main()
