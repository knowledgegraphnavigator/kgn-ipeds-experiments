# Experiment 8: The Claim Verification Graph

> Arizona State University's facts page says "203,700+ Total 2025–26 annual enrollment." IPEDS says 79,818.

Both numbers are right. The page counts everyone enrolled at any point in a year, across the university. IPEDS counts the fall 2024 headcount of one reporting unit, ASU Campus Immersion. A spreadsheet audit would flag a 155% error. The useful answer is "different measure," and that answer needs to be written down next to the claim, with the evidence and the rule that produced it.

This experiment reads 194 claims from 56 real web pages for 44 of the 45 institutions in the dataset, writes each one as a node in an RDF graph (JSON-LD source, schema.org plus the kgn vocabulary), links it to the IPEDS field and value it's compared with, and gives it a status from fixed rules: match, mismatch, stale, definitional or unverifiable. A sixth status, missing, marks IPEDS facts that a homepage's structured data doesn't state at all. SPARQL queries the graph and SHACL checks that every claim in it can be traced back to its evidence.

**The answer:** of the 158 claims that could be compared with an IPEDS value, 118 match, 19 mismatch, 5 are stale and 16 are definitional. Another 36 have no IPEDS field to check against. Most mismatches are small (student-faculty ratios one or two points off) or are addresses that belong to a different office or campus than the IPEDS reporting unit. The bigger gap is what isn't published: 14 of 44 homepages have no JSON-LD at all and 3 more have JSON-LD with no organization node, which leaves 148 basic identity facts (name, website, street, city, state, ZIP) unstated in structured data.

[![Institution hub with claim edges colored by verification status](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/08-claim-verification-graph/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/08-claim-verification-graph/viz/)** to pick an institution, click any claim and see its evidence snippet, the IPEDS value and the rule that decided its status. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**The crawl.** On 2026-11-29 the lead crawled 56 pages in a real Chrome browser, with JavaScript on: one homepage per institution (44) and 12 facts or about pages for a sample (ASU about and facts and figures, Hunter, Richmond, Baylor, NOVA, SJSU, USC, Kennesaw, BYU about and facts and figures, UCF about). A small extractor ([`crawl/extract.js`](crawl/extract.js)) ran on each page and recorded the JSON-LD organization nodes plus short text windows around patterns like "student-faculty ratio," "acceptance rate," "tuition" and "N,NNN students." The raw output is [`crawl/pages.json`](crawl/pages.json); the lead's notes are in [`crawl/CRAWL-NOTES.md`](crawl/CRAWL-NOTES.md). California State University-Northridge wasn't crawled: the browser extension refused to open csun.edu.

**The claims.** [`claims/claims.csv`](claims/claims.csv) has one row per claim, picked by hand from `pages.json`: the institution, the page, whether it came from JSON-LD or visible text, the property, the value, any qualifier ("more than," "approximately"), any scope or time the page states, the exact evidence string and a pointer to the field it came from. `run.py` checks every evidence string against `pages.json` character for character. Snippets that were read and not used are listed with a reason in [`claims/skipped.csv`](claims/skipped.csv) (38 entries).

**The graph.** `build.py` decides each status and writes one JSON-LD document. A claim looks like this (from [`output/sample/claim-graph-asu-nuc.jsonld`](output/sample/claim-graph-asu-nuc.jsonld), trimmed):

```json
{
  "@id": "ipeds:claim/104151-09",
  "@type": ["schema:Claim", "kgn:Claim"],
  "about": "ipeds:104151",
  "appearance": "https://www.asu.edu/about/facts-and-figures",
  "sourceKind": "text",
  "claimedProperty": "kgn:enrollmentTotal",
  "claimedValue": "203700", "qualifier": "more_than",
  "scope": "annual (12-month) enrollment on the university-wide facts page",
  "timeReference": "2025-26",
  "evidence": "ion A/C) 203,700+ Total 2025–26 annual enrollment 158,000+ Undergraduate students 45,700+ Graduate and professional studen",
  "comparedField": "https://knowledgegraphnavigator.com/id/ipeds/field/admissions-enrollment/enroll_total",
  "ipedsValue": {"@value": "79818", "@type": "xsd:decimal"},
  "status": "kgn:definitional",
  "ruleNote": "Page scope: annual (12-month) enrollment on the university-wide facts page. IPEDS enroll_total: fall 2024 headcount."
}
```

The full graph is 5,005 triples. Oxigraph and rdflib parse the JSON-LD to the same count.

## The rules

Each claim gets the first status whose rule applies. The rules are in `decide()` in [`build.py`](build.py); every claim carries a `ruleNote` that says which rule fired and with what numbers.

| Status | Rule |
|---|---|
| unverifiable | No IPEDS field for the property in dataset v1.0 (phone, founding date, alumni, staff counts and others), a blank IPEDS value, or a page figure for an earlier period than the dataset holds |
| definitional | The page states a different scope than the IPEDS field (annual vs. fall headcount, students and trainees, online rate vs. institution rate, students in housing vs. dormitory capacity, total vs. first-time applicants); or the page name is the IPEDS name with a qualifier added or removed ("Arizona State University" vs. "Arizona State University Campus Immersion") |
| match | Same value within tolerance: counts within 1% (5% when the page rounds or qualifies the figure), rates within 0.5 points, ratios equal, dollars within 1%; names equal to the IPEDS name or an alias; same web host; street addresses equal after normalizing abbreviations; state codes equal; same 5-digit ZIP |
| stale | Not a match, and the page states a later period than IPEDS (fall 2026, 2026-27), or the IPEDS web address now lands on another domain that uses the claimed name |
| mismatch | Everything else |
| missing | Not a claim: an IPEDS identity fact (name, website, street, city, state, ZIP) with no JSON-LD claim on the homepage |

Two judgments are written into `claims.csv` by hand, never inferred by the code: the `scope` column (filled only when the page's own words name a different population or period type) and the `time_ref` column (filled only when the page states a period for that figure). An undated figure that differs from IPEDS is a mismatch, even when it's probably just newer. That's conservative on purpose: "stale" needs the page to say so.

## Results

Full output is in [`output/results.md`](output/results.md).

| Status | Claims | From JSON-LD | From visible text |
|---|---|---|---|
| match | 118 | 99 | 19 |
| mismatch | 19 | 8 | 11 |
| stale | 5 | 2 | 3 |
| definitional | 16 | 8 | 8 |
| unverifiable | 36 | 24 | 12 |
| **total** | **194** | **141** | **53** |
| missing (not a claim) | 148 | | |

The 194 claims cover 35 institutions: 162 come from homepages and 32 from facts or about pages.

**Homepage structured data.** 27 of 44 crawled homepages have a JSON-LD organization node for the institution. 3 have JSON-LD with no organization node (Fond du Lac Tribal and Community College, Midwestern Baptist Theological Seminary, University of Southern California). 14 have no JSON-LD at all: Baylor, BYU, Cuesta, DePaul, East Los Angeles College, Howard, NYU, North Carolina A&T, Ohio State, Rose-Hulman, Tarrant County College, University of Washington, Utah Valley and Wesleyan. Those 17 institutions account for 102 of the 148 missing facts; the other 46 come from organization nodes that leave things out: 10 give a name and URL but no address, Bucknell's gives only a name, and ASU's address has no ZIP.

**What the JSON-LD gets right.** When a homepage does publish an organization node, it mostly agrees with IPEDS: 25 of 26 URLs, 16 of 16 states, 14 of 16 cities and 12 of 15 ZIP codes match. Names are the interesting case: 18 match, and 8 are definitional because the site names the institution while IPEDS names a reporting unit ("Keiser University" vs. "Keiser University-Ft Lauderdale," "University of Phoenix" vs. "University of Phoenix-Arizona").

| Claimed property | match | mismatch | stale | definitional | unverifiable |
|---|---|---|---|---|---|
| name | 18 | | 1 | 8 | |
| url | 25 | | 1 | | |
| street, city, state, ZIP | 55 | 8 | | | |
| student-faculty ratio | 6 | 5 | | | |
| enrollment (total, UG, grad) | 11 | 4 | 1 | 4 | |
| tuition and per-credit | 2 | 1 | 1 | 2 | |
| telephone | | | | | 15 |
| founding date | | | | | 13 |

## What the graph finds

**Different measures, not errors.** ASU's facts page reports 203,700+ total 2025-26 annual enrollment, 158,000+ undergraduates and 45,700+ graduate students. IPEDS unit 104151, ASU Campus Immersion, reports a fall 2024 headcount of 79,818. All three page figures are definitional. So are Mayo Clinic's "4,300+ students and trainees" (IPEDS: 1,439 enrolled students), SNHU's "$354 per credit" for undergraduates and "$659" for graduate students (described on the page as online rates; IPEDS reports one undergraduate and one graduate per-credit charge for the institution, $540 and $755), Kennesaw State's "more than 5,200 students" living on campus (IPEDS reports dormitory capacity, 5,912), and BYU's "Total applicants: 16,514" (IPEDS counts first-time applicants, 11,698).

**A renamed institution.** IPEDS 2024 lists NUC University at www.nuc.edu. That address now lands on northbridge.edu, whose JSON-LD names the institution "Northbridge University." The name and URL claims are both stale: the site has moved on and the federal record hasn't caught up yet. Anyone matching the site to IPEDS by name alone would miss it.

**Newer figures.** USC's facts page gives a 95% retention rate for the fall 2024 cohort (enrolled fall 2025), and says the rate is for full-time, first-time freshmen, the IPEDS definition. IPEDS has 96% for the fall 2023 cohort. Same measure, next cohort: stale. The same page's 2026-27 undergraduate tuition ($75,384 vs. IPEDS 2024-25 $69,904) and SJSU's "Nearly 41,000 Students Start Fall 2026" (IPEDS fall 2024: 37,661) are stale too. USC's 2025-26 enrollment figures (21,000 undergraduates, 25,000 graduate, 46,000 total) are round numbers within 5% of IPEDS, so they match despite the year difference.

**Student-faculty ratios.** 11 pages state a ratio; 6 match IPEDS and 5 don't. Four of the five are a point or two off: Utah Valley 25:1 (IPEDS 26:1), Hunter 13:1 (14:1), St. Francis 16:1 (15:1) and Trine 18:1 (16:1). East Los Angeles College says 24:1 and IPEDS says 33:1. None of the five pages gives a year, so the rules call them mismatches rather than stale.

**Exact figures that disagree.** Richmond's facts page gives 3,722 total, 3,055 undergraduate and 667 graduate students: all three equal IPEDS fall 2024 exactly. Baylor's facts page gives 19,858 total and 14,183 undergraduates; IPEDS has 20,626 and 14,915. The graduate count (5,675 vs. 5,711) is within 1% and matches. The page doesn't say which term its totals are for or which students it counts, so the two are mismatches with a note.

**Tuition.** Hunter's facts page lists $6,930 full-time annual tuition for in-state residents, the IPEDS 2024-25 figure exactly. CT State's homepage says "$5,218 One-Year Full-Time In-State Tuition" with no year; IPEDS has $4,608 tuition and $5,338 tuition plus fees, so it matches neither.

**Admit rate.** BYU's facts page says "Freshman acceptance rate: 69%." IPEDS fall 2024 is 67.8% (7,929 of 11,698 applicants). The page gives no year for the rate, and the next item on the page is 2026-27 tuition, so it may be a later admissions cycle. Under the rules it's a mismatch by 1.2 points.

**Addresses for a different unit.** Three institutions have JSON-LD street addresses that aren't the IPEDS address. Chamberlain's homepage gives 3005 Highland Parkway, Downers Grove; IPEDS's Chamberlain University-Illinois is at 1221 N. Swift Road, Addison. Ultimate Medical Academy's node, named "Ultimate Medical Academy (Online)," is in Tampa; IPEDS unit 441371 is in Clearwater. ASU gives 1151 S Forest Ave; IPEDS gives "University Drive and Mill Avenue," Tempe. Each of these is probably a headquarters or a different campus rather than an error, but the page doesn't say, so they're mismatches. UMA's "approximately 15,000 students" (IPEDS: 8,932) may describe that different unit too.

## The queries and shapes

Four SPARQL queries in [`queries/`](queries/), run in Oxigraph and checked against the same numbers computed in Python:

- [`status_counts.rq`](queries/status_counts.rq): claims and missing facts by status.
- [`mismatches.rq`](queries/mismatches.rq): every mismatch with its page, evidence, IPEDS field and value.
- [`no_org_node.rq`](queries/no_org_node.rq): crawled institutions whose homepage has no JSON-LD organization node, with their count of missing facts.
- [`status_by_property.rq`](queries/status_by_property.rq): status by claimed property.

[`shapes/claims.shacl.ttl`](shapes/claims.shacl.ttl) validates the claim graph itself with pyshacl: every claim names one institution, one crawled page, its evidence, the field the evidence came from, a status and a rule note; every match, mismatch, stale or definitional claim names the IPEDS field and value it was compared with; every missing fact names the page that was checked. The graph conforms. `run.py` then seeds five defects (a claim with no evidence, a claim with status missing, a stale claim with no compared field, a missing fact with no checked page, a page with no fetch time) and checks that each one is caught by the right shape. All five are.

## Limits

- **One day, 56 pages.** This is a snapshot of 44 homepages and 12 facts or about pages on 2026-11-29. Pages change. Most facts pages weren't crawled, so most institutions have only homepage claims.
- **Regex snippets, not full text.** The extractor keeps up to two text windows per pattern, about 50 characters either side. It misses figures written without commas or without "students" next to them (NOVA's At a Glance page returned nothing), and some windows are cut off mid-label. The absence of a snippet is not the absence of a claim, which is why "missing" only counts JSON-LD. For JSON-LD the extractor parses every block, but keeps only a few fields (name, URL, address, telephone, founding date and a few counts) from at most two nodes whose type names a college, university, organization or school. Microdata (NYU has 12 itemscope elements, WGU 23) and the LocalBusiness node on Fond du Lac's homepage weren't extracted.
- **CSUN not crawled.** California State University-Northridge has no claims and no missing facts; it's marked "not crawled."
- **Time mismatch.** The pages are from late 2026 and often report 2025-26 or later figures. IPEDS 2024 reports fall 2024 enrollment, the fall 2023 retention cohort and 2024-25 charges. Only figures where the page states its period can be called stale; undated figures that differ are mismatches, and some of them are surely just newer.
- **Hand curation.** Picking claims and reading scope from snippets are judgment calls. Each one is recorded in the `note`, `scope` and `time_ref` columns of `claims.csv`, and each skipped snippet is in `skipped.csv` with a reason.
- **Fields that don't exist.** Dataset v1.0 has no telephone, founding date, alumni, staff or per-campus fields, so 36 claims are unverifiable. IPEDS HD does carry a general phone number (GENTELE); adding it would make the 15 telephone claims checkable.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/08-claim-verification-graph
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: decides statuses and writes the JSON-LD graph
python run.py     # checks evidence, loads, queries, validates (exit 0 = all checks pass)
python viz.py     # builds viz/index.html
```

`run.py` takes about 2 seconds, nearly all of it SHACL validation of the graph and the five seeded copies. The full graph goes to `.work/`, which isn't committed.

## How it works

- **`crawl/`** holds the lead's crawl output (`pages.json`), the extractor (`extract.js`; the crawl notes call it `extract4.js`, and the two are byte-identical) and the crawl notes, copied unchanged.
- **`claims/claims.csv`** is the hand-curated claim list; **`claims/skipped.csv`** lists snippets read and not used.
- **`build.py`** loads the claims and the IPEDS CSVs, decides each status, finds missing facts, and writes `.work/claim-graph.jsonld` plus a two-institution sample in `output/sample/`.
- **`queries/`** holds the four SPARQL queries; **`shapes/`** holds the SHACL shapes.
- **`run.py`** checks every evidence string against `pages.json`, parses the JSON-LD with Oxigraph and rdflib, runs the queries and checks them against Python, validates with pyshacl, runs the seeded defects, and writes `output/results.md` and `output/results.json`.
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Engines.** pyoxigraph 0.5.13 (JSON-LD parsing and SPARQL), rdflib 7.6.0 and pyshacl 0.40.2 (SHACL Core with `sh:or`/`sh:and`).
- **Vocabulary.** Claims are typed `schema:Claim` and `kgn:Claim`. `schema:about` links the institution and `schema:appearance` the page the claim appeared on, as schema.org defines them. Everything about the comparison (`kgn:comparedField`, `kgn:ipedsValue`, `kgn:status`, `kgn:ruleNote`, `kgn:evidence`) is in the kgn vocabulary, since schema.org has no terms for fact-checking against a reference dataset. Institution IRIs are `https://knowledgegraphnavigator.com/id/ipeds/{UNITID}`, IPEDS fields are `.../id/ipeds/field/{file}/{column}`.
- **Why this matters for LLMs.** LLMs that describe a university pick up whatever numbers its pages state. A graph like this one says which of those numbers agree with the federal record, which are newer, and which measure something else, and it keeps the evidence attached so a reader can check.
- **Crawl timestamps** in `pages.json` are UTC (2026-11-30T02:18Z to 04:08Z), which is the evening of 2026-11-29 in US time.

## Data

NCES IPEDS, 2024 collection year: HD2024 (name, alias, address, web address), EF2024A (fall 2024 enrollment), EF2024D (retention and student-faculty ratio), ADM2024 (fall 2024 admissions) and COST1_2024 (2024-25 tuition, per-credit charges and housing capacity). Web pages: the 2026-11-29 crawl in [`crawl/`](crawl/). See the dataset [README](../../data/README.md) for sources, sampling and known gaps.
