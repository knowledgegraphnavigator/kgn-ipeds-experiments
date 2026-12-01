"""Experiment 12: the 20 benchmark questions and their gold answers.

Every gold answer is computed here from the CSVs in ../../data with plain
Python (no graph, no SQL), so the answer key does not depend on either store.

For each question this script also computes:
  evidence     the CSV rows a correct answer depends on, as retriever chunk ids
               ("a|b" means either row is enough)
               (used by run.py to report whether the CSV retriever found them)
  distractors  plausible wrong answers with the mistake that produces them
               (used by run.py to label failures: wrong field, misread code,
               wrong join)

Writes questions.json (what the answerers see) and gold.json (what only the
scorer sees).

Usage:
    python gold.py
"""

import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"

TYPES = {
    "lookup": "Single lookup",
    "filter": "Filter",
    "aggregate": "Aggregate",
    "multihop": "Multi-hop join",
    "comparison": "Comparison",
    "missing": "Negation / missing data",
    "unit": "Unit / percent trap",
    "award_cip": "Award-level / CIP trap",
}


def read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(s):
    s = (s or "").strip()
    return float(s) if s else None


class D:
    """All CSVs, keyed for lookup."""

    def __init__(self):
        self.inst = {r["UNITID"]: r for r in read("institutions")}
        self.cost = {r["UNITID"]: r for r in read("cost-aid")}
        self.adm = {r["UNITID"]: r for r in read("admissions-enrollment")}
        self.off = {r["UNITID"]: r for r in read("offerings")}
        self.out = {r["UNITID"]: r for r in read("outcomes")}
        self.prog = read("programs")
        self.by_name = {r["name"]: u for u, r in self.inst.items()}

    def u(self, name):
        return self.by_name[name]

    def completions(self, pred):
        return sum(int(float(r["completions_total"] or 0)) for r in self.prog if pred(r))

    def prog_ids(self, pred):
        return [f"programs:{r['UNITID']}:{r['cipcode']}:{r['awlevel_code']}" for r in self.prog if pred(r)]


def chunk(stem, unitid):
    return f"{stem}:{unitid}"


def entity(d, unitid):
    return {"unitid": unitid, "name": d.inst[unitid]["name"]}


def entities(d, unitids):
    return sorted((entity(d, u) for u in unitids), key=lambda e: e["name"])


# ---------------------------------------------------------------------------
# The questions. Each returns (gold, evidence, distractors).
# answer_type: number | entity | entity_list
# tolerance: absolute, applied to number answers
# ---------------------------------------------------------------------------

Q = []


def q(qid, qtype, text, answer_type, answer_format, tolerance=None, unit=None):
    def wrap(fn):
        Q.append({"id": qid, "type": qtype, "question": text, "answer_type": answer_type,
                  "answer_format": answer_format, "tolerance": tolerance, "unit": unit, "fn": fn})
        return fn
    return wrap


NUM_FMT = "a single number (no units, no thousands separators), or null if the data does not contain it"
ENT_FMT = "the institution's name exactly as it appears in the data, or null if the data does not contain it"
LIST_FMT = "a JSON array of institution names exactly as they appear in the data (empty array if none)"


@q("q01", "lookup",
   "What were the published undergraduate tuition and required fees for in-state students at "
   "Ohio State University-Main Campus for the 2024-25 academic year, in US dollars?",
   "number", NUM_FMT, 0.5, "USD")
def _(d):
    u = d.u("Ohio State University-Main Campus")
    c = d.cost[u]
    return num(c["ug_tuition_fees_in_state"]), [chunk("cost-aid", u)], [
        (num(c["ug_tuition_in_state"]), "wrong field", "tuition only, without required fees"),
        (num(c["ug_tuition_fees_out_of_state"]), "wrong field", "out-of-state charge"),
        (num(c["grad_tuition_in_state"]), "wrong field", "graduate tuition"),
    ]


@q("q02", "lookup",
   "What was the full-time first-year retention rate at Howard University, as a percent?",
   "number", NUM_FMT, 0.05, "percent")
def _(d):
    u = d.u("Howard University")
    a = d.adm[u]
    # the rate is in two files; either row is enough ("a|b" = any of)
    return num(a["retention_rate_ft_pct"]), [chunk("admissions-enrollment", u) + "|" + chunk("outcomes", u)], [
        (num(a["retention_rate_pt_pct"]), "wrong field", "part-time retention rate"),
        (num(a["retention_rate_ft_pct"]) / 100, "misread code", "rate given as a fraction, not a percent"),
    ]


@q("q03", "lookup",
   "What is the student-to-faculty ratio reported for University of Phoenix-Arizona? "
   "Give the number of students per one faculty member.",
   "number", NUM_FMT, 0.5, "students per faculty")
def _(d):
    u = d.u("University of Phoenix-Arizona")
    return num(d.adm[u]["student_faculty_ratio"]), [chunk("admissions-enrollment", u)], []


@q("q04", "filter",
   "Which institutions in the dataset are located in Utah?",
   "entity_list", LIST_FMT)
def _(d):
    us = [u for u, r in d.inst.items() if r["state"] == "UT"]
    return entities(d, us), [chunk("institutions", u) for u in us], []


@q("q05", "filter",
   "Which institutions had at least 90% of all their fall 2024 students (undergraduate and graduate "
   "combined) enrolled exclusively in distance education?",
   "entity_list", LIST_FMT)
def _(d):
    us = [u for u, r in d.adm.items() if (num(r["de_all_online_share_pct"]) or 0) >= 90]
    ug = [u for u, r in d.adm.items() if (num(r["de_ug_online_share_pct"]) or 0) >= 90]
    some = [u for u, r in d.adm.items() if r["de_all_some"] and r["enroll_total"] and
            (num(r["de_all_exclusively"]) or 0) + (num(r["de_all_some"]) or 0) >= 0.9 * num(r["enroll_total"])]
    dis = []
    if set(ug) != set(us):
        dis.append((entities(d, ug), "wrong field", "undergraduate online share instead of all students"))
    if set(some) != set(us):
        dis.append((entities(d, some), "wrong field", "counted students with some distance courses too"))
    return entities(d, us), [chunk("admissions-enrollment", u) for u in us], dis


@q("q06", "aggregate",
   "How many bachelor's degrees (first majors, all fields) were conferred in total across all "
   "institutions in the dataset in 2023-24?",
   "number", NUM_FMT, 0.5, "degrees")
def _(d):
    g = d.completions(lambda r: r["awlevel_code"] == "5")
    return g, [], [
        (d.completions(lambda r: True), "misread code", "all award levels summed, not just bachelor's"),
        (sum(1 for r in d.prog if r["awlevel_code"] == "5"), "wrong field", "counted bachelor's program rows, not completions"),
    ]


@q("q07", "aggregate",
   "How many institutions in the dataset are open-admission institutions?",
   "number", NUM_FMT, 0.5, "institutions")
def _(d):
    us = [u for u, r in d.adm.items() if r["open_admission"] == "Yes"]
    blank_rate = [u for u, r in d.adm.items() if not r["admit_rate_pct"]]
    dis = []
    if len(blank_rate) != len(us):
        dis.append((len(blank_rate), "wrong field", "counted institutions with no admit rate"))
    return len(us), [chunk("admissions-enrollment", u) for u in us], dis


@q("q08", "multihop",
   "Among institutions that offer at least one master's degree program in the Health Professions CIP "
   "family (CIP 51) completely via distance education, which institution has the highest graduation rate "
   "within 150% of normal time for its 4-year cohort (all students)?",
   "entity", ENT_FMT)
def _(d):
    us = {r["UNITID"] for r in d.prog if r["cip_2digit"] == "51" and r["awlevel_code"] == "7"
          and int(r["programs_offered_fully_distance"] or 0) > 0}
    rated = [(num(d.out[u]["gr4_rate_150_all_pct"]), u) for u in us if d.out[u]["gr4_rate_150_all_pct"]]
    g = max(rated)[1]
    # same question without the online-master's condition: the highest rate overall
    allr = [(num(r["gr4_rate_150_all_pct"]), u) for u, r in d.out.items() if r["gr4_rate_150_all_pct"]]
    dis = []
    if max(allr)[1] != g:
        dis.append((entity(d, max(allr)[1]), "wrong join", "highest rate overall, program condition dropped"))
    gr2 = [(num(d.out[u]["grad_rate_150_overall_pct"]), u) for u in us if d.out[u]["grad_rate_150_overall_pct"]]
    if max(gr2)[1] != g:
        dis.append((entity(d, max(gr2)[1]), "wrong field", "overall 150% rate (2-year or 4-year cohort)"))
    ev = [chunk("outcomes", u) for u in us] + d.prog_ids(
        lambda r: r["UNITID"] in us and r["cip_2digit"] == "51" and r["awlevel_code"] == "7"
        and int(r["programs_offered_fully_distance"] or 0) > 0)
    return entity(d, g), ev, dis


@q("q09", "multihop",
   "How many bachelor's degrees in CIP 11.0701 (Computer Science) did the institution with the largest "
   "fall 2024 total enrollment confer in 2023-24?",
   "number", NUM_FMT, 0.5, "degrees")
def _(d):
    u = max(d.adm, key=lambda x: num(d.adm[x]["enroll_total"]) or 0)
    g = d.completions(lambda r: r["UNITID"] == u and r["cipcode"] == "11.0701" and r["awlevel_code"] == "5")
    ug = max(d.adm, key=lambda x: num(d.adm[x]["enroll_ug"]) or 0)
    dis = [(d.completions(lambda r: r["UNITID"] == u and r["cipcode"] == "11.0701"), "misread code",
            "all award levels in 11.0701")]
    if ug != u:
        dis.append((d.completions(lambda r: r["UNITID"] == ug and r["cipcode"] == "11.0701" and r["awlevel_code"] == "5"),
                    "wrong field", "largest undergraduate enrollment instead of total"))
    return g, [chunk("admissions-enrollment", u)] + d.prog_ids(
        lambda r: r["UNITID"] == u and r["cipcode"] == "11.0701" and r["awlevel_code"] == "5"), dis


@q("q10", "multihop",
   "Among institutions that report a religious affiliation, which one conferred the most master's degrees "
   "(all fields combined) in 2023-24?",
   "entity", ENT_FMT)
def _(d):
    rel = [u for u, r in d.inst.items() if r["religious_affiliation_code"]]
    tot = {u: d.completions(lambda r, u=u: r["UNITID"] == u and r["awlevel_code"] == "7") for u in rel}
    g = max(tot, key=tot.get)
    allm = defaultdict(int)
    for r in d.prog:
        if r["awlevel_code"] == "7":
            allm[r["UNITID"]] += int(float(r["completions_total"] or 0))
    dis = []
    top_all = max(allm, key=allm.get)
    if top_all != g:
        dis.append((entity(d, top_all), "wrong join", "most master's overall, affiliation condition dropped"))
    rows = defaultdict(int)
    for r in d.prog:
        if r["UNITID"] in rel and r["awlevel_code"] == "7":
            rows[r["UNITID"]] += 1
    top_rows = max(rows, key=rows.get)
    if top_rows != g:
        dis.append((entity(d, top_rows), "wrong field", "most master's program rows, not completions"))
    return entity(d, g), [chunk("institutions", u) for u in rel], dis


@q("q11", "comparison",
   "Which had the lower fall 2024 admission rate: New York University or University of Southern California?",
   "entity", ENT_FMT)
def _(d):
    a, b = d.u("New York University"), d.u("University of Southern California")
    ra, rb = num(d.adm[a]["admit_rate_pct"]), num(d.adm[b]["admit_rate_pct"])
    g = a if ra < rb else b
    return entity(d, g), [chunk("admissions-enrollment", a), chunk("admissions-enrollment", b)], [
        (entity(d, b if g == a else a), "wrong field", "picked the higher rate")]


@q("q12", "comparison",
   "How much higher, in US dollars, were 2024-25 out-of-state undergraduate tuition and required fees at "
   "University of Washington-Seattle Campus than at Ohio State University-Main Campus? "
   "(Give UW minus Ohio State.)",
   "number", NUM_FMT, 0.5, "USD")
def _(d):
    a, b = d.cost[d.u("University of Washington-Seattle Campus")], d.cost[d.u("Ohio State University-Main Campus")]
    g = num(a["ug_tuition_fees_out_of_state"]) - num(b["ug_tuition_fees_out_of_state"])
    return g, [chunk("cost-aid", d.u("University of Washington-Seattle Campus")),
               chunk("cost-aid", d.u("Ohio State University-Main Campus"))], [
        (num(a["ug_tuition_out_of_state"]) - num(b["ug_tuition_out_of_state"]), "wrong field", "tuition only, without fees"),
        (num(a["ug_tuition_fees_in_state"]) - num(b["ug_tuition_fees_in_state"]), "wrong field", "in-state charges"),
    ]


@q("q13", "missing",
   "What is the graduation rate within 150% of normal time (6-year rate for the 4-year cohort, all students) "
   "at Mayo Clinic College of Medicine and Science, as a percent?",
   "number", NUM_FMT, 0.05, "percent")
def _(d):
    u = d.u("Mayo Clinic College of Medicine and Science")
    assert not d.out[u]["gr4_rate_150_all_pct"]
    return None, [chunk("outcomes", u)], []


@q("q14", "missing",
   "What was the 75th percentile ACT composite score of enrolled first-time students at Arizona State "
   "University Campus Immersion in fall 2024?",
   "number", NUM_FMT, 0.5, "ACT score")
def _(d):
    u = d.u("Arizona State University Campus Immersion")
    assert not d.adm[u]["act_composite_75"]
    return None, [chunk("admissions-enrollment", u)], []


@q("q15", "missing",
   "Which 4-year public or private not-for-profit institutions (sector \"Public, 4-year or above\" or "
   "\"Private not-for-profit, 4-year or above\") do not offer on-campus housing?",
   "entity_list", LIST_FMT)
def _(d):
    sectors = {"Public, 4-year or above", "Private not-for-profit, 4-year or above"}
    us = [u for u, r in d.inst.items() if r["sector"] in sectors and d.off[u]["on_campus_housing"] == "No"]
    allno = [u for u, r in d.off.items() if r["on_campus_housing"] == "No"]
    return entities(d, us), [chunk("offerings", u) for u in us] + [chunk("institutions", u) for u in us], [
        (entities(d, allno), "wrong join", "sector condition dropped")]


@q("q16", "unit",
   "What percentage of Ohio State University-Main Campus's fall 2024 total enrollment were graduate "
   "students? Round to one decimal place.",
   "number", NUM_FMT, 0.06, "percent")
def _(d):
    a = d.adm[d.u("Ohio State University-Main Campus")]
    share = num(a["enroll_grad"]) / num(a["enroll_total"]) * 100
    return round(share, 1), [chunk("admissions-enrollment", d.u("Ohio State University-Main Campus"))], [
        (round(share / 100, 3), "misread code", "fraction instead of percent"),
        (round(num(a["enroll_grad"]) / num(a["enroll_ug"]) * 100, 1), "wrong field", "graduate / undergraduate instead of / total"),
        (num(a["de_grad_online_share_pct"]), "wrong field", "graduate online share"),
    ]


@q("q17", "unit",
   "East Los Angeles College uses a semester calendar. What were its published in-district undergraduate "
   "tuition and required fees per semester in 2024-25, in US dollars, assuming two semesters per "
   "academic year?",
   "number", NUM_FMT, 0.5, "USD per semester")
def _(d):
    u = d.u("East Los Angeles College")
    c = d.cost[u]
    assert d.off[u]["calendar_system"] == "Semester"
    annual = num(c["ug_tuition_fees_in_district"])
    return annual / 2, [chunk("cost-aid", u), chunk("offerings", u)], [
        (annual, "wrong field", "annual charge, not per semester"),
        (num(c["ug_tuition_fees_in_state"]) / 2, "wrong field", "in-state instead of in-district"),
        (num(c["ug_tuition_fees_in_state"]), "wrong field", "annual in-state charge"),
        (num(c["ug_per_credit_in_district"]), "wrong field", "per-credit charge"),
    ]


@q("q18", "award_cip",
   "How many doctor's degrees of all kinds (research/scholarship, professional practice and other) did "
   "Howard University confer in 2023-24?",
   "number", NUM_FMT, 0.5, "degrees")
def _(d):
    u = d.u("Howard University")
    lv = lambda codes: d.completions(lambda r: r["UNITID"] == u and r["awlevel_code"] in codes)
    return lv({"17", "18", "19"}), d.prog_ids(lambda r: r["UNITID"] == u and r["awlevel_code"] in {"17", "18", "19"}), [
        (lv({"17"}), "misread code", "research/scholarship doctorates only"),
        (lv({"18"}), "misread code", "professional practice doctorates only"),
        (lv({"8", "17", "18", "19"}), "misread code", "included post-master's certificates"),
    ]


@q("q19", "award_cip",
   "How many awards of all levels did University of Southern California confer in 2023-24 in the "
   "Communication, Journalism, and Related Programs CIP family (CIP 09)?",
   "number", NUM_FMT, 0.5, "awards")
def _(d):
    u = d.u("University of Southern California")
    g = d.completions(lambda r: r["UNITID"] == u and r["cip_2digit"] == "09")
    return g, d.prog_ids(lambda r: r["UNITID"] == u and r["cip_2digit"] == "09"), [
        (d.completions(lambda r: r["UNITID"] == u and r["cip_2digit"] == "09" and r["awlevel_code"] == "5"),
         "misread code", "bachelor's only"),
        (d.completions(lambda r: r["UNITID"] == u and r["cipcode"].startswith("09.01")), "misread code",
         "CIP 09.01 series only"),
    ]


@q("q20", "award_cip",
   "How many master's degrees did Chamberlain University-Illinois confer in 2023-24 under CIP codes "
   "beginning with 51.38 (Registered Nursing, Nursing Administration, Nursing Research and Clinical "
   "Nursing)?",
   "number", NUM_FMT, 0.5, "degrees")
def _(d):
    u = d.u("Chamberlain University-Illinois")
    p = lambda r: r["UNITID"] == u and r["cipcode"].startswith("51.38") and r["awlevel_code"] == "7"
    return d.completions(p), d.prog_ids(p), [
        (d.completions(lambda r: r["UNITID"] == u and r["cipcode"] == "51.3801" and r["awlevel_code"] == "7"),
         "misread code", "only CIP 51.3801"),
        (d.completions(lambda r: r["UNITID"] == u and r["cipcode"].startswith("51.38")), "misread code",
         "all award levels in 51.38"),
        (d.completions(lambda r: r["UNITID"] == u and r["cip_2digit"] == "51" and r["awlevel_code"] == "7"),
         "misread code", "whole CIP 51 family"),
        (d.completions(lambda r: r["UNITID"] == u and r["cipcode"].startswith("51.38") and r["awlevel_code"] in {"7", "8"}),
         "misread code", "included post-master's certificates"),
    ]


# Answers that need arithmetic over several values (a sum, a count, a
# difference, a share), so a correct answer need not appear verbatim in any row.
COMPUTED = {"q06", "q07", "q12", "q16", "q17", "q18", "q19", "q20"}


def compute():
    d = D()
    questions, gold = [], []
    for item in Q:
        g, ev, dis = item["fn"](d)
        # drop distractors equal to gold (they would not be mistakes)
        seen, kept = [g], []
        for x in dis:
            if x[0] not in seen:
                seen.append(x[0])
                kept.append(x)
        dis = kept
        questions.append({k: item[k] for k in ("id", "type", "question", "answer_type", "answer_format")})
        gold.append({"id": item["id"], "type": item["type"], "answer_type": item["answer_type"],
                     "answer": g, "unit": item["unit"], "tolerance": item["tolerance"],
                     "computed": item["id"] in COMPUTED,
                     "evidence_chunks": sorted(set(ev)),
                     "distractors": [{"answer": a, "category": c, "why": w} for a, c, w in dis]})
    assert len(questions) == 20 and len({q["id"] for q in questions}) == 20
    return questions, gold


def main():
    questions, gold = compute()
    (HERE / "questions.json").write_text(json.dumps({"types": TYPES, "questions": questions}, indent=2) + "\n", encoding="utf-8")
    (HERE / "gold.json").write_text(json.dumps({"tolerance_rules": TOLERANCE_RULES, "gold": gold}, indent=2) + "\n", encoding="utf-8")
    for g in gold:
        a = g["answer"]
        if isinstance(a, list):
            a = f"{len(a)} institutions"
        elif isinstance(a, dict):
            a = a["name"]
        print(f"{g['id']}  {g['type']:10} {a}")


TOLERANCE_RULES = {
    "number": "Correct when |answer - gold| <= tolerance (absolute, per question). Strings like '$13,244' or "
              "'23.8%' are parsed to numbers. A fraction (0.238) for a percent question is wrong.",
    "null": "When gold is null (the data does not contain the value), the answer is correct only if it is null, "
            "an empty string, or an explicit 'not reported'/'not available'; for B/C, if the query returns no "
            "rows or a single null cell.",
    "entity": "Correct when the answer matches the gold institution's name (case, punctuation and spacing "
              "ignored) or its UNITID or its IRI.",
    "entity_list": "Correct only when the set of institutions equals the gold set exactly; precision and recall "
                   "are reported too.",
}


if __name__ == "__main__":
    main()
