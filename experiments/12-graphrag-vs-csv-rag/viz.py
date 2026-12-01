"""Build viz/index.html: the scoreboard by question type, with a drill-down per question.

Run after run.py. Reads output/results.json, output/retrieval.json and gold.json.
"""

import csv
import json
from pathlib import Path

import gold as goldmod
from run import CONDITIONS, LABELS, show

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
VIZ = HERE / "viz"
DATA = HERE.parent.parent / "data"


def chunk_label(cid, names):
    """'programs:131520:05.0101:17' -> 'programs row: Howard University, CIP 05.0101, award level 17'."""
    parts = cid.split("|")[0].split(":")
    name = names.get(parts[1], parts[1]) if len(parts) > 1 else ""
    if parts[0] == "programs" and len(parts) == 4:
        return f"programs row: {name}, CIP {parts[2]}, award level {parts[3]}"
    return f"{parts[0]} row: {name}"


def main():
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    retr = json.loads((OUT / "retrieval.json").read_text(encoding="utf-8"))
    gold = {g["id"]: g for g in json.loads((HERE / "gold.json").read_text(encoding="utf-8"))["gold"]}
    with open(DATA / "institutions-v1.0.csv", newline="", encoding="utf-8") as f:
        names = {r["UNITID"]: r["name"] for r in csv.DictReader(f)}
    with open(DATA / "programs-v1.0.csv", newline="", encoding="utf-8") as f:
        bachelor_rows = sum(1 for r in csv.DictReader(f) if r["awlevel_code"] == "5")  # q06 sums these

    conds = [c for c in CONDITIONS if c in res["conditions"]]
    questions = []
    for q in res["questions"]:
        qid, g = q["id"], gold[q["id"]]
        item = {"id": qid, "type": q["type"], "question": q["question"],
                "gold": show(g["answer"], names), "goldNull": g["answer"] is None, "conds": {}}
        for c in conds:
            r = next(x for x in res["conditions"][c]["results"] if x["id"] == qid)
            d = {"correct": r["correct"], "answer": show(r["answer"], names) if r["answer"] is not None else "null",
                 "failure": r.get("failure"), "notes": r.get("notes")}
            if c == "csv-rag":
                ev = retr["questions"][qid]
                d["retrieval"] = {"needed": ev["evidence_needed"], "retrieved": ev["evidence_retrieved"],
                                  "rows": len(ev["retrieved"]),
                                  "missing": [chunk_label(m, names) for m in ev["evidence_missing"]]}
            else:
                d.update(query=r.get("query"), status=r.get("status"), error=r.get("error"),
                         rowsReturned=r.get("rows_returned"), rowsSample=r.get("rows_sample"))
            item["conds"][c] = d
        questions.append(item)

    data = {"types": goldmod.TYPES, "conditions": [{"key": c, "label": LABELS[c],
                                                    "correct": res["conditions"][c]["correct"],
                                                    "total": res["conditions"][c]["total"]} for c in conds],
            "bachelorRows": bachelor_rows, "questions": questions}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'}")


if __name__ == "__main__":
    main()
