"""Build viz/index.html: a zoomable sunburst of CIP 2020 (family > series >
code) sized by 2023-24 completions, with concept details and the checks.

Run after run.py (it reads output/results.json).
"""

import json
from collections import defaultdict
from pathlib import Path

from build import ACTIVE, award_levels, level, load_programs, parse_crossrefs, parse_examples, read_cip, strip_period, display_title

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
VIZ = HERE / "viz"


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    cip_rows, _ = read_cip()
    programs = load_programs()
    by = {r["code"]: r for r in cip_rows if r["action"] in ACTIVE}
    agg = defaultdict(lambda: {"v": 0, "o": 0, "s": set(), "a": defaultdict(lambda: [0, 0])})
    for p in programs:
        for key in (p["cipcode"], p["cipcode"][:5], p["cip2"]):
            a = agg[key]
            a["v"] += p["completions"]
            a["o"] += 1
            a["s"].add(p["unitid"])
            a["a"][p["level"]][0] += 1
            a["a"][p["level"]][1] += p["completions"]
    nodes = {}
    for code in sorted(agg):
        r, a = by[code], agg[code]
        n = {"t": strip_period(r["title"]), "v": a["v"], "o": a["o"], "s": len(a["s"]),
             "a": {str(k): v for k, v in sorted(a["a"].items())}}
        lv = level(code)
        if lv == "family":
            n["dl"] = display_title(strip_period(r["title"]))
            n["d"] = r["definition"]
        if lv == "code":
            n["d"] = r["definition"]
            n["r"] = [c for c, _ in parse_crossrefs(r["crossrefs"]) if c in by]
            n["x"] = parse_examples(r["examples"])
        nodes[code] = n
    # Titles for cross-referenced codes outside the dataset
    extra = {c: strip_period(by[c]["title"]) for n in nodes.values() for c in n.get("r", []) if c not in nodes}
    integ = [{"label": i["label"], "count": i["count"], "ok": i["ok"]} for i in res["integrity"]]
    sc, j, ov = res["source_checks"], res["join"], res["owl_vs_skos"]
    data = {
        "nodes": nodes, "extra": extra,
        "levels": {str(k): v for k, v in award_levels(programs).items()},
        "integrity": integ,
        "shared": next(i for i in res["integrity"] if i["check"] == "preflabel-shared"),
        "source": {"actions": sc["actions"], "refs": sc["crossrefs"]["refs"],
                   "to_missing": len(sc["crossrefs"]["to_codes_not_in_file"]),
                   "to_retired": len(sc["crossrefs"]["to_retired_codes"]),
                   "related": sc["crossrefs"]["linked_as_skos_related"],
                   "cross_family": sc["moves"]["cross_family_by_route"]},
        "scheme": res["scheme"], "concepts": sc["concepts"]["active"],
        "join": {"codes": j["codes"], "found": j["found_active"], "missing": len(j["missing"]),
                 "retired": len(j["retired"]), "zero": j["zero_completion_offerings"],
                 "total": j["completions_total"], "offerings": len(programs)},
        "owl": {"skos51": ov["skos_model"]["family_51"], "owl51": ov["class_model"]["family_51"],
                "skos_two": len(ov["skos_model"]["offerings_in_two_families"]),
                "owl_two": len(ov["class_model"]["offerings_in_two_families"]),
                "owl_two_rows": ov["class_model"]["offerings_in_two_families"],
                "inconsistent": ov["class_model_disjoint"]["inconsistencies"],
                "skos_errors": ov["skos_model"]["errors"],
                "example_types": ov["class_model"]["example"]["types"]},
        "query": (HERE / "queries" / "family-51-offerings.rq").read_text().split("\n\n", 1)[1].strip(),
    }
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page) / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
