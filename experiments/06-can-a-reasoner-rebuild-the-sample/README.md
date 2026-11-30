# Experiment 6: Can a Reasoner Rebuild the Sample?

> S03: Public regional/master's (Carnegie 18-20, <50% exclusively distance). Take 3.

The 45 institutions in this dataset were picked with 26 written rules like that one ([`data/README.md`](../../data/README.md), "Sample method"). Each rule looks like a class definition: public, Carnegie 18 to 20, under half its students exclusively online. This experiment writes all 26 as OWL 2 classes, loads the facts the rules depend on as individuals, runs two description-logic reasoners (HermiT and Pellet) and compares what they infer with the stratum each school was actually given.

**The answer:** half of it. The reasoner puts all 45 schools back in their own stratum without being told, and adds 19 memberships the sample never made: only 14 of 26 strata come back exact. The definitions say who *could* be picked. The rest of each rule, "largest enrollment first," "not already chosen by an earlier stratum," "at most one per region," is a procedure, and OWL can't express it. Written as SPARQL 1.1 Update over the reasoner's classes, that procedure reproduces 41 of 45 placements as the README states the rules, and all 45 once S05 gets a campus-based filter the README doesn't mention.

[![Strata on the left, institutions on the right, asserted and inferred memberships drawn as gray lines and colored arcs](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/06-can-a-reasoner-rebuild-the-sample/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/06-can-a-reasoner-rebuild-the-sample/viz/)** to run the reasoner and watch the inferred memberships draw in, switch between the five methods below, and click any stratum for its OWL definition and the reason behind every gap. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**The facts.** Each school is an individual (`<https://knowledgegraphnavigator.com/id/ipeds/{UNITID}>`) with the 21 values the rules and the eligibility filter use, taken from four CSVs: sector, control, level, institutional category, Carnegie 2021 basic class, HBCU, tribal, locale, BEA region, religious affiliation code, state and web address (institutions); fall 2024 total enrollment, exclusively-distance share, Hispanic share of undergraduates, applicants and open admission (admissions-enrollment); in-state tuition and fees and the program reporters' charge (cost-aid); and the 4-year and 2-year graduation-rate cohorts (outcomes). A blank CSV cell becomes no triple at all. [`output/sample/facts-sample.ttl`](output/sample/facts-sample.ttl) shows two schools.

**The classes.** One `owl:equivalentClass` per stratum, built from `hasValue`, datatype restrictions and one `DataOneOf`, all in [`ontology/strata.ttl`](ontology/strata.ttl). In Manchester syntax:

```
Class: kgn:S03
    EquivalentTo: kgn:EligibleInstitution
        and kgn:sectorCode value 1
        and kgn:carnegieBasic2021Code some xsd:integer[>= 18, <= 20]
        and kgn:exclusivelyDistanceSharePct some xsd:decimal[< 50.0]

Class: kgn:S18
    EquivalentTo: kgn:EligibleInstitution
        and kgn:sectorCode value 1
        and kgn:carnegieBasic2021Code some xsd:integer[>= 17, <= 20]
        and kgn:ugHispanicSharePct some xsd:decimal[>= 25.0]
        and kgn:stateAbbr some {"AK" "AL" "AR" "AZ" ... (51 values)}
```

`kgn:EligibleInstitution` encodes the README's eligibility filter as far as the CSVs carry it: a web address, sector 1 to 6, enrollment above zero, a COST1 charge (in-state tuition and fees or the program reporters' charge), and either graduate-only status or a graduation-rate cohort plus applicant data or open admission. All 45 schools are inferred eligible. Two filters, CYACTIVE=1 and PSET4FLG=1, aren't in the dataset at all, so they can't be checked.

**The reasoners.** HermiT 1.3.8 and Pellet 2.3.1, both shipped inside owlready2 0.49 and run on Java 21. They return identical memberships for every class in every run where both were used.

## Results

Full tables are in [`output/results.md`](output/results.md).

| Method | Engine | Asserted memberships recovered | Extra | Missed | Strata exact |
|---|---|---|---|---|---|
| OWL definitions | HermiT and Pellet | **45 of 45** | 19 | 0 | 14 of 26 |
| OWL definitions + "and not any earlier stratum" | Pellet; HermiT agrees | 31 of 45 | 11 | 14 | 7 of 26 |
| Same, with data properties not functional | Pellet | 4 of 45 | 0 | 41 | 1 of 26 |
| Same as the second row, plus "no religious affiliation" stated as a fact | Pellet | 34 of 45 | 11 | 11 | 9 of 26 |
| SPARQL selection over the reasoner's classes, rules as written | rdflib | 41 of 45 | 2 | 4 | 24 of 26 |
| SPARQL selection, plus an S05 campus-based filter | rdflib | **45 of 45** | 0 | 0 | **26 of 26** |

The reasoner also classifies the classes. From the definitions alone, it infers `S19 SubClassOf S13` and `S26 SubClassOf S13`: every HSI-proxy 2-year school and every rural public 2-year school is a public 2-year school. That's a real use of a reasoner, and nobody had to write it down.

### Where the definitions and the sample disagree

Fourteen strata match exactly. In the other 12, every gap is an extra, a school that fits the definition but sits in another stratum, and every one has a reason the dataset can show:

| Stratum | Extra memberships the reasoner infers | Why the sample doesn't have them |
|---|---|---|
| S02 Public R2 | NC A&T | Below the 2 picks by enrollment (14,311 vs. 43,662) |
| S03 Public regional | San Jose State | Far West region already taken by Cal State Northridge |
| S04 Private R1 | Baylor | Below the 2 picks (20,626 vs. 46,566) |
| S05 Private doctoral/master's | WGU, SNHU | **Not explained by the written rule.** With 210,208 and 189,531 students, both outrank St. John's (19,389) |
| S08 Religious, campus-based | St. John's; Midwestern Baptist; Touro | St. John's already chosen by S05; the other two below the 3 picks |
| S10 For-profit online | Chamberlain | Below the 2 picks (32,944 vs. 50,715) |
| S12 For-profit 2yr | Jersey College | Below the 1 pick (4,478 vs. 8,504) |
| S13 Public 2yr | East LA College; Cuesta | Below the 4 picks (33,677 and 11,283 vs. 36,315) |
| S18 HSI proxy 4yr | Cal State Northridge; CUNY Hunter | Already chosen by S03 |
| S19 HSI proxy 2yr | Tarrant County; CT State; Cuesta | Tarrant and CT State already chosen by S13; Cuesta below the 1 pick |
| S21 Online nonprofit/public | Ultimate Medical Academy | Already chosen by S14 |
| S23 Health 2yr | Ultimate Medical Academy | Already chosen by S14 |

By reason: 9 extras fall below the top N, 7 were already chosen by an earlier stratum, 1 lost to the one-per-region rule, and 2 aren't explained by the rule as written.

## What OWL can't say

**"Largest enrollment first, take N."** Ranking is aggregation over all candidates. A class definition only describes one individual at a time, so it can say "enrollment under 5,000" but not "one of the four largest." This accounts for 9 of the 19 extras.

**"Not already chosen by an earlier stratum."** This rule depends on what an earlier step *did*, not on the school's facts. The closest OWL gets is a complement: `Ordered_S18 = S18 and not S01 and ... and not S17`. Pellet and HermiT run it fine, and it gives the wrong answer for a different reason. It sorts every school into the *first* definition it matches, while the sample chose by rank. San Jose State fits S03, so `not S03` removes it from S18, even though S03 never chose it (S03 took three larger schools from other regions). Eleven of the 14 misses in that run are this first-match effect.

**The open world.** The other 3 misses are Howard, Mayo Clinic and Rose-Hulman. To put Howard in S16, the reasoner has to prove Howard is not in S08, the religious stratum. Howard's `religious_affiliation_code` is blank, and in OWL a missing value means unknown, not "none." IPEDS uses -2 for "no affiliation," and the dataset writes it as a blank, so the information was there and the file dropped it. The CNTLAFFI column does say "Private not-for-profit (no religious affiliation)" for 14 schools, including all three. Stating that as a fact (`religiousAffiliationCode max 0`) fixes all three and nothing else: 34 of 45.

Functional properties matter for the same reason. Declare each data property functional (one value per school, which is true of a CSV cell) and the reasoner can prove that a school with sector 2 isn't sector 1. Drop that declaration and it can't: every `not` fails, and only S01, the one class with no complements, still works (4 of 45).

**"At most one per region."** OWL does have cardinality: `kgn:Region SubClassOf: inverse kgn:inRegion max 1 kgn:S03`. But OWL makes no unique-name assumption, so the reasoner satisfies the axiom by concluding that two schools are the *same* school. With the axiom on S02, S03 and S13, HermiT entails `owl:sameAs` for NC A&T and Kennesaw State, Cal State Northridge and San Jose State, and Cuesta and East LA College. A control pair from different regions (Utah Valley and Cal State Northridge) isn't merged. Make the data properties functional, or assert `owl:AllDifferent` over the 45, and the ontology becomes inconsistent. Either way the reasoner never *picks* one: a cardinality restriction is a constraint on the data, not a selection rule.

## What closes the gap

[`queries/select-next.rq`](queries/select-next.rq) is one SPARQL 1.1 Update. `run.py` runs it once per pick, stratum by stratum, in order. Here it is for S03, with the optional lines for other strata removed:

```sparql
INSERT { ?pick kgn:selectedFor kgn:S03 }
WHERE {
  SELECT ?pick WHERE {
    ?pick a kgn:S03 ;                               # eligibility: the reasoner's class
          kgn:enrollmentTotal ?enrollment ;
          kgn:regionCode ?region .
    FILTER NOT EXISTS { ?pick kgn:selectedFor ?earlier }                     # not already chosen
    FILTER NOT EXISTS { ?other kgn:selectedFor kgn:S03 ; kgn:regionCode ?region }  # one per region
  }
  ORDER BY DESC(?enrollment) STR(?pick)             # largest first, ties by UNITID
  LIMIT 1
}
```

Everything OWL lacked is here: `ORDER BY` and `LIMIT` for ranking, `FILTER NOT EXISTS` for negation as failure (closed world), and the loop for order. The reasoner still supplies eligibility. As a cross-check, [`queries/eligibility.rq`](queries/eligibility.rq) writes all 26 definitions as plain SPARQL filters, and it returns exactly the reasoner's 64 memberships.

Run with the rules exactly as the README writes them, the selection puts 41 of 45 schools in their asserted stratum:

- **S05 doesn't reproduce.** Western Governors University and Southern New Hampshire University are private nonprofit Carnegie 18 schools, so S05's definition covers them, and they're far larger than Keiser and St. John's. The rule as written picks them for S05, leaving Keiser and St. John's unselected and S21 (predominantly online) with no one left. Adding "under 50% exclusively distance" to S05, the campus-based threshold S03, S08 and S11 use, gives 45 of 45 and 26 of 26 strata. Any cutoff above 47.4% (Keiser) and at most 97.0% (SNHU) works. The README doesn't state this filter, so it's a hypothesis that fits the data, not a documented rule.
- **The region rule matters in one place.** The README says some strata are marked "distinct regions" but doesn't say which. Every asserted stratum with more than one school has distinct regions, so the run applies the rule to all of them. Turning it off moves San Jose State into S03 and CUNY Hunter into S18 (39 of 45). No other stratum changes.

One caveat applies to all of this: the dataset holds only the 45 schools that were chosen. The reasoner can check that the sample is consistent with its rules, but not that, say, Arizona State really is among the four largest public R1 universities nationally. That needs the full IPEDS universe.

## What it costs

- **Definitions are cheap and useful.** Twenty-six short class expressions, and two independent reasoners agree on every membership in a few seconds. The reasoner also finds the subclass relations between strata for free.
- **Complements are expensive.** Pellet classified the "not any earlier stratum" version in about 3.5 seconds; HermiT took about 90 seconds on the same ontology. Each class nests up to 25 negated definitions, which become disjunctions inside the reasoner.
- **Cardinality is the most expensive.** With the one-per-region axiom on all 12 multi-school strata, Pellet's consistency check ran past 200 seconds and HermiT's first entailment check past 400 seconds in testing, and both were stopped. The run puts the axiom on the 3 strata where it bites. Each `sameAs` entailment check then takes about 10 seconds.
- **The procedural part belongs in a query language.** The SPARQL selection takes about one second for all 26 strata.

## Run it

Requires Python 3.10 or later and a Java runtime on your `PATH` (HermiT and Pellet are Java programs; this was run with OpenJDK 21).

```bash
cd experiments/06-can-a-reasoner-rebuild-the-sample
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes the ontology, the facts and queries/eligibility.rq
python run.py     # runs every reasoner and SPARQL variant (exit 0 = all checks pass)
python viz.py     # builds viz/index.html
```

`run.py` takes about three minutes, most of it HermiT on the complement classes (about 90 seconds) and four HermiT entailment checks (about 40 seconds). The full fact graph and the probe ontology go to `.work/`, which isn't committed.

## How it works

- **`build.py`** holds the 26 rules as data (`STRATA`: a condition list per stratum, plus N and the selection flags) and the eligibility filter. From that one list it builds the owlready2 ontology in each variant, a Manchester-syntax rendering, the SPARQL patterns in `queries/eligibility.rq`, `ontology/strata.ttl` (classes and properties only) and the Turtle samples.
- **`run.py`** classifies the definitions with HermiT and Pellet, runs the complement variants with Pellet (and HermiT once as a cross-check), adds the one-per-region axiom and asks HermiT's command line whether specific `owl:sameAs` triples are entailed, then loads the facts plus the reasoner's memberships into rdflib and runs `queries/select-next.rq` once per pick. Every gap gets a reason computed from the CSV values. It writes `output/results.json` and `output/results.md`.
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Pinned versions.** owlready2 0.50 and 0.51 ship a Pellet build whose Jena jar needs Java 25 (it fails on Java 21 with `UnsupportedClassVersionError`, class file version 69). 0.49 runs both reasoners on Java 21. Its bundled HermiT is 1.3.8 and its Pellet is 2.3.1; both are old, stable releases.
- **Why HermiT's command line for `sameAs`.** owlready2 reads inferred class memberships back from the reasoners. For `owl:sameAs`, `run.py` asks the same HermiT jar directly instead of relying on owlready2's read-back, using its `--checkEntailment` mode. An inconsistent ontology entails everything, so the control pair coming back "not entailed" also shows that version is consistent.
- **Strings.** owlready2 writes `"CA"^^xsd:string`, and rdflib doesn't treat that as equal to the plain literal `"CA"` in a SPARQL `IN` list, although RDF 1.1 says they're the same term. The eligibility query compares `STR(?state)`.
- **Thresholds.** Shares in the CSV are rounded to one decimal place. No school is close enough to a threshold for rounding to matter: the nearest are Keiser at 47.4% exclusively distance (rule: under 50%), Los Angeles Film School at 77.5% (rule: 80% or more) and Northern Virginia Community College at 24.7% Hispanic (rule: 25% or more).
- **Readings of the rules.** "Private nonprofit" is control 2; "public 4yr," "for-profit 2yr" and the like are sector codes; "4yr" and "2yr" for S22 and S23 are the level code. "Community college" (S13) isn't a coded fact, so S13 is every public 2-year school. The S18 row of the composition table says "50 states"; the method text says "50 states + DC," which is what the class uses. These readings are in `STRATA` in `build.py`.
- **Missing values in the rules' facts.** Mayo Clinic College of Medicine and Science has a blank exclusively-distance share, and 39 of 45 schools have a blank religious affiliation code. Neither blank changes any definition's members, because the definitions only test for values that are present. They matter only once complements ask the reasoner to prove a value is absent.
- **SHACL.** SHACL Advanced Features rules were an option for closing the gap. Its SPARQL-based rules would wrap the same queries, and the 2017 SHACL Advanced Features document is a W3C Working Group Note rather than a Recommendation, so this experiment uses SPARQL 1.1 Update directly.

## Data

NCES IPEDS, 2024 collection year, through the dataset CSVs: HD2024 (sector, control, level, institutional category, Carnegie 2021 basic class, HBCU, tribal, locale, BEA region, state, web address), IC2024 (religious affiliation, control/affiliation, open admission), EF2024A (fall 2024 total enrollment, Hispanic undergraduate share), EF2024A_DIST (fall 2024 exclusively-distance share), COST1_2024 (2024-25 charges), ADM2024 (fall 2024 applicants) and GR2024 (graduation-rate cohorts). The stratum assignments are the dataset's `stratum_id` column. See the dataset [README](../../data/README.md) for sources, the sample method and known gaps.
