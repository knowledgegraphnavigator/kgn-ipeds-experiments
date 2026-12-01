# Experiment 9: Red Nodes: Validating a Graph with SHACL

> Mayo Clinic College of Medicine and Science is a graduate-only institution in IPEDS. It also enrolled 309 undergraduates in fall 2024.

A graph is only as good as the rules it's checked against. This experiment builds one RDF graph of the whole dataset (institutions, prices, admissions, enrollment, outcomes and 8,034 program offerings), writes 28 SHACL shapes that say what the data should look like, and runs them with pyshacl. Every node that breaks a shape turns red (Violation), amber (Warning) or blue (Info).

**The answer:** the final shapes find no Violations and 1,369 results in all: 1,328 Warnings and 41 Info. Most of them, 1,259, are gaps the dataset README already documents: no accreditor, no CIP titles, raw codes, labels still marked "verify". That leaves 103 results that point at the data itself, plus 7 notes. Two of my first shapes were wrong, not the data, and had to be relaxed after the first run. They had produced 79 Violations between them.

[![A grid of 45 institution nodes, all amber, beside a list of failed constraints](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/09-shacl-data-quality/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/09-shacl-data-quality/viz/)** to filter by severity and by kind of result, switch to the shapes as first written, and click any school or constraint to see why it failed. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**The graph** ([`build.py`](build.py)) has 115,257 triples. Each institution is a `schema:CollegeOrUniversity` with its identifiers, address and coded fields. Admissions, enrollment, outcomes and the IPEDS service flags are `kgn:` properties on the same node. Prices are `schema:Offer` nodes with a `schema:UnitPriceSpecification`. The published undergraduate tuition and fees is a `schema:CompoundPriceSpecification` whose `priceComponent`s are average tuition and required fees. Each programs row is a `schema:EducationalOccupationalProgram` pointing to the school, a CIP `schema:DefinedTerm` and an award level (`schema:EducationalOccupationalCredential`).

| Class | Nodes |
|---|---|
| CollegeOrUniversity | 45 |
| EducationalOccupationalProgram | 8,034 |
| DefinedTerm (CIP codes) | 1,065 |
| Offer | 851 |
| UnitPriceSpecification | 974 |
| CompoundPriceSpecification | 123 |
| MonetaryAmount (average aid) | 304 |
| EducationalOccupationalCredential (award levels) | 12 |

The mapping writes what the CSVs say and fixes nothing. A URL without a scheme stays that way, and a blank stays absent.

**The vocabulary** ([`ontology/kgn-ipeds.ttl`](ontology/kgn-ipeds.ttl), generated from the data dictionary) says, for each `kgn:` property, which IPEDS variable it comes from, whether it is a percent (35 are), whether it is an outcome rate (16), which student population it describes, and whether the README says its label still needs verifying (34). Several shapes read these annotations instead of listing properties. The rate check covers every property typed `kgn:PercentProperty`, so a new rate column is covered as soon as it's declared.

**The shapes** are in [`shapes/`](shapes/): 16 use core SHACL (`sh:minCount`, `sh:datatype`, `sh:pattern`, `sh:class`, `sh:lessThanOrEquals`) and 12 use SPARQL-based constraints for cross-field arithmetic and conditions. Each shape has a comment explaining its severity. Shapes that are expected to fail because of a documented gap carry a `kgn:knownGap` annotation that quotes the README, so `run.py` can tell a known gap from a new problem. The two first drafts are kept in [`shapes/before-relaxing/`](shapes/before-relaxing/).

## How severity was chosen

- **Violation** when a failure means the data is wrong or can't be joined: identifiers, award levels, currencies, rates outside 0 to 100, counts that don't add up, an undecoded religious affiliation code, a graduation rate on a graduate-only school. A wrong number published as structured data gets quoted by search engines and LLMs as fact.
- **Warning** when something expected is missing, or two sources disagree and a person has to look: no accreditor, no CIP title, raw codes, relative URLs, a program at a level the school's own flags don't list.
- **Info** when it's worth knowing but isn't a defect: labels still marked "verify", an award-level flag with no program rows yet, undergraduates at a graduate-only school.

## Results

Full tables are in [`output/results.md`](output/results.md).

| Shape | Severity | Results | Reading |
|---|---|---|---|
| CIP term has a title | Warning | 1,065 | Documented gap |
| Admissions, aid, net price, application and veterans URLs are absolute | Warning | 95 (27 schools) | Data problem |
| Institution names its institutional accreditor | Warning | 45 | Documented gap |
| Meal plan code has a decoded label | Warning | 45 | Documented gap |
| All-programs-distance code has a decoded label | Warning | 45 | Documented gap |
| Field label verified against the IPEDS dictionary | Info | 34 | Documented gap |
| Homepage URL is absolute | Warning | 25 | Documented gap |
| Published tuition and fees within 10% of its components | Warning | 6 (2 schools) | Data problem |
| Graduate-only institutions: undergraduate students or certificates | Info | 4 (2 schools) | Note |
| IC award-level flags have at least one program row | Info | 3 (3 schools) | Note |
| Graduate-only institutions offer no undergraduate degrees | Warning | 1 | Data problem |
| Award levels with programs are listed in the school's IC flags | Warning | 1 | Data problem |
| 16 other shapes | 14 Violation, 2 Warning | 0 | Pass |

**By institution.** Every school gets the same three documented-gap Warnings (accreditor, meal-plan code, distance code). Beyond those, 32 of the 45 have at least one more result, almost all relative URLs. Touro University California has the most (8), Mayo Clinic College has 6, and 13 schools have nothing beyond the three gaps. The per-school table is in `results.md`.

## Three kinds of red

**Documented gaps (1,259 results).** These fail because the README says they will.

- No institutional accreditor for any school: College Scorecard isn't joined yet. schema.org has no "accredited by" property on an organization, so the shape checks `schema:hasCredential / schema:recognizedBy`.
- No title on any of the 1,065 CIP codes: `cip_title` is blank by design.
- Meal plan (COST1 BOARD) and DISTNCED are raw codes with no labels, on all 45 schools.
- 34 properties whose labels were inferred. Here the focus node is the property, not a school, because the doubt is about what the field means, not any one value. Adding `kgn:verifiedAgainst "IC2024_Dict"` to a property clears it.
- 25 homepage URLs have no `https://`. The data dictionary says the scheme is "often omitted."

`run.py` fails if any of these shapes stops firing, so the README and the data can't drift apart silently.

**Data problems (103 results).** Nothing documents these.

- **95 office URLs without a scheme at 27 schools.** The dictionary mentions this only for the homepage. In `schema:url`, `www.asu.edu/` is a relative URL, and a consumer resolves it against the page it sits on.
- **Touro University California says it offers an associate's degree.** Its IPEDS category is "graduate with no undergraduate degrees," and its IC2024 award-level flags include associate's. The programs file has no associate's row for Touro either. One of the two IPEDS codes is wrong.
- **Brigham Young University has a postbaccalaureate certificate program row** (CIP 30.1401, one completion) at a level its IC2024 flags don't list. The two surveys disagree.
- **Mayo Clinic College's published undergraduate tuition and fees is $3,257, but its average tuition plus required fees is $9,040.** Midwestern Baptist Theological Seminary's is $10,120 against $11,530. Each school has three results, one per residency.

**Notes (7 results).** Mayo reports 309 undergraduates and undergraduate certificate programs at two levels; Touro reports 23 undergraduates. Howard, Fond du Lac and Touro each have an IC2024 award-level flag with no matching program row. IC2024 describes 2024-25 and the completions file covers awards from July 2023 to June 2024, so that's weak evidence.

## Two shapes I had to relax

**Graduate-only schools.** My first shape said a graduate-only school (INSTCAT = 1) carries no undergraduate data at all. It produced 55 Violations: 41 on Mayo and 14 on Touro, from undergraduate enrollment, admissions, aid, prices, award levels and Mayo's 15 undergraduate certificate offerings. The category's label says "no undergraduate *degrees*," not "no undergraduates." Certificates aren't degrees. The rule became three shapes, each with the severity its failure deserves:

- No undergraduate outcome rates (Violation): IPEDS doesn't collect graduation or retention rates for these schools. Both pass. A retention cohort of 0 isn't flagged, because it says there was nobody to measure.
- No undergraduate degree levels (Warning): Touro fails, on its associate's flag.
- Undergraduate students or certificates (Info): both schools, 4 notes.

**Tuition.** My first shape said a compound price equals the sum of its components: published tuition and fees (COST1 CHG*AY3) equals average tuition (TUITION*) plus required fees (FEE*), within $1. It produced 24 Violations at 8 schools. The data dictionary labels them "published" and "average." They're different IPEDS measures, so equality isn't a rule. The final shape is a Warning when the two differ by more than 10%, which leaves Mayo and Midwestern Baptist.

Switch the visualization to "Before relaxing" to see both drafts.

## Does every passing shape bite?

A shape that never fires might just be a shape that can't fire. `run.py` builds a 4-school copy of the graph (Arizona State, BYU, Mayo and Touro), seeds one defect per shape that passes on the real data, and checks that the right shape catches it on the right node. All 16 of 16 did. The defects include an OPE ID read as a number (`00108100` to `108100`, which is what a type-guessing CSV reader does), a CIP code read as a number, a graduation rate of 104, more admits than applicants, a price with no currency, and a religious affiliation code with its label dropped. The list is in `results.md`.

The "verify" fields get one more test. SHACL can't check what a label means, but it can check what the label implies. If "accepts none of these credit types" is true while "accepts AP credit" is also true, one guessed label is wrong. All six implication checks pass, but some had little to work with: "none of the above" is true at 3 schools, "no veteran services" at 1, and DISTNCED = 1 at 2 (American Public University System and Western Governors University, both 100% exclusively online, which supports reading 1 as "yes"). A pass here is evidence for the labels, not proof.

## SHACL, JSON Schema and the Rich Results Test

This comparison is conceptual. Nothing here was run through JSON Schema or Google.

- **JSON Schema** validates one JSON document's shape: required keys, types, patterns, ranges, and `if`/`then` conditions inside one record. That covers the identifier patterns, the currency, the 0 to 100 range and most of the graduate-only rules, if all of a school's data sits in one document. It can't follow links between documents: "the award level this offering points to is an undergraduate degree", "a program row exists at every flagged level" and "CIP terms shared by many schools have titles" all need the graph. It also checks the JSON, not the meaning. Two JSON-LD documents that are the same graph can pass or fail differently.
- **Google's Rich Results Test** checks markup against the properties Google requires or recommends for the rich result types it supports, and reports whether a page is eligible. It doesn't know your business rules. As far as I know, there's no rich result type for a college's tuition or graduation rate, and none of these checks would apply to a 104% graduation rate or a graduate-only school offering an associate's degree. The schema.org validator checks vocabulary use, not your data's values.
- **SHACL** validates the graph itself, with your own rules, at whatever severity you choose, and its results are RDF you can query. The cost is writing and maintaining the shapes, and for SPARQL-based constraints, knowing your engine. See Notes.

Teams that publish structured data at scale can treat shapes like unit tests: run them on every build, expect documented gaps to fail, and fail the build on Violations.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/09-shacl-data-quality
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes .work/graph.nt, the vocabulary and the sample, and prints node counts
python run.py     # validates, runs the seeded defects, writes output/ (exit 0 = no Violations, gaps still fire, all defects caught)
python viz.py     # builds viz/index.html
```

`run.py` takes about 35 seconds; validating the full graph takes about 24 of them. The full graph and the full validation report go to `.work/`, which isn't committed.

## How it works

- **`build.py`** reads the six CSVs and the data dictionary, builds the graph with rdflib and writes the vocabulary to `ontology/kgn-ipeds.ttl`. One institution's slice (Touro, UNITID 459736) is in [`output/sample/graph-459736.ttl`](output/sample/graph-459736.ttl).
- **`shapes/*.ttl`** are the final shapes, grouped by topic: identifiers, programs, prices, rates, graduate-only, labels, publishing. `_prefixes.ttl` declares prefixes for the SPARQL constraints.
- **`run.py`** validates the graph once against every shape (final and first drafts), splits the results into the two views, sorts them into documented gaps, data problems, notes and too-strict shapes, runs the seeded-defect tests, and writes `output/results.md` and `output/results.json`. Touro's results are in [`output/sample/report-459736.ttl`](output/sample/report-459736.ttl) as a standard SHACL validation report.
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Engine.** pyshacl 0.40.2 on rdflib 7.6.0. pyshacl runs SPARQL constraints once per focus node through rdflib's query engine, which orders triple patterns by how many constants they contain and doesn't know `$this` is already bound. My first versions took minutes. Starting each query with `$this a <Class>` and targeting the node the rule is about (the compound price, not the school) brought the full run to about 24 seconds. pyshacl also rejects a constraint whose text matches its `SERVICE` check, and a message containing the word "service" followed by a space tripped it.
- **What's "documented."** Shapes count as documented gaps when `data/README.md` or the data dictionary says so. The README's "verify" list includes the SLO (ROTC, study abroad and similar) fields, which the dictionary's notes don't mark. The README also says RELAFFIL code 102 was left raw, but no school in this sample has code 102, so the religious-affiliation shape passes.
- **Severity is a choice.** In standard SHACL, any validation result makes `sh:conforms` false, whatever its severity; severity is a label for the consumer. pyshacl's `allow_warnings=True` option, used here, is a pyshacl extension that lets Warning and Info results through, so only Violations make this graph non-conforming.
- **Standards.** SHACL 1.0 has been a W3C Recommendation since July 2017. The W3C Data Shapes Working Group is drafting SHACL 1.2 (SHACL 1.2 Core was a Working Draft as of November 2026); nothing here depends on it.
- **The tuition threshold.** 10% is a judgment call. Of the eight schools the strict version flagged, only Mayo and Midwestern Baptist differ by more than 10%.

## Data

NCES IPEDS, 2024 collection year: HD2024, IC2024, COST1_2024, ADM2024, EF2024A, EF2024A_DIST, EF2024D, GR2024, GR200_24, SFA2324, C2024_A and C2024DEP, as prepared in all six CSVs of the dataset and its data dictionary. See the dataset [README](../../data/README.md) for sources, sampling and known gaps.
