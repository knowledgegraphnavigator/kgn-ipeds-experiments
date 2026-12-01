# Experiment 10: From Local IDs to Global Entities

> Inside IPEDS, Ohio State is 204796. Its OPE ID, the key College Scorecard uses, is 00309000. In Wikidata it's Q309331.

Each identifier is a door into a different body of knowledge, and none of them points at the others. This experiment reconciles all 45 institutions in the dataset to Wikidata using Wikidata's own IPEDS ID property (P1771), checks every match against the IPEDS name and website, and writes the result as a linked graph with `schema:sameAs` bridges. It also tries the same reconciliation by name alone, to show what the ID saves you from.

**The answer:** 43 of 45 institutions have a Wikidata item that carries their UNITID, but only 33 are clean one-to-one matches where the name and the website agree. Two have no item at all, one UNITID sits on two items (a college and one of its campuses), three pair a campus with a whole institution or system, one points to an item whose name and website belong to a different college, and five match on one check but can't be confirmed by the other. Matching by name needed a tuned threshold, still couldn't place up to 12 schools, and at a loose threshold linked NUC University to Trine University.

[![Local identifiers on the left, Wikidata items on the right, sameAs links colored by match status](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/10-entity-linking-sameas/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/10-entity-linking-sameas/viz/)** to filter to the problem cases, switch on the name-only baseline at different thresholds, and see the JSON-LD emitted for each school. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## The Wikidata snapshot

Wikidata isn't reachable from the sandbox this experiment was built in, so the lookup was run once in a browser on 2026-11-29 against `https://query.wikidata.org/sparql`. The exact query is [`reference/wikidata-query.rq`](reference/wikidata-query.rq) and its results are [`reference/wikidata-snapshot-2026-11-29.tsv`](reference/wikidata-snapshot-2026-11-29.tsv). Everything below reads that dated snapshot. Wikidata is edited constantly, so the same query run later can return different items, labels and websites.

The query asks for every item whose P1771 (IPEDS ID) is one of the 45 UNITIDs, with its English label, official website (P856), Google Knowledge Graph ID (P2671) and inception date (P571). It returned 45 rows: 44 UNITID-item pairs, one of which (USC) appears twice because it has two websites. `run.py` checks that the query's `VALUES` list is exactly the 45 UNITIDs before using it.

## How each match is classified

For every UNITID-item pair, `build.py` compares three things:

- **Cardinality.** How many items carry the UNITID: none, one, or more than one.
- **Name.** The IPEDS name, or any IPEDS alias, against the item's English label, after lowercasing, stripping accents (San José) and treating dashes and punctuation as spaces (Rose–Hulman). If one name is the other plus extra words, the extra words are a qualifier. A qualifier containing "campus" or "region" means one record is a campus and the other a whole institution or system. Other qualifiers, like "-Ft Lauderdale" or "-Boulder", are just locations.
- **Website.** The IPEDS web address against the item's official website, comparing hosts with the scheme, `www.` and path removed.

Those roll up into one status per institution:

| Status | Rule | Institutions |
|---|---|---|
| Clean one-to-one | one item, name or alias agrees (location qualifiers allowed), website host matches | 33 |
| One-to-one, a check can't confirm it | one item, but the label differs, is missing, or the item has no website | 5 |
| One-to-one, campus vs. whole institution | one item, and a "campus" or "region" qualifier separates the names | 3 |
| One-to-one, website disagrees | one item whose website host differs from IPEDS | 1 |
| One-to-many | two items carry the UNITID | 1 |
| No match | no item carries the UNITID | 2 |

Across the 44 pairs: 31 exact name matches, 2 alias matches (CUNY Hunter College's alias "Hunter College"; Tarrant County College District's alias "Tarrant County College"), 5 where IPEDS adds a qualifier, 2 where the Wikidata label adds one, 3 different names and 1 missing label. Website hosts match on 41 pairs, differ on 1, and 2 items have no official website. Of the 43 website values, 18 still use `http://`. Full per-school detail is in [`output/results.md`](output/results.md) and [`output/links.csv`](output/links.csv).

## Where the match goes wrong

**No item.** NUC University (242972) and Ultimate Medical Academy (441371) have no Wikidata item with their IPEDS ID. They may have items without P1771, but finding those means matching by name, which is the problem the ID was supposed to solve.

**One UNITID, two items.** Northern Virginia Community College (232946) is on two items: Q7059119, the college, and Q14712981, "Northern Virginia Community College (Annandale Campus)". Both list nvcc.edu. The campus item's inception is 1965 and the college's is 1964.

**Campus vs. whole institution.** IPEDS reports Arizona State University Campus Immersion (104151) and Ohio State University-Main Campus (204796) as campuses. The items that carry those UNITIDs, Q670897 and Q309331, are the universities. The reverse happens with Ivy Tech: IPEDS 150987 is "Ivy Tech Community College", but the only item carrying that UNITID is labeled "Ivy Tech Community College, Central Indiana Region".

**A different college.** IPEDS 129367 is Connecticut State Community College at ctstate.edu. The item that carries 129367 is Q5035532, Capital Community College, with website ccc.commnet.edu and inception 1992. Name and website both disagree. The likely explanation is that CT State, formed in 2023 by merging Connecticut's 12 community colleges, reports under a predecessor's UNITID, but this experiment didn't verify that.

**Can't confirm.** University of Washington-Seattle Campus matches Q219563 on website, but the item's English label came back as the bare QID, which is what Wikidata's label service returns when it finds no label in the requested language. It's also the only item in the snapshot with a Google Knowledge Graph ID (/g/1tdkxdnn). North Carolina A & T State University matches on website, and the label spells out "Agricultural and Technical". Mayo Clinic College of Medicine and Science matches on website (college.mayo.edu), but the label is "Mayo Medical School", which reads like one school inside the college. University of Phoenix-Arizona and Chamberlain University-Illinois match their labels exactly, but their items have no official website and no inception date, so only the name agrees.

**Clean, with a note.** USC's item lists two official websites, usc.edu and usc.cn. The IPEDS host matches one of them, so it counts as clean.

## What the ID avoids: matching by name

The baseline scores every IPEDS name against every distinct label in the snapshot (44 items) with two common [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) scorers, takes the best label, and accepts it if the score clears a threshold and doesn't tie with a different item. Each pick is graded against the ID match.

This is the easiest version of name matching there is: the candidate pool is just the 44 items the ID query already found, not all of Wikidata.

| Scorer | Score ≥ | Same item as ID | Wrong item | Tie | Below threshold | Rightly no match |
|---|---|---|---|---|---|---|
| `ratio` (edit similarity) | 80 | 36 | 1 | 0 | 7 | 1 |
| `ratio` | 90 | 32 | 0 | 0 | 11 | 2 |
| `WRatio` (RapidFuzz's blended scorer) | 85 | 39 | 0 | 5 | 0 | 1 |
| `WRatio` | 90 | 38 | 0 | 1 | 4 | 2 |

All thresholds (80, 85, 90, 95) are in [`output/results.md`](output/results.md).

- **Loose thresholds link schools that have no item.** With `ratio` at 80, NUC University links to Trine University (score 80.0).
- **Strict thresholds drop real matches.** With `ratio` at 90, 11 schools that do have an item get no link, including Arizona State (73.8), Ohio State (77.8) and Tarrant County College District (83.0).
- **Generic words create ties.** `WRatio` gives 85.5 to many pairs that share only "University" or "College", so UW-Seattle, NUC University, CT State and Mayo all tie between two unrelated items. St. John's University-New York ties at 95.0 between St. John's University and New York University.
- **A missing label can't be matched at all.** UW's label is "Q219563", so no name scorer can find it.
- **The ID has problems a name match can't see either.** With `ratio`, Ivy Tech's best label is Capital Community College (78.4), and CT State's best label is the same Capital item the ID points to.

The ID needed no threshold. Its mistakes (CT State, the NVCC campus item, Ivy Tech's region item) are in the data, and checking names and websites catches them.

## owl:sameAs or schema:sameAs

The linked graph uses **`schema:sameAs`**, pointing at Wikidata entity IRIs (`http://www.wikidata.org/entity/Q309331`).

`owl:sameAs` says two IRIs name exactly the same thing. A reasoner then copies every statement across, and the identity is transitive. Several of these matches aren't exact: a campus record linked to a whole university, a college linked to its campus. To show what that does, `run.py` writes the same links both ways, runs each graph through an OWL RL reasoner (owlrl 7.1.4), and asks what got merged:

| Graph | Triples | After OWL RL | Wikidata items merged |
|---|---|---|---|
| `owl:sameAs` on every P1771 match | 807 | 1,955 | Q14712981 = Q7059119 |
| `schema:sameAs`, held links left out | 807 | 1,423 | none |

The counts after reasoning include the reasoner's own axiom triples. With `owl:sameAs`, Northern Virginia Community College and its Annandale Campus become one thing, with two inception dates (1964 and 1965) and two labels. Connecticut State Community College inherits Capital Community College's label, its 1992 inception date and its ccc.commnet.edu website.

`schema:sameAs` has no OWL semantics, so the reasoner merges nothing. Schema.org defines it as a reference page that indicates the item's identity, such as a Wikidata entry. It's also the property schema.org markup uses for exactly this, and it's the right strength for "this IPEDS record and this Wikidata item describe the same institution, as far as we can tell".

Even with the weaker property, three links are held back as `kgn:heldCandidate` rather than emitted:

- **The item's website disagrees** (CT State to Capital Community College).
- **The item is narrower than the IPEDS record**: a campus or region item for a whole college (Ivy Tech to its Central Indiana Region item, NVCC to its Annandale Campus item).

Links where the item is broader (ASU Campus Immersion and Ohio State Main Campus to the universities) are emitted: the campus belongs to the institution the item describes, and the websites match. A stricter publisher could hold those too. The result is 41 `schema:sameAs` links and 3 held candidates.

## The linked graph

[`output/linked-graph.jsonld`](output/linked-graph.jsonld) and [`output/linked-graph.ttl`](output/linked-graph.ttl) hold the same 807 triples. `run.py` parses both and checks they're isomorphic. Each institution looks like this (abridged, IRIs shortened):

```turtle
ipeds:236948 a schema:CollegeOrUniversity ;
    schema:name "University of Washington-Seattle Campus" ;
    kgn:unitid "236948" ;
    kgn:opeid "00379800" ;
    kgn:webAddress "https://www.washington.edu/" ;
    kgn:matchStatus "needs_review" ;
    schema:identifier <.../236948/identifier/unitid>,
        <.../236948/identifier/opeid>,
        <.../236948/identifier/google-kg> ;
    schema:sameAs wd:Q219563 .
```

- **Identifiers** are `schema:PropertyValue` nodes ("IPEDS UNITID", "OPE ID", "Google Knowledge Graph ID"). They get IRIs instead of blank nodes so the Turtle is identical from run to run.
- **The Google KG ID** is an identifier, not a `sameAs` target, because /g/1tdkxdnn isn't a URL. It comes from Wikidata's P2671, not from Google. It's attached only where the item is linked, which here means UW alone.
- **OPE IDs** are kept as 8-character strings (all 45 start with 0, and all are unique) in `kgn:opeid` and as identifiers. They're the planned join key for College Scorecard, which isn't in this dataset yet. **The Scorecard join was not run.**
- **Wikidata items** get their label, official websites, inception date and KG ID as they appear in the snapshot.

[`queries/links-by-status.rq`](queries/links-by-status.rq) counts the links by status in SPARQL; `run.py` checks those counts against the Python classification.

## What this doesn't cover

- **The institutions' own markup.** The synopsis planned to report which schools' websites declare `sameAs` links. No website was crawled for this experiment, so it says nothing about that.
- **College Scorecard.** OPE IDs are carried for the join, but no Scorecard data was loaded.
- **Google's Knowledge Graph.** The one KG ID comes from Wikidata. Google's Knowledge Graph Search API wasn't queried, so KG IDs for the other 44 schools may exist and simply aren't recorded in Wikidata.
- **Searching Wikidata by name.** The name-only baseline only searches the 44 items the ID query found. A real name search across Wikidata would face far more candidates.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/10-entity-linking-sameas
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: classifies the matches and writes the linked graph
python run.py     # checks, baseline, graph, OWL RL test (exit 0 = every check passes)
python viz.py     # builds viz/index.html
```

`run.py` takes about two seconds and makes no network calls. The `owl:sameAs` variant goes to `.work/`, which isn't committed.

## How it works

- **`build.py`** reads `institutions-v1.0.csv` and the Wikidata snapshot, groups the snapshot rows into items, compares names, scope and websites, assigns a status and a link decision, runs the name-only scorers, and writes the JSON-LD (Turtle is serialized from it by rdflib) plus `links.csv`.
- **`run.py`** recomputes each fact the snapshot was expected to show (43 of 45 matched, the two misses, NVCC's two items, USC's two websites, ASU's name, the single KG ID with its bare-QID label), checks the inputs and the two graph files, grades the baseline, runs the OWL RL comparison, and writes `output/results.md` and `output/results.json`.
- **`queries/`** holds the SPARQL: link counts by status, and two queries run after reasoning (items merged into each other, institutions with more than one inception date or label).
- **`viz.py`** writes `viz/index.html` from `viz_template.html` and the results.

## Notes

- **Versions.** rdflib 7.6.0, owlrl 7.1.4, RapidFuzz 3.14.3.
- **Entity IRIs vs. page URLs.** The graph uses Wikidata's entity IRIs (`http://www.wikidata.org/entity/Q…`). The page URL (`https://www.wikidata.org/wiki/Q…`) is the other common form in `sameAs`. Both identify the same item.
- **P1771 is community data.** Anyone can add or move an IPEDS ID on Wikidata. The CT State and Ivy Tech cases look like IDs left on predecessor or regional items; fixing them is a Wikidata edit, not a change to this code.
- **Name normalization is deliberately simple.** It doesn't expand abbreviations ("A & T"), so North Carolina A & T lands in "can't confirm" even though its website matches.

## Data

NCES IPEDS, 2024 collection year: HD2024 (UNITID, OPE ID, institution name, alias, web address), via [`institutions-v1.0.csv`](../../data/institutions-v1.0.csv). Wikidata: one SPARQL query run on 2026-11-29, saved in [`reference/`](reference/). See the dataset [README](../../data/README.md) for sources, sampling and known gaps.
