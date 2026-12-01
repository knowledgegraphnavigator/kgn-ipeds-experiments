# Results: where did this fact come from?

Engine: pyoxigraph 0.5.13. 120,241 facts (one per non-blank cell) from 220 dictionary columns; 120,198 distinct triples (43 facts repeat a triple another dataset file already states).

## Size

| Approach | Format | Statements | Overhead vs bare | Per fact | x bare | File size |
|---|---|---|---|---|---|---|
| Bare facts (no provenance) | Turtle | 120,198 | 0 | 0.0 | 1.0 | 7.0 MB |
| RDF 1.2 reifiers | Turtle | 380,106 | 259,908 | 2.16 | 3.16 | 20.2 MB |
| Named graphs, one per source file | TriG | 120,279 (120,198 quads in 13 graphs + 81 default) | 81 | 0.0 | 1.0 | 7.5 MB |
| Named graphs, one per fact (variant) | TriG | 259,908 (120,241 quads in 120,241 graphs + 139,667 default) | 139,710 | 1.16 | 2.16 | 25.0 MB |
| PROV-O on RDF 1.2 reifiers | Turtle | 687,459 | 567,261 | 4.72 | 5.72 | 31.0 MB |

## Can each approach answer?

| Approach | Q1 UCF admit rate | Q2 from ADM2024 | Q3 derived, from what | Q4 before 2024 |
|---|---|---|---|---|
| Bare facts (no provenance) | ◐ partial (missing: source, variable, surveyYear, datasetFile, inputs) | ✗ no | ✗ no | ✗ no |
| RDF 1.2 reifiers | ✓ yes | ✓ yes | ✓ yes | ✓ yes |
| Named graphs, one per source file | ◐ partial (missing: variable, inputs) | ✓ yes | ✗ no | ✓ yes |
| Named graphs, one per fact (variant) | ✓ yes | ✓ yes | ✓ yes | ✓ yes |
| PROV-O on RDF 1.2 reifiers | ✓ yes | ✓ yes | ✓ yes | ✓ yes |

## Answers and truth

**Q1.** Where did UCF's fall 2024 admit rate come from? Dictionary: value [40.1], source ['ADM2024'], variable ['ADMSSN/APPLCN'], survey year ['Fall 2024 admissions'], dataset file ['admissions-enrollment-v1.0.csv'], inputs [['kgn:admits', 24653], ['kgn:applicants', 61456]].

- Bare facts (no provenance): value ok, source not recorded, variable not recorded, surveyYear not recorded, datasetFile not recorded, inputs not recorded
- RDF 1.2 reifiers: value ok, source ok, variable ok, surveyYear ok, datasetFile ok, inputs ok
- Named graphs, one per source file: value ok, source ok, variable not recorded, surveyYear ok, datasetFile ok, inputs not recorded
- Named graphs, one per fact (variant): value ok, source ok, variable ok, surveyYear ok, datasetFile ok, inputs ok
- PROV-O on RDF 1.2 reifiers: value ok, source ok, variable ok, surveyYear ok, datasetFile ok, inputs ok

**Q2.** Which facts came from ADM2024? Dictionary: 418 facts about 29 schools.

- Bare facts (no provenance): cannot answer
- RDF 1.2 reifiers: 418 facts, 29 schools (yes)
- Named graphs, one per source file: 418 facts, 29 schools (yes)
- Named graphs, one per fact (variant): 418 facts, 29 schools (yes)
- PROV-O on RDF 1.2 reifiers: 418 facts, 29 schools (yes)

**Q3.** Which facts are derived calculations, and from what? Dictionary: 24,723 derived facts, 16,599 of them linkable to at least one input fact.

- Bare facts (no provenance): cannot answer
- RDF 1.2 reifiers: 24,723 derived, 16,599 with input facts (yes)
- Named graphs, one per source file: cannot answer
- Named graphs, one per fact (variant): 24,723 derived, 16,599 with input facts (yes)
- PROV-O on RDF 1.2 reifiers: 24,723 derived, 16,599 with input facts (yes)

**Q4.** Which facts describe a survey year before 2024? Dictionary: 105,645 facts (87.9% of all facts).

| Source file | Reference year | Facts |
|---|---|---|
| C2024DEP | 2023 | 32,136 |
| C2024_A | 2023 | 72,306 |
| GR200_24 | 2016 | 126 |
| GR2024 | 2018 | 329 |
| SFA2324 | 2023 | 748 |

- Bare facts (no provenance): cannot answer
- RDF 1.2 reifiers: 105,645 facts (yes)
- Named graphs, one per source file: 105,645 facts (yes)
- Named graphs, one per fact (variant): 105,645 facts (yes)
- PROV-O on RDF 1.2 reifiers: 105,645 facts (yes)

## Derived columns

| Dataset column | Facts | Linked to input facts | IPEDS expression | Input columns found | Not in the dataset |
|---|---|---|---|---|---|
| institutions.stratum_id | 45 | 0 | (none) | - | - |
| institutions.stratum | 45 | 0 | (none) | - | - |
| admissions-enrollment.admit_rate_pct | 29 | 29 | ADMSSN/APPLCN | admits, applicants | - |
| admissions-enrollment.yield_pct | 28 | 28 | ENRLT/ADMSSN | enrolled_first_time, admits | - |
| admissions-enrollment.nonresident_share_pct | 45 | 45 | EFNRALT/EFTOTLT | enroll_nonresident, enroll_total | - |
| admissions-enrollment.ug_hispanic_share_pct | 45 | 45 | EFHISPT/EFTOTLT (EFALEVEL=2) | enroll_ug_hispanic, enroll_ug | - |
| admissions-enrollment.de_all_online_share_pct | 44 | 44 | EFDEEXC/EFDETOT where EFDELEV=1 | de_all_exclusively | EFDETOT |
| admissions-enrollment.de_ug_online_share_pct | 44 | 44 | EFDEEXC/EFDETOT where EFDELEV=2 | de_ug_exclusively | EFDETOT |
| admissions-enrollment.de_grad_online_share_pct | 32 | 32 | EFDEEXC/EFDETOT where EFDELEV=12 | de_grad_exclusively | EFDETOT |
| offerings.awards_offered | 45 | 45 | LEVEL1A-LEVEL19 | offers_certificate_lt12_weeks, offers_certificate_12_weeks_lt1_yr, offers_certificate_1_lt2_yrs, offers_associates, offers_certificate_2_lt4_yrs, offers_bachelors, offers_postbaccalaureate_certificate, offers_masters, offers_post_masters_certificate, offers_doctors_research_scholarship, offers_doctors_professional_practice, offers_doctors_other | - |
| outcomes.gr4_rate_150_all_pct | 34 | 34 | GRTYPE 3/2 | gr4_completers_150_all, gr4_cohort_all | - |
| outcomes.gr4_rate_150_bach_pct | 33 | 33 | GRTYPE 9/8 | gr4_cohort_bach | GRTYPE=9 |
| outcomes.gr4_rate_100_bach_pct | 33 | 33 | GRTYPE 13/8 | gr4_cohort_bach | GRTYPE=13 |
| outcomes.gr4_rate_125_bach_pct | 33 | 33 | GRTYPE (13+14)/8 | gr4_cohort_bach | GRTYPE=13, GRTYPE=14 |
| outcomes.gr4_transfer_out_rate_pct | 26 | 26 | GRTYPE 4/2 | gr4_cohort_all | GRTYPE=4 |
| outcomes.gr2_rate_150_pct | 9 | 9 | GRTYPE 30/29 | gr2_cohort | GRTYPE=30 |
| outcomes.gr2_transfer_out_rate_pct | 8 | 8 | GRTYPE 33/29 | gr2_cohort | GRTYPE=33 |
| outcomes.grad_rate_150_overall_pct | 43 | 43 | GRTYPE 3/2 else 30/29 | gr4_completers_150_all, gr4_cohort_all, gr2_cohort | GRTYPE=30 |
| programs.cip_2digit | 8,034 | 8,034 | CIPCODE[:2] | cipcode | - |
| programs.cip_family | 8,034 | 8,034 | CIPCODE[:2] | cipcode | - |
| programs.distance_ed_available | 8,034 | 0 | derived | - | - |

Recomputed 181 plain A/B ratios from their input facts: 181 match the published value to one decimal.

Derived facts: 24,723. With at least one input fact linked: 16,599. With every input linked: 16,294.

## Example facts (Q1 asked of each)

| Fact | Value | Bare facts (no provenance) | RDF 1.2 reifiers | Named graphs, one per source file | Named graphs, one per fact (variant) | PROV-O on RDF 1.2 reifiers |
|---|---|---|---|---|---|---|
| UCF admit_rate_pct | 40.1 | ◐ partial | ✓ yes | ◐ partial | ✓ yes | ✓ yes |
| UCF gr4_rate_150_bach_pct | 78.0 | ◐ partial | ✓ yes | ◐ partial | ✓ yes | ✓ yes |
| UCF pct_ftft_pell | 25 | ◐ partial | ✓ yes | ◐ partial | ✓ yes | ✓ yes |
| UCF retention_rate_ft_pct | 92 | ◐ partial | ✓ yes | ◐ partial | ✓ yes | ✓ yes |
