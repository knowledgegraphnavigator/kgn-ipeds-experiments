# Results: same data, three worldviews

45 institutions, 24 measures, 808 non-blank values. Engine: pyoxigraph 0.5.13.

## Size

| Model | Triples | Triples per value | One institution (ASU) | File |
|---|---|---|---|---|
| schema.org JSON-LD | 6,717 | 8.3 | 179 | 244 KB |
| Wikibase-style statements | 10,329 | 12.8 | 351 | 398 KB |
| Custom OWL ontology + data | 8,952 | 11.1 | 274 | 324 KB |

Wikibase: 1,078 statements, 827 truthy wdt: triples, 2,997 qualifier triples, 200 triples declaring properties.
OWL: 281 ontology triples + 8,671 data triples. Closed-world cardinality check: 7,236 instance checks, 0 violations.

## Competency questions

Correct = answer rows that match the CSV exactly. Patterns = triple patterns in the query. Strings = string functions or string-valued codes the query depends on.

| CQ | Question | Model | How | Correct | Extra | Lines | Patterns | Strings |
|---|---|---|---|---|---|---|---|---|
| CQ1 | Out-of-state undergraduate tuition and fees, 2024-25 | schema | convention | 41/41 | 0 | 7 | 5 | 1 |
| CQ1 | Out-of-state undergraduate tuition and fees, 2024-25 | wikibase | direct | 41/41 | 0 | 7 | 5 | 0 |
| CQ1 | Out-of-state undergraduate tuition and fees, 2024-25 | owl | direct | 41/41 | 0 | 9 | 7 | 0 |
| CQ2 | Six-year graduation rate, 2018 bachelor's-seeking cohort | schema | text | 33/33 | 0 | 8 | 4 | 4 |
| CQ2 | Six-year graduation rate, 2018 bachelor's-seeking cohort | wikibase | direct | 33/33 | 0 | 7 | 5 | 0 |
| CQ2 | Six-year graduation rate, 2018 bachelor's-seeking cohort | owl | direct | 33/33 | 0 | 10 | 8 | 0 |
| CQ3 | Admit rate below 50%, fall 2024 | schema | convention | 11/11 | 0 | 6 | 3 | 1 |
| CQ3 | Admit rate below 50%, fall 2024 | wikibase | direct | 11/11 | 0 | 6 | 3 | 0 |
| CQ3 | Admit rate below 50%, fall 2024 | owl | direct | 11/11 | 0 | 7 | 4 | 0 |
| CQ4 | Out-of-state minus in-state undergraduate tuition and fees | schema | convention | 41/41 | 0 | 6 | 8 | 2 |
| CQ4 | Out-of-state minus in-state undergraduate tuition and fees | wikibase | direct | 41/41 | 0 | 12 | 10 | 0 |
| CQ4 | Out-of-state minus in-state undergraduate tuition and fees | owl | direct | 41/41 | 0 | 9 | 14 | 0 |
| CQ5 | Survey file, variable and year behind every figure | schema | partial | 0/808 (file+variable 583/808) | 583 | 8 | 3 | 2 |
| CQ5 | Survey file, variable and year behind every figure | wikibase | direct | 808/808 (file+variable 808/808) | 0 | 11 | 8 | 2 |
| CQ5 | Survey file, variable and year behind every figure | owl | direct | 808/808 (file+variable 808/808) | 0 | 9 | 6 | 0 |
| CQ6 | 2018 bachelor's cohort: size and 4-, 5-, 6-year rates | schema | convention | 33/33 | 0 | 7 | 12 | 4 |
| CQ6 | 2018 bachelor's cohort: size and 4-, 5-, 6-year rates | wikibase | direct | 33/33 | 0 | 11 | 19 | 0 |
| CQ6 | 2018 bachelor's cohort: size and 4-, 5-, 6-year rates | owl | direct | 33/33 | 0 | 10 | 16 | 0 |

## Shortcut queries

| CQ | Model | Query | Correct | Extra rows | Schools with several answers | Max answers per school |
|---|---|---|---|---|---|---|
| CQ1 | schema | `cq1/schema-shortcut.rq` | 41/41 | 65 | 40 | 4 |
| CQ1 | wikibase | `cq1/wikibase-shortcut.rq` | 41/41 | 19 | 18 | 3 |
| CQ2 | schema | `cq2/schema-shortcut.rq` | 33/33 | 32 | 32 | 2 |
| CQ2 | wikibase | `cq2/wikibase-shortcut.rq` | 33/33 | 137 | 33 | 6 |
| CQ3 | wikibase | `cq3/wikibase-shortcut.rq` | 11/11 | 0 | 0 | 1 |
