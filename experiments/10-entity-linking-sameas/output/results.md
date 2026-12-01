# Results: from local IDs to global entities

Wikidata snapshot of 2026-11-29 (reference/wikidata-snapshot-2026-11-29.tsv): 45 rows, 44 UNITID-item pairs, 44 distinct items. Engines: rdflib 7.6.0, owlrl 7.1.4, rapidfuzz 3.14.3.

## Checks

| Check | Result | Detail |
|---|---|---|
| 43 of 45 UNITIDs match a Wikidata item via P1771 | ✓ | 43 of 45 |
| Unmatched: 242972 (NUC University) and 441371 (Ultimate Medical Academy) | ✓ | 242972 (NUC University), 441371 (Ultimate Medical Academy) |
| 232946 (Northern Virginia Community College) maps to two items | ✓ | 232946: Q7059119 (Northern Virginia Community College), Q14712981 (Northern Virginia Community College (Annandale Campus)) |
| 123961 (USC) has two official websites, .edu and .cn | ✓ | https://usc.cn, https://usc.edu |
| 104151 is 'Arizona State University Campus Immersion' in IPEDS; the item is 'Arizona State University' | ✓ | Arizona State University Campus Immersion -> Arizona State University |
| Only one item (UW, Q219563) has a Google KG ID, and its label is the bare QID | ✓ | Q219563 label=Q219563 kg=/g/1tdkxdnn |
| The query's VALUES list is exactly the 45 UNITIDs | ✓ | 45 values |
| Every snapshot UNITID is one of the 45 | ✓ | 45 rows |
| Every OPE ID is an 8-character digit string (leading zeros kept) | ✓ | 45 start with 0 |
| OPE IDs are unique | ✓ | 45 distinct |
| JSON-LD and Turtle files hold isomorphic graphs | ✓ | 807 triples |
| SPARQL link counts match the Python classification | ✓ | 41 sameAs, 3 held |

## Match status (45 institutions)

| Status | Institutions |
|---|---|
| Clean one-to-one | 33 |
| One-to-one, a check can't confirm it | 5 |
| One-to-one, campus vs. whole institution | 3 |
| One-to-one, website disagrees | 1 |
| One-to-many | 1 |
| No match | 2 |

| Institution | UNITID | Status | Wikidata | Notes |
|---|---|---|---|---|
| Arizona State University Campus Immersion | 104151 | campus_system | Q670897 (Arizona State University, sameAs) | Q670897: IPEDS record is a campus; the item is the whole institution |
| Ohio State University-Main Campus | 204796 | campus_system | Q309331 (Ohio State University, sameAs) | Q309331: IPEDS record is a campus; the item is the whole institution |
| University of Washington-Seattle Campus | 236948 | needs_review | Q219563 (Q219563, sameAs) | Q219563: English label came back as the bare QID |
| University of Southern California | 123961 | clean | Q4614 (University of Southern California, sameAs) | Q4614: 2 official websites (usc.cn, usc.edu) |
| Keiser University-Ft Lauderdale | 135081 | clean | Q6383859 (Keiser University, sameAs) | Q6383859: IPEDS name adds a location (ft lauderdale) |
| St. John's University-New York | 195809 | clean | Q1138374 (St. John's University, sameAs) | Q1138374: IPEDS name adds a location (new york) |
| University of Phoenix-Arizona | 484613 | needs_review | Q114339971 (University of Phoenix-Arizona, sameAs) | Q114339971: item has no official website |
| NUC University | 242972 | none | none |  |
| Auguste Escoffier School of Culinary Arts-Boulder | 454810 | clean | Q5192952 (Auguste Escoffier School of Culinary Arts, sameAs) | Q5192952: IPEDS name adds a location (boulder) |
| Ivy Tech Community College | 150987 | campus_system | Q6099948 (Ivy Tech Community College, Central Indiana Region, held) | Q6099948: item is a campus or region of the IPEDS institution |
| Northern Virginia Community College | 232946 | one_to_many | Q7059119 (Northern Virginia Community College, sameAs), Q14712981 (Northern Virginia Community College (Annandale Campus), held) | Q14712981: item is a campus or region of the IPEDS institution |
| Connecticut State Community College | 129367 | conflict | Q5035532 (Capital Community College, held) | Q5035532: label differs from the IPEDS name and aliases; Q5035532: official website (ccc.commnet.edu) differs from IPEDS (ctstate.edu) |
| Ultimate Medical Academy | 441371 | none | none |  |
| North Carolina A & T State University | 199102 | needs_review | Q1476484 (North Carolina Agricultural and Technical State University, sameAs) | Q1476484: label differs from the IPEDS name and aliases |
| Mayo Clinic College of Medicine and Science | 173957 | needs_review | Q6797536 (Mayo Medical School, sameAs) | Q6797536: label differs from the IPEDS name and aliases |
| Chamberlain University-Illinois | 454227 | needs_review | Q114339870 (Chamberlain University-Illinois, sameAs) | Q114339870: item has no official website |

Rows not listed above are clean one-to-one matches with no flags.

## Per UNITID-item pair

- Name vs. label: alias 2, different 3, exact 31, ipeds_qualifier 5, label_missing 1, wikidata_qualifier 2
- Scope: ipeds_narrower 2, item_narrower 2, none 40
- Website host: differs 1, match 41, missing 2
- P856 values: 43 (25 https, 18 http); items without one: 2
- Google KG IDs: Q219563 /g/1tdkxdnn

## Linked graph

807 triples. 41 schema:sameAs links, 3 held back as kgn:heldCandidate.

| Status | Institutions | sameAs | Held |
|---|---|---|---|
| clean | 33 | 33 | 0 |
| needs_review | 5 | 5 | 0 |
| campus_system | 3 | 2 | 1 |
| none | 2 | 0 | 0 |
| conflict | 1 | 0 | 1 |
| one_to_many | 1 | 1 | 1 |

## Name-only baseline

Scorer `ratio`, best of 44 snapshot labels per IPEDS name. Accepted when score >= threshold and not tied.

| Threshold | Correct | Wrong | Tie | Missed | Correctly rejected |
|---|---|---|---|---|---|
| 80 | 36 | 1 | 0 | 7 | 1 |
| 85 | 32 | 0 | 0 | 11 | 2 |
| 90 | 32 | 0 | 0 | 11 | 2 |
| 95 | 31 | 0 | 0 | 12 | 2 |

| IPEDS name | Best label | Score | Runner-up | Score | ID match? |
|---|---|---|---|---|---|
| Arizona State University Campus Immersion | Arizona State University | 73.8 | California State University, Fullerton | 71.8 | yes |
| Ohio State University-Main Campus | Ohio State University | 77.8 | Arizona State University | 66.7 | yes |
| University of Washington-Seattle Campus | University of Phoenix-Arizona | 58.8 | University of Central Florida | 58.8 | tie |
| CUNY Hunter College | Hunter College | 84.8 | Cuesta College | 66.7 | yes |
| Keiser University-Ft Lauderdale | Keiser University | 70.8 | University of Central Florida | 60.0 | yes |
| St. John's University-New York | St. John's University | 80.9 | Western Governors University | 60.7 | yes |
| NUC University | Trine University | 80.0 | Bucknell University | 78.8 | no item |
| Ivy Tech Community College | Capital Community College | 78.4 | Ivy Tech Community College, Central Indiana Region | 69.3 | no |
| Tarrant County College District | Tarrant County College | 83.0 | Capital Community College | 60.7 | yes |
| Connecticut State Community College | Capital Community College | 73.3 | Fond du Lac Tribal and Community College | 66.7 | yes |
| Ultimate Medical Academy | Mayo Medical School | 55.8 | Midwestern Baptist Theological Seminary | 41.3 | no item |
| North Carolina A & T State University | North Carolina Agricultural and Technical State University | 80.4 | Arizona State University | 69.8 | yes |
| Mayo Clinic College of Medicine and Science | Ivy Tech Community College, Central Indiana Region | 47.8 | Mayo Medical School | 45.2 | no |

Names not listed scored 90 or more on the right item with no tie.

Scorer `WRatio`, best of 44 snapshot labels per IPEDS name. Accepted when score >= threshold and not tied.

| Threshold | Correct | Wrong | Tie | Missed | Correctly rejected |
|---|---|---|---|---|---|
| 80 | 39 | 0 | 5 | 0 | 1 |
| 85 | 39 | 0 | 5 | 0 | 1 |
| 90 | 38 | 0 | 1 | 4 | 2 |
| 95 | 34 | 0 | 1 | 8 | 2 |

| IPEDS name | Best label | Score | Runner-up | Score | ID match? |
|---|---|---|---|---|---|
| University of Washington-Seattle Campus | Howard University | 85.5 | University of Richmond | 85.5 | tie |
| St. John's University-New York | St. John's University | 95.0 | New York University | 95.0 | tie |
| NUC University | California State University, Fullerton | 85.5 | California State University, Northridge | 85.5 | tie |
| Connecticut State Community College | Hunter College | 85.5 | North Carolina Agricultural and Technical State University | 85.5 | tie |
| Ultimate Medical Academy | Mayo Medical School | 55.8 | North Carolina Agricultural and Technical State University | 45.0 | no item |
| North Carolina A & T State University | North Carolina Agricultural and Technical State University | 89.9 | Howard University | 85.5 | yes |
| Mayo Clinic College of Medicine and Science | University of Richmond | 85.5 | Hunter College | 85.5 | tie |

Names not listed scored 90 or more on the right item with no tie.

## owl:sameAs vs. schema:sameAs under OWL RL

| Graph | Triples before | After reasoning | Wikidata items merged | Institutions with >1 inception or label |
|---|---|---|---|---|
| owl:sameAs for every P1771 match | 807 | 1,955 | Q14712981 = Q7059119 | Northern Virginia Community College (1964-01-01, 1965-01-01) |
| schema:sameAs, held links kept out | 807 | 1,423 | none | none |

Held-back items and what they hand the institution under owl:sameAs:

- Ivy Tech Community College <- Q6099948 (Ivy Tech Community College, Central Indiana Region; held: item is a campus or region): labels ['Ivy Tech Community College, Central Indiana Region'], inception ['1963-01-01'], url ['http://www.ivytech.edu']
- Northern Virginia Community College <- Q14712981 (Northern Virginia Community College (Annandale Campus); held: item is a campus or region): labels ['Northern Virginia Community College', 'Northern Virginia Community College (Annandale Campus)'], inception ['1964-01-01', '1965-01-01'], url ['http://www.nvcc.edu', 'https://www.nvcc.edu']
- Connecticut State Community College <- Q5035532 (Capital Community College; held: website differs): labels ['Capital Community College'], inception ['1992-01-01'], url ['http://www.ccc.commnet.edu']
