"""Experiment 11: Do Program Portfolios Recover the Carnegie Classes?

Builds the institution-to-CIP bipartite graph from programs-v1.0.csv in four
variants, projects each onto an institution-to-institution similarity graph,
and loads the same data into a Kuzu property graph so the projection can also
be written as one Cypher query.

Variants (the first is the main one; see README for why):

  levels       6-digit CIP code x award level, offered = 1. This is how IPEDS
               counts programs: a bachelor's and a master's in the same CIP
               code are two programs. Similarity: Jaccard (programs both
               schools offer / programs either school offers).
  presence     6-digit CIP code, award levels collapsed, offered = 1. Jaccard.
               Subject only: "does this school teach nursing at any level?"
  completions  6-digit CIP code, award levels collapsed, weight = completions
               in 2023-24. Similarity: cosine. Big programs count for more.
  family       2-digit CIP family, weight = completions. Cosine. A coarse
               "what does this school mostly teach" view.

Everything is deterministic: rows and nodes are sorted, and the only random
step (Louvain, in run.py) takes a fixed seed.
"""

import csv
import math
import shutil
from collections import defaultdict
from pathlib import Path

import networkx as nx

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"  # generated graphs and the Kuzu database; not committed
REF = HERE / "reference"

K = 5  # each school links to its 5 most similar schools (kNN graph, union of directions)
SEED = 11  # Louvain seed for the reported partition (stability is checked over many seeds)

VARIANTS = {
    "levels": {"label": "Programs offered (6-digit CIP x award level), Jaccard",
               "short": "Offered, CIP x level", "metric": "jaccard"},
    "presence": {"label": "Programs offered (6-digit CIP, levels collapsed), Jaccard",
                 "short": "Offered, CIP only", "metric": "jaccard"},
    "completions": {"label": "Completions (6-digit CIP, levels collapsed), cosine",
                    "short": "Completions, CIP", "metric": "cosine"},
    "family": {"label": "Completions by 2-digit CIP family, cosine",
               "short": "Completions, family", "metric": "cosine"},
}
MAIN = "levels"

# Carnegie 2021 basic codes grouped into the classification's own top-level
# families. Single-member basic classes can't be recovered by any clustering,
# so the grouped version is the fairer comparison; both are reported.
def carnegie_group(code):
    c = int(code)
    if 1 <= c <= 9 or c == 14:
        return "Associate's"
    if 10 <= c <= 13:
        return "Special focus 2-year"
    if 15 <= c <= 17:
        return "Doctoral"
    if 18 <= c <= 20:
        return "Master's"
    if 21 <= c <= 23:
        return "Baccalaureate"
    if 24 <= c <= 32:
        return "Special focus 4-year"
    if c == 33:
        return "Tribal"
    raise ValueError(code)


GROUP_ORDER = ["Doctoral", "Master's", "Baccalaureate", "Associate's",
               "Special focus 4-year", "Special focus 2-year", "Tribal"]

SHORT = {
    "Arizona State University Campus Immersion": "Arizona State",
    "University of Central Florida": "UCF",
    "Ohio State University-Main Campus": "Ohio State",
    "University of Washington-Seattle Campus": "U of Washington",
    "Kennesaw State University": "Kennesaw State",
    "California State University-Fullerton": "Cal State Fullerton",
    "Utah Valley University": "Utah Valley",
    "California State University-Northridge": "Cal State Northridge",
    "CUNY Hunter College": "Hunter College",
    "New York University": "NYU",
    "University of Southern California": "USC",
    "Keiser University-Ft Lauderdale": "Keiser",
    "St. John's University-New York": "St. John's",
    "Wesleyan University": "Wesleyan",
    "Bucknell University": "Bucknell",
    "University of Richmond": "Richmond",
    "Trine University": "Trine",
    "St. Francis College": "St. Francis",
    "Brigham Young University": "BYU",
    "DePaul University": "DePaul",
    "Baylor University": "Baylor",
    "Midwestern Baptist Theological Seminary": "Midwestern Baptist",
    "University of Phoenix-Arizona": "U of Phoenix",
    "American Public University System": "APUS",
    "NUC University": "NUC University",
    "Auguste Escoffier School of Culinary Arts-Boulder": "Escoffier",
    "Ivy Tech Community College": "Ivy Tech",
    "Northern Virginia Community College": "NOVA",
    "Tarrant County College District": "Tarrant County",
    "Connecticut State Community College": "CT State",
    "Ultimate Medical Academy": "Ultimate Medical",
    "North Carolina A & T State University": "NC A&T",
    "Howard University": "Howard",
    "Fond du Lac Tribal and Community College": "Fond du Lac",
    "San Jose State University": "San Jose State",
    "East Los Angeles College": "East LA College",
    "Mayo Clinic College of Medicine and Science": "Mayo Clinic",
    "Touro University California": "Touro California",
    "Western Governors University": "WGU",
    "Southern New Hampshire University": "SNHU",
    "Chamberlain University-Illinois": "Chamberlain",
    "Jersey College": "Jersey College",
    "Rose-Hulman Institute of Technology": "Rose-Hulman",
    "Los Angeles Film School": "LA Film School",
    "Cuesta College": "Cuesta",
}


def load_institutions():
    out = {}
    with open(DATA / "institutions-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[r["UNITID"]] = {
                "unitid": r["UNITID"], "name": r["name"], "short": SHORT[r["name"]],
                "carnegie_code": int(r["carnegie_basic_2021_code"]),
                "carnegie": r["carnegie_basic_2021"],
                "group": carnegie_group(r["carnegie_basic_2021_code"]),
                "stratum_id": r["stratum_id"], "stratum": r["stratum"],
                "sector": r["sector"], "state": r["state"],
            }
    return dict(sorted(out.items()))


def load_programs():
    """One dict per programs row (UNITID x CIP code x award level)."""
    rows = []
    with open(DATA / "programs-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"unitid": r["UNITID"], "cipcode": r["cipcode"], "cip2": r["cip_2digit"],
                         "family": r["cip_family"], "level": int(r["awlevel_code"]),
                         "award_level": r["award_level"], "completions": int(r["completions_total"] or 0)})
    rows.sort(key=lambda r: (r["unitid"], r["cipcode"], r["level"]))
    return rows


def cip_titles():
    with open(REF / "cip2020-titles.csv", newline="", encoding="utf-8") as f:
        return {r["cipcode"]: r["title"] for r in csv.DictReader(f)}


def bipartite(rows, variant):
    """{unitid: {feature: weight}}: the institution side of the bipartite graph."""
    vec = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if variant == "presence":
            vec[r["unitid"]][r["cipcode"]] = 1.0
        elif variant == "levels":
            vec[r["unitid"]][f"{r['cipcode']}|{r['level']}"] = 1.0
        elif variant == "completions":
            vec[r["unitid"]][r["cipcode"]] += r["completions"]
        elif variant == "family":
            vec[r["unitid"]][r["cip2"]] += r["completions"]
    # drop zero weights (programs offered with no completers in 2023-24)
    return {u: {k: w for k, w in sorted(v.items()) if w > 0} for u, v in sorted(vec.items())}


def similarity(vectors, metric):
    """{(a, b): sim} for every unordered pair a < b."""
    ids = sorted(vectors)
    norm = {u: math.sqrt(sum(w * w for w in vectors[u].values())) for u in ids}
    sim = {}
    for i, a in enumerate(ids):
        va = vectors[a]
        for b in ids[i + 1:]:
            vb = vectors[b]
            if metric == "jaccard":
                shared = len(va.keys() & vb.keys())
                union = len(va) + len(vb) - shared
                sim[(a, b)] = shared / union if union else 0.0
            else:
                dot = sum(w * vb[k] for k, w in va.items() if k in vb)
                sim[(a, b)] = dot / (norm[a] * norm[b]) if norm[a] and norm[b] else 0.0
    return sim


def get(sim, a, b):
    return sim[(a, b)] if a < b else sim[(b, a)]


def knn_graph(ids, sim, k=K):
    """Keep each school's k most similar schools (ties broken by UNITID); union of both directions."""
    g = nx.Graph()
    g.add_nodes_from(sorted(ids))
    for a in sorted(ids):
        ranked = sorted((b for b in ids if b != a), key=lambda b: (-get(sim, a, b), b))
        for b in ranked[:k]:
            s = get(sim, a, b)
            if s > 0:
                g.add_edge(min(a, b), max(a, b), weight=s)
    return g


def threshold_graph(ids, sim, t):
    g = nx.Graph()
    g.add_nodes_from(sorted(ids))
    for (a, b), s in sorted(sim.items()):
        if s >= t:
            g.add_edge(a, b, weight=s)
    return g


def kuzu_db(rows, insts):
    """Property graph: (:Institution)-[:CONFERRED {awardLevelCode, completions}]->(:Cip), one edge per row."""
    import kuzu
    db_path = WORK / "kuzu"
    if db_path.exists():
        shutil.rmtree(db_path) if db_path.is_dir() else db_path.unlink()
    WORK.mkdir(exist_ok=True)
    inst_csv, cip_csv, edge_csv = WORK / "inst.csv", WORK / "cip.csv", WORK / "conferred.csv"
    with open(inst_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for u, i in insts.items():
            w.writerow([u, i["name"], i["carnegie_code"]])
    with open(cip_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for c in sorted({r["cipcode"] for r in rows}):
            w.writerow([c])
    with open(edge_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for r in rows:
            w.writerow([r["unitid"], r["cipcode"], r["level"], r["completions"]])
    db = kuzu.Database(str(db_path))
    con = kuzu.Connection(db)
    con.execute("CREATE NODE TABLE Institution(unitid STRING, name STRING, carnegie INT64, PRIMARY KEY(unitid))")
    con.execute("CREATE NODE TABLE Cip(code STRING, PRIMARY KEY(code))")
    con.execute("CREATE REL TABLE CONFERRED(FROM Institution TO Cip, awardLevelCode INT64, completions INT64)")
    con.execute(f"COPY Institution FROM '{inst_csv.as_posix()}' (header=false)")
    con.execute(f"COPY Cip FROM '{cip_csv.as_posix()}' (header=false)")
    con.execute(f"COPY CONFERRED FROM '{edge_csv.as_posix()}' (header=false)")
    return db, con


def main():
    insts, rows = load_institutions(), load_programs()
    print(f"{len(insts)} institutions, {len(rows):,} program rows, "
          f"{len({r['cipcode'] for r in rows}):,} distinct 6-digit CIP codes")
    WORK.mkdir(exist_ok=True)
    for v, spec in VARIANTS.items():
        vec = bipartite(rows, v)
        feats = {k for d in vec.values() for k in d}
        edges = sum(len(d) for d in vec.values())
        sim = similarity(vec, spec["metric"])
        g = knn_graph(list(insts), sim)
        with open(WORK / f"similarity-{v}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["unitid_a", "unitid_b", spec["metric"]])
            for (a, b), s in sorted(sim.items()):
                w.writerow([a, b, f"{s:.6f}"])
        print(f"{v:12s} bipartite: {len(vec)} schools x {len(feats):,} features, {edges:,} edges; "
              f"kNN graph (k={K}): {g.number_of_edges()} edges")
    kuzu_db(rows, insts)
    print(f"Kuzu property graph and similarity CSVs written to {WORK}")


if __name__ == "__main__":
    main()
