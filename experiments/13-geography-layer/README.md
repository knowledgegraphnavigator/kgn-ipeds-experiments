# Experiment 13: Putting the Graph on a Map

> Cuesta College is at latitude 35.331276, longitude -120.742235, in San Luis Obispo County, California. Its NCES locale is "Rural: Fringe" and its BEA region is Far West.

Every one of the 45 institutions in [`institutions-v1.0.csv`](../../data/institutions-v1.0.csv) comes with a point, a county, a locale code and a region like this. This experiment adds them to the graph as a spatial layer, written two ways on the same campus node: as a schema.org `Place` with `GeoCoordinates`, and as an OGC GeoSPARQL feature with a WKT geometry. It loads US state polygons beside them and asks four spatial questions in SPARQL, checking every answer against plain Python over the CSVs.

**The answer:** schema.org describes a location; GeoSPARQL lets a query reason about one. With the geometry in place, the graph finds the 17 pairs of campuses within 25 km of each other and places 45 of 45 campuses in the state their address names, using full-resolution boundaries. The same test on the simplified boundaries this repository commits puts St. Francis College in the East River. The most dangerous slip is the oldest one: write the WKT point latitude first, and no campus lands in any state, yet no query raises an error.

[![Map of the 45 campuses beside a region, state and campus graph](viz/screenshot.jpg)](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/13-geography-layer/viz/)

**[Open the interactive visualization](https://knowledgegraphnavigator.github.io/kgn-ipeds-experiments/experiments/13-geography-layer/viz/)** to filter the map and the graph by BEA region and NCES locale, draw pairs within 10 to 100 km, and compare how each model writes a campus. (GitHub shows `viz/index.html` as source code; the link above runs it.)

## The two models

The same campus, Cuesta College, in each. Full samples are in [`output/sample/`](output/sample/).

**schema.org: describe the location.** The college has a `location`, a `Place` with a `geo` (`GeoCoordinates`: latitude and longitude as plain numbers), a `PostalAddress` and `containedInPlace` links to its county and state. This is what a page's JSON-LD carries.

```json
"location": {
  "@type": "Place",
  "geo": { "@type": "GeoCoordinates", "latitude": 35.331276, "longitude": -120.742235 },
  "address": { "@type": "PostalAddress", "addressLocality": "San Luis Obispo", "addressRegion": "CA", ... },
  "containedInPlace": { "@type": "AdministrativeArea", "name": "San Luis Obispo County" }
}
```

**GeoSPARQL: make it a geometry.** The same campus node is also a `geo:Feature` with `geo:hasGeometry`. The geometry's `geo:asWKT` is a `geo:wktLiteral`. States and BEA regions are features too, with polygon geometries.

```turtle
<.../id/ipeds/113193/campus> a geo:Feature ;
    geo:hasGeometry <.../id/ipeds/113193/geometry> .
<.../id/ipeds/113193/geometry> a sf:Point ;
    geo:asWKT "<http://www.opengis.net/def/crs/OGC/1.3/CRS84> POINT(-120.742235 35.331276)"^^geo:wktLiteral .
```

**Longitude comes first.** WKT under CRS84, GeoSPARQL's default, is `POINT(longitude latitude)`: x then y. schema.org, most people and most spreadsheets say latitude first. EPSG:4326 adds to the confusion: it's the same WGS84 datum, but its official axis order is latitude first, so the same numbers can be right under one CRS IRI and swapped under another. Every WKT literal here names CRS84 explicitly.

The NCES locale and BEA region are attributes, not geometry, so they're plain codes (`kgn:localeCode 41`, `kgn:beaRegion region:8`). The program rows and distance-education counts from Experiments 2 and 3 are in the same graph: 49,936 triples in all. The location layers themselves are small: 1,017 triples for schema.org (with addresses, counties, locale and region codes) and 589 for GeoSPARQL (45 points, 52 state polygons and 9 region polygons, each polygon a single literal).

## Results

Engine: rdflib 7.6.0's SPARQL engine with four GeoSPARQL functions registered in [`geof.py`](geof.py) and backed by shapely and pyproj. Every SPARQL answer matched the plain-Python answer. Full numbers are in [`output/results.md`](output/results.md).

**Q1. Rural and town institutions that offer fully online programs.** The sample has 1 rural campus (locale 41-43) and 4 town campuses (31-33). Three offer at least one program completely through distance education (C2024DEP).

| Institution | Locale | Programs offered fully online |
|---|---|---|
| American Public University System | Town: Fringe | 200 |
| Fond du Lac Tribal and Community College | Town: Fringe | 4 |
| Cuesta College | Rural: Fringe | 1 |
| Bucknell University | Town: Distant | 0 |
| Trine University | Town: Distant | 0 |

This question needs no geometry: the locale code is an attribute. It's here because it's the kind of question people expect a map to answer, and the honest answer is that the sample is mostly urban (31 city, 9 suburb, 4 town, 1 rural).

**Q2. Within N km.** `geof:distance` between campus points, geodesic on the WGS84 ellipsoid.

| N | Pairs of campuses within N km |
|---|---|
| 10 km | 6 |
| 25 km | 17 |
| 50 km | 25 |
| 100 km | 30 |

The closest pairs are NYU and St. Francis College (4.4 km), CUNY Hunter and NYU (5.1 km) and Brigham Young and Utah Valley (6.6 km). Arizona State and the University of Phoenix-Arizona are 7.3 km apart.

Within N km of a point, asked two ways: GeoSPARQL distance, and a schema.org-only query that filters latitude and longitude inside a box (SPARQL 1.1 has no trigonometry, so a box is the best a plain query can do).

| Within | Times Square: GeoSPARQL | Times Square: box | LA City Hall: GeoSPARQL | LA City Hall: box |
|---|---|---|---|---|
| 10 km | 3 | 3 | 3 | 3 |
| 25 km | 5 | 5 | 3 | 3 |
| 50 km | 5 | 5 | 5 | 5 |
| 100 km | 5 | 5 | 5 | 5 |
| 150 km | 6 | 7 | 5 | 5 |
| 300 km | 8 | 11 | 6 | 6 |

The box agrees in 10 of 12 cases. At 150 km from Times Square it adds Connecticut State Community College (157.1 km); at 300 km it adds Howard (330.0 km), Southern New Hampshire (329.2 km) and Northern Virginia Community College (351.0 km). In a sparse 45-school sample the box is usually good enough. It gets worse as the radius grows and the data gets denser, because the corners of a box reach about 41% farther than the circle.

**Q3. Which state polygon contains each campus?** `geof:sfWithin` of each point against 52 state polygons, compared with the state in the CSV (the `addressRegion` of the postal address).

| Boundaries | Points in the CSV state |
|---|---|
| Natural Earth 1:10m, full resolution (53,655 vertices, 40.7 MB file) | 45 of 45 |
| Simplified copy committed here (10,059 vertices, 182 KB) | 44 of 45 |

Every campus is where its address says, at full resolution. On the simplified copy, St. Francis College, in Brooklyn near the East River, falls in no state: simplifying the shoreline by about 2 km moved the water's edge past the campus point. The BEA region polygons, built as unions of the simplified states, miss the same campus: 44 of 45 points fall in the region IPEDS assigns. No point landed in the wrong state or in two states.

**Q4. Out-of-state share of exclusively-distance students, by home region.** EF2024A_DIST splits students enrolled exclusively in distance education by where they live. The share below is other-US-state students divided by in-state plus other-US-state; students with an unknown state or outside the US are left out. 41 institutions have a breakdown.

| Home region | Schools | Exclusively distance | In state | Other US state | Out-of-state share |
|---|---|---|---|---|---|
| New England | 3 | 192,874 | 14,665 | 175,645 | 92.3% |
| Rocky Mountains | 3 | 217,761 | 17,198 | 200,498 | 92.1% |
| Southwest | 4 | 125,920 | 20,974 | 104,320 | 83.3% |
| Plains | 2 | 1,987 | 352 | 1,384 | 79.7% |
| Southeast | 8 | 107,147 | 43,871 | 60,031 | 57.8% |
| Great Lakes | 6 | 53,455 | 23,425 | 29,892 | 56.1% |
| Outlying areas | 1 | 9,040 | 4,063 | 4,977 | 55.1% |
| Mid East | 5 | 6,744 | 3,184 | 3,150 | 49.7% |
| Far West | 9 | 41,039 | 33,957 | 6,463 | 16.0% |

Across all 41, 78.4% of exclusively-distance students live in another state. That number is mostly four institutions: Western Governors, Southern New Hampshire, University of Phoenix-Arizona and American Public University System account for 89.6% of all out-of-state exclusively-distance students. Without them the share is 31.0%, and the median school's share is 18.0%. The regional ranking mostly says where the big online institutions are headquartered: New England is Southern New Hampshire, and Rocky Mountains is Western Governors.

## Where location goes wrong

**Swapped axes fail silently.** Rebuild the graph with each point written `POINT(latitude longitude)` and rerun the same queries. No campus falls in any state (0 of 45). For the 20 campuses west of 90° W, the swapped "latitude" is impossible, so `geof:distance` raises an error, which SPARQL turns into an unbound value: those campuses just disappear from distance results. For the other 25 the swapped point is a valid spot near Antarctica, and distances between them are computed as if that's where they are. Pairs within 50 km drop from 25 to 15, and 2 of the 15 are wrong: DePaul and Rose-Hulman (really 267.1 km apart) and Northern Virginia Community College and the University of Richmond (141.9 km). Nothing in the output says anything went wrong.

**Simplified boundaries move coastlines.** A 2 km simplification is invisible on a national map and still enough to put a waterfront campus in the water. If containment matters, test it on full-resolution boundaries, or store the answer (the state, county or region) as a fact and use polygons only to check it.

**A point is the headquarters, not the audience.** IPEDS reports multi-state online institutions under their home state. Western Governors' point is in Salt Lake County, Utah, but 199,614 of its 210,208 exclusively-distance students live in other states. A distance query treats it as a Utah school, which is true of its address and not of its students.

## Describing a location versus reasoning about one

schema.org's location vocabulary is descriptive. `GeoCoordinates` holds two numbers and `containedInPlace` holds a link someone typed. A consumer can display them, copy them into a map or compare them with other numbers, but nothing in the vocabulary says how to compute with them. That's enough for what schema.org is for: telling search engines and LLMs what an entity is and where it is.

GeoSPARQL adds geometry as a datatype and a function library over it: distance, within, contains, intersects, buffer. That lets a query derive facts no one stated, such as "this campus is in California" or "these two campuses are 7.3 km apart," and check the stated ones. In this experiment, it confirmed all 45 addresses against independent boundaries and caught a boundary file that was too coarse.

The two fit together: publish the descriptive layer on the page, keep the geometric layer in the graph behind it, and use the second to verify the first.

## Why it matters for local-intent search

Searches like "nursing programs near me," "community college in Fort Worth" or "online MBA in Ohio" are local. Search engines and LLMs answer them by matching the searcher's location against what they believe about each institution: coordinates, address, county, the places it says it serves. An institution whose structured data has swapped or stale coordinates, a missing county, or an address that disagrees with its directory listings gives those systems conflicting signals. The checks in Q3 are cheap to run on your own data. The Q4 numbers add a caution: for online programs, the campus point says little about where students actually are, so "near me" for an online program is really about the states the institution can enroll from, which a single `geo` point can't express.

## What each approach costs

- **schema.org coordinates are cheap and universal.** A few triples per campus, understood by every major search engine. They can't answer "within" questions without client-side math, and a plain SPARQL query can only approximate distance with a box.
- **GeoSPARQL needs geometry data and an engine.** The points are trivial. The polygons aren't: the state file had to be found, licensed, simplified and checked, and simplification changed an answer. Engine support is the bigger cost in Python (see the notes below).
- **Stored facts and computed facts disagree in useful ways.** The CSV state and the polygon test agreed 45 of 45 at full resolution. When they disagreed, the cause was the polygons, not the data. That's the main use of a geometric layer in a graph like this: verification.

## Run it

Requires Python 3.10 or later.

```bash
cd experiments/13-geography-layer
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build.py   # optional: writes the full graph to .work/ and the samples to output/sample/
python run.py     # builds the graph, runs every query, checks against the CSVs (exit 0 = all agree)
python viz.py     # builds viz/index.html
```

`run.py` takes about 9 seconds, most of it rdflib evaluating the pair and containment queries. The simplified state boundaries are committed, so nothing is downloaded. To rebuild them from Natural Earth (a 41 MB download into `.work/`) and rerun the full-resolution containment check:

```bash
python fetch_states.py   # writes reference/us-states-simplified.geojson and output/states-fullres-check.json
python run.py && python viz.py
```

## How it works

- **`fetch_states.py`** downloads Natural Earth 1:10m states (pinned to v5.1.2 and checked by SHA-256), keeps the 50 states, DC and Puerto Rico, simplifies and rounds them, and tests the 45 campus points against both the full and simplified polygons.
- **`geof.py`** registers `geof:distance`, `geof:sfWithin`, `geof:sfContains` and `geof:sfIntersects` as rdflib custom SPARQL functions.
- **`build.py`** reads the institutions, admissions-enrollment and programs CSVs and the state polygons, and builds one rdflib graph with both location models, state and BEA region features, program rows and distance-education counts. It can also write the WKT latitude first, for the slip.
- **`queries/`** holds the SPARQL: Q1 (`q1-rural-town-online.rq`), Q2 (`q2a-pairs-within.rq`, `q2b-near-point.rq`, `q2c-near-point-schema-bbox.rq`), Q3 (`q3-state-containment.rq`, `q3b-region-containment.rq`) and Q4 (`q4-out-of-state-by-region.rq`). `{{KM}}`, `{{LAT}}` and similar placeholders are filled in by `run.py`.
- **`run.py`** runs every query, computes the same answers in plain Python (pyproj for distances, shapely for containment, sums for Q4), runs the swapped-axis slip, and writes `output/results.md` and `output/results.json`.
- **`viz.py`** projects the simplified states and campus points with an Albers equal-area conic computed in Python (lower 48 and DC, with Alaska, Hawaii's main islands and Puerto Rico as insets at their own scales) and writes `viz/index.html` from `viz_template.html`. No map tiles or external scripts.

## Notes

- **Not a conformant GeoSPARQL engine.** No pip-installable Python engine implements `geof:distance` and `geof:sfWithin` over WKT. rdflib has no GeoSPARQL support, Oxigraph doesn't implement it, and the `geosparql-dggs` package on PyPI covers DGGS geometries, not WKT. Apache Jena's GeoSPARQL module is a full implementation but is Java, and Maven Central wasn't reachable from the sandbox. So `geof.py` implements four functions as a clearly limited subset: `geof:distance` for point to point only and only in `uom:metre`; `sfWithin` uses shapely's `covered_by`, so a point on a border counts as inside (none of the 45 is on one); topological tests are planar in longitude and latitude; only `geo:wktLiteral` with no CRS or CRS84 is read. There's no spatial index, no query rewriting (`geo:sfWithin` as a triple pattern), no GML or GeoJSON literals and no other CRS. The queries are standard GeoSPARQL 1.1 and should run unchanged on a full engine.
- **Versions.** rdflib 7.6.0, shapely 2.1.2 (GEOS), pyproj 3.7.1 (PROJ). GeoSPARQL 1.1 is the current OGC version (2024); the function and property IRIs used here are unchanged from 1.0.
- **Geodesic distance.** pyproj's `Geod.inv` on the WGS84 ellipsoid. A spherical haversine differs by up to about 0.5%, which can move pairs near a threshold.
- **Projection.** Albers equal-area on a sphere, standard parallels 29.5° and 45.5° N for the lower 48. The insets use their own parameters and scales, so areas are only comparable within each panel. Alaska and Hawaii have no campuses in the sample; the region zoom for Far West shows the lower 48 only.
- **Distance-education labels.** The dataset dictionary takes the in-state and out-of-state labels for EFDEEX1 and EFDEEX2 from the prior-year IPEDS dictionary ordering and asks for them to be verified against EF2024A_DIST_Dict. If that ordering changed, Q4's columns would be mislabeled.
- **Locale is not geometry.** NCES locale codes come from Census urbanized-area definitions applied to the campus point. They're stored here as attributes from HD2024, not recomputed.
- **State boundaries.** Natural Earth v5.1.2, public domain; see [`reference/README.md`](reference/README.md) for the source, checksum, license and processing.

## Data

NCES IPEDS, 2024 collection year: HD2024 (latitude, longitude, address, county, locale and BEA region), EF2024A_DIST (fall 2024 enrollment by distance-education status and student location) and C2024DEP (programs offered completely via distance education). See the dataset [README](../../data/README.md) for sources, sampling and known gaps. State boundaries: Natural Earth.
