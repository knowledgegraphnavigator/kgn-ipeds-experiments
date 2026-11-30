# Results: can a reasoner rebuild the sample?

Engines: owlready2 0.49, HermiT 1.3.8.1099, Pellet 2.3.1 (openjdk version "21.0.13.1" 2026-11-17), rdflib 7.6.0.

## 1. Defined classes, classified by a DL reasoner

HermiT and Pellet agree on every class: yes. Institutions inferred eligible: 45 of 45.

Inferred memberships: 64 (45 asserted). Asserted members inferred: 45 of 45. Extras: 19. Misses: 0. Strata where inferred = asserted: 14 of 26.

Inferred subclass axioms between strata: S19 SubClassOf S13; S26 SubClassOf S13.

| Stratum | N | Asserted | Inferred | Extras (reason) | Misses |
|---|---|---|---|---|---|
| S01 | 4 | 4 | 4 | none | none |
| S02 | 2 | 2 | 3 | North Carolina A & T State University (ranks below the 2 picks by enrollment (14,311 vs. 43,662)) | none |
| S03 | 3 | 3 | 4 | San Jose State University (Far West region already taken by California State University-Northridge) | none |
| S04 | 2 | 2 | 3 | Baylor University (ranks below the 2 picks by enrollment (20,626 vs. 46,566)) | none |
| S05 | 2 | 2 | 4 | Western Governors University (not explained by the written rule: 210,208 students would rank it above St. John's University-New York); Southern New Hampshire University (not explained by the written rule: 189,531 students would rank it above St. John's University-New York) | none |
| S06 | 3 | 3 | 3 | none | none |
| S07 | 2 | 2 | 2 | none | none |
| S08 | 3 | 3 | 6 | St. John's University-New York (already chosen by S05, which comes earlier); Midwestern Baptist Theological Seminary (ranks below the 3 picks by enrollment (3,945 vs. 20,626)); Touro University California (ranks below the 3 picks by enrollment (1,144 vs. 20,626)) | none |
| S09 | 1 | 1 | 1 | none | none |
| S10 | 2 | 2 | 3 | Chamberlain University-Illinois (ranks below the 2 picks by enrollment (32,944 vs. 50,715)) | none |
| S11 | 1 | 1 | 1 | none | none |
| S12 | 1 | 1 | 2 | Jersey College (ranks below the 1 pick by enrollment (4,478 vs. 8,504)) | none |
| S13 | 4 | 4 | 6 | East Los Angeles College (ranks below the 4 picks by enrollment (33,677 vs. 36,315)); Cuesta College (ranks below the 4 picks by enrollment (11,283 vs. 36,315)) | none |
| S14 | 1 | 1 | 1 | none | none |
| S15 | 1 | 1 | 1 | none | none |
| S16 | 1 | 1 | 1 | none | none |
| S17 | 1 | 1 | 1 | none | none |
| S18 | 1 | 1 | 3 | California State University-Northridge (already chosen by S03, which comes earlier); CUNY Hunter College (already chosen by S03, which comes earlier) | none |
| S19 | 1 | 1 | 4 | Tarrant County College District (already chosen by S13, which comes earlier); Connecticut State Community College (already chosen by S13, which comes earlier); Cuesta College (ranks below the 1 pick by enrollment (11,283 vs. 33,677)) | none |
| S20 | 2 | 2 | 2 | none | none |
| S21 | 2 | 2 | 3 | Ultimate Medical Academy (already chosen by S14, which comes earlier) | none |
| S22 | 1 | 1 | 1 | none | none |
| S23 | 1 | 1 | 2 | Ultimate Medical Academy (already chosen by S14, which comes earlier) | none |
| S24 | 1 | 1 | 1 | none | none |
| S25 | 1 | 1 | 1 | none | none |
| S26 | 1 | 1 | 1 | none | none |

Extras by reason: top-n 9, order 7, unexplained 2, one-per-region 1.

## 2. "Not already chosen" as OWL complements

Ordered_Sxx = Sxx and not S01 and ... and not S(xx-1).

**Functional data properties:** asserted members inferred 31 of 45; extras 11; misses 14; exact strata 7 of 26.

- S08 misses: Baylor University (also matches the definition of S04, so 'not S04' removes it, though S04 never chose it)
- S09 misses: Midwestern Baptist Theological Seminary (also matches the definition of S08, so 'not S08' removes it, though S08 never chose it)
- S15 misses: North Carolina A & T State University (also matches the definition of S02, so 'not S02' removes it, though S02 never chose it)
- S16 misses: Howard University (can't prove it is outside S08: religiousAffiliationCode is blank, and a blank is not a 'no')
- S18 misses: San Jose State University (also matches the definition of S03, so 'not S03' removes it, though S03 never chose it)
- S19 misses: East Los Angeles College (also matches the definition of S13, so 'not S13' removes it, though S13 never chose it)
- S20 misses: Mayo Clinic College of Medicine and Science (can't prove it is outside S08: exclusivelyDistanceSharePct and religiousAffiliationCode are blank, and a blank is not a 'no'); Touro University California (also matches the definition of S08, so 'not S08' removes it, though S08 never chose it)
- S21 misses: Western Governors University (also matches the definition of S05, so 'not S05' removes it, though S05 never chose it); Southern New Hampshire University (also matches the definition of S05, so 'not S05' removes it, though S05 never chose it)
- S22 misses: Chamberlain University-Illinois (also matches the definition of S10, so 'not S10' removes it, though S10 never chose it)
- S23 misses: Jersey College (also matches the definition of S12, so 'not S12' removes it, though S12 never chose it)
- S24 misses: Rose-Hulman Institute of Technology (can't prove it is outside S08: religiousAffiliationCode is blank, and a blank is not a 'no')
- S26 misses: Cuesta College (also matches the definition of S13, S19, so 'not S13' removes it, though S13 never chose it)

**Data properties not functional:** asserted members inferred 4 of 45; extras 0; misses 41; exact strata 1 of 26.

- Every miss has the same reason: without functional properties, a school with sector 2 might also have sector 1, so no 'not Sxx' can be proven.

**Functional, plus 'no religious affiliation' stated where CNTLAFFI says so:** asserted members inferred 34 of 45; extras 11; misses 11; exact strata 9 of 26.

- S08 misses: Baylor University (also matches the definition of S04, so 'not S04' removes it, though S04 never chose it)
- S09 misses: Midwestern Baptist Theological Seminary (also matches the definition of S08, so 'not S08' removes it, though S08 never chose it)
- S15 misses: North Carolina A & T State University (also matches the definition of S02, so 'not S02' removes it, though S02 never chose it)
- S18 misses: San Jose State University (also matches the definition of S03, so 'not S03' removes it, though S03 never chose it)
- S19 misses: East Los Angeles College (also matches the definition of S13, so 'not S13' removes it, though S13 never chose it)
- S20 misses: Touro University California (also matches the definition of S08, so 'not S08' removes it, though S08 never chose it)
- S21 misses: Western Governors University (also matches the definition of S05, so 'not S05' removes it, though S05 never chose it); Southern New Hampshire University (also matches the definition of S05, so 'not S05' removes it, though S05 never chose it)
- S22 misses: Chamberlain University-Illinois (also matches the definition of S10, so 'not S10' removes it, though S10 never chose it)
- S23 misses: Jersey College (also matches the definition of S12, so 'not S12' removes it, though S12 never chose it)
- S26 misses: Cuesta College (also matches the definition of S13, S19, so 'not S13' removes it, though S13 never chose it)

HermiT and Pellet agree on the functional version: yes.

## 3. "At most one per region" as a cardinality axiom

Axiom added for S02, S03, S13 (the strata where two inferred members share a region): kgn:Region SubClassOf inverse(kgn:inRegion) max 1 kgn:Sxx.

- Non-functional properties, no unique-name assumption: consistent = True.
- Functional data properties: consistent = False.
- Non-functional, owl:AllDifferent over the 45: consistent = False.

| Stratum | Pair | Same region | HermiT entails owl:sameAs |
|---|---|---|---|
| S02 | North Carolina A & T State University / Kennesaw State University | yes (Southeast) | yes |
| S03 | California State University-Northridge / San Jose State University | yes (Far West) | yes |
| S13 | Cuesta College / East Los Angeles College | yes (Far West) | yes |
| S03 | Utah Valley University / California State University-Northridge | no | no |

## 4. The selection procedure in SPARQL

SPARQL eligibility query (closed world) returns the same members as the OWL classes: yes.

| Variant | In asserted stratum | Strata exact | In another stratum | Not selected |
|---|---|---|---|---|
| As written (one per region for N > 1, one per affiliation in S08) | 41 of 45 | 24 of 26 | Southern New Hampshire University (S05 instead of S21); Western Governors University (S05 instead of S21) | Keiser University-Ft Lauderdale; St. John's University-New York |
| Without the one-per-region rule | 39 of 45 | 22 of 26 | San Jose State University (S03 instead of S18); Southern New Hampshire University (S05 instead of S21); CUNY Hunter College (S18 instead of S03); Western Governors University (S05 instead of S21) | Keiser University-Ft Lauderdale; St. John's University-New York |
| As written, plus S05 limited to <50% exclusively distance | 45 of 45 | 26 of 26 | none | none |

An S05 filter "exclusively distance share < c" reproduces the sample for any c above 47.4 and at most 97.0 (blocked without it: Southern New Hampshire University, Western Governors University).
