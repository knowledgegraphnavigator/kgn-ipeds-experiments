# Experiment 7: Where Did This Fact Come From?

> UCF's fall 2024 admit rate is 40.1%.

That number comes from the ADM2024 survey file. Nobody reported it: the dataset calculated it by dividing 24,653 admits by 61,456 applicants, both also from ADM2024. A graph that stores only `ipeds:132903 kgn:admitRatePct 40.1` has thrown away all of that, and next year's survey will add a second admit rate it can't tell apart from this one.

This experiment attaches provenance to every one of the dataset's 120,241 facts, generated automatically from the [data dictionary](../../data/data-dictionary-v1.0.csv), in three ways: RDF 1.2 reifiers, named graphs in TriG, and W3C PROV-O. It loads each into Oxigraph, asks the same four provenance questions, and checks every answer against the dictionary. It then compares all three with Wikidata's qualifiers and references.

**The answer:** RDF 1.2 reifiers and PROV-O answer all four questions; named graphs, one per survey file, answer two and a half. Graph-level provenance is almost free (81 extra triples) and knows each fact's survey file and year, but it can't say which IPEDS variable a fact came from or which facts it was calculated from. Reifiers carry all of it for 3.16 times the bare graph. PROV-O carries the same information for 5.72 times, and it still needed RDF 1.2 reifiers to point at a single statement.

[![UCF's admit rate expanded into its reifier, dictionary column, source file and the two facts it was calculated from](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/07-provenance-three-ways/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/07-provenance-three-ways/viz/)** to expand four UCF facts in each approach and see what each one's query returns. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**Facts.** Every non-blank cell in the six dataset files is one fact: 120,241 in all, from 220 dictionary columns. In the five one-row-per-school files, `UNITID` names the subject. In `programs-v1.0.csv` the subject is the offering (school x CIP code x award level, as in Experiment 3), and `UNITID` becomes a `schema:provider` link. Those 120,241 facts make 120,198 distinct triples, because 43 facts repeat one another: `retention_rate_ft_pct` appears in both `admissions-enrollment` and `outcomes`, with the same values.

**Provenance from the dictionary.** Each dictionary row names the dataset file, the IPEDS survey file, the IPEDS variable and the survey year. [`build.py`](build.py) turns that into provenance with no hand-written facts:

- **Derived or copied.** A column is derived when its IPEDS variable is an expression (`ADMSSN/APPLCN`, `GRTYPE 9/8`, `CIPCODE[:2]`) or its source is `(derived)`. That marks 21 columns and 24,723 facts.
- **Calculated from what.** The expression's variable names are matched to other columns from the same file and survey (`ADMSSN` is `admits`). Each derived fact then links to the input facts in the same row. Variables the dataset didn't keep become named placeholders instead, like `var:GR2024.GRTYPE-9`.
- **Survey year.** The dictionary's survey-year label is kept as text, plus a reference year: the first year the label mentions once the file's own name is removed. GR2024's label begins "4-yr institutions 2018 entering cohort", so its reference year is 2018.

The four approaches, shown for the running example. Full files for UCF's admit rate and its two inputs are in [`output/sample/`](output/sample/).

**RDF 1.2 reifiers** (Turtle). Each fact gets a reifier named for the fact. The reifier points to its dictionary column, which carries the source file, variable and survey year, and to the reifiers of its inputs.

```turtle
ipeds:132903 kgn:admitRatePct 40.1 ~ fact:admissions-enrollment.132903.admit_rate_pct
    {| kgn:column col:admissions-enrollment.admit_rate_pct ;
       kgn:derivedFrom fact:admissions-enrollment.132903.admits,
                       fact:admissions-enrollment.132903.applicants |} .

col:admissions-enrollment.admit_rate_pct a kgn:Column ;
    kgn:ipedsSourceFile src:ADM2024 ; kgn:ipedsVariable "ADMSSN/APPLCN" ;
    kgn:surveyYear "Fall 2024 admissions" ; kgn:referenceYear 2024 ;
    kgn:datasetFile "admissions-enrollment-v1.0.csv" ; kgn:isDerived true .
```

Experiment 3 showed how one `<< >>` file means different things under the 2021 RDF-star report and RDF 1.2 ([where the number goes wrong](../03-rdf-vs-property-graph/README.md#where-the-number-goes-wrong)). Here every reifier is named, so that ambiguity doesn't arise, and the retention-rate triple shows why RDF 1.2's many-reifiers-per-triple reading matters: the one triple has two reifiers, one per dataset file.

**Named graphs** (TriG). One graph per IPEDS survey file: 13 graphs, including one for the two sample-stratum columns the dataset authors computed. Metadata about each graph sits in the default graph. A fact's graph is the only provenance it has.

```trig
g:ADM2024 a kgn:SourceGraph ; kgn:ipedsSourceFile "ADM2024" ;
    kgn:surveyYear "Fall 2024 admissions" ; kgn:referenceYear 2024 ;
    kgn:datasetFile "admissions-enrollment-v1.0.csv" .

g:ADM2024 {
    ipeds:132903 kgn:admits 24653 .
    ipeds:132903 kgn:applicants 61456 .
    ipeds:132903 kgn:admitRatePct 40.1 .
}
```

**PROV-O** (Turtle). Each fact's reifier is a `prov:Entity` that `prov:wasDerivedFrom` its dictionary column, which `prov:wasDerivedFrom` the IPEDS source file (a `prov:Entity` attributed to NCES, carrying the survey year). Copied values `prov:wasGeneratedBy` one shared `act:build` activity, which `prov:used` the 12 IPEDS files. Each calculated value gets its own `prov:Activity` that `prov:used` the input facts.

```turtle
ipeds:132903 kgn:admitRatePct 40.1 ~ fact:admissions-enrollment.132903.admit_rate_pct
    {| a prov:Entity ;
       prov:wasDerivedFrom col:admissions-enrollment.admit_rate_pct,
           fact:admissions-enrollment.132903.admits, fact:admissions-enrollment.132903.applicants ;
       prov:wasGeneratedBy act:admissions-enrollment.132903.admit_rate_pct |} .
act:admissions-enrollment.132903.admit_rate_pct a prov:Activity ;
    prov:wasInformedBy act:build ;
    prov:used fact:admissions-enrollment.132903.admits, fact:admissions-enrollment.132903.applicants .
```

**A fourth, not in the plan: one named graph per fact.** The graph name does the reifier's job, and its metadata in the default graph is the same as the reifier's. It's included because it's the usual answer to "named graphs can't reach one statement."

**Bare facts** are the baseline: the 120,198 triples and nothing else.

## Results

All approaches were loaded with all 120,241 facts into Oxigraph 0.5.13 (pyoxigraph). Full numbers are in [`output/results.md`](output/results.md).

| Approach | Statements | Overhead vs bare | Per fact | x bare |
|---|---|---|---|---|
| Bare facts | 120,198 | 0 | 0 | 1.00 |
| Named graphs, one per survey file | 120,279 (120,198 quads in 13 graphs + 81 triples) | 81 | 0.00 | 1.00 |
| Named graphs, one per fact | 259,908 (120,241 quads in 120,241 graphs + 139,667 triples) | 139,710 | 1.16 | 2.16 |
| RDF 1.2 reifiers | 380,106 | 259,908 | 2.16 | 3.16 |
| PROV-O on RDF 1.2 reifiers | 687,459 | 567,261 | 4.72 | 5.72 |

The four questions, checked against answers computed straight from the CSVs and the dictionary:

| Approach | Q1 Where did UCF's admit rate come from? | Q2 Which facts came from ADM2024? | Q3 Which facts are derived, and from what? | Q4 Which facts describe a survey year before 2024? |
|---|---|---|---|---|
| Bare facts | value only | no | no | no |
| Named graphs, one per survey file | partial: no variable, no inputs | ✓ 418 | no | ✓ 105,645 |
| Named graphs, one per fact | ✓ | ✓ 418 | ✓ 24,723 | ✓ 105,645 |
| RDF 1.2 reifiers | ✓ | ✓ 418 | ✓ 24,723 | ✓ 105,645 |
| PROV-O on RDF 1.2 reifiers | ✓ | ✓ 418 | ✓ 24,723 | ✓ 105,645 |

- **Q1.** The dictionary says ADM2024, variable `ADMSSN/APPLCN`, "Fall 2024 admissions", `admissions-enrollment-v1.0.csv`, calculated from admits (24,653) and applicants (61,456). Reifiers, PROV-O and per-fact graphs return all of it. Per-file graphs return the value, source, survey year and dataset file.
- **Q2.** 418 facts about 29 schools came from ADM2024. Every approach with provenance gets it right; for per-file graphs it's the whole graph.
- **Q3.** 24,723 facts are derived; 16,599 of them link to at least one input fact. Per-file graphs can't answer: copied and calculated values from one survey file share a graph, and a graph can't point at other facts.
- **Q4.** 105,645 facts (87.9%) describe a survey year that starts before 2024: C2024_A and C2024DEP (2023, 72,306 and 32,136 facts), SFA2324 (2023, 748), GR2024 (2018, 329) and GR200_24 (2016, 126).

The same Q1 query was also run for three more UCF facts (the six-year bachelor's graduation rate, the Pell share and the retention rate). Every approach returned the same pattern, and all answers matched the dictionary. As a separate check, the 181 derived values that are a plain ratio of two input facts (admit rate, yield, nonresident share, Hispanic share, all-student graduation rate) were recomputed from those facts, and all 181 match the published value to one decimal.

## What the provenance shows

**Most of the provenance belongs to the column, not the statement.** Source file, variable and survey year are the same for every fact in a column, so 220 dictionary entries carry them for all 120,241 facts. The only provenance that differs from one statement to the next is the derivation: 17,246 links from derived facts to their input facts, and 338 links to variables the dataset didn't keep. That's why per-file graphs get so far for 81 triples, and why the reifier approaches spend most of their overhead (two triples per fact: `rdf:reifies` and the link to the column) on pointing at the statement at all.

**That changes as soon as a predicate has two sources.** `kgn:admitRatePct` will get a fall 2025 value. With no statement-level provenance, the graph would hold two admit rates for UCF and nothing to tell them apart. The 43 retention-rate facts already show the problem in miniature: the bare graph and the per-file graphs keep the triple once and lose which file stated it, while reifiers keep one per file.

**The derivation chain breaks where the dataset stopped keeping inputs.** Of the 24,723 derived facts, 16,294 link to every input, 305 more link to some, and 8,124 to none. Most of the derived facts are three columns in the programs file (8,034 rows each). `cip_2digit` and `cip_family` trace back to `cipcode`. `distance_ed_available` ("derived from DE/DES counts") and the two sample-stratum columns have no formula to parse, so nothing links. The graduation rates link to the cohort count but not the completer count: `GRTYPE 9/8` needs GRTYPE 9, which the dataset never kept. The distance-ed shares need `EFDETOT`, which isn't a column either. The chain ends at a named placeholder rather than a fact, and the graph says so.

**The "2024" dataset is mostly about earlier years.** 87.9% of the facts describe a period that starts before 2024, almost all of them completions (July 2023 to June 2024). Every source file is from the 2024 collection, so a question about collection year would get a different answer: none. The reference year is a choice, and the provenance has to say which one it means. It also can't be more precise than its source: the dictionary gives GR2024 one survey-year label covering both the 2018 four-year cohort and the 2021 two-year cohort, so the two-year rates get 2018 too.

**PROV-O needs care with `prov:used`.** The shared build activity used all 12 IPEDS files. A first version of the Q1 query followed `prov:wasGeneratedBy` and `prov:used` from every fact and reported all 12 files as the inputs to UCF's Pell share. The fixed query only follows calculation activities (`prov:wasInformedBy act:build`). PROV-O's terms are general on purpose, so the graph has to make distinctions like this one explicit, and every query has to respect them.

## Compared with Wikidata

This comparison is conceptual. Nothing was fetched from or checked against Wikidata; the visualization's Wikidata view is a sketch filled in from the dictionary.

Wikidata gives every claim a statement node, which is the same move as a named RDF 1.2 reifier. It then splits what this experiment lumped together as "provenance":

| Piece | This experiment | Wikidata pattern |
|---|---|---|
| The value | the triple | `ps:` main value on the statement node |
| Survey year | provenance on the column, graph or source | qualifier, `P585` point in time. It changes what the claim means. |
| Source survey file | provenance | reference, `P248` stated in (an item for the file) |
| Dataset file or URL | provenance | reference, `P854` reference URL; `P813` retrieved for the date |
| Formula | `kgn:ipedsVariable` | qualifier such as `P459` determination method |
| Input facts | `kgn:derivedFrom`, `prov:used` | no standard way to point at other statements |
| Which value is current | not modeled | rank: preferred for the newest year, normal for older ones |

References link to statements with `prov:wasDerivedFrom` in Wikidata's RDF export, so PROV-O is already part of that model. Two lessons carry over. The survey year isn't only provenance: "40.1% for fall 2024" and "40.1%" are different claims, and a graph that keeps the year only as provenance is relying on its provenance to say what the fact means. And ranks are one answer to the fall 2025 problem: keep both values, and mark which one is current.

## What each approach costs

- **Named graphs, one per survey file, are nearly free** and answer the questions people ask first: where did this come from, and how old is it? They can't reach one statement, so they can't record a formula or an input, and duplicate triples from two files collapse into one.
- **RDF 1.2 reifiers answer everything** for about two extra triples per fact, and the facts stay ordinary triples in the default graph. The cost is RDF 1.2 support: Oxigraph 0.5 has it, but not every store does yet.
- **One named graph per fact also answers everything**, at 2.16 times the bare graph, and works in any store that supports named graphs. The trade-off is that the facts live only inside their 120,241 graphs, so a query over the default graph sees none of them unless the store unions the graphs.
- **PROV-O adds a shared vocabulary for entities, activities and agents** that other tools understand, at 5.72 times the bare graph. It doesn't replace a statement-level handle; here it sits on RDF 1.2 reifiers, and it could equally sit on per-fact graphs.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/07-provenance-three-ways
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes all five graphs and prints sizes and derivations
python run.py     # builds, loads and queries every approach (exit 0 = no wrong answers)
python viz.py     # builds viz/index.html
```

`run.py` takes about 15 seconds, most of it loading the PROV-O and reifier graphs. Generated graphs (about 90 MB) go to `.work/`, which isn't committed.

## How it works

- **`build.py`** reads the dictionary and the six CSVs, classifies derived columns, resolves their inputs, and writes each approach as Turtle or TriG to `.work/`, plus the UCF admit-rate example to `output/sample/`.
- **`queries/q1/` to `queries/q4/`** hold one SPARQL query per approach. A file with only comments means the approach can't answer that question, and says why.
- **`run.py`** loads each graph into Oxigraph, runs the queries, compares them with answers computed from the CSVs and dictionary, recomputes the plain ratios, extracts the provenance tree for each example fact, and writes `output/results.json` and `output/results.md`.
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Engine.** pyoxigraph 0.5.13, which implements RDF 1.2 and SPARQL 1.2 (triple terms, `rdf:reifies`, `~ reifier {| |}` annotation syntax). RDF 1.2 Concepts became a W3C Candidate Recommendation with its April 2026 snapshot and was still at that stage (Candidate Recommendation Draft of November 16, 2026) as of late November 2026. PROV-O has been a W3C Recommendation since 2013.
- **Input resolution is a rule, not a reading.** The input facts in Q3 come from matching variable names in the dictionary's expressions, with documented rules in `build.py` (same file and survey, same qualifier, a range like `LEVEL1A-LEVEL19` matches every `LEVEL` column, columns with no data are skipped). Q3's "from what" is checked against that rule, not against an independent source. The ratio recomputation is the independent check, and it covers only 181 facts.
- **Dictionary caveats carry through.** The dictionary marks several labels as inferred (GR2024 GRTYPE codes, C2024DEP `DE`/`DES` suffixes). Provenance generated from it repeats those caveats in `kgn:derivationNote`; it can't make them more certain.
- **Wikidata** property IDs (P585, P459, P248, P854, P813) are standard Wikidata properties named from documentation, not from a query run here.

## Data

NCES IPEDS, 2024 collection year: HD2024, IC2024, ADM2024, EF2024A, EF2024A_DIST, EF2024D, COST1_2024, SFA2324, GR2024, GR200_24, C2024_A and C2024DEP, through all six files of the dataset and its data dictionary. See the dataset [README](../../data/README.md) for sources, sampling and known gaps.
