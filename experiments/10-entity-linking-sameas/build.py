"""Experiment 10: From Local IDs to Global Entities.

Reconciles the 45 IPEDS institutions to Wikidata by IPEDS ID (Wikidata
property P1771) and writes the result as a linked graph.

Wikidata isn't reachable from the sandbox this was built in, so the lookup
was run once in a browser on 2026-11-29. The exact SPARQL is
reference/wikidata-query.rq and its results are
reference/wikidata-snapshot-2026-11-29.tsv. Everything here reads that
snapshot; nothing calls Wikidata, Google or any institution's website.

For each institution this script works out:

  cardinality  how many Wikidata items carry its UNITID (0, 1 or more)
  name         how the IPEDS name (or an IPEDS alias) compares with the item's
               English label: exact, alias, one side adds a qualifier, or
               different
  scope        whether a qualifier names a campus or region, which means one
               side is a campus and the other a whole institution or system
  domain       whether the IPEDS web address and the item's official website
               (P856) share a host once scheme, "www." and path are dropped
  status       one label per institution, used for the tables and colors
  link         which items get schema:sameAs and which are held back

It also runs a name-only baseline: string similarity between each IPEDS name
and every label in the snapshot, to show what matching without the ID would
have done.

Outputs: output/linked-graph.ttl and output/linked-graph.jsonld (45
institutions, small enough to commit) and output/links.csv.
"""

import csv
import json
import re
import unicodedata
from collections import OrderedDict
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
REF = HERE / "reference"
OUT = HERE / "output"
WORK = HERE / ".work"  # scratch graphs (owl:sameAs variant, inferred closure); not committed

SNAPSHOT = REF / "wikidata-snapshot-2026-11-29.tsv"
SNAPSHOT_DATE = "2026-11-29"

SCHEMA = "https://schema.org/"
KGN = "https://knowledgegraphnavigator.com/vocab/ipeds#"
ID = "https://knowledgegraphnavigator.com/id/ipeds/"
WD = "http://www.wikidata.org/entity/"
OWL = "http://www.w3.org/2002/07/owl#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"

# A qualifier that contains one of these words names a campus or region, so
# the two records describe different scopes (a campus vs. the whole school or
# system). Other qualifiers ("-Ft Lauderdale", "-Boulder") are only locations.
SCOPE_WORDS = {"campus", "region"}

# Name-only baseline: rapidfuzz WRatio scores (0-100) and the thresholds reported.
THRESHOLDS = [80, 85, 90, 95]

STATUS_ORDER = ["clean", "needs_review", "campus_system", "conflict", "one_to_many", "none"]
STATUS_LABEL = {
    "clean": "Clean one-to-one",
    "needs_review": "One-to-one, a check can't confirm it",
    "campus_system": "One-to-one, campus vs. whole institution",
    "conflict": "One-to-one, website disagrees",
    "one_to_many": "One-to-many",
    "none": "No match",
}


# ---------------------------------------------------------------- loading

def split_aliases(text):
    """IPEDS IALIAS is free text: aliases are separated by |, comma, slash or two spaces."""
    parts = re.split(r"\s*\|\s*|\s*,\s*|\s*/\s*|\s{2,}", text or "")
    return [p.strip() for p in parts if p.strip()]


def load_institutions():
    rows = []
    with open(DATA / "institutions-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"unitid": r["UNITID"], "opeid": r["opeid"], "name": r["name"],
                         "alias_raw": r["alias"], "aliases": split_aliases(r["alias"]),
                         "web_url": r["web_url"], "host": host(r["web_url"]), "state": r["state"]})
    return rows


def load_snapshot():
    with open(SNAPSHOT, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def items_by_unitid(snapshot):
    """Group snapshot rows (one per item x website x KG ID x inception) into items."""
    out = OrderedDict()
    for r in snapshot:
        items = out.setdefault(r["ipeds_unitid"], OrderedDict())
        it = items.setdefault(r["qid"], {"qid": r["qid"], "label": r["label"], "websites": [],
                                         "kg_ids": [], "inceptions": []})
        for key, col in (("websites", "official_website"), ("kg_ids", "google_kg_id"), ("inceptions", "inception")):
            if r[col] and r[col] not in it[key]:
                it[key].append(r[col])
    return {u: list(v.values()) for u, v in out.items()}


# ---------------------------------------------------------------- normalizing

def norm_name(s):
    """Lowercase, strip accents, treat dashes and punctuation as spaces, & -> and."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"^the ", "", s)


def host(url):
    """Host of a URL with scheme, 'www.' and path dropped. IPEDS often omits the scheme."""
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


# ---------------------------------------------------------------- comparing

def name_relation(inst, item):
    """How the IPEDS name compares with the item's English label.

    Returns (relation, qualifier words, which side carries the qualifier).
    """
    label = item["label"]
    if label == item["qid"]:
        return "label_missing", [], None
    a, b = norm_name(inst["name"]), norm_name(label)
    if a == b:
        return "exact", [], None
    if any(norm_name(x) == b for x in inst["aliases"]):
        return "alias", [], None
    ta, tb = a.split(), b.split()
    if set(tb) < set(ta):
        return "ipeds_qualifier", [t for t in ta if t not in tb], "ipeds"
    if set(ta) < set(tb):
        return "wikidata_qualifier", [t for t in tb if t not in ta], "wikidata"
    return "different", [], None


def domain_relation(inst, item):
    hosts = [host(w) for w in item["websites"]]
    if not hosts:
        return "missing", hosts
    return ("match" if inst["host"] in hosts else "differs"), hosts


def compare(inst, item):
    rel, qual, side = name_relation(inst, item)
    scope = None
    if SCOPE_WORDS & set(qual):
        scope = "ipeds_narrower" if side == "ipeds" else "item_narrower"
    dom, hosts = domain_relation(inst, item)
    # Link rule: hold the link when the item's website disagrees or the item is
    # narrower than the IPEDS record (a campus or region item for a whole school).
    hold = []
    if dom == "differs":
        hold.append("website differs")
    if scope == "item_narrower":
        hold.append("item is a campus or region")
    return {**item, "name_relation": rel, "qualifier": qual, "scope": scope,
            "domain": dom, "hosts": hosts, "link": "held" if hold else "sameAs", "hold_reason": hold,
            "label_missing": rel == "label_missing"}


def status_for(matches):
    if not matches:
        return "none"
    if len(matches) > 1:
        return "one_to_many"
    m = matches[0]
    if m["domain"] == "differs":
        return "conflict"
    if m["scope"]:
        return "campus_system"
    if m["domain"] == "match" and m["name_relation"] in ("exact", "alias", "ipeds_qualifier"):
        return "clean"
    return "needs_review"


def flags_for(inst, matches):
    out = []
    for m in matches:
        if m["label_missing"]:
            out.append(f"{m['qid']}: English label came back as the bare QID")
        if m["name_relation"] == "different":
            out.append(f"{m['qid']}: label differs from the IPEDS name and aliases")
        if m["name_relation"] == "ipeds_qualifier" and not m["scope"]:
            out.append(f"{m['qid']}: IPEDS name adds a location ({' '.join(m['qualifier'])})")
        if m["scope"] == "ipeds_narrower":
            out.append(f"{m['qid']}: IPEDS record is a campus; the item is the whole institution")
        if m["scope"] == "item_narrower":
            out.append(f"{m['qid']}: item is a campus or region of the IPEDS institution")
        if m["domain"] == "missing":
            out.append(f"{m['qid']}: item has no official website")
        if m["domain"] == "differs":
            out.append(f"{m['qid']}: official website ({', '.join(m['hosts'])}) differs from IPEDS ({inst['host']})")
        if len(m["websites"]) > 1:
            out.append(f"{m['qid']}: {len(m['websites'])} official websites ({', '.join(m['hosts'])})")
    return out


def reconcile(insts, by_unitid):
    rows = []
    for inst in insts:
        matches = [compare(inst, it) for it in by_unitid.get(inst["unitid"], [])]
        rows.append({**inst, "matches": matches, "status": status_for(matches),
                     "flags": flags_for(inst, matches)})
    return rows


# ---------------------------------------------------------------- name-only baseline

def scorers():
    """Two common rapidfuzz scorers, both 0-100: plain normalized edit similarity,
    and WRatio, rapidfuzz's default blend of partial and token-based ratios."""
    from rapidfuzz import fuzz
    return OrderedDict([("ratio", fuzz.ratio), ("WRatio", fuzz.WRatio)])


def name_baseline(insts, by_unitid, scorer):
    """Score every IPEDS name against every distinct label in the snapshot.

    The candidate pool is only the items the ID query already found (44), which
    is far easier than searching all of Wikidata. It flatters the baseline.
    """
    cands = OrderedDict()
    for items in by_unitid.values():
        for it in items:
            cands.setdefault(it["qid"], it["label"])
    out = []
    for inst in insts:
        truth = [it["qid"] for it in by_unitid.get(inst["unitid"], [])]
        scored = sorted(((round(scorer(norm_name(inst["name"]), norm_name(lab)), 1), q, lab)
                         for q, lab in cands.items()), key=lambda x: (-x[0], x[1]))
        best, second = scored[0], scored[1]
        # A tie at the top between items that aren't both ID matches can only be
        # broken arbitrarily, so the baseline can't pick.
        tie = best[0] == second[0] and not (best[1] in truth and second[1] in truth)
        out.append({"unitid": inst["unitid"], "name": inst["name"], "truth": truth,
                    "best_qid": best[1], "best_label": best[2], "best_score": best[0],
                    "second_qid": second[1], "second_label": second[2], "second_score": second[0],
                    "tie": tie, "best_is_id_match": best[1] in truth})
    return out, len(cands)


def grade(b, threshold):
    """Accept the best-scoring label when its score >= threshold and it isn't tied,
    then grade it against the ID match."""
    if b["best_score"] < threshold:
        return "missed" if b["truth"] else "correctly_rejected"
    if b["tie"]:
        return "tie"
    if not b["truth"]:
        return "wrong"
    return "correct" if b["best_is_id_match"] else "wrong"


def baseline_outcomes(base, threshold):
    c = OrderedDict((k, 0) for k in ("correct", "wrong", "tie", "missed", "correctly_rejected"))
    for b in base:
        c[grade(b, threshold)] += 1
    return c


# ---------------------------------------------------------------- graph

def jsonld(rows):
    """The linked graph as JSON-LD. Turtle is produced from it by rdflib."""
    ctx = {"schema": SCHEMA, "kgn": KGN, "wd": WD, "ipeds": ID, "rdfs": RDFS,
           "xsd": "http://www.w3.org/2001/XMLSchema#",
           "name": "schema:name", "url": {"@id": "schema:url", "@type": "@id"},
           "sameAs": {"@id": "schema:sameAs", "@type": "@id"},
           "identifier": "schema:identifier", "propertyID": "schema:propertyID", "value": "schema:value",
           "label": "rdfs:label",
           "unitid": "kgn:unitid", "opeid": "kgn:opeid", "webAddress": "kgn:webAddress",
           "matchStatus": "kgn:matchStatus",
           "heldCandidate": {"@id": "kgn:heldCandidate", "@type": "@id"},
           "googleKgId": "kgn:googleKgId",
           "inception": {"@id": "kgn:inception", "@type": "xsd:date"}}
    graph = []
    items = OrderedDict()
    for r in rows:
        node = OrderedDict([("@id", f"ipeds:{r['unitid']}"), ("@type", "schema:CollegeOrUniversity"),
                            ("name", r["name"]), ("unitid", r["unitid"]), ("opeid", r["opeid"]),
                            ("webAddress", r["web_url"]), ("matchStatus", r["status"])])
        # Identifier nodes get IRIs rather than blank nodes so the Turtle is stable run to run.
        ids = [{"@id": f"ipeds:{r['unitid']}/identifier/unitid", "@type": "schema:PropertyValue",
                "propertyID": "IPEDS UNITID", "value": r["unitid"]},
               {"@id": f"ipeds:{r['unitid']}/identifier/opeid", "@type": "schema:PropertyValue",
                "propertyID": "OPE ID", "value": r["opeid"]}]
        same = [f"wd:{m['qid']}" for m in r["matches"] if m["link"] == "sameAs"]
        held = [f"wd:{m['qid']}" for m in r["matches"] if m["link"] == "held"]
        for m in r["matches"]:
            if m["link"] == "sameAs":
                ids += [{"@id": f"ipeds:{r['unitid']}/identifier/google-kg", "@type": "schema:PropertyValue",
                         "propertyID": "Google Knowledge Graph ID", "value": k} for k in m["kg_ids"]]
        node["identifier"] = ids
        if same:
            node["sameAs"] = same
        if held:
            node["heldCandidate"] = held
        graph.append(node)
        for m in r["matches"]:
            it = items.setdefault(m["qid"], OrderedDict([("@id", f"wd:{m['qid']}")]))
            if not m["label_missing"]:
                it["label"] = m["label"]
            if m["websites"]:
                it["url"] = m["websites"]
            if m["kg_ids"]:
                it["googleKgId"] = m["kg_ids"]
            if m["inceptions"]:
                it["inception"] = m["inceptions"]
    graph += list(items.values())
    return {"@context": ctx, "@graph": graph}


def owl_variant(rows):
    """Turtle for the alternative: owl:sameAs for every P1771 match, held ones included."""
    lines = [f"@prefix owl: <{OWL}> .", f"@prefix wd: <{WD}> .", f"@prefix ipeds: <{ID}> .", ""]
    for r in rows:
        for m in r["matches"]:
            lines.append(f"ipeds:{r['unitid']} owl:sameAs wd:{m['qid']} .")
    return "\n".join(lines) + "\n"


def write_outputs(rows):
    import rdflib
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    doc = jsonld(rows)
    jpath = OUT / "linked-graph.jsonld"
    jpath.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    g = rdflib.Graph()
    g.parse(jpath, format="json-ld")
    for p, ns in [("schema", SCHEMA), ("kgn", KGN), ("wd", WD), ("ipeds", ID), ("rdfs", RDFS)]:
        g.bind(p, ns, replace=True)
    tpath = OUT / "linked-graph.ttl"
    tpath.write_text(g.serialize(format="turtle"), encoding="utf-8")
    (WORK / "owl-sameas.ttl").write_text(owl_variant(rows), encoding="utf-8")
    with open(OUT / "links.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["unitid", "opeid", "ipeds_name", "ipeds_host", "status", "qid", "wikidata_label",
                    "name_relation", "scope", "domain", "wikidata_hosts", "google_kg_id", "link", "hold_reason"])
        for r in rows:
            for m in r["matches"] or [None]:
                if m is None:
                    w.writerow([r["unitid"], r["opeid"], r["name"], r["host"], r["status"]] + [""] * 9)
                    continue
                w.writerow([r["unitid"], r["opeid"], r["name"], r["host"], r["status"], m["qid"], m["label"],
                            m["name_relation"], m["scope"] or "", m["domain"], " ".join(m["hosts"]),
                            " ".join(m["kg_ids"]), m["link"], "; ".join(m["hold_reason"])])
    return jpath, tpath, len(g)


def build():
    insts = load_institutions()
    snapshot = load_snapshot()
    by_unitid = items_by_unitid(snapshot)
    rows = reconcile(insts, by_unitid)
    return insts, snapshot, by_unitid, rows


def main():
    _, snapshot, by_unitid, rows = build()
    jpath, tpath, n = write_outputs(rows)
    print(f"{len(rows)} institutions, {len(snapshot)} snapshot rows, "
          f"{sum(len(v) for v in by_unitid.values())} UNITID-item pairs")
    for s in STATUS_ORDER:
        print(f"  {STATUS_LABEL[s]}: {sum(r['status'] == s for r in rows)}")
    print(f"Wrote {jpath.name} and {tpath.name} ({n} triples)")


if __name__ == "__main__":
    main()
