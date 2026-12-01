"""Build viz/index.html: local identifiers on the left, global entities on the right.

Run after run.py.
"""

import json
from pathlib import Path

from build import OUT, STATUS_ORDER

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    doc = json.loads((OUT / "linked-graph.jsonld").read_text(encoding="utf-8"))
    nodes = {n["@id"]: n for n in doc["@graph"]}
    insts = []
    for r in res["institutions"]:
        node = nodes[f"ipeds:{r['unitid']}"]
        snippet = {"@context": "(see output/linked-graph.jsonld)", **{k: v for k, v in node.items()}}
        insts.append({**r, "jsonld": json.dumps(snippet, indent=2, ensure_ascii=False)})
    baseline = {}
    for name, b in res["baseline"].items():
        baseline[name] = {"candidates": b["candidates"], "outcomes": b["outcomes"],
                          "rows": {x["unitid"]: {k: x[k] for k in ("best_qid", "best_label", "best_score", "second_label",
                                                                   "second_score", "tie", "best_is_id_match", "truth")}
                                   for x in b["rows"]}}
    data = {"snapshot": res["snapshot"], "engines": res["engines"], "status_order": STATUS_ORDER,
            "status_labels": res["status_labels"], "status_counts": res["status_counts"],
            "graph": res["graph"], "owl": res["owl_test"], "pairs": res["pairs"], "p856": res["p856"],
            "institutions": insts, "baseline": baseline}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'}")


if __name__ == "__main__":
    main()
