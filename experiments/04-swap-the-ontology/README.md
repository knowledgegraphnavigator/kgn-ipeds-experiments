# Experiment 4: Same Data, Three Worldviews

> Arizona State University Campus Immersion charged out-of-state undergraduates $33,139 in tuition and required fees for 2024-25. Of its 2018 bachelor's-seeking cohort, 68% graduated within six years.

Both numbers come with context that matters: which students, which residency, which cohort, which year, which IPEDS file. An ontology decides where that context goes, or whether it goes anywhere at all.

This experiment writes the same 808 values (24 IPEDS measures for 45 institutions) three ways: in schema.org as JSON-LD, in a Wikidata-style statement model, and in a small purpose-built OWL ontology. It then asks all three the same six competency questions in SPARQL and checks every answer row against the CSVs.

**The answer:** all three models can be made to return the right numbers for five of the six questions. What differs is how. The Wikidata-style and OWL models answer every question with terms their vocabularies define. schema.org answers four questions only through conventions this markup invented (a free-text category, IPEDS codes in `propertyID`), answers one by matching words in names and descriptions, and can't answer the sixth: tuition has no source at all, and no figure has a year as data. The shortcut queries are where the shapes bite: the Wikidata-style `wdt:` triple returns up to six graduation rates per school, all for different cohorts.

[![One institution drawn in the Wikidata-style view, above the competency-question table](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/04-swap-the-ontology/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/04-swap-the-ontology/viz/)** to pick any of the 45 schools, switch between the three views of its tuition and graduation rate, and see which view answers which question. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## The three models

Each model holds the same 24 measures: undergraduate tuition and fees and graduate tuition at three residency levels, applicants, admits, admit rate, fall enrollment (total, undergraduate, graduate), the retention rate and its cohort, and graduation rates for the 2018 cohorts (GR2024) and the 2016 bachelor's cohort (GR200_24). Full examples for ASU are in [`output/sample/`](output/sample/).

**schema.org (JSON-LD).** A `CollegeOrUniversity` with a `PostalAddress`, `GeoCoordinates` and an IPEDS `identifier`. Tuition is an `Offer` under `makesOffer` (schema.org's `offers` property doesn't apply to organizations). Every other measure is a `PropertyValue` under `additionalProperty`, which `CollegeOrUniversity` inherits through `CivicStructure` and `Place`. schema.org has no property for an institution's enrollment, admit rate, retention or graduation rate, no slot for a cohort, and no residency or student level on a price. So this markup makes choices: `category: "Undergraduate"` on the offer, `eligibleRegion` (in-state) or `ineligibleRegion` (out-of-state) set to the home state, the IPEDS file and variable packed into `propertyID`, and the data dictionary's period text in `description`.

```json
{ "@type": "Offer", "name": "UG published tuition + required fees, out-of-state, 2024-25",
  "category": "Undergraduate", "price": 33139, "priceCurrency": "USD",
  "ineligibleRegion": { "@type": "State", "name": "AZ" } }
{ "@type": "PropertyValue", "name": "Bachelor's-seeking graduation rate within 150% (6 yrs)",
  "propertyID": "GR2024 GRTYPE 9/8", "value": 68, "unitText": "percent",
  "description": "GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024)" }
```

The 2018 cohort lives only inside that description, which names a 2021 cohort too.

**Wikidata-style statements (Wikibase RDF pattern).** Each value is a statement node with a main value (`ps:`), qualifiers (`pq:`) for student group, residency, academic year, cohort start year, timeframe, point in time and unit, and a reference (`prov:wasDerivedFrom`) whose `pr:P248` (stated in) points to an item for the IPEDS file. Best-rank statements also get a "truthy" `wdt:` triple straight from the school. Total enrollment is marked preferred over the undergraduate and graduate counts, so its truthy triple is the only one for students count (a choice made here; Wikidata's own ranking practice varies by item).

```turtle
ipeds:104151 p:tuitionAndFees kws:104151-ug_tuition_fees_out_of_state ;
    wdt:tuitionAndFees 33139 .
kws:104151-ug_tuition_fees_out_of_state a wikibase:Statement ;
    ps:tuitionAndFees 33139 ;
    pq:appliesToPart kwd:undergraduate ; pq:residency kwd:outOfState ;
    pq:academicYear "2024-25" ; pq:unit kwd:USD ;
    prov:wasDerivedFrom kwr:COST1_2024-CHG3AY3 .
kwr:COST1_2024-CHG3AY3 pr:P248 kwd:COST1_2024 ; pr:ipedsVariable "CHG3AY3" .
```

**This is not Wikidata.** Every namespace (`wdt:`, `p:`, `ps:`, `pq:`, `pr:`, items and statements) is minted under `https://knowledgegraphnavigator.com/wikibase/`. Seven real Wikidata property IDs are reused and linked with `skos:exactMatch`: P31 (instance of), P1771 (IPEDS ID), P856 (official website), P2196 (students count), P585 (point in time), P248 (stated in) and P625 (coordinate location). Every other property is minted here and named with a word (`tuitionAndFees`, `graduationRate`, `appliesToPart`, `cohortStartYear`...) rather than a P-number, so the two can't be confused. Items such as `kwd:undergraduate` and `kwd:COST1_2024` are local too.

**Custom OWL ontology.** [`ontology/kgn-ipeds.ttl`](ontology/kgn-ipeds.ttl) (281 triples) defines `Institution`, `Observation`, `TuitionCharge`, `CohortObservation`, `CohortRate`, `CohortCount`, `Cohort`, `Measure`, `SurveyFile`, `Period`, and enumerated classes for residency, student level, cohort type and unit. It declares domains and ranges and cardinality restrictions: every observation has exactly one institution, measure, value, unit and source file; every tuition charge exactly one residency and student level; every cohort exactly one type and entry year. A graduation rate points to a `Cohort` node, which the cohort count and the other rates for that cohort share.

```turtle
obs:104151-gr4_rate_150_bach_pct a kgn:CohortRate ;
    kgn:institution ipeds:104151 ; kgn:measure measure:graduation-rate ;
    kgn:value "68"^^xsd:decimal ; kgn:unit kgn:Percent ; kgn:normalTimePercent 150 ;
    kgn:cohort cohort:104151-bach-2018 ; kgn:statusDate "2024-08-31"^^xsd:date ;
    kgn:fromSurvey survey:GR2024 ; kgn:ipedsVariable "GRTYPE 9/8" .
cohort:104151-bach-2018 a kgn:Cohort ; kgn:institution ipeds:104151 ;
    kgn:cohortType kgn:BachelorsSeeking ; kgn:entryYear "2018"^^xsd:gYear .
```

## Results

Every query ran in Oxigraph (pyoxigraph 0.5.13) against all 45 schools. "Correct" counts answer rows that match the CSV exactly. Apart from schema.org on CQ5, whose rows have no year, no main query returned a wrong or extra row. Full numbers are in [`output/results.md`](output/results.md).

| Competency question | schema.org | Wikibase-style | Custom OWL |
|---|---|---|---|
| CQ1. Out-of-state undergraduate tuition and fees, 2024-25 | By convention, 41/41 | Direct, 41/41 | Direct, 41/41 |
| CQ2. Six-year graduation rate, 2018 bachelor's-seeking cohort | Text match, 33/33 | Direct, 33/33 | Direct, 33/33 |
| CQ3. Admit rate below 50%, fall 2024 | By convention, 11/11 | Direct, 11/11 | Direct, 11/11 |
| CQ4. Out-of-state minus in-state undergraduate tuition and fees | By convention, 41/41 | Direct, 41/41 | Direct, 41/41 |
| CQ5. Survey file, variable and year behind every figure | **Partial, 0/808** (file and variable for 583) | Direct, 808/808 | Direct, 808/808 |
| CQ6. 2018 bachelor's cohort: size and 4-, 5- and 6-year rates | By convention, 33/33 | Direct, 33/33 | Direct, 33/33 |

**Direct:** every condition in the query matches a term the vocabulary defines. **By convention:** the query depends on strings or codes the vocabulary doesn't define, so another publisher's markup would need a different query. **Text match:** the query depends on words in human-readable names and descriptions. **Partial:** part of the answer isn't in the graph.

What each query costs (lines exclude comments and prefixes; strings are string functions or string-valued codes the query relies on):

| | schema.org | Wikibase-style | Custom OWL |
|---|---|---|---|
| CQ1 lines / triple patterns / strings | 7 / 5 / 1 | 7 / 5 / 0 | 9 / 7 / 0 |
| CQ2 | 8 / 4 / 4 | 7 / 5 / 0 | 10 / 8 / 0 |
| CQ3 | 6 / 3 / 1 | 6 / 3 / 0 | 7 / 4 / 0 |
| CQ4 | 6 / 8 / 2 | 12 / 10 / 0 | 9 / 14 / 0 |
| CQ5 | 8 / 3 / 2 | 11 / 8 / 2 | 9 / 6 / 0 |
| CQ6 | 7 / 12 / 4 | 11 / 19 / 0 | 10 / 16 / 0 |

Size of each model:

| Model | Triples, all 45 schools | Triples per value | ASU sample file |
|---|---|---|---|
| schema.org JSON-LD | 6,717 | 8.3 | 179 |
| Wikibase-style statements | 10,329 | 12.8 | 351 |
| Custom OWL (281 ontology + 8,671 data) | 8,952 | 11.1 | 274 |

The Wikibase-style graph holds 1,078 statements, 827 truthy `wdt:` triples, 2,997 qualifier triples and 200 triples declaring its 25 properties. A closed-world SPARQL check of the OWL cardinality restrictions ran 7,236 instance checks and found 0 violations.

## Where each worldview strains

**schema.org flattens the context into words.** Nothing in schema.org says "out-of-state", "undergraduate", "2018 cohort" or "within 150% of normal time". The CQ2 query finds the right rate for all 33 schools only because the dictionary label happens to say "Bachelor's" and "150%" and the description happens to say "2018". Drop the year test and 32 schools return two rates: the 2018 cohort from GR2024 and the 2016 cohort from GR200_24, both bachelor's, both six-year. ASU's are 68% and 67%. The year can't be pulled out reliably either, since the GR2024 description names both a 2018 and a 2021 cohort.

**schema.org has nowhere to put a source on a price.** `Offer` has no `propertyID`, so the 225 tuition values carry no IPEDS file. For the other 583 values, the file and variable come back only by splitting this markup's `propertyID` string. That's why CQ5 is the one question schema.org can't answer.

**The Wikidata-style shortcut loses the qualifiers, and sometimes the values.** The `wdt:` triple is the short, fast way to query Wikibase, and it's the right tool for CQ3: one admission-rate statement per school, 11/11 correct. For tuition it returns every undergraduate residency level with nothing to tell them apart: 18 schools get two or three numbers. The other 23 get one, because their in-district, in-state and out-of-state prices are identical, and identical triples collapse into one. Those are exactly the 23 schools with a $0 gap in CQ4. For graduation rates, the shortcut returns up to six values per school, mixing cohorts, years and timeframes. At ASU it returns 55.6, 65.6, 67, 68 and 69: the all-students and bachelor's six-year rates are both 68, so they also collapse into one triple.

**The statement model has no cohort.** CQ6 needs a cohort size and three rates that describe the same students. The Wikidata-style query links four statements by repeating the same two qualifiers on each (19 triple patterns, the longest here). The OWL model has a `Cohort` node they all point to (16 patterns), and schema.org links them only through the shared `8` in four IPEDS codes.

**The custom ontology is precise and private.** It answers every question directly, and its restrictions say what a complete record looks like. But no search engine, LLM crawler or public knowledge base knows `kgn:TuitionCharge`. The ontology declares `kgn:Institution` a subclass of `schema:CollegeOrUniversity` as a start on mapping between the models, which is where most real projects end up: a purpose-built model inside, schema.org on the web pages, and Wikidata-style IDs for linking out.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/04-swap-the-ontology
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes the three graphs and prints their sizes
python run.py     # builds the graphs, runs every query, grades the answers (exit 0 = all checks pass)
python viz.py     # builds viz/index.html
```

`run.py` takes about a second. Full graphs go to `.work/`, which isn't committed.

## How it works

- **`build.py`** reads the CSVs and the data dictionary, defines the 24 measures (with their level, residency, cohort and year, checked against the dictionary's period text), and writes the three models to `.work/` plus ASU's records to `output/sample/`.
- **`ontology/kgn-ipeds.ttl`** is the OWL ontology. The OWL model loads it together with the instance data.
- **`queries/cq1/` to `queries/cq6/`** hold one SPARQL query per model, plus `*-shortcut.rq` versions for CQ1 to CQ3.
- **`run.py`** loads each model into Oxigraph, runs every query, compares every answer row with values computed straight from the CSVs, counts query lines and triple patterns (using rdflib's SPARQL parser), checks the OWL cardinality restrictions, and writes `output/results.md` and `output/results.json`.
- **`viz.py`** reads each school's real triples from the three models and writes `viz/index.html` from `viz_template.html`.

## Notes

- **Engines.** Oxigraph 0.5.13 parses the JSON-LD and Turtle and runs the SPARQL. rdflib 7.6.0 is used only to parse each query and count its triple patterns. The JSON-LD uses an inline `@context`, so nothing is fetched from schema.org.
- **No reasoning.** The OWL file is loaded as plain triples and queried without a reasoner; instances are typed with their most specific class. OWL is open-world, so a reasoner wouldn't flag a missing value. The cardinality check in `run.py` is a closed-world SPARQL count, not OWL inference.
- **Wikibase simplifications.** Values are plain literals, not full Wikibase value nodes (`psv:`, `wikibase:QuantityValue`), so units sit in a `pq:unit` qualifier. Years use `xsd:gYear` and dates `xsd:date` rather than Wikibase's `xsd:dateTime` with a precision. Fall-term figures get point in time 2024 with no term qualifier.
- **Judgments.** The "How" labels are a judgment about each query, not a measurement; `run.py` records the reason for each one. The schema.org markup is one reasonable way to write this data. Different choices would change the queries, which is the point: schema.org leaves those choices to each publisher.
- **Website URLs.** HD2024 often omits the scheme (`www.asu.edu/`), so `https://` is added to make an IRI.
- **Deviations from the synopsis.** The synopsis mentions `EducationalOccupationalProgram`; every measure here is institution-level, so programs aren't modeled. The visualization fades between views rather than morphing nodes from one layout to the next, because the three graphs don't share nodes to morph.

## Data

NCES IPEDS, 2024 collection year: HD2024 (directory), COST1_2024 (2024-25 charges), ADM2024 (fall 2024 admissions), EF2024A (fall 2024 enrollment), EF2024D (retention of the fall 2023 cohort), GR2024 (graduation rates; 4-year 2018 cohort, 2-year 2021 cohort, status as of August 31, 2024) and GR200_24 (4-year 2016 cohort). Values come from [`institutions`, `cost-aid`, `admissions-enrollment` and `outcomes`](../../data/), with meanings and periods from [`data-dictionary-v1.0.csv`](../../data/data-dictionary-v1.0.csv). See the dataset [README](../../data/README.md) for sources, sampling and known gaps, including that the GR2024 GRTYPE codes were inferred and should be checked against the IPEDS dictionary.
