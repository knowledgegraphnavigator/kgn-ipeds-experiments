"""Experiment 7: Where Did This Fact Come From?

Every non-blank value in the dataset becomes one fact (one triple). The data
dictionary (data/data-dictionary-v1.0.csv) says, for every column, which
IPEDS survey file and variable it came from and which survey year it covers.
This script turns that dictionary into statement-level provenance for every
fact, automatically, and writes it four ways:

  bare             the facts alone, no provenance (the baseline)
  rdf12            RDF 1.2 reifiers: each fact gets a reifier, written with the
                   annotation syntax  s p o ~ fact:ID {| ... |}
  graphs           named graphs (TriG): one graph per IPEDS source file, with
                   metadata about each graph in the default graph
  graphs-per-fact  variant: one named graph per fact (not in the synopsis;
                   included to show what graph-level provenance costs when it
                   has to reach a single statement)
  prov             W3C PROV-O on top of RDF 1.2 reifiers: each fact's reifier
                   is a prov:Entity; calculated facts get their own
                   prov:Activity that prov:used the input facts

Full graphs go to .work/ (not committed). The running example, UCF's fall 2024
admit rate and the two facts it is calculated from, goes to output/sample/.
"""

import csv
import re
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
OUT = HERE / "output"
WORK = HERE / ".work"  # generated graphs; not committed

ID = "https://knowledgegraphnavigator.com/id/ipeds/"
NS = {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "schema": "https://schema.org/",
    "prov": "http://www.w3.org/ns/prov#",
    "kgn": "https://knowledgegraphnavigator.com/vocab/ipeds#",
    "ipeds": ID,
    "offering": ID + "offering/",
    "fact": ID + "fact/",
    "col": ID + "column/",
    "src": ID + "source/",
    "var": ID + "variable/",
    "g": ID + "graph/",
    "act": ID + "activity/",
    "agent": ID + "agent/",
}
PREFIXES = "".join(f"@prefix {p}: <{iri}> .\n" for p, iri in NS.items()) + "\n"

FILES = ["institutions", "cost-aid", "admissions-enrollment", "offerings", "outcomes", "programs"]
APPROACHES = ["bare", "rdf12", "graphs", "graphs-per-fact", "prov"]
ID_COLUMNS = {"UNITID", "opeid", "zip", "cipcode", "cip_2digit"}  # identifiers: keep as text

# The running example: University of Central Florida, fall 2024 admit rate.
UCF = "132903"
# Facts shown in the visualization: (unitid, dataset file stem, column).
EXAMPLES = [
    (UCF, "admissions-enrollment", "admit_rate_pct"),
    (UCF, "outcomes", "gr4_rate_150_bach_pct"),
    (UCF, "cost-aid", "pct_ftft_pell"),
    (UCF, "outcomes", "retention_rate_ft_pct"),
]

PLAIN_VARIABLE = re.compile(r"[A-Z0-9_]+( where \w+=\d+)?|GRTYPE=\d+|P<AWARD>\w*( e\.g\. \w+)?")


# ---------------------------------------------------------------- dictionary

def reference_year(label, source):
    """The first year the dictionary's survey-year label mentions, after
    removing the survey file's own name (GR2024 -> the 2018 cohort it covers).
    None when the label is blank."""
    m = re.search(r"\b(19|20)\d{2}\b", label.replace(source, ""))
    return int(m.group(0)) if m else None


def load_dictionary():
    """One dict per dictionary row, keyed by (file stem, column)."""
    dic = {}
    with open(DATA / "data-dictionary-v1.0.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            stem = r["file"].replace("-v1.0.csv", "")
            src = r["ipeds_source_file"]
            var = r["ipeds_variable"]
            derived = src == "(derived)" or not PLAIN_VARIABLE.fullmatch(var)
            dic[(stem, r["column"])] = {
                "stem": stem, "file": r["file"], "column": r["column"], "label": r["label"],
                "source": src, "source_id": "derived" if src == "(derived)" else src,
                "variable": var, "survey_year": r["survey_year"],
                "ref_year": reference_year(r["survey_year"], src),
                "notes": r["value_coding_notes"], "derived": derived,
            }
    return dic


def var_tokens(expr):
    """IPEDS variables named in a derived column's expression, plus any
    qualifier (EFALEVEL=2, EFDELEV=1). GRTYPE expressions name codes."""
    q = re.search(r"\b(EFALEVEL|EFDELEV)=(\d+)", expr)
    qual = f"{q.group(1)}={q.group(2)}" if q else None
    if expr.startswith("GRTYPE"):
        return [("GRTYPE=" + n) for n in re.findall(r"\d+", expr)], None, False
    rng = re.fullmatch(r"([A-Z]+)\w*-\1\w*", expr)  # e.g. LEVEL1A-LEVEL19
    if rng:
        return [rng.group(1)], qual, True
    names = [t for t in re.findall(r"\b[A-Z][A-Z0-9_]*\b", expr) if t not in ("EFALEVEL", "EFDELEV")]
    return names, qual, False


def base_var(v):
    """'EFTOTLT where EFALEVEL=1' -> ('EFTOTLT', 'EFALEVEL=1')."""
    m = re.fullmatch(r"(\S+)(?: where (\w+=\d+))?", v)
    return (m.group(1), m.group(2)) if m else (v, None)


def resolve_inputs(dic, filled):
    """For each derived column, the dataset columns (same file, same IPEDS
    source file) its expression is computed from. Variables the dataset did
    not keep come back as unresolved names. Rules, applied automatically:
      - a variable matches a column whose IPEDS variable is that name, with
        the same qualifier when the expression gives one;
      - if a name matches several columns and the expression has no qualifier,
        the qualifier of the expression's other (uniquely matched) inputs is used;
      - a range like LEVEL1A-LEVEL19 matches every column with that prefix;
      - columns with no values in the data (cip_title) are never matched."""
    out = {}
    for key, d in dic.items():
        if not d["derived"] or d["source"] == "(derived)" or not d["variable"] or d["variable"] == "derived":
            out[key] = {"columns": [], "unresolved": [], "parsed": False}
            continue
        names, qual, is_range = var_tokens(d["variable"])
        same = [k for k, e in dic.items() if k[0] == d["stem"] and e["source"] == d["source"]
                and k != key and not e["derived"] and k in filled]

        def matches(name, q):
            hits = []
            for k in same:
                b, bq = base_var(dic[k]["variable"])
                if (b.startswith(name) if is_range else b == name) and (q is None or bq == q):
                    hits.append(k)
            return hits

        resolved, unresolved, pending = [], [], []
        for n in names:
            hits = matches(n, qual)
            if is_range or len(hits) == 1:
                resolved += hits
            elif not hits:
                unresolved.append(n)
            else:
                pending.append(n)
        inherited = {base_var(dic[k]["variable"])[1] for k in resolved} - {None}
        for n in pending:
            hits = matches(n, inherited.pop()) if len(inherited) == 1 else []
            resolved += hits[:1] if len(hits) == 1 else []
            if len(hits) != 1:
                unresolved.append(n)
        out[key] = {"columns": resolved, "unresolved": unresolved, "parsed": True}
    return out


# --------------------------------------------------------------------- facts

def camel(col):
    parts = col.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def column_types(stem, rows):
    types = {}
    for col in rows[0].keys():
        vals = [r[col] for r in rows if r[col] != ""]
        if col in ID_COLUMNS or not vals:
            types[col] = "string"
            continue
        try:
            nums = [float(v) for v in vals]
        except ValueError:
            types[col] = "string"
            continue
        types[col] = "integer" if all(n.is_integer() for n in nums) else "decimal"
    return types


def typed(value, kind):
    if kind == "integer":
        return int(float(value))
    if kind == "decimal":
        return Decimal(value)
    return value


def load_facts(dic):
    """One fact per non-blank cell. In the five one-row-per-school files the
    UNITID column names the subject, so it isn't a fact itself. In
    programs-v1.0.csv the subject is the offering (school x CIP x award level)
    and UNITID becomes a schema:provider link to the school."""
    facts = []
    for stem in FILES:
        with open(DATA / f"{stem}-v1.0.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        types = column_types(stem, rows)
        for r in rows:
            u = r["UNITID"]
            if stem == "programs":
                row_key = f"{u}-{r['cipcode']}-{int(float(r['awlevel_code']))}"
                subj = f"offering:{row_key}"
            else:
                row_key, subj = u, f"ipeds:{u}"
            for col, raw in r.items():
                if raw == "" or (col == "UNITID" and stem != "programs"):
                    continue
                if (stem, col) not in dic:
                    raise KeyError(f"{stem}.{col} is not in the data dictionary")
                if col == "UNITID":
                    pred, obj, value = "schema:provider", f"ipeds:{u}", u
                else:
                    pred, value = f"kgn:{camel(col)}", typed(raw, types[col])
                    obj = lit(value)
                facts.append({"id": f"fact:{stem}.{row_key}.{col}", "stem": stem, "column": col,
                              "unitid": u, "row": row_key, "s": subj, "p": pred, "o": obj, "value": value})
    return facts


def lit(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, Decimal):
        s = str(v)
        return s if "." in s else s + ".0"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def link_inputs(facts, dic, inputs):
    """For each derived fact, the input facts (same row) and unresolved
    variables it was computed from."""
    by_cell = {(f["stem"], f["row"], f["column"]): f for f in facts}
    for f in facts:
        d = dic[(f["stem"], f["column"])]
        f["derived"] = d["derived"]
        res = inputs[(f["stem"], f["column"])]
        f["inputs"] = [by_cell[(f["stem"], f["row"], k[1])]["id"] for k in res["columns"]
                       if (f["stem"], f["row"], k[1]) in by_cell]
        f["unresolved"] = [f"var:{d['source']}.{n.replace('=', '-')}" for n in res["unresolved"]]
    return facts


def ratio_check(facts, dic, inputs):
    """Recompute every derived value whose expression is a plain A/B ratio of
    two dataset columns, and compare with the published value (rounded
    half-up to one decimal, as the dataset README says)."""
    by_id = {f["id"]: f for f in facts}
    checked = matched = 0
    mismatches = []
    for f in facts:
        d = dic[(f["stem"], f["column"])]
        res = inputs[(f["stem"], f["column"])]
        if not f["derived"] or len(res["columns"]) != 2 or res["unresolved"] or "/" not in d["variable"]:
            continue
        if re.search(r"[+()]|else", d["variable"].split(" where ")[0].replace("(EFALEVEL=2)", "")):
            continue
        if len(f["inputs"]) != 2:
            continue
        a, b = (by_id[i]["value"] for i in f["inputs"])
        if not b:
            continue
        calc = (Decimal(a) / Decimal(b) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        checked += 1
        if calc == Decimal(f["value"]):
            matched += 1
        else:
            mismatches.append({"fact": f["id"], "published": float(f["value"]), "recomputed": float(calc)})
    return {"checked": checked, "matched": matched, "mismatches": mismatches}


# -------------------------------------------------------------------- writers

def col_iri(stem, column):
    return f"col:{stem}.{column}"


def act_iri(fact_id):
    return "act:" + fact_id[len("fact:"):]


def used(facts, dic):
    cols = sorted({(f["stem"], f["column"]) for f in facts}, key=lambda k: (FILES.index(k[0]), k[1]))
    srcs = sorted({dic[k]["source_id"] for k in cols})
    unresolved = sorted({u for f in facts for u in f["unresolved"]})
    return cols, srcs, unresolved


def source_by_id(dic):
    out = {}
    for d in dic.values():
        out.setdefault(d["source_id"], d)
    return out


def source_label(sid):
    return "Computed by the dataset authors (sample method)" if sid == "derived" else f"IPEDS {sid}"


def survey_year_by_source(dic):
    """The dictionary gives one survey-year label per IPEDS source file."""
    years = defaultdict(set)
    for d in dic.values():
        years[d["source_id"]].add((d["survey_year"], d["ref_year"]))
    assert all(len(v) == 1 for v in years.values()), years
    return {k: next(iter(v)) for k, v in years.items()}


def column_block(dic, key, prov=False):
    d = dic[key]
    lines = [f"{col_iri(*key)} a kgn:Column{', prov:Entity' if prov else ''} ;",
             f"    rdfs:label {lit(d['label'])} ;",
             f"    kgn:datasetFile {lit(d['file'])} ;",
             f"    kgn:columnName {lit(d['column'])} ;"]
    if d["variable"]:
        lines.append(f"    kgn:ipedsVariable {lit(d['variable'])} ;")
    if d["derived"]:
        lines.append(f"    kgn:isDerived true ;")
        if d["notes"]:
            lines.append(f"    kgn:derivationNote {lit(d['notes'])} ;")
    if prov:
        lines.append(f"    prov:wasDerivedFrom src:{d['source_id']} .")
    else:
        if d["survey_year"]:
            lines.append(f"    kgn:surveyYear {lit(d['survey_year'])} ;")
        if d["ref_year"] is not None:
            lines.append(f"    kgn:referenceYear {d['ref_year']} ;")
        lines.append(f"    kgn:ipedsSourceFile src:{d['source_id']} .")
    return "\n".join(lines)


def var_block(v, prov=False):
    src = v.split(":")[1].split(".")[0]
    name = v.split(".", 1)[1].replace("-", "=")
    if prov:
        return (f"{v} a prov:Entity ; rdfs:label {lit(f'{src} {name} (not kept in the dataset)')} ;\n"
                f"    prov:wasDerivedFrom src:{src} .")
    return (f"{v} a kgn:Variable ; rdfs:label {lit(f'{src} {name} (not kept in the dataset)')} ;\n"
            f"    kgn:ipedsSourceFile src:{src} .")


def write_bare(facts, dic):
    seen, out = set(), []
    for f in facts:
        t = f"{f['s']} {f['p']} {f['o']} ."
        if t not in seen:
            seen.add(t)
            out.append(t)
    return PREFIXES + "\n".join(out) + "\n"


def write_rdf12(facts, dic):
    cols, srcs, unresolved = used(facts, dic)
    out = [f"src:{s} a kgn:SourceFile ; rdfs:label {lit(source_label(s))} ." for s in srcs]
    out += [column_block(dic, k) for k in cols]
    out += [var_block(v) for v in unresolved]
    out.append("")
    for f in facts:
        ann = [f"kgn:column {col_iri(f['stem'], f['column'])}"]
        links = f["inputs"] + f["unresolved"]
        if links:
            ann.append("kgn:derivedFrom " + ", ".join(links))
        out.append(f"{f['s']} {f['p']} {f['o']} ~ {f['id']}\n    {{| {' ; '.join(ann)} |}} .")
    return PREFIXES + "\n".join(out) + "\n"


def write_graphs(facts, dic):
    """One named graph per IPEDS source file. Graph metadata lives in the
    default graph. A fact's graph is the only provenance it carries."""
    _, srcs, _ = used(facts, dic)
    years = survey_year_by_source(dic)
    files = defaultdict(set)
    for f in facts:
        files[dic[(f["stem"], f["column"])]["source_id"]].add(dic[(f["stem"], f["column"])]["file"])
    out = []
    for s in srcs:
        label, ry = years[s]
        meta = [f"g:{s} a kgn:SourceGraph", f"rdfs:label {lit(source_label(s))}",
                f"kgn:ipedsSourceFile {lit(s if s != 'derived' else '(derived)')}"]
        if label:
            meta.append(f"kgn:surveyYear {lit(label)}")
        if ry is not None:
            meta.append(f"kgn:referenceYear {ry}")
        meta.append("kgn:datasetFile " + ", ".join(lit(x) for x in sorted(files[s])))
        out.append(" ;\n    ".join(meta) + " .")
    out.append("")
    by_graph = defaultdict(dict)  # dict keeps order and drops repeats
    for f in facts:
        t = f"    {f['s']} {f['p']} {f['o']} ."
        by_graph[dic[(f["stem"], f["column"])]["source_id"]][t] = None
    for s in srcs:
        out.append(f"g:{s} {{\n" + "\n".join(by_graph[s]) + "\n}")
    return PREFIXES + "\n".join(out) + "\n"


def write_graphs_per_fact(facts, dic):
    """Variant: one named graph per fact, named like the fact's reifier.
    The graph name carries the same links the RDF 1.2 reifier does."""
    cols, srcs, unresolved = used(facts, dic)
    out = [f"src:{s} a kgn:SourceFile ; rdfs:label {lit(source_label(s))} ." for s in srcs]
    out += [column_block(dic, k) for k in cols]
    out += [var_block(v) for v in unresolved]
    out.append("")
    for f in facts:
        links = f["inputs"] + f["unresolved"]
        meta = f"{f['id']} kgn:column {col_iri(f['stem'], f['column'])}"
        if links:
            meta += " ;\n    kgn:derivedFrom " + ", ".join(links)
        out.append(meta + " .")
        out.append(f"{f['id']} {{ {f['s']} {f['p']} {f['o']} }}")
    return PREFIXES + "\n".join(out) + "\n"


def write_prov(facts, dic):
    """PROV-O. PROV says what happened to an entity, but it has no way of its
    own to point at one RDF statement, so each fact's entity is its RDF 1.2
    reifier. Copied values are prov:wasGeneratedBy the dataset build;
    calculated values get their own prov:Activity that prov:used the input
    facts."""
    cols, srcs, unresolved = used(facts, dic)
    years = survey_year_by_source(dic)
    out = ["agent:nces a prov:Agent, prov:Organization ; rdfs:label \"National Center for Education Statistics\" .",
           "agent:kgn a prov:Agent ; rdfs:label \"IPEDS 2024 GEO Audit Test Dataset authors\" .",
           "act:build a prov:Activity ; rdfs:label \"Build the IPEDS 2024 GEO Audit Test Dataset v1.0\" ;",
           "    prov:wasAssociatedWith agent:kgn ;",
           "    prov:used " + ", ".join(f"src:{s}" for s in srcs if s != "derived") + " ."]
    for s in srcs:
        label, ry = years[s]
        meta = [f"src:{s} a prov:Entity", f"rdfs:label {lit(source_label(s))}"]
        meta.append("prov:wasAttributedTo " + ("agent:kgn" if s == "derived" else "agent:nces"))
        if label:
            meta.append(f"kgn:surveyYear {lit(label)}")
        if ry is not None:
            meta.append(f"kgn:referenceYear {ry}")
        out.append(" ;\n    ".join(meta) + " .")
    out += [column_block(dic, k, prov=True) for k in cols]
    out += [var_block(v, prov=True) for v in unresolved]
    out.append("")
    for f in facts:
        col = col_iri(f["stem"], f["column"])
        if f["derived"]:
            act = act_iri(f["id"])
            links = f["inputs"] + f["unresolved"]
            ann = ["a prov:Entity", "prov:wasDerivedFrom " + ", ".join([col] + links), f"prov:wasGeneratedBy {act}"]
            out.append(f"{f['s']} {f['p']} {f['o']} ~ {f['id']}\n    {{| {' ; '.join(ann)} |}} .")
            a = [f"{act} a prov:Activity", "prov:wasInformedBy act:build"]
            if links:
                a.append("prov:used " + ", ".join(links))
            out.append(" ;\n    ".join(a) + " .")
        else:
            out.append(f"{f['s']} {f['p']} {f['o']} ~ {f['id']}\n"
                       f"    {{| a prov:Entity ; prov:wasDerivedFrom {col} ; prov:wasGeneratedBy act:build |}} .")
    return PREFIXES + "\n".join(out) + "\n"


WRITERS = {"bare": (write_bare, "ttl"), "rdf12": (write_rdf12, "ttl"), "graphs": (write_graphs, "trig"),
           "graphs-per-fact": (write_graphs_per_fact, "trig"), "prov": (write_prov, "ttl")}


def build():
    dic = load_dictionary()
    facts = load_facts(dic)
    inputs = resolve_inputs(dic, {(f["stem"], f["column"]) for f in facts})
    facts = link_inputs(facts, dic, inputs)
    return dic, inputs, facts


def sample_facts(facts):
    """UCF's admit rate and the two facts it is calculated from."""
    by_id = {f["id"]: f for f in facts}
    main = by_id[f"fact:admissions-enrollment.{UCF}.admit_rate_pct"]
    return [by_id[i] for i in main["inputs"]] + [main]


def write_all(dic, facts):
    WORK.mkdir(exist_ok=True)
    (OUT / "sample").mkdir(parents=True, exist_ok=True)
    sample = sample_facts(facts)
    paths = {}
    for name, (fn, ext) in WRITERS.items():
        paths[name] = WORK / f"{name}.{ext}"
        paths[name].write_text(fn(facts, dic), encoding="utf-8")
        (OUT / "sample" / f"ucf-admit-rate.{name}.{ext}").write_text(fn(sample, dic), encoding="utf-8")
    return paths


if __name__ == "__main__":
    dic, inputs, facts = build()
    print(f"{len(dic)} dictionary rows; {len(facts):,} facts; "
          f"{sum(f['derived'] for f in facts):,} derived")
    dup = Counter((f["s"], f["p"], f["o"]) for f in facts)
    print(f"{sum(1 for v in dup.values() if v > 1)} triples stated by more than one dataset file")
    for k, v in inputs.items():
        if dic[k]["derived"]:
            print(f"  {k[0]}.{k[1]:28} {dic[k]['variable']:32} -> {[c[1] for c in v['columns']]} unresolved {v['unresolved']}")
    print(ratio_check(facts, dic, inputs) | {"mismatches": "..."})
    for name, p in write_all(dic, facts).items():
        print(f"{name:16} {p.stat().st_size / 1e6:6.1f} MB  {p}")
