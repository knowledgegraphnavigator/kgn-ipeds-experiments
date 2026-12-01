# Results: red nodes

pyshacl 0.40.2, rdflib 7.6.0. Data graph: 115,257 triples; vocabulary: 898 triples (35 percent properties, 16 outcome-rate properties, 34 properties marked 'verify').

| Class | Nodes |
|---|---|
| schema:CollegeOrUniversity | 45 |
| schema:EducationalOccupationalProgram | 8,034 |
| schema:DefinedTerm | 1,065 |
| schema:Offer | 851 |
| schema:UnitPriceSpecification | 974 |
| schema:CompoundPriceSpecification | 123 |
| schema:MonetaryAmount | 304 |
| schema:EducationalOccupationalCredential | 12 |

## Final shapes

1,369 results: 0 Violation, 1,328 Warning, 41 Info.
By classification: 103 data problem, 1,259 documented gap, 7 note, 0 passes.

| Shape | Severity | Kind | Results | Focus nodes | Institutions | Classification |
|---|---|---|---|---|---|---|
| Every aid amount has a value and a currency (`AmountHasCurrency`) | Violation | core | 0 | 0 | 0 | passes |
| CIP term has a well-formed 6-digit code (`CipCode`) | Violation | core | 0 | 0 | 0 | passes |
| CIP term has a title (`CipTitle`) | Warning | core | 1,065 | 1,065 | 0 | documented gap |
| Completions by men and women add up to the total (`CompletionsAddUp`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Counts and percentiles are in order (`CountsInOrder`) | Violation | core | 0 | 0 | 0 | passes |
| All-programs-distance code has a decoded label (`DistanceCodeDecoded`) | Warning | core | 45 | 45 | 45 | documented gap |
| Enrollment breakdowns add up to the total (`EnrollmentAddsUp`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Field label verified against the IPEDS dictionary (`FieldLabelVerified`) | Info | core | 34 | 34 | 0 | documented gap |
| Graduate-only institutions offer no undergraduate degrees (`GraduateOnlyNoUndergradDegrees`) | Warning | SPARQL | 1 | 1 | 1 | data problem |
| Graduate-only institutions carry no undergraduate outcome rates (`GraduateOnlyNoUndergradOutcomes`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Graduate-only institutions: undergraduate students or certificates (`GraduateOnlyUndergradFootprint`) | Info | SPARQL | 4 | 2 | 2 | note |
| Highest level offered is at least the highest program level (`HighestLevelCoversPrograms`) | Warning | SPARQL | 0 | 0 | 0 | passes |
| Homepage URL is absolute (has http:// or https://) (`HomepageUrlAbsolute`) | Warning | core | 25 | 25 | 25 | documented gap |
| IC award-level flags have at least one program row (`ICLevelHasPrograms`) | Info | SPARQL | 3 | 3 | 3 | note |
| Institution has UNITID, OPE ID and name (`InstitutionIdentifiers`) | Violation | core | 0 | 0 | 0 | passes |
| Institution names its institutional accreditor (`InstitutionalAccreditor`) | Warning | core | 45 | 45 | 45 | documented gap |
| Meal plan code has a decoded label (`MealPlanDecoded`) | Warning | core | 45 | 45 | 45 | documented gap |
| Every offer has exactly one price specification (`OfferHasPrice`) | Violation | core | 0 | 0 | 0 | passes |
| Every program offering has a credential (award) level (`OfferingAwardLevel`) | Violation | core | 0 | 0 | 0 | passes |
| Program offering points to one school and one CIP code (`OfferingLinks`) | Violation | core | 0 | 0 | 0 | passes |
| Admissions, aid, net price, application and veterans URLs are absolute (`OfficeUrlsAbsolute`) | Warning | core | 95 | 27 | 27 | data problem |
| Every rate is a decimal between 0 and 100 (`PercentInRange`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Every price has an amount and a currency (`PriceHasCurrency`) | Violation | core | 0 | 0 | 0 | passes |
| Award levels with programs are listed in the school's IC award-level flags (`ProgramLevelListedInIC`) | Warning | SPARQL | 1 | 1 | 1 | data problem |
| Published tuition + fees within 10% of average tuition plus fees (`PublishedChargeNearComponents`) | Warning | SPARQL | 6 | 6 | 2 | data problem |
| Religious affiliation code has a decoded label (`ReligiousAffiliationDecoded`) | Violation | core | 0 | 0 | 0 | passes |
| Religious affiliation code agrees with control/affiliation (`ReligiousControlAgrees`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Fields marked 'verify' are consistent with their guessed labels (`VerifyFieldsConsistent`) | Warning | SPARQL | 0 | 0 | 0 | passes |

## Before relaxing (first drafts)

1,437 results: 79 Violation, 1,321 Warning, 37 Info.
By classification: 96 data problem, 1,259 documented gap, 3 note, 0 passes, 79 too strict (rejected).

| Shape | Severity | Kind | Results | Focus nodes | Institutions | Classification |
|---|---|---|---|---|---|---|
| Every aid amount has a value and a currency (`AmountHasCurrency`) | Violation | core | 0 | 0 | 0 | passes |
| CIP term has a well-formed 6-digit code (`CipCode`) | Violation | core | 0 | 0 | 0 | passes |
| CIP term has a title (`CipTitle`) | Warning | core | 1,065 | 1,065 | 0 | documented gap |
| Completions by men and women add up to the total (`CompletionsAddUp`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Counts and percentiles are in order (`CountsInOrder`) | Violation | core | 0 | 0 | 0 | passes |
| All-programs-distance code has a decoded label (`DistanceCodeDecoded`) | Warning | core | 45 | 45 | 45 | documented gap |
| Enrollment breakdowns add up to the total (`EnrollmentAddsUp`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Field label verified against the IPEDS dictionary (`FieldLabelVerified`) | Info | core | 34 | 34 | 0 | documented gap |
| Graduate-only institutions carry no undergraduate data (strict, rejected) (`GraduateOnlyNoUndergradData`) | Violation | SPARQL | 55 | 2 | 2 | too strict (rejected) |
| Highest level offered is at least the highest program level (`HighestLevelCoversPrograms`) | Warning | SPARQL | 0 | 0 | 0 | passes |
| Homepage URL is absolute (has http:// or https://) (`HomepageUrlAbsolute`) | Warning | core | 25 | 25 | 25 | documented gap |
| IC award-level flags have at least one program row (`ICLevelHasPrograms`) | Info | SPARQL | 3 | 3 | 3 | note |
| Institution has UNITID, OPE ID and name (`InstitutionIdentifiers`) | Violation | core | 0 | 0 | 0 | passes |
| Institution names its institutional accreditor (`InstitutionalAccreditor`) | Warning | core | 45 | 45 | 45 | documented gap |
| Meal plan code has a decoded label (`MealPlanDecoded`) | Warning | core | 45 | 45 | 45 | documented gap |
| Every offer has exactly one price specification (`OfferHasPrice`) | Violation | core | 0 | 0 | 0 | passes |
| Every program offering has a credential (award) level (`OfferingAwardLevel`) | Violation | core | 0 | 0 | 0 | passes |
| Program offering points to one school and one CIP code (`OfferingLinks`) | Violation | core | 0 | 0 | 0 | passes |
| Admissions, aid, net price, application and veterans URLs are absolute (`OfficeUrlsAbsolute`) | Warning | core | 95 | 27 | 27 | data problem |
| Every rate is a decimal between 0 and 100 (`PercentInRange`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Every price has an amount and a currency (`PriceHasCurrency`) | Violation | core | 0 | 0 | 0 | passes |
| Award levels with programs are listed in the school's IC award-level flags (`ProgramLevelListedInIC`) | Warning | SPARQL | 1 | 1 | 1 | data problem |
| Published tuition + fees equals tuition plus fees (strict, rejected) (`PublishedChargeEqualsComponents`) | Violation | SPARQL | 24 | 24 | 8 | too strict (rejected) |
| Religious affiliation code has a decoded label (`ReligiousAffiliationDecoded`) | Violation | core | 0 | 0 | 0 | passes |
| Religious affiliation code agrees with control/affiliation (`ReligiousControlAgrees`) | Violation | SPARQL | 0 | 0 | 0 | passes |
| Fields marked 'verify' are consistent with their guessed labels (`VerifyFieldsConsistent`) | Warning | SPARQL | 0 | 0 | 0 | passes |

## Results by institution (final shapes)

Every institution gets the same three documented-gap Warnings (no accreditor, raw meal-plan code, raw all-programs-distance code); the last column lists results beyond those.

| Institution | Violation | Warning | Info | Shapes (beyond the universal gaps) |
|---|---|---|---|---|
| Touro University California | 0 | 9 | 2 | GraduateOnlyNoUndergradDegrees (1), GraduateOnlyUndergradFootprint (1), HomepageUrlAbsolute (1), ICLevelHasPrograms (1), OfficeUrlsAbsolute (4) |
| Fond du Lac Tribal and Community College | 0 | 9 | 1 | HomepageUrlAbsolute (1), ICLevelHasPrograms (1), OfficeUrlsAbsolute (5) |
| Ivy Tech Community College | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Kennesaw State University | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Los Angeles Film School | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Mayo Clinic College of Medicine and Science | 0 | 6 | 3 | GraduateOnlyUndergradFootprint (3), PublishedChargeNearComponents (3) |
| Ohio State University-Main Campus | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Tarrant County College District | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Trine University | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Utah Valley University | 0 | 9 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (5) |
| Auguste Escoffier School of Culinary Arts-Boulder | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| Baylor University | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| CUNY Hunter College | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| California State University-Fullerton | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| Howard University | 0 | 7 | 1 | HomepageUrlAbsolute (1), ICLevelHasPrograms (1), OfficeUrlsAbsolute (3) |
| Keiser University-Ft Lauderdale | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| NUC University | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| Southern New Hampshire University | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| St. John's University-New York | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| Western Governors University | 0 | 8 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (4) |
| San Jose State University | 0 | 7 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (3) |
| Midwestern Baptist Theological Seminary | 0 | 6 | 0 | PublishedChargeNearComponents (3) |
| North Carolina A & T State University | 0 | 6 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (2) |
| Bucknell University | 0 | 5 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (1) |
| Connecticut State Community College | 0 | 5 | 0 | OfficeUrlsAbsolute (2) |
| University of Southern California | 0 | 5 | 0 | HomepageUrlAbsolute (1), OfficeUrlsAbsolute (1) |
| American Public University System | 0 | 4 | 0 | OfficeUrlsAbsolute (1) |
| Arizona State University Campus Immersion | 0 | 4 | 0 | HomepageUrlAbsolute (1) |
| Brigham Young University | 0 | 4 | 0 | ProgramLevelListedInIC (1) |
| Cuesta College | 0 | 4 | 0 | OfficeUrlsAbsolute (1) |
| East Los Angeles College | 0 | 4 | 0 | HomepageUrlAbsolute (1) |
| University of Phoenix-Arizona | 0 | 4 | 0 | OfficeUrlsAbsolute (1) |
| California State University-Northridge | 0 | 3 | 0 |  |
| Chamberlain University-Illinois | 0 | 3 | 0 |  |
| DePaul University | 0 | 3 | 0 |  |
| Jersey College | 0 | 3 | 0 |  |
| New York University | 0 | 3 | 0 |  |
| Northern Virginia Community College | 0 | 3 | 0 |  |
| Rose-Hulman Institute of Technology | 0 | 3 | 0 |  |
| St. Francis College | 0 | 3 | 0 |  |
| Ultimate Medical Academy | 0 | 3 | 0 |  |
| University of Central Florida | 0 | 3 | 0 |  |
| University of Richmond | 0 | 3 | 0 |  |
| University of Washington-Seattle Campus | 0 | 3 | 0 |  |
| Wesleyan University | 0 | 3 | 0 |  |

## Results on shared nodes (not tied to one institution)

- `CipTitle`: 1,065 nodes, e.g. cip/01.0000, cip/01.0101, cip/01.0102, cip/01.0103
- `FieldLabelVerified`: 34 nodes, e.g. kgn:allProgramsDistanceCode, kgn:creditForAp, kgn:creditForLifeExperience, kgn:creditForMilitaryTraining

## Notable results (final shapes)

- Brigham Young University: [Warning] `ProgramLevelListedInIC`: Offering offering/230038-30.1401-6 is at award level 'Postbaccalaureate certificate', which the school's IC2024 award-level flags do not list
- Fond du Lac Tribal and Community College: [Info] `ICLevelHasPrograms`: IC2024 says the school offers 'Certificate of at least 2 but less than 4 academic years', but the programs file has no offering at that level
- Howard University: [Info] `ICLevelHasPrograms`: IC2024 says the school offers 'Postbaccalaureate certificate', but the programs file has no offering at that level
- Mayo Clinic College of Medicine and Science: [Info] `GraduateOnlyUndergradFootprint`: Graduate-only institution has 309 undergraduate students in fall 2024
- Mayo Clinic College of Medicine and Science: [Info] `GraduateOnlyUndergradFootprint`: Graduate-only institution has undergraduate certificate programs (Certificate of at least 1 but less than 2 academic years)
- Mayo Clinic College of Medicine and Science: [Info] `GraduateOnlyUndergradFootprint`: Graduate-only institution has undergraduate certificate programs (Certificate of at least 12 weeks but less than 1 year)
- Mayo Clinic College of Medicine and Science: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, in-district (3257.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (9040.00 USD)
- Mayo Clinic College of Medicine and Science: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, in-state (3257.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (9040.00 USD)
- Mayo Clinic College of Medicine and Science: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, out-of-state (3257.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (9040.00 USD)
- Midwestern Baptist Theological Seminary: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, in-district (10120.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (11530.00 USD)
- Midwestern Baptist Theological Seminary: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, in-state (10120.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (11530.00 USD)
- Midwestern Baptist Theological Seminary: [Warning] `PublishedChargeNearComponents`: Published UG tuition and fees, out-of-state (10120.00 USD), is more than 10% away from the sum of its components, average tuition plus required fees (11530.00 USD)
- Touro University California: [Warning] `GraduateOnlyNoUndergradDegrees`: Graduate-only institution (IC2024 award-level flag) lists an undergraduate degree: Associate's degree
- Touro University California: [Info] `GraduateOnlyUndergradFootprint`: Graduate-only institution has 23 undergraduate students in fall 2024
- Touro University California: [Info] `ICLevelHasPrograms`: IC2024 says the school offers 'Associate's degree', but the programs file has no offering at that level

## What the 'verify' consistency checks had to work with

| Premise | Nodes |
|---|---|
| CREDITS4 'none of the above' is true | 3 |
| VET9 'no veteran services' is true | 1 |
| SLO5 ROTC is false | 22 |
| EFDEEX1/EFDEEX2 reported | 41 |
| DISTNCED = 1 | 2 |
| Offerings with DE and DES counts | 8,034 |

DISTNCED = 1: American Public University System (100.0% exclusively online); Western Governors University (100.0% exclusively online).

## Seeded defects

16 of 16 shapes that pass on the real data caught a defect seeded into a 4-school copy of the graph.

| Shape | Seeded defect | Focus node | Caught |
|---|---|---|---|
| `AmountHasCurrency` | Aid amount loses its currency | 104151/aid/avg_ftft_pell | ✓ |
| `CipCode` | CIP code read as a number (01.0304 -> 1.0304) | cip/01.0304 | ✓ |
| `CompletionsAddUp` | Completions by men off by one | 104151 | ✓ |
| `CountsInOrder` | More admits than applicants | 104151 | ✓ |
| `EnrollmentAddsUp` | Undergraduate enrollment off by one | 104151 | ✓ |
| `GraduateOnlyNoUndergradOutcomes` | Graduate-only school given a graduation rate | 173957 | ✓ |
| `HighestLevelCoversPrograms` | Highest level offered set to master's at a school with doctoral programs | 459736 | ✓ |
| `InstitutionIdentifiers` | OPE ID read as a number (00108100 -> 108100), as a type-guessing CSV reader does | 104151 | ✓ |
| `OfferHasPrice` | Offer loses its price | 104151/offer/on_campus_room_board | ✓ |
| `OfferingAwardLevel` | Offering loses its award level | offering/104151-11.0701-7 | ✓ |
| `OfferingLinks` | Offering loses its provider | offering/104151-11.0701-5 | ✓ |
| `PercentInRange` | Graduation rate of 104 | 104151 | ✓ |
| `PriceHasCurrency` | Price loses its currency | 104151/price/books_supplies | ✓ |
| `ReligiousAffiliationDecoded` | Religious affiliation label dropped (raw code only) | 230038 | ✓ |
| `ReligiousControlAgrees` | Control/affiliation says no religious affiliation, but RELAFFIL is coded | 230038 | ✓ |
| `VerifyFieldsConsistent` | 'None of the above' credit types set while AP credit is accepted | 104151 | ✓ |

## Checks

- Violations under the final shapes: 0
- Every documented-gap shape still fires: yes
- Seeded defects caught: 16 of 16
- Overall: pass
