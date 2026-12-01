"""Build viz/index.html: the similarity network for each variant.

Run after run.py. Node positions are computed here with networkx's spring
layout (Fruchterman-Reingold) and a fixed seed, then embedded, so the page
needs no physics library and draws the same picture every time.
"""

import json
import math
from pathlib import Path

import networkx as nx

from build import GROUP_ORDER, OUT, SEED

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"


def layout(ids, edges):
    """Spring layout on the kNN graph (square-root weights soften the pull of the
    strongest pairs so dense clusters stay readable), rotated so its long axis
    runs left to right, then scaled to 0..1."""
    g = nx.Graph()
    g.add_nodes_from(ids)
    for a, b, w in edges:
        g.add_edge(a, b, weight=math.sqrt(w))
    pos = nx.spring_layout(g, weight="weight", k=0.3, seed=SEED, iterations=300)
    mx = sum(p[0] for p in pos.values()) / len(pos)
    my = sum(p[1] for p in pos.values()) / len(pos)
    sxx = sum((p[0] - mx) ** 2 for p in pos.values())
    syy = sum((p[1] - my) ** 2 for p in pos.values())
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pos.values())
    t = -0.5 * math.atan2(2 * sxy, sxx - syy)
    rot = {u: ((p[0] - mx) * math.cos(t) - (p[1] - my) * math.sin(t),
               (p[0] - mx) * math.sin(t) + (p[1] - my) * math.cos(t)) for u, p in pos.items()}
    pos = rot
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    nx_ = lambda v, lo, hi: round((v - lo) / (hi - lo), 4) if hi > lo else 0.5
    return {u: [nx_(pos[u][0], min(xs), max(xs)), nx_(pos[u][1], min(ys), max(ys))] for u in ids}


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    ids = list(res["institutions"])
    variants = {}
    for v, r in res["variants"].items():
        variants[v] = {k: r[k] for k in ("label", "short", "metric", "edges", "partition", "communities", "scores",
                                         "stability", "neighbors", "anchors", "graph", "outside_plurality")}
        variants[v]["pos"] = layout(ids, r["edges"])
    data = {"meta": res["meta"], "institutions": res["institutions"], "programs": res["programs_offered"],
            "groups": GROUP_ORDER, "variants": variants, "features": res["features"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
