# RDF graph schema (SPARQL)

Engine: Oxigraph (SPARQL 1.1/1.2). One default graph. Prefixes:

```sparql
PREFIX schema: <https://schema.org/>
PREFIX kgn:    <https://knowledgegraphnavigator.com/vocab/ipeds#>
PREFIX ipeds:  <https://knowledgegraphnavigator.com/id/ipeds/>
PREFIX rdfs:   <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
```

## Classes and links

- `schema:CollegeOrUniversity`: one node per institution, IRI `ipeds:{UNITID}` (45 nodes).
- `schema:EducationalOccupationalProgram`: one "offering" node per programs row (institution x 6-digit CIP code x award level), IRI `ipeds:{UNITID}/offering/{cipcode}-{awardLevelCode}` (8034 nodes).
  - `schema:provider` links the offering to its institution.
  - `kgn:cipFamily` links the offering to its 2-digit CIP family node.
- `kgn:CipFamily`: IRI `ipeds:cip/{2-digit code}` (38 nodes), with `kgn:cipCode` (string, two digits with leading zero, e.g. "01") and `rdfs:label` (family title).

A blank CSV cell produces no triple: a missing value is an absent property, not a zero or empty string.

## Institution properties

- `kgn:unitid` (string; CSV `institutions.UNITID`): IPEDS unit ID (join key). 2024-25 (IC Header, collected fall 2024)
- `kgn:opeid` (string; CSV `institutions.opeid`): OPE ID (join key for College Scorecard v1.1). 2024-25 (IC Header, collected fall 2024). raw text
- `schema:name` (string; CSV `institutions.name`): Institution name. 2024-25 (IC Header, collected fall 2024)
- `kgn:alias` (string; CSV `institutions.alias`): Institution name alias(es). 2024-25 (IC Header, collected fall 2024). free text from IPEDS
- `kgn:address` (string; CSV `institutions.address`): Street address. 2024-25 (IC Header, collected fall 2024)
- `kgn:city` (string; CSV `institutions.city`): City. 2024-25 (IC Header, collected fall 2024)
- `kgn:state` (string; CSV `institutions.state`): State abbreviation. 2024-25 (IC Header, collected fall 2024)
- `kgn:zip` (string; CSV `institutions.zip`): ZIP code. 2024-25 (IC Header, collected fall 2024). text, may be ZIP+4
- `kgn:county` (string; CSV `institutions.county`): County name. 2024-25 (IC Header, collected fall 2024)
- `kgn:latitude` (xsd:decimal; CSV `institutions.latitude`): Latitude. 2024-25 (IC Header, collected fall 2024). decimal degrees
- `kgn:longitude` (xsd:decimal; CSV `institutions.longitude`): Longitude. 2024-25 (IC Header, collected fall 2024). decimal degrees
- `kgn:webUrl` (string; CSV `institutions.web_url`): Institution website. 2024-25 (IC Header, collected fall 2024). as reported, scheme often omitted
- `kgn:admissionsUrl` (string; CSV `institutions.admissions_url`): Admissions office URL. 2024-25 (IC Header, collected fall 2024)
- `kgn:finaidUrl` (string; CSV `institutions.finaid_url`): Financial aid office URL. 2024-25 (IC Header, collected fall 2024)
- `kgn:netpriceUrl` (string; CSV `institutions.netprice_url`): Net price calculator URL. 2024-25 (IC Header, collected fall 2024)
- `kgn:applicationUrl` (string; CSV `institutions.application_url`): Online application URL. 2024-25 (IC Header, collected fall 2024)
- `kgn:veteransUrl` (string; CSV `institutions.veterans_url`): Veterans tuition policies URL. 2024-25 (IC Header, collected fall 2024)
- `kgn:sectorCode` (xsd:integer; CSV `institutions.sector_code`): Sector (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:sector` (string; CSV `institutions.sector`): Sector (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:controlCode` (xsd:integer; CSV `institutions.control_code`): Control of institution (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:control` (string; CSV `institutions.control`): Control of institution (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:levelCode` (xsd:integer; CSV `institutions.level_code`): Level of institution (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:level` (string; CSV `institutions.level`): Level of institution (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:highestLevelOfferedCode` (xsd:integer; CSV `institutions.highest_level_offered_code`): Highest level of offering (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:highestLevelOffered` (string; CSV `institutions.highest_level_offered`): Highest level of offering (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:institutionCategoryCode` (xsd:integer; CSV `institutions.institution_category_code`): Institutional category (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:institutionCategory` (string; CSV `institutions.institution_category`): Institutional category (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:carnegieBasic2021Code` (xsd:integer; CSV `institutions.carnegie_basic_2021_code`): Carnegie Classification 2021: Basic (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:carnegieBasic2021` (string; CSV `institutions.carnegie_basic_2021`): Carnegie Classification 2021: Basic (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:hbcuCode` (xsd:integer; CSV `institutions.hbcu_code`): Historically Black College or University (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:hbcu` (xsd:boolean; CSV `institutions.hbcu`): Historically Black College or University (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list; 1=Yes 2=No
- `kgn:tribalCode` (xsd:integer; CSV `institutions.tribal_code`): Tribal college (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:tribal` (xsd:boolean; CSV `institutions.tribal`): Tribal college (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list; 1=Yes 2=No
- `kgn:localeCode` (xsd:integer; CSV `institutions.locale_code`): Degree of urbanization (NCES locale) (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:locale` (string; CSV `institutions.locale`): Degree of urbanization (NCES locale) (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:sizeCategoryCode` (xsd:integer; CSV `institutions.size_category_code`): Institution size category (total enrollment) (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:sizeCategory` (string; CSV `institutions.size_category`): Institution size category (total enrollment) (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:regionCode` (xsd:integer; CSV `institutions.region_code`): Bureau of Economic Analysis (BEA) region (raw code). 2024-25 (IC Header, collected fall 2024)
- `kgn:region` (string; CSV `institutions.region`): Bureau of Economic Analysis (BEA) region (decoded label). 2024-25 (IC Header, collected fall 2024). decoded from IPEDS code list
- `kgn:religiousAffiliationCode` (xsd:integer; CSV `institutions.religious_affiliation_code`): Religious affiliation (raw code). 2024-25 (Institutional Characteristics). IPEDS missing/not-applicable codes (-1,-2,-3) and blanks output as blank. -2 = not applicable (no affiliation)
- `kgn:religiousAffiliation` (string; CSV `institutions.religious_affiliation`): Religious affiliation (decoded). 2024-25 (Institutional Characteristics). Decoded only for codes 30,54,75,80,94; other codes (e.g. 102) left blank - decode with IC2024_Dict
- `kgn:controlAffiliation` (string; CSV `institutions.control_affiliation`): Institutional control or affiliation (decoded). 2024-25 (Institutional Characteristics). 1 Public, 2 For-profit, 3 Nonprofit independent, 4 Nonprofit religious
- `kgn:stratumId` (string; CSV `institutions.stratum_id`): Sample stratum ID. see README sample method
- `kgn:stratum` (string; CSV `institutions.stratum`): Why selected (stratum definition)
- `kgn:ugTuitionFeesInDistrict` (xsd:integer; CSV `cost-aid.ug_tuition_fees_in_district`): UG published tuition + required fees, in-district, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugTuitionFeesInState` (xsd:integer; CSV `cost-aid.ug_tuition_fees_in_state`): UG published tuition + required fees, in-state, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugTuitionFeesOutOfState` (xsd:integer; CSV `cost-aid.ug_tuition_fees_out_of_state`): UG published tuition + required fees, out-of-state, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugTuitionInDistrict` (xsd:integer; CSV `cost-aid.ug_tuition_in_district`): UG average tuition, full-time, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugFeesInDistrict` (xsd:integer; CSV `cost-aid.ug_fees_in_district`): UG required fees, full-time, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugTuitionInState` (xsd:integer; CSV `cost-aid.ug_tuition_in_state`): UG average tuition, full-time, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugFeesInState` (xsd:integer; CSV `cost-aid.ug_fees_in_state`): UG required fees, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugTuitionOutOfState` (xsd:integer; CSV `cost-aid.ug_tuition_out_of_state`): UG average tuition, full-time, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugFeesOutOfState` (xsd:integer; CSV `cost-aid.ug_fees_out_of_state`): UG required fees, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugPerCreditInDistrict` (xsd:integer; CSV `cost-aid.ug_per_credit_in_district`): UG per-credit-hour charge, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugPerCreditInState` (xsd:integer; CSV `cost-aid.ug_per_credit_in_state`): UG per-credit-hour charge, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:ugPerCreditOutOfState` (xsd:integer; CSV `cost-aid.ug_per_credit_out_of_state`): UG per-credit-hour charge, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradTuitionInDistrict` (xsd:integer; CSV `cost-aid.grad_tuition_in_district`): Graduate average tuition, full-time, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradFeesInDistrict` (xsd:integer; CSV `cost-aid.grad_fees_in_district`): Graduate required fees, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradTuitionInState` (xsd:integer; CSV `cost-aid.grad_tuition_in_state`): Graduate average tuition, full-time, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradFeesInState` (xsd:integer; CSV `cost-aid.grad_fees_in_state`): Graduate required fees, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradTuitionOutOfState` (xsd:integer; CSV `cost-aid.grad_tuition_out_of_state`): Graduate average tuition, full-time, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradFeesOutOfState` (xsd:integer; CSV `cost-aid.grad_fees_out_of_state`): Graduate required fees, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradPerCreditInDistrict` (xsd:integer; CSV `cost-aid.grad_per_credit_in_district`): Graduate per-credit-hour charge, in-district. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradPerCreditInState` (xsd:integer; CSV `cost-aid.grad_per_credit_in_state`): Graduate per-credit-hour charge, in-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:gradPerCreditOutOfState` (xsd:integer; CSV `cost-aid.grad_per_credit_out_of_state`): Graduate per-credit-hour charge, out-of-state. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:programReporterTuitionFeesLargestProgram` (xsd:integer; CSV `cost-aid.program_reporter_tuition_fees_largest_program`): Program reporters: tuition + fees for largest program, 2024-25 (non-academic-year schools). 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:booksSupplies` (xsd:integer; CSV `cost-aid.books_supplies`): Books and supplies, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:onCampusRoomBoard` (xsd:integer; CSV `cost-aid.on_campus_room_board`): On-campus room and board, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:onCampusOtherExpenses` (xsd:integer; CSV `cost-aid.on_campus_other_expenses`): On-campus other expenses, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:offCampusRoomBoard` (xsd:integer; CSV `cost-aid.off_campus_room_board`): Off-campus (not with family) room and board, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:offCampusOtherExpenses` (xsd:integer; CSV `cost-aid.off_campus_other_expenses`): Off-campus (not with family) other expenses, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:offCampusWithFamilyOtherExpenses` (xsd:integer; CSV `cost-aid.off_campus_with_family_other_expenses`): Off-campus (with family) other expenses, 2024-25. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:roomChargeAnnual` (xsd:integer; CSV `cost-aid.room_charge_annual`): Typical room charge, academic year. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:boardChargeAnnual` (xsd:integer; CSV `cost-aid.board_charge_annual`): Typical board charge, academic year. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:combinedRoomBoardCharge` (xsd:integer; CSV `cost-aid.combined_room_board_charge`): Combined room and board charge (when not separable). 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:applicationFeeUg` (xsd:integer; CSV `cost-aid.application_fee_ug`): Undergraduate application fee. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:applicationFeeGrad` (xsd:integer; CSV `cost-aid.application_fee_grad`): Graduate application fee. 2024-25 academic year charges. US dollars; blank = not reported/not applicable
- `kgn:tuitionVariesByResidency` (xsd:boolean; CSV `cost-aid.tuition_varies_by_residency`): Tuition varies for in-district/in-state/out-of-state students. 2024-25 academic year charges. 1=Yes 2=No
- `kgn:pctFtftAnyAid` (xsd:integer; CSV `cost-aid.pct_ftft_any_aid`): % of full-time first-time (FTFT) UG awarded any financial aid. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctFtftGrantAid` (xsd:integer; CSV `cost-aid.pct_ftft_grant_aid`): % FTFT UG awarded grant/scholarship aid (any source). 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgFtftGrantAid` (xsd:integer; CSV `cost-aid.avg_ftft_grant_aid`): Average grant/scholarship aid to FTFT UG (any source). 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctFtftPell` (xsd:integer; CSV `cost-aid.pct_ftft_pell`): % FTFT UG awarded Pell grants. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgFtftPell` (xsd:integer; CSV `cost-aid.avg_ftft_pell`): Average Pell grant to FTFT UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctFtftInstitutionalGrant` (xsd:integer; CSV `cost-aid.pct_ftft_institutional_grant`): % FTFT UG awarded institutional grants. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgFtftInstitutionalGrant` (xsd:integer; CSV `cost-aid.avg_ftft_institutional_grant`): Average institutional grant to FTFT UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctFtftStateLocalGrant` (xsd:integer; CSV `cost-aid.pct_ftft_state_local_grant`): % FTFT UG awarded state/local grants. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctFtftFederalLoan` (xsd:integer; CSV `cost-aid.pct_ftft_federal_loan`): % FTFT UG awarded federal student loans. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgFtftFederalLoan` (xsd:integer; CSV `cost-aid.avg_ftft_federal_loan`): Average federal student loan to FTFT UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:ugTotalCountSfa` (xsd:integer; CSV `cost-aid.ug_total_count_sfa`): Total number of undergraduates (SFA universe, 2023-24). 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctAllUgGrantAid` (xsd:integer; CSV `cost-aid.pct_all_ug_grant_aid`): % of all UG awarded grant aid. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgAllUgGrantAid` (xsd:integer; CSV `cost-aid.avg_all_ug_grant_aid`): Average grant aid, all UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctAllUgPell` (xsd:integer; CSV `cost-aid.pct_all_ug_pell`): % of all UG awarded Pell grants. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgAllUgPell` (xsd:integer; CSV `cost-aid.avg_all_ug_pell`): Average Pell grant, all UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:pctAllUgFederalLoan` (xsd:integer; CSV `cost-aid.pct_all_ug_federal_loan`): % of all UG awarded federal loans. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:avgAllUgFederalLoan` (xsd:integer; CSV `cost-aid.avg_all_ug_federal_loan`): Average federal loan, all UG. 2023-24 aid year. Percent 0-100 or US dollars
- `kgn:openAdmission` (xsd:boolean; CSV `admissions-enrollment.open_admission`): Open admission policy (UG). 2024-25 (Institutional Characteristics). 1=Yes 2=No; open-admission schools do not report ADM, so ADM columns blank
- `kgn:applicants` (xsd:integer; CSV `admissions-enrollment.applicants`): Applicants, first-time degree/cert-seeking UG, fall 2024. Fall 2024 admissions. count
- `kgn:admits` (xsd:integer; CSV `admissions-enrollment.admits`): Admissions (admitted applicants). Fall 2024 admissions. count
- `kgn:enrolledFirstTime` (xsd:integer; CSV `admissions-enrollment.enrolled_first_time`): Enrolled first-time UG (admitted and enrolled). Fall 2024 admissions. count
- `kgn:enrolledFirstTimeFt` (xsd:integer; CSV `admissions-enrollment.enrolled_first_time_ft`): Enrolled first-time, full-time. Fall 2024 admissions. count
- `kgn:enrolledFirstTimePt` (xsd:integer; CSV `admissions-enrollment.enrolled_first_time_pt`): Enrolled first-time, part-time. Fall 2024 admissions. count
- `kgn:admitRatePct` (xsd:decimal; CSV `admissions-enrollment.admit_rate_pct`): Admission rate (%), computed. Fall 2024 admissions. derived = admits/applicants*100
- `kgn:yieldPct` (xsd:decimal; CSV `admissions-enrollment.yield_pct`): Admissions yield (%), computed. Fall 2024 admissions. derived = enrolled/admits*100
- `kgn:testPolicyCode` (xsd:integer; CSV `admissions-enrollment.test_policy_code`): Admission consideration: admission test scores (SAT/ACT), raw code. Fall 2024 admissions. 1 Required, 2 Recommended, 3 Neither required nor recommended, 4 Do not know, 5 Considered but not required (test-optional)
- `kgn:testPolicy` (string; CSV `admissions-enrollment.test_policy`): Admission test score policy (decoded). Fall 2024 admissions. 5 = test-optional
- `kgn:gpaPolicy` (string; CSV `admissions-enrollment.gpa_policy`): Admission consideration: secondary school GPA (decoded). Fall 2024 admissions. same coding as ADMCON7
- `kgn:satSubmitPct` (xsd:integer; CSV `admissions-enrollment.sat_submit_pct`): % of enrolled first-time submitting SAT. Fall 2024 admissions
- `kgn:actSubmitPct` (xsd:integer; CSV `admissions-enrollment.act_submit_pct`): % submitting ACT. Fall 2024 admissions
- `kgn:satEbrw25` (xsd:integer; CSV `admissions-enrollment.sat_ebrw_25`): SAT Evidence-Based Reading & Writing 25th pct. Fall 2024 admissions
- `kgn:satEbrw75` (xsd:integer; CSV `admissions-enrollment.sat_ebrw_75`): SAT EBRW 75th pct. Fall 2024 admissions
- `kgn:satMath25` (xsd:integer; CSV `admissions-enrollment.sat_math_25`): SAT Math 25th pct. Fall 2024 admissions
- `kgn:satMath75` (xsd:integer; CSV `admissions-enrollment.sat_math_75`): SAT Math 75th pct. Fall 2024 admissions
- `kgn:actComposite25` (xsd:integer; CSV `admissions-enrollment.act_composite_25`): ACT Composite 25th pct. Fall 2024 admissions
- `kgn:actComposite75` (xsd:integer; CSV `admissions-enrollment.act_composite_75`): ACT Composite 75th pct. Fall 2024 admissions
- `kgn:enrollTotal` (xsd:integer; CSV `admissions-enrollment.enroll_total`): Fall 2024 total enrollment (all students). Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollUg` (xsd:integer; CSV `admissions-enrollment.enroll_ug`): Fall 2024 undergraduate enrollment. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollGrad` (xsd:integer; CSV `admissions-enrollment.enroll_grad`): Fall 2024 graduate enrollment. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollFullTime` (xsd:integer; CSV `admissions-enrollment.enroll_full_time`): Fall 2024 full-time enrollment, all students. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollPartTime` (xsd:integer; CSV `admissions-enrollment.enroll_part_time`): Fall 2024 part-time enrollment, all students. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollUgFirstTime` (xsd:integer; CSV `admissions-enrollment.enroll_ug_first_time`): Fall 2024 first-time degree/cert-seeking UG. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollWomen` (xsd:integer; CSV `admissions-enrollment.enroll_women`): Fall 2024 total enrollment, women. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollNonresident` (xsd:integer; CSV `admissions-enrollment.enroll_nonresident`): Fall 2024 U.S. nonresident (international) students, total. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:enrollUgHispanic` (xsd:integer; CSV `admissions-enrollment.enroll_ug_hispanic`): Fall 2024 Hispanic/Latino UG. Fall 2024 enrollment. EFALEVEL 1=all students, 2=UG total, 4=first-time UG, 12=graduate, 21=full-time total, 41=part-time total
- `kgn:nonresidentSharePct` (xsd:decimal; CSV `admissions-enrollment.nonresident_share_pct`): U.S. nonresident share of total enrollment (%). Fall 2024 enrollment. derived
- `kgn:ugHispanicSharePct` (xsd:decimal; CSV `admissions-enrollment.ug_hispanic_share_pct`): Hispanic share of UG headcount (%) - HSI proxy. Fall 2024 enrollment. derived; official HSI status uses FTE and eligibility, not available here
- `kgn:deAllExclusively` (xsd:integer; CSV `admissions-enrollment.de_all_exclusively`): Fall 2024 all students enrolled exclusively in distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deAllSome` (xsd:integer; CSV `admissions-enrollment.de_all_some`): Fall 2024 all students enrolled in some (not all) distance education courses. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deAllNone` (xsd:integer; CSV `admissions-enrollment.de_all_none`): Fall 2024 all students not enrolled in any distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deAllOnlineSharePct` (xsd:decimal; CSV `admissions-enrollment.de_all_online_share_pct`): Share of all students exclusively distance (%). Fall 2024 enrollment by distance-ed status. derived
- `kgn:deUgExclusively` (xsd:integer; CSV `admissions-enrollment.de_ug_exclusively`): Fall 2024 ug students enrolled exclusively in distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deUgSome` (xsd:integer; CSV `admissions-enrollment.de_ug_some`): Fall 2024 ug students enrolled in some (not all) distance education courses. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deUgNone` (xsd:integer; CSV `admissions-enrollment.de_ug_none`): Fall 2024 ug students not enrolled in any distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deUgOnlineSharePct` (xsd:decimal; CSV `admissions-enrollment.de_ug_online_share_pct`): Share of ug students exclusively distance (%). Fall 2024 enrollment by distance-ed status. derived
- `kgn:deGradExclusively` (xsd:integer; CSV `admissions-enrollment.de_grad_exclusively`): Fall 2024 grad students enrolled exclusively in distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deGradSome` (xsd:integer; CSV `admissions-enrollment.de_grad_some`): Fall 2024 grad students enrolled in some (not all) distance education courses. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deGradNone` (xsd:integer; CSV `admissions-enrollment.de_grad_none`): Fall 2024 grad students not enrolled in any distance education. Fall 2024 enrollment by distance-ed status. EFDELEV 1=all, 2=UG, 12=graduate
- `kgn:deGradOnlineSharePct` (xsd:decimal; CSV `admissions-enrollment.de_grad_online_share_pct`): Share of grad students exclusively distance (%). Fall 2024 enrollment by distance-ed status. derived
- `kgn:deAllExclusiveInState` (xsd:integer; CSV `admissions-enrollment.de_all_exclusive_in_state`): Exclusively-distance students located in same state as institution. Fall 2024 enrollment by distance-ed status. label from prior-year dictionary ordering (EX1-EX5 = in-state, other state, US state unknown, outside US, unknown); verify with EF2024A_DIST_Dict
- `kgn:deAllExclusiveOutOfState` (xsd:integer; CSV `admissions-enrollment.de_all_exclusive_out_of_state`): Exclusively-distance students located in U.S., different state. Fall 2024 enrollment by distance-ed status. label from prior-year dictionary ordering (EX1-EX5 = in-state, other state, US state unknown, outside US, unknown); verify with EF2024A_DIST_Dict
- `kgn:retentionRateFtPct` (xsd:integer; CSV `admissions-enrollment.retention_rate_ft_pct`): Full-time retention rate (%), fall 2023 cohort to fall 2024. Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:retentionRatePtPct` (xsd:integer; CSV `admissions-enrollment.retention_rate_pt_pct`): Part-time retention rate (%). Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:retentionCohortFtAdj` (xsd:integer; CSV `admissions-enrollment.retention_cohort_ft_adj`): Full-time adjusted retention cohort. Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:studentFacultyRatio` (xsd:integer; CSV `admissions-enrollment.student_faculty_ratio`): Student-to-faculty ratio (x:1), fall 2024. Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:enteringUgTotal` (xsd:integer; CSV `admissions-enrollment.entering_ug_total`): Total entering UG students, fall 2024. Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:pctEnteringInGrCohort` (xsd:integer; CSV `admissions-enrollment.pct_entering_in_gr_cohort`): % of entering UG in the GR (full-time first-time) cohort. Fall 2024 (retention: fall 2023 cohort returning fall 2024)
- `kgn:distanceCoursesOffered` (xsd:boolean; CSV `offerings.distance_courses_offered`): Offers distance education courses. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:distanceProgramsOffered` (xsd:boolean; CSV `offerings.distance_programs_offered`): Offers programs completely via distance education. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:ugDistanceCourses` (xsd:boolean; CSV `offerings.ug_distance_courses`): UG: distance education courses offered. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:ugDistancePrograms` (xsd:boolean; CSV `offerings.ug_distance_programs`): UG: programs offered completely via distance education. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:ugNoDistance` (xsd:boolean; CSV `offerings.ug_no_distance`): UG: no distance education offered. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:gradDistanceCourses` (xsd:boolean; CSV `offerings.grad_distance_courses`): Graduate: distance education courses offered. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:gradDistancePrograms` (xsd:boolean; CSV `offerings.grad_distance_programs`): Graduate: programs offered completely via distance education. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:gradNoDistance` (xsd:boolean; CSV `offerings.grad_no_distance`): Graduate: no distance education offered. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:creditForLifeExperience` (xsd:boolean; CSV `offerings.credit_for_life_experience`): Accepts credit for life experiences. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; CREDITS1-4 labels from prior-year IC dictionary (CREDITS1 dual credit absent in 2024 file); verify with IC2024_Dict
- `kgn:creditForAp` (xsd:boolean; CSV `offerings.credit_for_ap`): Accepts Advanced Placement (AP) credits. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; CREDITS1-4 labels from prior-year IC dictionary (CREDITS1 dual credit absent in 2024 file); verify with IC2024_Dict
- `kgn:creditNoneOfAbove` (xsd:boolean; CSV `offerings.credit_none_of_above`): None of the listed credit types accepted. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; CREDITS1-4 labels from prior-year IC dictionary (CREDITS1 dual credit absent in 2024 file); verify with IC2024_Dict
- `kgn:yellowRibbon` (xsd:boolean; CSV `offerings.yellow_ribbon`): Yellow Ribbon Program participant (officially approved). 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:creditForMilitaryTraining` (xsd:boolean; CSV `offerings.credit_for_military_training`): Credit for military training. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:veteranPointOfContact` (xsd:boolean; CSV `offerings.veteran_point_of_contact`): Dedicated point of contact for veterans/service members. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:studentVeteranOrg` (xsd:boolean; CSV `offerings.student_veteran_org`): Recognized student veteran organization. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:servicemembersOpportunityColleges` (xsd:boolean; CSV `offerings.servicemembers_opportunity_colleges`): Member of Servicemembers Opportunity Colleges (SOC). 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:veteranServicesNone` (xsd:boolean; CSV `offerings.veteran_services_none`): None of the veteran services. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank; VET1-5 labels per prior-year IC dictionary; verify
- `kgn:rotc` (xsd:boolean; CSV `offerings.rotc`): ROTC offered. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:rotcArmy` (xsd:boolean; CSV `offerings.rotc_army`): Army ROTC. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:rotcNavy` (xsd:boolean; CSV `offerings.rotc_navy`): Navy ROTC. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:rotcAirForce` (xsd:boolean; CSV `offerings.rotc_air_force`): Air Force ROTC. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:studyAbroad` (xsd:boolean; CSV `offerings.study_abroad`): Study abroad. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:weekendEveningCollege` (xsd:boolean; CSV `offerings.weekend_evening_college`): Weekend/evening college. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:teacherCertification` (xsd:boolean; CSV `offerings.teacher_certification`): Teacher certification (below postsecondary level). 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:calendarSystem` (string; CSV `offerings.calendar_system`): Calendar system. 2024-25 (Institutional Characteristics). 1 Semester,2 Quarter,3 Trimester,4 4-1-4,5 Other,6 Differs by program,7 Continuous
- `kgn:allProgramsDistanceCode` (xsd:integer; CSV `offerings.all_programs_distance_code`): All programs offered completely via distance education (raw code). 2024-25 (Institutional Characteristics). raw code (1/2 observed; likely 1=Yes 2=No) - verify with IC2024_Dict
- `kgn:onCampusHousing` (xsd:boolean; CSV `offerings.on_campus_housing`): Institution provides on-campus housing. 2024-25 academic year charges. 1=Yes 2=No
- `kgn:housingCapacity` (xsd:integer; CSV `offerings.housing_capacity`): Total dormitory capacity. 2024-25 academic year charges. count
- `kgn:ftftRequiredOnCampus` (xsd:boolean; CSV `offerings.ftft_required_on_campus`): Full-time first-time students required to live on campus. 2024-25 academic year charges. 1=Yes 2=No
- `kgn:mealPlanCode` (xsd:integer; CSV `offerings.meal_plan_code`): Meal plan offered (raw code). 2024-25 academic year charges. raw code 1/2/3 - decode with COST1_2024_Dict
- `kgn:offersCertificateLt12Weeks` (xsd:boolean; CSV `offerings.offers_certificate_lt12_weeks`): Award level offered: Certificate <12 weeks. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersCertificate12WeeksLt1Yr` (xsd:boolean; CSV `offerings.offers_certificate_12_weeks_lt1_yr`): Award level offered: Certificate 12 weeks-<1 yr. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersCertificate1Lt2Yrs` (xsd:boolean; CSV `offerings.offers_certificate_1_lt2_yrs`): Award level offered: Certificate 1-<2 yrs. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersAssociates` (xsd:boolean; CSV `offerings.offers_associates`): Award level offered: Associate's. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersCertificate2Lt4Yrs` (xsd:boolean; CSV `offerings.offers_certificate_2_lt4_yrs`): Award level offered: Certificate 2-<4 yrs. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersBachelors` (xsd:boolean; CSV `offerings.offers_bachelors`): Award level offered: Bachelor's. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersPostbaccalaureateCertificate` (xsd:boolean; CSV `offerings.offers_postbaccalaureate_certificate`): Award level offered: Postbaccalaureate certificate. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersMasters` (xsd:boolean; CSV `offerings.offers_masters`): Award level offered: Master's. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersPostMastersCertificate` (xsd:boolean; CSV `offerings.offers_post_masters_certificate`): Award level offered: Post-master's certificate. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersDoctorsResearchScholarship` (xsd:boolean; CSV `offerings.offers_doctors_research_scholarship`): Award level offered: Doctor's research/scholarship. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersDoctorsProfessionalPractice` (xsd:boolean; CSV `offerings.offers_doctors_professional_practice`): Award level offered: Doctor's professional practice. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:offersDoctorsOther` (xsd:boolean; CSV `offerings.offers_doctors_other`): Award level offered: Doctor's other. 2024-25 (Institutional Characteristics). 1=Yes, 0=No (implied no); -2 not applicable -> blank
- `kgn:awardsOffered` (string; CSV `offerings.awards_offered`): Award levels offered (list). 2024-25 (Institutional Characteristics). derived
- `kgn:gr4CohortAll` (xsd:integer; CSV `outcomes.gr4_cohort_all`): 4-yr inst: adjusted cohort, all degree/cert-seeking FTFT (2018 cohort). GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4Completers150All` (xsd:integer; CSV `outcomes.gr4_completers_150_all`): 4-yr inst: completers within 150% normal time. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4Rate150AllPct` (xsd:decimal; CSV `outcomes.gr4_rate_150_all_pct`): 4-yr inst: graduation rate within 150%, all degree-seeking. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4CohortBach` (xsd:integer; CSV `outcomes.gr4_cohort_bach`): 4-yr inst: adjusted bachelor's-seeking cohort. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4Rate150BachPct` (xsd:decimal; CSV `outcomes.gr4_rate_150_bach_pct`): Bachelor's-seeking graduation rate within 150% (6 yrs). GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4Rate100BachPct` (xsd:decimal; CSV `outcomes.gr4_rate_100_bach_pct`): Bachelor's 4-year (100%) graduation rate. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4Rate125BachPct` (xsd:decimal; CSV `outcomes.gr4_rate_125_bach_pct`): Bachelor's 5-year (125%) graduation rate. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr4TransferOutRatePct` (xsd:decimal; CSV `outcomes.gr4_transfer_out_rate_pct`): 4-yr inst: transfer-out rate. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr2Cohort` (xsd:integer; CSV `outcomes.gr2_cohort`): 2-yr inst: adjusted degree/cert-seeking cohort (2021 cohort). GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr2Rate150Pct` (xsd:decimal; CSV `outcomes.gr2_rate_150_pct`): 2-yr inst: graduation rate within 150%. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr2TransferOutRatePct` (xsd:decimal; CSV `outcomes.gr2_transfer_out_rate_pct`): 2-yr inst: transfer-out rate. GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gradRate150OverallPct` (xsd:decimal; CSV `outcomes.grad_rate_150_overall_pct`): Overall graduation rate within 150% (4-yr or 2-yr cohort as applicable). GR2024: 4-yr institutions 2018 entering cohort; 2-yr 2021 cohort (status as of Aug 31, 2024). GR2024 GRTYPE codes inferred from CHRTSTAT/COHORT structure (verify with GR2024_Dict); rate derived = completers/adjusted cohort*100
- `kgn:gr200BachRate100Pct` (xsd:integer; CSV `outcomes.gr200_bach_rate_100_pct`): GR200: bachelor's completion within 100%. GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published
- `kgn:gr200BachRate150Pct` (xsd:integer; CSV `outcomes.gr200_bach_rate_150_pct`): GR200: bachelor's completion within 150%. GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published
- `kgn:gr200BachRate200Pct` (xsd:integer; CSV `outcomes.gr200_bach_rate_200_pct`): GR200: bachelor's completion within 200% (8 yrs). GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published
- `kgn:gr200Lt4Rate100Pct` (xsd:integer; CSV `outcomes.gr200_lt4_rate_100_pct`): GR200: less-than-4-yr inst completion within 100%. GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published
- `kgn:gr200Lt4Rate150Pct` (xsd:integer; CSV `outcomes.gr200_lt4_rate_150_pct`): GR200: less-than-4-yr inst completion within 150%. GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published
- `kgn:gr200Lt4Rate200Pct` (xsd:integer; CSV `outcomes.gr200_lt4_rate_200_pct`): GR200: less-than-4-yr inst completion within 200%. GR200_24: 4-yr 2016 cohort, 2-yr 2020 cohort. percent as published

## Offering properties

- `kgn:cipcode` (string; CSV `programs.cipcode`): CIP 2020 6-digit code. Awards conferred July 1, 2023 - June 30, 2024. text XX.XXXX; first majors only (MAJORNUM=1); grand-total CIP 99 excluded
- `kgn:cipTitle` (string; CSV `programs.cip_title`): CIP 6-digit title. Awards conferred July 1, 2023 - June 30, 2024. intentionally blank - not in downloaded files; join NCES CIP 2020 list
- `kgn:awardLevelCode` (xsd:integer; CSV `programs.awlevel_code`): Award level (raw code). Awards conferred July 1, 2023 - June 30, 2024
- `schema:educationalCredentialAwarded` (string; CSV `programs.award_level`): Award level (decoded). Awards conferred July 1, 2023 - June 30, 2024
- `kgn:completionsTotal` (xsd:integer; CSV `programs.completions_total`): Total awards conferred (first major), 2023-24. Awards conferred July 1, 2023 - June 30, 2024. count
- `kgn:completionsMen` (xsd:integer; CSV `programs.completions_men`): Awards to men. Awards conferred July 1, 2023 - June 30, 2024. count
- `kgn:completionsWomen` (xsd:integer; CSV `programs.completions_women`): Awards to women. Awards conferred July 1, 2023 - June 30, 2024. count
- `kgn:programsOffered` (xsd:integer; CSV `programs.programs_offered`): Number of programs offered at this CIP x award level. Programs offered, 2023-24 completions survey. AWLEVEL mapped to C2024DEP prefix (3 PASSOC,5 PBACHL,7 PMASTR,17 PDOCRS,18 PDOCPP,19 PDOCOT,20 PCERT1A,21 PCERT1B,2 PCERT2,4 PCERT4,6 PPBACC,8 PPMAST); blank where no DEP match
- `kgn:fullyDistancePrograms` (xsd:integer; CSV `programs.programs_offered_fully_distance`): Programs offered via distance education. Programs offered, 2023-24 completions survey. suffix DE = completely via distance ed (verify with C2024DEP_Dict)
- `kgn:someDistancePrograms` (xsd:integer; CSV `programs.programs_offered_some_distance`): Programs offered with some distance education component. Programs offered, 2023-24 completions survey. suffix DES interpretation inferred - verify with C2024DEP_Dict
- `kgn:distanceEdAvailable` (string; CSV `programs.distance_ed_available`): Distance-ed availability flag for program. Programs offered, 2023-24 completions survey. derived from DE/DES counts

## Example triples (one institution, a few properties; one offering)

```turtle
ipeds:113193 kgn:unitid "113193" .
ipeds:113193 schema:name "Cuesta College" .
ipeds:113193 kgn:city "San Luis Obispo" .
ipeds:113193 kgn:state "CA" .
ipeds:113193 kgn:sectorCode 4 .
ipeds:113193 kgn:sector "Public, 2-year" .
ipeds:113193 kgn:calendarSystem "Semester" .
ipeds:113193 kgn:studentFacultyRatio 27 .
ipeds:113193 a schema:CollegeOrUniversity .
<https://knowledgegraphnavigator.com/id/ipeds/113193/offering/01.0102-3> a schema:EducationalOccupationalProgram ;
    schema:provider ipeds:113193 ;
    kgn:cipFamily <https://knowledgegraphnavigator.com/id/ipeds/cip/01> ;
    kgn:cipCode "01.0102" ;
    kgn:awardLevelCode 3 ;
    schema:educationalCredentialAwarded "Associate's degree" .
```

