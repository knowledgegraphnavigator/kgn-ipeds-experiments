# Results: CIP 2020 as SKOS

Source: https://nces.ed.gov/ipeds/cipcode/Files/CIPCode2020.csv (1,099,448 bytes, 2,848 rows, SHA-256 matches 6cf0882c1f5b...). 5,696 Excel-quoted values unwrapped.

## The schemes

- CIP 2020: 2,687 concepts (50 families as top concepts, 464 series, 2,173 six-digit codes), 27,154 triples including the retired codes. 2,687 definitions, 1,039 skos:example values, 588 skos:related links.
- Retired CIP 2010 codes (own scheme, owl:deprecated): 161. Mappings: 63 exactMatch, 86 closeMatch, 12 broadMatch.
- Award levels: 12 concepts, 75 triples.

## Source file checks

| Action | Rows |
|---|---|
| No substantive changes | 1,994 |
| New | 544 |
| Moved from | 149 |
| Moved to | 149 |
| Deleted | 12 |

- Cross-references: 588 in 414 rows; 0 rows unparsed. 0 point to codes not in the file; 0 point to retired codes; 0 come from retired rows; 0 self-references; 0 quote a title that differs from the target's title; 230 pairs are stated in both directions. 588 became skos:related.
- Moves: 149 'Moved from' rows, 149 'Moved to' rows, 12 'Deleted'. Move targets not marked 'Moved to': 0. Deleted codes whose replacement is not live: 0. 143 moves or deletions change family: 39 -> 38 (1), 51 -> 01 (17), 60 -> 61 (125).

## SKOS integrity checks (CIP 2020 scheme)

| Check | Count | Result |
|---|---|---|
| Concepts without exactly one skos:prefLabel | 0 | pass |
| Same text as prefLabel and altLabel (S13) | 0 | pass |
| Concepts that are their own ancestor | 0 | pass |
| skos:broader pointing outside the scheme | 0 | pass |
| Series or codes without exactly one broader; families with one | 0 | pass |
| Duplicate notations | 0 | pass |
| Concepts cross-referenced to themselves | 0 | pass |
| Cross-references to an ancestor or descendant (S27) | 0 | reported |
| Families or series with no narrower concepts | 0 | reported |
| Pairs of concepts that share a prefLabel | 869 | reported |

Shared prefLabels: 667 pairs among the 39 concepts titled 'Reserved', 198 between a concept and its own ancestor or descendant, 4 between unrelated concepts: 16.17 and 32.0109 ('Second Language Learning'); 45.0199 and 45.99 ('Social Sciences, Other'); 45.0199 and 45.9999 ('Social Sciences, Other'); 36.0115 and 50.09 ('Music').

## Join to programs-v1.0.csv

- 1,065 distinct CIP codes; 1,065 found in CIP 2020, 0 retired, 0 missing. They sit in 342 series and 38 families.
- Offerings with no CIP 2020 concept: 0; with no award-level concept: 0. Offerings with zero completions: 1,562.
- Dataset cip_family labels that disagree with CIP 2020 family titles (ignoring case): 0. Generated display labels matching the dataset's: 38 of 38.

| Synopsis claim | Claimed | Actual |
|---|---|---|
| Distinct CIP codes | 1,065 | 1,065 |
| Offerings (school x CIP x award level rows) | 8,034 | 8,034 |
| Health Professions (51) "979" | 979 | 979 offerings (12.2%); 155 codes, 650 school-code pairs, 39 schools, 88,661 completions |
| Award levels | 12 | 12 |

## Completions by family (2023-24, 451,677 total)

Rolled up through skos:broader in SPARQL; matches the CSV: family True, series True.

| Family | Title | Offerings | Codes | Completions | Share |
|---|---|---|---|---|---|
| 52 | BUSINESS, MANAGEMENT, MARKETING, AND RELATED SUPPORT SERVICES | 799 | 74 | 93,123 | 20.6% |
| 51 | HEALTH PROFESSIONS AND RELATED PROGRAMS | 979 | 155 | 88,661 | 19.6% |
| 11 | COMPUTER AND INFORMATION SCIENCES AND SUPPORT SERVICES | 418 | 32 | 36,806 | 8.1% |
| 13 | EDUCATION | 773 | 89 | 32,627 | 7.2% |
| 24 | LIBERAL ARTS AND SCIENCES, GENERAL STUDIES AND HUMANITIES | 87 | 4 | 29,166 | 6.5% |
| 42 | PSYCHOLOGY | 149 | 20 | 18,964 | 4.2% |
| 14 | ENGINEERING | 466 | 42 | 17,919 | 4.0% |
| 50 | VISUAL AND PERFORMING ARTS | 579 | 61 | 13,965 | 3.1% |
| 45 | SOCIAL SCIENCES | 362 | 25 | 13,286 | 2.9% |
| 43 | HOMELAND SECURITY, LAW ENFORCEMENT, FIREFIGHTING AND RELATED PROTECTIVE SERVICES | 178 | 24 | 12,203 | 2.7% |
| 26 | BIOLOGICAL AND BIOMEDICAL SCIENCES | 369 | 60 | 11,000 | 2.4% |
| 09 | COMMUNICATION, JOURNALISM, AND RELATED PROGRAMS | 170 | 21 | 9,827 | 2.2% |
| 44 | PUBLIC ADMINISTRATION AND SOCIAL SERVICE PROFESSIONS | 143 | 13 | 8,500 | 1.9% |
| 12 | CULINARY, ENTERTAINMENT, AND PERSONAL SERVICES | 45 | 14 | 8,225 | 1.8% |
| 30 | MULTI/INTERDISCIPLINARY STUDIES | 266 | 39 | 6,894 | 1.5% |
| 22 | LEGAL PROFESSIONS AND STUDIES | 108 | 19 | 5,480 | 1.2% |
| 31 | PARKS, RECREATION, LEISURE, FITNESS, AND KINESIOLOGY | 113 | 11 | 4,946 | 1.1% |
| 15 | ENGINEERING/ENGINEERING-RELATED TECHNOLOGIES/TECHNICIANS | 191 | 48 | 4,700 | 1.0% |
| 23 | ENGLISH LANGUAGE AND LITERATURE/LETTERS | 111 | 9 | 4,265 | 0.9% |
| 27 | MATHEMATICS AND STATISTICS | 146 | 13 | 3,482 | 0.8% |
| 47 | MECHANIC AND REPAIR TECHNOLOGIES/TECHNICIANS | 74 | 18 | 3,129 | 0.7% |
| 46 | CONSTRUCTION TRADES | 49 | 18 | 2,880 | 0.6% |
| 40 | PHYSICAL SCIENCES | 218 | 24 | 2,537 | 0.6% |
| 03 | NATURAL RESOURCES AND CONSERVATION | 105 | 17 | 2,445 | 0.5% |
| 54 | HISTORY | 78 | 5 | 2,328 | 0.5% |
| 19 | FAMILY AND CONSUMER SCIENCES/HUMAN SCIENCES | 108 | 25 | 2,286 | 0.5% |
| 04 | ARCHITECTURE AND RELATED SERVICES | 71 | 10 | 1,714 | 0.4% |
| 48 | PRECISION PRODUCTION | 37 | 10 | 1,540 | 0.3% |
| 16 | FOREIGN LANGUAGES, LITERATURES, AND LINGUISTICS | 291 | 42 | 1,488 | 0.3% |
| 01 | AGRICULTURAL/ANIMAL/PLANT/VETERINARY SCIENCE AND RELATED FIELDS | 77 | 33 | 1,204 | 0.3% |
| 25 | LIBRARY SCIENCE | 16 | 4 | 1,080 | 0.2% |
| 49 | TRANSPORTATION AND MATERIALS MOVING | 25 | 5 | 1,014 | 0.2% |
| 05 | AREA, ETHNIC, CULTURAL, GENDER, AND GROUP STUDIES | 217 | 37 | 970 | 0.2% |
| 29 | MILITARY TECHNOLOGIES AND APPLIED SCIENCES | 15 | 6 | 858 | 0.2% |
| 39 | THEOLOGY AND RELIGIOUS VOCATIONS | 48 | 11 | 759 | 0.2% |
| 38 | PHILOSOPHY AND RELIGIOUS STUDIES | 90 | 11 | 695 | 0.2% |
| 10 | COMMUNICATIONS TECHNOLOGIES/TECHNICIANS AND SUPPORT SERVICES | 48 | 10 | 600 | 0.1% |
| 41 | SCIENCE TECHNOLOGIES/TECHNICIANS | 15 | 6 | 111 | 0.0% |

| Top series | Title | Offerings | Completions |
|---|---|---|---|
| 52.02 | Business Administration, Management and Operations | 202 | 53,164 |
| 51.38 | Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing | 173 | 34,490 |
| 24.01 | Liberal Arts and Sciences, General Studies and Humanities | 87 | 29,166 |
| 51.07 | Health and Medical Administrative Services | 118 | 18,581 |
| 42.01 | Psychology, General | 54 | 14,053 |
| 11.01 | Computer and Information Sciences, General | 111 | 11,449 |
| 11.10 | Computer/Information Technology Administration and Management | 104 | 10,434 |
| 43.01 | Criminal Justice and Corrections | 97 | 9,401 |
| 11.07 | Computer Science | 53 | 9,304 |
| 13.12 | Teacher Education and Professional Development, Specific Levels and Methods | 139 | 9,189 |

| Top codes | Title | Offerings | Completions |
|---|---|---|---|
| 52.0201 | Business Administration and Management, General | 96 | 47,148 |
| 51.3801 | Registered Nursing/Registered Nurse | 68 | 26,925 |
| 42.0101 | Psychology, General | 54 | 14,053 |
| 24.0102 | General Studies | 21 | 13,107 |
| 11.0701 | Computer Science | 53 | 9,304 |
| 24.0199 | Liberal Arts and Sciences, General Studies and Humanities, Other | 12 | 8,433 |
| 11.1003 | Computer and Information Systems Security/Auditing/Information Assurance | 48 | 7,652 |
| 52.0301 | Accounting | 61 | 6,827 |
| 24.0101 | Liberal Arts and Sciences/Liberal Studies | 30 | 6,826 |
| 52.1301 | Management Science | 30 | 5,982 |

## skos:broader+ from family 51

Concepts under cip:51: 263 code, 31 series. Offerings: 979 in 155 codes, 88,661 completions. Matches the CSV: True.

## subClassOf vs SKOS, with the CIP 2010 moves

Moves written as owl:equivalentClass in the class model: 63 (title unchanged; 86 retitled moves left out). Deleted codes as rdfs:subClassOf their replacement: 12.

| Model | Triples before / after OWL RL | Offerings under 51 | Completions under 51 | Offerings in two families | Inconsistencies |
|---|---|---|---|---|---|
| rdfs:subClassOf + owl:equivalentClass | 32,510 / 85,912 | 986 | 88,919 | 7 | not checked |
| same, families declared disjoint | 32,612 / 86,084 | | | | 7 |
| skos:broader + skos:exactMatch (SKOS axioms) | 19,061 / 59,809 | 979 | 88,661 | 0 | 0 |

Offerings the class model puts in two families:

| Offering | School | CIP | Award level | Completions | Families |
|---|---|---|---|---|---|
| 204796-01.8001-18 | Ohio State University-Main Campus | 01.8001 Veterinary Medicine | Doctor's degree - professional practice | 168 | 01, 51 |
| 129367-01.8301-3 | Connecticut State Community College | 01.8301 Veterinary/Animal Health Technology/Technician and Veterinary Assistant | Associate's degree | 31 | 01, 51 |
| 232946-01.8301-3 | Northern Virginia Community College | 01.8301 Veterinary/Animal Health Technology/Technician and Veterinary Assistant | Associate's degree | 27 | 01, 51 |
| 204796-01.8102-17 | Ohio State University-Main Campus | 01.8102 Comparative and Laboratory Animal Medicine | Doctor's degree - research/scholarship | 9 | 01, 51 |
| 204796-01.8110-7 | Ohio State University-Main Campus | 01.8110 Veterinary Preventive Medicine, Epidemiology, and Public Health | Master's degree | 9 | 01, 51 |
| 204796-01.8102-7 | Ohio State University-Main Campus | 01.8102 Comparative and Laboratory Animal Medicine | Master's degree | 8 | 01, 51 |
| 236948-01.8102-7 | University of Washington-Seattle Campus | 01.8102 Comparative and Laboratory Animal Medicine | Master's degree | 6 | 01, 51 |

Inferred CIP types of offering:204796-01.8001-18: 01, 01.80, 01.8001, 51, 51.24, 51.2401.
Inferred CIP types of offering:454227-51.3801-5 (Chamberlain University-Illinois): 51, 51.38, 51.3801.
