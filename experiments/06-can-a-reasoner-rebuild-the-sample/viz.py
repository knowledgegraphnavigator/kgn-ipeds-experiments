"""Build viz/index.html: strata and institutions, asserted vs. inferred memberships.

Run after run.py.
"""

import json
from pathlib import Path

from build import OUT, sparql_filter
from run import select_query

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"

# Short names for the graph labels (full names are in the tooltips and table)
SHORT = {
    "104151": "ASU Campus Immersion", "132903": "Central Florida", "204796": "Ohio State",
    "236948": "U. of Washington", "486840": "Kennesaw State", "110565": "Cal State Fullerton",
    "230737": "Utah Valley", "110608": "Cal State Northridge", "190594": "CUNY Hunter",
    "193900": "NYU", "123961": "USC", "135081": "Keiser (Ft Lauderdale)", "195809": "St. John's (NY)",
    "130697": "Wesleyan", "211291": "Bucknell", "233374": "U. of Richmond", "152567": "Trine",
    "195173": "St. Francis College", "230038": "BYU", "144740": "DePaul", "223232": "Baylor",
    "178208": "Midwestern Baptist Sem.", "484613": "U. of Phoenix", "449339": "American Public U.",
    "242972": "NUC University", "454810": "Escoffier (Boulder)", "150987": "Ivy Tech",
    "232946": "Northern Virginia CC", "228547": "Tarrant County College", "129367": "CT State CC",
    "441371": "Ultimate Medical Acad.", "199102": "NC A&T", "131520": "Howard",
    "380368": "Fond du Lac Tribal", "122755": "San Jose State", "113856": "East LA College",
    "173957": "Mayo Clinic College", "459736": "Touro California", "433387": "WGU", "183026": "SNHU",
    "454227": "Chamberlain", "455196": "Jersey College", "152318": "Rose-Hulman",
    "436429": "LA Film School", "113193": "Cuesta College",
}

STRATUM_SHORT = {
    "S01": "Public R1", "S02": "Public R2", "S03": "Public regional", "S04": "Private R1",
    "S05": "Private doctoral/master's", "S06": "Liberal arts", "S07": "Small baccalaureate",
    "S08": "Religious, campus-based", "S09": "Faith special focus", "S10": "For-profit online",
    "S11": "For-profit campus", "S12": "For-profit 2yr", "S13": "Public 2yr", "S14": "Private 2yr",
    "S15": "HBCU public", "S16": "HBCU private", "S17": "Tribal college", "S18": "HSI proxy 4yr",
    "S19": "HSI proxy 2yr", "S20": "Graduate-only", "S21": "Online nonprofit/public",
    "S22": "Nursing special focus", "S23": "Health 2yr", "S24": "Engineering special focus",
    "S25": "Arts special focus", "S26": "Rural public 2yr",
}


def edges(strata_rows):
    return [[s["id"], u] for s in strata_rows for u in s["inferred"]]


def table(strata_rows):
    return [{"id": s["id"], "asserted": s["asserted"], "inferred": s["inferred"],
             "extras": [[x["unitid"], x["why"]["type"] if x["why"] else None, x["why"]["text"] if x["why"] else None]
                        for x in s["extras"]],
             "misses": [[x["unitid"], x["why"]["type"] if x["why"] else None, x["why"]["text"] if x["why"] else None]
                        for x in s["misses"]]}
            for s in strata_rows]


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    e = res["engines"]
    variants = [
        {"key": "defs", "kind": "owl", "label": "OWL definitions",
         "engine": f"HermiT {e['hermit']} and Pellet {e['pellet']} (identical results)", "rows": res["defs"]},
        {"key": "ordered", "kind": "owl", "label": "OWL + “not an earlier stratum”",
         "engine": f"Pellet {e['pellet']}; HermiT {e['hermit']} agrees", "rows": res["ordered"]["functional"]},
        {"key": "closed", "kind": "owl", "label": "… + “no affiliation” stated",
         "engine": f"Pellet {e['pellet']}", "rows": res["ordered"]["closed_affiliation"]},
        {"key": "sparql", "kind": "sparql", "label": "SPARQL selection, as written",
         "engine": f"rdflib {e['rdflib']}, over HermiT's classes",
         "rows": res["selection"]["as_written"]["strata"]},
        {"key": "sparql-s05", "kind": "sparql", "label": "SPARQL + S05 campus filter",
         "engine": f"rdflib {e['rdflib']}, over HermiT's classes",
         "rows": res["selection"]["s05_campus"]["strata"]},
    ]
    data = {
        "institutions": [{**i, "short": SHORT[i["unitid"]]} for i in res["institutions"]],
        "strata": [{**s, "short": STRATUM_SHORT[s["id"]], "sparql": sparql_filter(s["id"])} for s in res["strata"]],
        "variants": [{"key": v["key"], "kind": v["kind"], "label": v["label"], "engine": v["engine"],
                      "edges": edges(v["rows"]), "table": table(v["rows"])} for v in variants],
        "subsumptions": res["subsumptions"],
        "probe": res["one_per_region_probe"],
        "s05_cutoff": res["s05_cutoff"],
        "selection_scores": {k: v["score"] for k, v in res["selection"].items()},
        "select_query": select_query("S03", True, False, False),
        "engines": e,
    }
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
