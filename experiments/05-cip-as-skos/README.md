# Experiment 5: Programs as a Taxonomy: CIP in SKOS

> Health Professions (CIP 51) accounts for 979 of the 8,034 program offerings in this dataset, more than any other family, and 88,661 of its 451,677 completions in 2023-24.

Every U.S. academic program is classified with a CIP code: a two-digit family (51, Health Professions), a four-digit series (51.38, Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing) and a six-digit code (51.3801, Registered Nursing/Registered Nurse). The dataset's [`programs-v1.0.csv`](../../data/programs-v1.0.csv) carries the codes but leaves `cip_title` blank.

This experiment turns the official NCES CIP 2020 file into a SKOS concept scheme, adds a second scheme for the 12 IPEDS award levels, runs integrity checks on both the scheme and the source file, joins the 8,034 program rows to it, and rolls completions up the hierarchy with `skos:broader`. It then writes the same hierarchy as `rdfs:subClassOf` and runs both versions through the same OWL reasoner.

**The answer:** CIP 2020 converts to SKOS cleanly. The scheme has 2,687 concepts, every structural check passes, and all 1,065 of the dataset's CIP codes are in it. The synopsis's numbers hold, with one clarification: 979 counts offerings (school x CIP code x award level rows), not codes; family 51 has 155 distinct codes. Written as `rdfs:subClassOf`, the hierarchy answers "what's under family 51?" just as well, until two editions of CIP meet. CIP 2020 moved Veterinary Medicine from 51 to 01. Write that move the way a class model writes "same thing" (`owl:equivalentClass`) and the reasoner makes 7 offerings members of both families. Ohio State's veterinary doctorate becomes a kind of Health Professions program and a kind of Agriculture program at once. Declare the families disjoint and the ontology is inconsistent. The SKOS version, with the same move as `skos:exactMatch`, keeps every offering in one family.

[![Zoomable sunburst of CIP families, series and codes sized by completions](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/05-cip-as-skos/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/05-cip-as-skos/viz/)** to zoom from family to series to code, see each concept's definition, cross-references, award-level breakdown and Turtle, and switch the sizing between completions and offerings. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**CIP 2020 as SKOS.** One `skos:ConceptScheme` with the 50 families as top concepts, 464 series and 2,173 six-digit codes, 27,154 triples in all. Each concept has a `skos:notation` (the code), one `skos:prefLabel` (the CIP title with its trailing period removed) and a `skos:definition`. Series point to their family and codes to their series with `skos:broader`, and the inverse `skos:narrower` is stated too. The file's Examples column becomes 1,039 `skos:example` values, and its CrossReferences column becomes 588 `skos:related` links. Families keep the source's uppercase title as the prefLabel and get a title-case `skos:altLabel` for display. A slice of the scheme (family 51, series 51.38 and its codes) is in [`output/sample/cip-51.38-skos.ttl`](output/sample/cip-51.38-skos.ttl).

```turtle
cip:51.3801 a skos:Concept ;
    skos:inScheme scheme:cip2020 ;
    skos:notation "51.3801" ;
    skos:prefLabel "Registered Nursing/Registered Nurse"@en ;
    skos:broader cip:51.38 ;
    skos:example "Nursing (BSN, BScN)"@en, "Registered Nurse (RN)"@en ;
    skos:definition "A program that generally prepares individuals in the knowledge, ..."@en .
```

**Retired CIP 2010 codes.** The NCES file also lists 161 codes that no longer exist in CIP 2020: 149 marked "Moved from" and 12 marked "Deleted". They go in a separate scheme as `owl:deprecated` concepts with `dcterms:isReplacedBy` and a SKOS mapping to the 2020 code: 63 `skos:exactMatch` (moved, title unchanged), 86 `skos:closeMatch` (moved and retitled, mostly "Residency" becoming "Fellowship") and 12 `skos:broadMatch` (deleted, "report under" a broader code).

**Award levels.** The 12 AWLEVEL codes used in the dataset, as a flat scheme with notations and the dataset's labels: [`output/awlevel-skos.ttl`](output/awlevel-skos.ttl). IPEDS doesn't define a hierarchy over award levels, so none was invented.

**The join.** Each of the 8,034 program rows becomes an offering node, as in Experiment 3, that points at a CIP concept (`kgn:cip`) and an award-level concept (`kgn:awardLevel`). [`output/cip-titles.csv`](output/cip-titles.csv) gives the CIP 2020 title for each of the dataset's 1,065 codes, the column `programs-v1.0.csv` leaves blank.

## Results

All numbers come from [`output/results.md`](output/results.md) and [`output/results.json`](output/results.json).

### The synopsis's numbers

| Claim | Checked against the CSV |
|---|---|
| 1,065 distinct CIP codes | **1,065.** All 1,065 are live CIP 2020 codes; none is retired or missing. |
| 8,034 offerings | **8,034** rows, one per school x CIP code x award level. |
| Health Professions accounts for 979 | **979 offerings** (12.2% of rows). That's 155 distinct codes, 650 school-code pairs and 39 of the 45 schools, with 88,661 completions. |
| 12 IPEDS award levels | **12.** |

So "1,065 distinct codes spread across 8,034 offerings, and Health Professions alone accounts for 979 of them" is right only if "them" means offerings. Health Professions has more offerings than any other family. By completions it's second: Business (52) has 93,123 (20.6%) to Health Professions' 88,661 (19.6%).

The same totals come out of SPARQL. `skos:broader+` from `cip:51` finds 31 series and 263 codes in CIP 2020, and the offerings that point at any of them number 979, in 155 codes, with 88,661 completions:

```sparql
SELECT (COUNT(?o) AS ?offerings) (COUNT(DISTINCT ?code) AS ?codes) (SUM(?n) AS ?completions)
WHERE {
  ?o kgn:cip ?code ;
     kgn:completions ?n .
  ?code skos:broader+ cip:51 .
}
```

Rolled up the same way for every family and series, the SPARQL totals match the CSV's `cip_2digit` column and code prefixes exactly.

### Where degrees get conferred

| Family | Offerings | Completions | Share |
|---|---|---|---|
| 52 Business, Management, Marketing, and Related Support Services | 799 | 93,123 | 20.6% |
| 51 Health Professions and Related Programs | 979 | 88,661 | 19.6% |
| 11 Computer and Information Sciences and Support Services | 418 | 36,806 | 8.1% |
| 13 Education | 773 | 32,627 | 7.2% |
| 24 Liberal Arts and Sciences, General Studies and Humanities | 87 | 29,166 | 6.5% |

The dataset's codes fall in 38 families and 342 series. The largest single code is 52.0201 Business Administration and Management, General (47,148 completions), then 51.3801 Registered Nursing (26,925 completions in 68 offerings). Series 51.38 alone has 34,490. 1,562 offerings report zero completions; they disappear from the sunburst when it is sized by completions and come back when it is sized by offerings.

### Integrity checks

On the CIP 2020 scheme, in SPARQL ([`queries/integrity/`](queries/integrity/)):

| Check | Count |
|---|---|
| Concepts without exactly one `skos:prefLabel` | 0 |
| Same text as prefLabel and altLabel (SKOS S13) | 0 |
| Concepts that are their own ancestor (`skos:broader` cycles) | 0 |
| `skos:broader` pointing outside the scheme | 0 |
| Series or codes without exactly one broader concept, or families with one | 0 |
| Duplicate notations | 0 |
| Concepts cross-referenced to themselves | 0 |
| Cross-references to an ancestor or descendant (SKOS S27) | 0 |
| Families or series with no narrower concepts | 0 |
| Pairs of concepts that share a prefLabel | 869 |

On the source file:

| Action | Rows |
|---|---|
| No substantive changes | 1,994 |
| New | 544 |
| Moved from | 149 |
| Moved to | 149 |
| Deleted | 12 |

- **Cross-references parse completely.** All 588 references in 414 rows match the `NN.NNNN - Title.` pattern. None points to a code missing from the file, none points to a retired code, and none comes from a retired row, so all 588 became `skos:related`. 230 pairs are stated in both directions in the source.
- **Moves line up.** Every "Moved from" target is a "Moved to" code, and every "Deleted" row's "report under" code is live in CIP 2020. 143 moves or deletions change family: 125 from 60 to 61 (medical residencies got their own family), 17 from 51 to 01 (veterinary programs) and 1 from 39 to 38 (Talmudic Studies).
- **Labels aren't identifiers.** The 869 shared prefLabels break down into 667 pairs among the 39 concepts titled "Reserved" (including families 21 and 55), 198 pairs where a series and one of its own codes share a title (01.00 and 01.0000, "Agriculture, General"), and 4 pairs of unrelated concepts: "Music" is both 36.0115 (leisure and recreational activities) and 50.09 (visual and performing arts), "Second Language Learning" is both 16.17 and 32.0109, and "Social Sciences, Other" is 45.0199, 45.99 and 45.9999. The notation, not the label, tells them apart.

## Where subClassOf goes wrong

SKOS describes how concepts are organized. OWL classes describe what things are. CIP is a classification of instructional programs, so writing `cip:51.3801 rdfs:subClassOf cip:51.38` and typing each offering with its code is tempting, and on its own it works. After OWL 2 RL reasoning (owlrl), Chamberlain University's bachelor's in nursing has the types 51, 51.38 and 51.3801, and family 51 has the same 979 offerings as in SKOS.

The trouble starts when the code is treated as the thing. Codes outlive editions: older IPEDS files and many program pages still use CIP 2010 codes, and this repo's own IRIs (`cip:11.0701`, from Experiments 2 and 3) don't carry an edition. CIP 2020 moved Veterinary Medicine from 51.2401 (Health Professions) to 01.8001 (Agriculture). The experiment writes the 2010 positions of the retired codes into both models and maps each move both ways:

- **Class model:** the hierarchy as `rdfs:subClassOf`, the 63 moves with unchanged titles as `owl:equivalentClass`, the 12 deletions as `rdfs:subClassOf` the code they're now reported under. The 86 retitled moves are left out, so the damage below is a lower bound.
- **SKOS model:** the hierarchy as `skos:broader`, the same moves as `skos:exactMatch`, `skos:closeMatch` and `skos:broadMatch`, plus the SKOS vocabulary's own axioms ([`ontology/skos-axioms.ttl`](ontology/skos-axioms.ttl)).

Both go through the same OWL RL reasoner:

| | `skos:broader` + `skos:exactMatch` | `rdfs:subClassOf` + `owl:equivalentClass` |
|---|---|---|
| Triples before / after reasoning | 19,061 / 59,809 | 32,510 / 85,912 |
| Offerings under family 51 | 979 | **986** |
| Completions under family 51 | 88,661 | **88,919** |
| Offerings placed in two families | 0 | **7** |
| Inconsistencies once families are declared disjoint | not applicable | **7** |

Equivalent classes share all their superclasses, so 01.8001 inherits 51.24 and 51 from its 2010 twin. Ohio State's professional doctorate in Veterinary Medicine (168 completions) ends up with the types 01, 01.80, 01.8001, 51, 51.24 and 51.2401: by the class model's own logic, it is a kind of Health Professions program. Six more offerings follow it (two veterinary technician associate's degrees, three master's degrees and a research doctorate in 01.81 codes), adding 258 completions to Health Professions. Every CIP code belongs to exactly one family, so declaring the families disjoint is a natural axiom; with it, the reasoner reports 7 inconsistencies, one per offering.

`skos:exactMatch` says two concepts can be used interchangeably for retrieval, and nothing more. SKOS doesn't carry `skos:broader` across a mapping, so 01.8001 stays under 01 and 51.2401 stays under 51. The SKOS model returns the same 979 offerings before and after the 2010 codes are added.

The underlying error is treating a code as a class of programs and an edition's tree as facts about what programs are. A CIP code is a concept with a notation, a label, a definition and a history, and it gets moved, merged and retitled. SKOS is built for that kind of object.

## What SKOS costs

- **`skos:broader` isn't transitive.** Queries walk the tree with a property path (`skos:broader+`). That's the documented design: `skos:broaderTransitive` exists for reasoners that want the closure.
- **No type inference.** An offering points at a concept; it isn't an instance of one. "Is this a health program?" is a path query, not a type check. That's the trade for being able to map editions and vocabularies without merging their hierarchies.
- **Labels need care.** SKOS allows one prefLabel per language, but nothing stops two concepts sharing one (869 pairs here). Use `skos:notation` and the IRI to identify a concept.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/05-cip-as-skos
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes the schemes and prints their sizes (about 3 seconds)
python run.py     # checks, join, SPARQL and the reasoner comparison (exit 0 = all checks pass)
python viz.py     # builds viz/index.html
```

`run.py` takes one to three minutes, nearly all of it in owlrl, a pure-Python reasoner that computes three closures of 19,000 to 33,000 triples each. Generated graphs go to `.work/`, which isn't committed.

## How it works

- **`build.py`** reads `reference/CIPCode2020.csv.gz`, checks its SHA-256, strips the Excel quoting and builds the CIP 2020 and retired-code schemes, the award-level scheme and the offering nodes with rdflib. It writes full Turtle to `.work/` and the samples, `awlevel-skos.ttl` and `cip-titles.csv` to `output/`. It also builds the class model and the SKOS edition model used in the comparison.
- **`queries/`** holds the SPARQL: `family-51-*.rq`, the family and series roll-ups, the ten integrity checks in `integrity/`, and the reasoner-comparison queries (`owl-*.rq`, `skos-two-families.rq`).
- **`ontology/skos-axioms.ttl`** is the subset of the SKOS vocabulary's OWL axioms the comparison needs.
- **`run.py`** loads the graphs into Oxigraph, runs every query, checks the source file in Python, compares SPARQL totals with the CSV, runs owlrl on both models and writes `output/results.md` and `output/results.json`.
- **`viz.py`** writes `viz/index.html` from `viz_template.html`, the CIP file and the results.

## Notes

- **Engines.** rdflib 7.6.0 builds and serializes the graphs, Oxigraph 0.5.13 (pyoxigraph) answers the SPARQL, and owlrl 7.6.2 computes the OWL 2 RL closures. owlrl records an inconsistency as a triple rather than raising an error; `run.py` counts those triples. Its closure also contains generalized triples with literal subjects, which are dropped before loading into Oxigraph.
- **SKOS axioms.** The published SKOS schema couldn't be downloaded from this sandbox, so `ontology/skos-axioms.ttl` writes out the relevant axioms by hand from the SKOS Reference (W3C Recommendation, 2009), sections 8 and 10.
- **IRIs.** CIP concepts use `https://knowledgegraphnavigator.com/id/ipeds/cip/{code}` as in Experiments 2 and 3, award levels `.../id/ipeds/awlevel/{code}`, schemes `.../id/ipeds/scheme/...`. Retired codes don't collide with live ones, because no code appears twice in the file.
- **Text.** Trailing periods are removed from titles and runs of whitespace collapsed in titles, definitions and cross-reference text. Family display labels are generated by title-casing the source; they match the dataset's `cip_family` labels for all 38 families in the dataset. `skos:related` is stated in the direction the source gives; SKOS makes it symmetric.
- **Moved codes.** A move maps to `skos:exactMatch` when the title is unchanged and `skos:closeMatch` when it changed. Deleted codes map with `skos:broadMatch`, which SKOS defines as a subproperty of `skos:broader`.
- **Folder size.** About 1.1 MB without the screenshot, a little over this repo's 1 MB target. Most of it is `viz/index.html` (646 KB, which embeds the definitions and Turtle for every concept it shows) and the gzipped CIP file (218 KB).
- **What's in the sunburst.** Only the 1,065 codes that appear in the dataset, and only codes with completions when sized by completions. The full scheme has 2,173 codes.

## Data

NCES IPEDS, 2024 collection year: C2024_A (completions by CIP code and award level, awards from July 2023 to June 2024). See the dataset [README](../../data/README.md) for sources, sampling and known gaps.

CIP 2020: [`reference/CIPCode2020.csv.gz`](reference/CIPCode2020.csv.gz) is a gzipped copy of the official NCES file at https://nces.ed.gov/ipeds/cipcode/Files/CIPCode2020.csv (1,099,448 bytes uncompressed, SHA-256 `6cf0882c1f5beb94981d0a1a72285ab5cf633759f45433fb909afbfb6d6b2657`). The NCES site isn't reachable from the sandbox this was built in; the copy's checksum was confirmed against the file NCES serves in November 2026, and `build.py` checks it on every run.
