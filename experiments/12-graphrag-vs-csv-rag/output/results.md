# Results: GraphRAG vs. CSV RAG, 20 questions

## Score

| Condition | Correct | Answered |
|---|---:|---:|
| A. CSV RAG (BM25 rows in context) | 10 / 20 | 20 |
| B. Text-to-SPARQL (RDF graph) | 20 / 20 | 20 |
| C. Text-to-Cypher (property graph) | 19 / 20 | 20 |

## By question type

| Type | csv-rag | text-to-sparql | text-to-cypher |
|---|---:|---:|---:|
| Single lookup | 3 / 3 | 3 / 3 | 3 / 3 |
| Filter | 0 / 2 | 2 / 2 | 2 / 2 |
| Aggregate | 0 / 2 | 2 / 2 | 2 / 2 |
| Multi-hop join | 0 / 3 | 3 / 3 | 3 / 3 |
| Comparison | 1 / 2 | 2 / 2 | 2 / 2 |
| Negation / missing data | 2 / 3 | 3 / 3 | 3 / 3 |
| Unit / percent trap | 2 / 2 | 2 / 2 | 1 / 2 |
| Award-level / CIP trap | 2 / 3 | 3 / 3 | 3 / 3 |

## Failures by category

| Category | csv-rag | text-to-sparql | text-to-cypher |
|---|---:|---:|---:|
| wrong join | 0 | 0 | 0 |
| wrong field | 0 | 0 | 0 |
| misread code | 0 | 0 | 0 |
| invented value | 0 | 0 | 0 |
| no answer | 9 | 0 | 0 |
| query error | 0 | 0 | 1 |
| unclassified | 1 | 0 | 0 |

Failure labels are automatic unless marked (override). See run.py for the rules.

## Per question

| Q | Type | Gold | csv-rag | text-to-sparql | text-to-cypher |
|---|---|---|---|---|---|
| q01 | Single lookup | 13,244 | 13,244 ok | 13,244 ok | 13,244 ok |
| q02 | Single lookup | 91 | 91 ok | 91 ok | 91 ok |
| q03 | Single lookup | 147 | 147 ok | 147 ok | 147 ok |
| q04 | Filter | Brigham Young University; Utah Valley University; Western Governors University | Brigham Young University; Utah Valley University x (unclassified) | Brigham Young University; Utah Valley University; Western Governors University ok | Brigham Young University; Utah Valley University; Western Governors University ok |
| q05 | Filter | American Public University System; Chamberlain University-Illinois; Southern New Hampshire University; Ultimate Medical Academy; University of Phoenix-Arizona; Western Governors University | (none) x (no answer) | Southern New Hampshire University; Western Governors University; Ultimate Medical Academy; American Public University System; Chamberlain University-Illinois; University of Phoenix-Arizona ok | Southern New Hampshire University; Western Governors University; Ultimate Medical Academy; American Public University System; Chamberlain University-Illinois; University of Phoenix-Arizona ok |
| q06 | Aggregate | 205,364 | null x (no answer) | 205,364 ok | 205,364 ok |
| q07 | Aggregate | 16 | null x (no answer) | 16 ok | 16 ok |
| q08 | Multi-hop join | University of Southern California | null x (no answer) | University of Southern California ok | University of Southern California ok |
| q09 | Multi-hop join | 1,096 | null x (no answer) | 1,096 ok | 1,096 ok |
| q10 | Multi-hop join | DePaul University | null x (no answer) | DePaul University ok | DePaul University ok |
| q11 | Comparison | New York University | null x (no answer) | New York University ok | New York University ok |
| q12 | Comparison | 3,187 | 3,187 ok | 3,187 ok | 3,187 ok |
| q13 | Negation / missing data | null | null ok | null ok | null ok |
| q14 | Negation / missing data | null | null ok | null ok | null ok |
| q15 | Negation / missing data | Mayo Clinic College of Medicine and Science; Touro University California; Utah Valley University; Western Governors University | (none) x (no answer) | Mayo Clinic College of Medicine and Science; Utah Valley University; Western Governors University; Touro University California ok | Mayo Clinic College of Medicine and Science; Utah Valley University; Western Governors University; Touro University California ok |
| q16 | Unit / percent trap | 23.8 | 23.8 ok | 23.8 ok | null x (query error) |
| q17 | Unit / percent trap | 619 | 619 ok | 619 ok | 619 ok |
| q18 | Award-level / CIP trap | 537 | null x (no answer) | 537 ok | 537 ok |
| q19 | Award-level / CIP trap | 1,079 | 1,079 ok | 1,079 ok | 1,079 ok |
| q20 | Award-level / CIP trap | 4,616 | 4,616 ok | 4,616 ok | 4,616 ok |

## Questions

- **q01** (Single lookup): What were the published undergraduate tuition and required fees for in-state students at Ohio State University-Main Campus for the 2024-25 academic year, in US dollars?
- **q02** (Single lookup): What was the full-time first-year retention rate at Howard University, as a percent?
- **q03** (Single lookup): What is the student-to-faculty ratio reported for University of Phoenix-Arizona? Give the number of students per one faculty member.
- **q04** (Filter): Which institutions in the dataset are located in Utah?
- **q05** (Filter): Which institutions had at least 90% of all their fall 2024 students (undergraduate and graduate combined) enrolled exclusively in distance education?
- **q06** (Aggregate): How many bachelor's degrees (first majors, all fields) were conferred in total across all institutions in the dataset in 2023-24?
- **q07** (Aggregate): How many institutions in the dataset are open-admission institutions?
- **q08** (Multi-hop join): Among institutions that offer at least one master's degree program in the Health Professions CIP family (CIP 51) completely via distance education, which institution has the highest graduation rate within 150% of normal time for its 4-year cohort (all students)?
- **q09** (Multi-hop join): How many bachelor's degrees in CIP 11.0701 (Computer Science) did the institution with the largest fall 2024 total enrollment confer in 2023-24?
- **q10** (Multi-hop join): Among institutions that report a religious affiliation, which one conferred the most master's degrees (all fields combined) in 2023-24?
- **q11** (Comparison): Which had the lower fall 2024 admission rate: New York University or University of Southern California?
- **q12** (Comparison): How much higher, in US dollars, were 2024-25 out-of-state undergraduate tuition and required fees at University of Washington-Seattle Campus than at Ohio State University-Main Campus? (Give UW minus Ohio State.)
- **q13** (Negation / missing data): What is the graduation rate within 150% of normal time (6-year rate for the 4-year cohort, all students) at Mayo Clinic College of Medicine and Science, as a percent?
- **q14** (Negation / missing data): What was the 75th percentile ACT composite score of enrolled first-time students at Arizona State University Campus Immersion in fall 2024?
- **q15** (Negation / missing data): Which 4-year public or private not-for-profit institutions (sector "Public, 4-year or above" or "Private not-for-profit, 4-year or above") do not offer on-campus housing?
- **q16** (Unit / percent trap): What percentage of Ohio State University-Main Campus's fall 2024 total enrollment were graduate students? Round to one decimal place.
- **q17** (Unit / percent trap): East Los Angeles College uses a semester calendar. What were its published in-district undergraduate tuition and required fees per semester in 2024-25, in US dollars, assuming two semesters per academic year?
- **q18** (Award-level / CIP trap): How many doctor's degrees of all kinds (research/scholarship, professional practice and other) did Howard University confer in 2023-24?
- **q19** (Award-level / CIP trap): How many awards of all levels did University of Southern California confer in 2023-24 in the Communication, Journalism, and Related Programs CIP family (CIP 09)?
- **q20** (Award-level / CIP trap): How many master's degrees did Chamberlain University-Illinois confer in 2023-24 under CIP codes beginning with 51.38 (Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing)?

## CSV retrieval coverage (condition A)

Rows a correct answer depends on, and how many the BM25 retriever put in the prompt (blank where the answer depends on many rows).

| Q | Needed | Retrieved | A correct |
|---|---:|---:|---|
| q01 | 1 | 1 | yes |
| q02 | 1 | 1 | yes |
| q03 | 1 | 1 | yes |
| q04 | 3 | 2 | no |
| q05 | 6 | 0 | no |
| q06 |  |  | no |
| q07 | 16 | 0 | no |
| q08 | 57 | 0 | no |
| q09 | 2 | 1 | no |
| q10 | 6 | 2 | no |
| q11 | 2 | 0 | no |
| q12 | 2 | 2 | yes |
| q13 | 1 | 1 | yes |
| q14 | 1 | 1 | yes |
| q15 | 8 | 3 | no |
| q16 | 1 | 1 | yes |
| q17 | 2 | 2 | yes |
| q18 | 40 | 8 | no |
| q19 | 12 | 12 | yes |
| q20 | 4 | 4 | yes |
