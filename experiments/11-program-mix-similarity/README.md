# Experiment 11: Do Program Portfolios Recover the Carnegie Classes?

> Midwestern Baptist Theological Seminary and the Los Angeles Film School share exactly two programs: a bachelor's in Communication and a bachelor's in Graphic Design. Out of all 45 schools in the sample, each is the other's closest match.

Carnegie classifications group institutions by research activity, degree levels and size. This experiment asks a different question: if you only knew which programs a school offers, which schools would look alike?

It builds the school-to-program graph from the 8,034 rows of [`programs-v1.0.csv`](../../data/programs-v1.0.csv), projects it onto a school-to-school similarity graph, finds communities in that graph with Louvain, and compares the communities with the Carnegie 2021 basic classes and with the sample's 26 strata. It does this four ways, because "program" and "similar" can each be defined more than one way.

**The answer:** only partly. The community colleges and the big research universities come out as their own groups, as expected. Everything in between mixes. In the main variant, the four communities agree with the Carnegie groups at an adjusted Rand index (ARI) of 0.196, where 1 means identical and 0 means chance. That's well above chance (permutation p = 0.0005) but a long way from recovering the classification. 21 of 45 schools sit in a community where another Carnegie group is the plurality. Program lists sort schools mostly by size and by mission (transfer and trades, arts and sciences, online and career, research breadth), not by Carnegie's research and degree-level rules.

[![The similarity network colored by detected community, with rings for Carnegie groups](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/11-program-mix-similarity/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/11-program-mix-similarity/viz/)** to switch between the four similarity measures, swap the coloring between detected community and Carnegie group, and hover any school to see the schools most like it and the shared programs behind each score. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## What was built

**1. A bipartite graph.** Schools on one side, programs on the other, an edge when a school offers the program. Every one of the 8,034 rows is a program the school reported as offered in IPEDS. 1,562 of them had no completers in 2023-24; they still count as offered.

**2. A projection.** Two schools are linked by how much their program lists overlap. In the main variant this turns 8,034 school-program edges into 990 school-school scores.

**3. A sparser graph.** All 990 pairs have some score, so each school keeps only its 5 most similar schools (a k-nearest-neighbor graph, joined in both directions). The result has 166 links in the main variant and is connected.

**4. Communities.** Louvain (networkx) groups schools that link to each other more than to the rest. It's randomized, so it was run with seeds 0 to 99 and the partition found most often is reported, together with the seed that reproduces it.

**5. Comparison.** ARI and normalized mutual information (NMI) against three reference groupings: the 2021 Carnegie basic class (19 classes in this sample), Carnegie's own top-level families (7 groups: Doctoral, Master's, Baccalaureate, Associate's, Special focus 4-year, Special focus 2-year, Tribal), and the 26 sample strata. Many basic classes have one member here, and no clustering can recover a class of one, so the grouped version is the fairer test. All three are reported.

### Four ways to define "similar"

| Variant | A program is | Weight | Similarity |
|---|---|---|---|
| **Offered, CIP x level (main)** | 6-digit CIP code at one award level (3,097 distinct) | offered = 1 | Jaccard |
| Offered, CIP only | 6-digit CIP code, any level (1,065) | offered = 1 | Jaccard |
| Completions, CIP | 6-digit CIP code, any level | completions in 2023-24 | cosine |
| Completions, family | 2-digit CIP family (38) | completions | cosine |

**Why the main variant counts CIP code and award level together.** That's how IPEDS counts programs, and it's how a prospective student shops: a bachelor's and an associate's in nursing (CIP 51.3801) are different programs with different competitors. Six-digit codes keep Italian apart from Spanish; two-digit families merge them. Presence rather than completions answers the question as asked ("which programs a school offers") and keeps one huge program from swamping the rest. The other three variants test each of those choices. The main variant was picked for these reasons before comparing scores, and it doesn't have the highest ARI: completions by CIP is slightly higher.

**Jaccard** is programs both schools offer divided by programs either school offers. **Cosine** compares the mix of completions, so it ignores size and asks whether the two schools graduate students in the same proportions.

## Results

From [`output/results.md`](output/results.md). Each row is the most common partition over 100 Louvain seeds.

| Variant | Communities | ARI Carnegie basic | ARI Carnegie group | NMI group | ARI strata | NMI strata | Seeds giving it |
|---|---|---|---|---|---|---|---|
| **Offered, CIP x level** | 4 | 0.147 | **0.196** | 0.445 | 0.098 | 0.529 | 30 of 100 |
| Offered, CIP only | 3 | 0.081 | 0.127 | 0.333 | 0.061 | 0.420 | 75 of 100 |
| Completions, CIP | 5 | 0.137 | 0.204 | 0.398 | 0.066 | 0.519 | 55 of 100 |
| Completions, family | 4 | 0.103 | 0.168 | 0.334 | 0.040 | 0.441 | 25 of 100 |

No variant gets past an ARI of 0.21 with the Carnegie groups. By ARI, all four agree less with the strata than with Carnegie (NMI runs the other way because it rewards matching a grouping with many small classes). That makes sense: several strata are defined by things a program list can't see, like HBCU status, Hispanic enrollment share or rural location.

The main variant's communities against the Carnegie groups:

| Community | Doctoral | Master's | Baccalaureate | Associate's | Special focus 4-yr | Special focus 2-yr | Tribal | Total |
|---|---|---|---|---|---|---|---|---|
| C1 arts and sciences | 6 | 2 | 5 | | 3 | | | 16 |
| C2 online and career | 3 | 5 | | | 3 | 1 | | 12 |
| C3 community colleges | | | | 6 | | 2 | 1 | 9 |
| C4 research breadth | 7 | 1 | | | | | | 8 |

The labels are mine. Among the most over-represented programs in each community: C1, bachelor's in Chemistry and in Biology (88% of members each); C2, a bachelor's in Computer Systems Networking (50%); C3, an associate's in Registered Nursing (89%); C4, a bachelor's in Italian (100%).

### Expected groupings

- **The community colleges.** All six Associate's colleges (Cuesta, East Los Angeles College, CT State, Ivy Tech, Tarrant County, NOVA) land in C3, joined by Fond du Lac Tribal and Community College and two health schools, Ultimate Medical Academy and Jersey College. Cuesta and East LA College are each other's closest match (Jaccard 0.281, 68 shared programs).
- **Research breadth.** C4 is Arizona State, USC, NYU, Ohio State, University of Washington, BYU, DePaul and Hunter College. These schools offer 452 programs at the median; the next-largest community's median is 151. Their nearest neighbors are each other, and what they share is rare: Arizona State and Washington share 217 programs, including bachelor's degrees in Environmental Design and American Indian Studies that only the two of them offer.
- **The Cal States.** Cal State Fullerton and Cal State Northridge are the most similar pair in the dataset (Jaccard 0.447, 93 shared programs, including two education doctorates only they offer). San Jose State's nearest school is Fullerton.

### Surprises

- **A seminary and a film school.** Midwestern Baptist (41 programs) and LA Film School (12) are each other's closest match at Jaccard 0.039, on two shared bachelor's programs: Communication and Graphic Design. They join C1 because the 5-nearest-neighbor rule gives every school five links, however weak. These are the weakest attachments in the graph, along with Escoffier (0.039 to NUC University), Jersey College (0.024) and Mayo Clinic (0.022). Weight by completions instead and Midwestern Baptist's closest school becomes Baylor (cosine 0.038), with Divinity/Ministry supplying 81% of the score: a special-focus school clustering with a research university, but on a very thin thread.
- **Baylor isn't with the R1s.** Baylor's closest school is BYU (0.263, 108 shared programs, including a research doctorate in Electrical and Computer Engineering that only they offer), but Louvain puts it in C1 with its next two, Cal State Fullerton and Northridge. Baylor offers 227 programs against C4's median of 452.
- **Hunter College is with the R1s.** Hunter is a Carnegie Master's college, but its 270 programs look most like BYU's (0.204), then Cal State Fullerton's (0.182) and DePaul's (0.182), and its shared programs with BYU include teacher education programs few schools offer.
- **St. John's is with the online schools.** St. John's (Doctoral/Professional) sits in C2 because its closest match is SNHU (0.191). The rarest shared programs are certificates: postbaccalaureate certificates in International Relations and in Finance, and a master's in Business Statistics.
- **Kennesaw State and Howard look like Cal States.** Kennesaw (an R2) is closest to Cal State Fullerton (0.213); Howard's three nearest are Fullerton, Northridge and Baylor.
- **Rose-Hulman looks like a liberal arts college.** The engineering school's nearest are Bucknell (0.198) and Trine (0.148), on shared engineering programs. By completions, it moves to Arizona State (cosine 0.485), with Computer Science supplying 57% of the score.

### The online schools

University of Phoenix, American Public University System (APUS), Western Governors University (WGU) and Southern New Hampshire University (SNHU) are all large and mostly online, and all land in C2. By program list, though, they barely overlap: Jaccard runs from 0.066 (APUS and WGU, 17 shared programs) to 0.172 (Phoenix and SNHU). For APUS, WGU is only its 21st closest school of 44. By completions they look alike, with cosine from 0.446 to 0.841, but that's one program doing the work: Business Administration and Management (CIP 52.0201) supplies 80% to 96% of every one of those six scores. Two online giants can offer different catalogs and still graduate most students in the same major.

## Stability

Louvain is randomized, and on a 45-school graph the edges are close calls. In the main variant, 100 seeds produced 10 distinct partitions. The reported one came up 30 times; 54 seeds found five communities instead of four, and 14 found six. Against the reported partition, the other seeds' ARI ranged from 0.520 to 1.000, and their agreement with the Carnegie groups from 0.184 to 0.364. The collapsed-levels variant is the most stable (75 of 100 seeds) and the CIP-family variant the least (21 distinct partitions).

The graph construction matters as much as the seed. With k from 3 to 10 nearest neighbors, the main variant's ARI with the Carnegie groups ranges from 0.186 to 0.295. Keeping the top 10% of all pairs instead of a kNN graph gives 0.228 but leaves 15 schools isolated, for 20 communities. The full sensitivity table is in [`output/results.md`](output/results.md). No graph construction lifts any variant above 0.35, and no seed lifts the main variant above 0.37. The conclusion holds; the exact membership of the middle communities doesn't.

## The projection as a query

The projection is one Cypher query over the property graph from Experiment 3, where each programs row is a `CONFERRED` edge from an institution to a CIP code. Two edges count as the same program when the CIP code and the award level both match ([`queries/projection-levels.cypher`](queries/projection-levels.cypher)):

```cypher
MATCH (a:Institution)-[x:CONFERRED]->(c:Cip)<-[y:CONFERRED]-(b:Institution)
WHERE a.unitid < b.unitid AND x.awardLevelCode = y.awardLevelCode
WITH a, b, count(*) AS shared
MATCH (a)-[ea:CONFERRED]->(:Cip)
WITH a, b, shared, count(ea) AS na
MATCH (b)-[eb:CONFERRED]->(:Cip)
WITH a, b, shared, na, count(eb) AS nb
RETURN a.unitid AS unitid_a, b.unitid AS unitid_b, shared, na, nb,
       CAST(shared AS DOUBLE) / (na + nb - shared) AS jaccard
ORDER BY jaccard DESC, unitid_a, unitid_b;
```

`run.py` runs it in Kùzu. It returns 730 pairs, the pairs that share at least one program, and every score matches the Python calculation exactly. The collapsed version ([`queries/projection-cip.cypher`](queries/projection-cip.cypher)) uses `count(DISTINCT c)` and returns 893 pairs, also an exact match. The nearest-neighbor step and Louvain run in Python.

## Using this for program marketing

The same projection answers a competitive question directly: which schools offer the most similar set of programs to mine, and which shared programs are rare enough to matter? Ranking shared programs by how few schools offer them separates real overlap (the two schools in the dataset with an Environmental Design bachelor's) from the business and psychology degrees everyone has. Restrict the graph to one program family or one award level and the same query finds competitors for a single graduate portfolio. With completions weights, check which single program dominates the score before calling two schools competitors.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/11-program-mix-similarity
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: prints graph sizes, writes similarity CSVs and the Kuzu database to .work/
python run.py     # all four variants, 100 seeds each, the Cypher check (exit 0 = all checks pass)
python viz.py     # precomputes the layouts and builds viz/index.html
```

`run.py` runs Louvain about 3,600 times and took 8 to 18 seconds in the build sandbox. Everything is deterministic: the same inputs and package versions give the same `results.json`. Results were identical under networkx 3.4.2 (pinned) and 3.7.

## How it works

- **`build.py`** loads the institutions and programs CSVs, builds each variant's bipartite graph and similarity scores, the kNN graph, and the Kùzu property graph used by the Cypher queries.
- **`queries/`** holds the projection in Cypher, with and without award levels.
- **`run.py`** runs Louvain over 100 seeds per variant, picks the most common partition, computes ARI and NMI (written out in the script; NMI uses scikit-learn's default arithmetic-mean normalization), a 2,000-shuffle permutation test, sensitivity to k and to a threshold graph, nearest neighbors with the shared programs behind each score, and the Cypher check. It writes `output/results.json` and `output/results.md`.
- **`viz.py`** computes a spring layout for each variant with a fixed seed, rotates it to fill a wide frame, and writes `viz/index.html` from `viz_template.html`. The page draws the network with plain SVG; nothing moves at load time.

## Notes

- **Community colors.** Each community takes the color of its plurality Carnegie group when that color is free, so a school whose fill matches its ring sits with the schools Carnegie would group it with. A second community with the same plurality gets a color outside the Carnegie set (red for C4).
- **Which partition to report.** The most common partition isn't the one with the highest modularity (0.442 against a best of 0.448 across seeds). The rule was chosen because it never looks at the Carnegie classes; it isn't a claim that this is the "true" partition.
- **The kNN rule forces links.** Every school gets five neighbors, so a school with almost nothing in common with anyone, like Mayo Clinic (closest score 0.022), still joins a community. Treat the placement of the weakest-linked schools as arbitrary.
- **Jaccard favors schools of similar size.** A school with 41 programs can't score high against one with 597, even if every one of its programs is also offered there. That's part of why size shows up so strongly in the communities. Cosine on completions removes size but lets one big program dominate.
- **Engine versions.** networkx 3.4.2 (Louvain, spring layout), Kùzu 0.11.3 (Cypher). Kùzu's developers stopped work on the project in October 2025, and 0.11.3 is its final release; the Cypher is core syntax.
- **Sample.** 45 schools, chosen largest-first within strata, so this is an illustration of the method, not a test of the Carnegie classification. With many single-member classes, ARI against the basic classes is capped well below 1.

## Data

NCES IPEDS, 2024 collection year: C2024_A (completions by CIP code and award level, awards from July 2023 to June 2024) and HD2024 (Carnegie 2021 basic classification, `carnegie_basic_2021_code`). Sample strata (`stratum_id`) come from the dataset. See the dataset [README](../../data/README.md) for sources, sampling and known gaps.

CIP titles come from the NCES CIP 2020 code list (`CIPCode2020.csv`, supplied with the brief because nces.ed.gov isn't reachable from the build sandbox). [`reference/cip2020-titles.csv`](reference/cip2020-titles.csv) keeps only the 1,065 six-digit codes and 38 two-digit families that appear in the programs file, with their titles unchanged except for a trailing period removed.
