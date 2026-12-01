"""Build viz/index.html: each institution as a hub, its claims as edges
colored by verification status. Run after run.py."""

import json
from pathlib import Path

from build import FIELDS, OUT, STATUS_TEXT, STATUSES, verify

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"

LABELS = {
    "name": "Name", "alternateName": "Alternate name", "url": "Website", "streetAddress": "Street",
    "addressLocality": "City", "addressRegion": "State", "postalCode": "ZIP", "telephone": "Telephone",
    "foundingDate": "Founded", "numberOfEmployees": "Employees", "alumni": "Alumni",
    "studentFacultyRatio": "Student-faculty ratio", "enrollmentTotal": "Total enrollment",
    "enrollmentUndergraduate": "Undergraduate enrollment", "enrollmentGraduate": "Graduate enrollment",
    "enrollmentStateResidents": "In-state residents enrolled", "pellRecipients": "Pell recipients",
    "studyAbroadParticipants": "Study abroad", "retentionRate": "Retention rate", "admitRate": "Admit rate",
    "transferAdmitRate": "Transfer admit rate", "applicants": "Applicants", "tuitionInState": "In-state tuition",
    "perCreditUndergradInState": "Per-credit, UG in-state", "perCreditUndergrad": "Per-credit, UG",
    "perCreditGraduate": "Per-credit, graduate", "studentsInHousing": "Students in housing",
}


# Display kind for claimed numbers that have no IPEDS field.
NO_FIELD_KIND = {"alumni": "count", "enrollmentStateResidents": "count", "pellRecipients": "count",
                 "studyAbroadParticipants": "count", "transferAdmitRate": "rate"}


def show(value, kind, qualifier=""):
    if kind in ("count", "money", "ratio", "rate"):
        v = float(value)
        s = {"money": f"${v:,.0f}", "rate": f"{v:g}%", "ratio": f"{v:g}:1"}.get(kind, f"{v:,.0f}")
        return {"more_than": s + "+", "approx": "~" + s}.get(qualifier, s)
    return value


def main():
    v = verify()
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    d = v["dictionary"]
    insts = []
    for i in sorted(v["institutions"], key=lambda i: i["name"]):
        u = i["unitid"]
        claims = []
        for c in v["claims"]:
            if c["unitid"] != u:
                continue
            kind = FIELDS[c["property"]][2] if c["property"] in FIELDS else NO_FIELD_KIND.get(c["property"], "text")
            stem_col = c["field"].split(".") if c["field"] else None
            claims.append({
                "id": c["claim_id"], "prop": LABELS[c["property"]], "status": c["status"],
                "value": show(c["value"], kind, c["qualifier"]),
                "ipeds": show(c["ipeds_value"], kind) if c["ipeds_value"] else "",
                "field": c["field"].split(".")[1] if c["field"] else "",
                "fieldLabel": d[tuple(stem_col)]["label"] if stem_col else "",
                "rule": c["rule_note"], "evidence": c["evidence"], "evidenceField": c["evidence_field"],
                "url": c["source_url"], "page": c["page_kind"], "source": c["source_kind"],
                "time": c["time_ref"], "scope": c["scope"], "note": c["note"]})
        missing = [{"id": f"{u}-{m['property']}", "prop": LABELS[m["property"]], "status": "missing",
                    "value": "", "ipeds": m["ipeds_value"], "field": m["field"].split(".")[1],
                    "fieldLabel": d[tuple(m["field"].split("."))]["label"], "rule": m["rule_note"],
                    "url": m["checked_page"], "page": "home", "source": "jsonld"}
                   for m in v["missing"] if m["unitid"] == u]
        insts.append({"unitid": u, "name": i["name"], "jsonld": i["jsonld"], "homepage": i["homepage"],
                      "pages": i["pages"], "types": i["schema_types"], "claims": claims, "missing": missing})
    data = {"institutions": insts, "statuses": STATUSES, "statusText": STATUS_TEXT,
            "summary": {**res["claims"]["status"], "missing": res["missing_facts"]["total"]},
            "claimsTotal": res["claims"]["total"], "jsonldMix": res["homepage_jsonld"], "crawl": res["crawl"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
