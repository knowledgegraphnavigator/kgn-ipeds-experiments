"""Build viz/index.html: one fact that expands into its source, survey year
and derivation chain, in each approach. Run after run.py."""

import json
from pathlib import Path

from build import OUT

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    approaches = {k: {key: v[key] for key in ("label", "format", "statements", "overhead", "overhead_per_fact",
                                               "ratio", "graphs", "named_graph_quads", "default_graph_triples")}
                  | {"answers": {q: {"status": a["status"], **({"fields": a["fields"]} if q == "q1" else {})}
                                 for q, a in v["answers"].items()}}
                  for k, v in res["approaches"].items()}
    data = {"engine": res["engine"], "dataset": res["dataset"], "truth": res["truth"],
            "approaches": approaches, "examples": res["examples"], "ratio_check": res["ratio_check"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page) / 1e3:.0f} KB)")


if __name__ == "__main__":
    main()
