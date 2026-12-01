# Results: putting the graph on a map

Engine: rdflib 7.6.0 SPARQL with custom GeoSPARQL functions (geof:distance, geof:sfContains, geof:sfIntersects, geof:sfWithin) backed by shapely 2.1.2 and pyproj 3.7.1. Each SPARQL answer is checked against plain Python over the CSVs.

Graph: 49,936 triples. Location layers alone: schema.org 1,017 triples (45 campuses, with addresses, counties, locale and region codes); GeoSPARQL 589 triples (45 points, 52 state polygons, 9 region polygons).

Locale mix: City 31, Rural 1, Suburb 9, Town 4.

## Q1. Rural and town institutions with fully online programs ✓

1 rural and 4 town institutions in the sample.

| Institution | Locale | Programs offered fully online |
|---|---|---|
| Bucknell University | Town: Distant | 0 |
| Trine University | Town: Distant | 0 |
| American Public University System | Town: Fringe | 200 |
| Fond du Lac Tribal and Community College | Town: Fringe | 4 |
| Cuesta College | Rural: Fringe | 1 |

## Q2. Within N km ✓

| N | Pairs within N km |
|---|---|
| 10 km | 6 |
| 25 km | 17 |
| 50 km | 25 |
| 100 km | 30 |

Pairs within 25 km:

- New York University / St. Francis College: 4.4 km
- CUNY Hunter College / New York University: 5.1 km
- Brigham Young University / Utah Valley University: 6.6 km
- Arizona State University Campus Immersion / University of Phoenix-Arizona: 7.3 km
- CUNY Hunter College / St. Francis College: 8.9 km
- University of Southern California / Los Angeles Film School: 9.5 km
- East Los Angeles College / University of Southern California: 12.7 km
- CUNY Hunter College / Jersey College: 13.0 km
- CUNY Hunter College / St. John's University-New York: 15.1 km
- New York University / Jersey College: 15.6 km
- St. Francis College / St. John's University-New York: 16.5 km
- New York University / St. John's University-New York: 17.0 km
- East Los Angeles College / Los Angeles Film School: 17.8 km
- St. Francis College / Jersey College: 20.0 km
- Howard University / Northern Virginia Community College: 21.3 km
- Connecticut State Community College / Wesleyan University: 23.8 km
- California State University-Northridge / Los Angeles Film School: 24.3 km

| Point | N | GeoSPARQL (geodesic) | schema.org lat/lon box | Box extras |
|---|---|---|---|---|
| Times Square, New York | 10 km | 3 | 3 | none |
| Times Square, New York | 25 km | 5 | 5 | none |
| Times Square, New York | 50 km | 5 | 5 | none |
| Times Square, New York | 100 km | 5 | 5 | none |
| Times Square, New York | 150 km | 6 | 7 | Connecticut State Community College (157.1 km) |
| Times Square, New York | 300 km | 8 | 11 | Howard University (330.0 km); Southern New Hampshire University (329.2 km); Northern Virginia Community College (351.0 km) |
| Los Angeles City Hall | 10 km | 3 | 3 | none |
| Los Angeles City Hall | 25 km | 3 | 3 | none |
| Los Angeles City Hall | 50 km | 5 | 5 | none |
| Los Angeles City Hall | 100 km | 5 | 5 | none |
| Los Angeles City Hall | 150 km | 5 | 5 | none |
| Los Angeles City Hall | 300 km | 6 | 6 | none |

## Q3. Which state contains each campus? ✓

Committed simplified polygons: 44 of 45 points fall in the state the CSV names. In no state: St. Francis College. In more than one: none. In a different state: none.

BEA region polygons: 44 of 45 points fall in the region IPEDS assigns. In no region: St. Francis College.

Full-resolution Natural Earth polygons (from fetch_states.py): 45 of 45 agree; simplified (0.02 degree tolerance, 53,655 -> 10,059 vertices, 40,726,851 -> 182,038 bytes): 44 of 45.

## Q4. Out-of-state share of exclusively-distance students, by home region ✓

41 institutions report in-state or out-of-state counts. Left out (no exclusively-distance students or no breakdown): Bucknell University, Auguste Escoffier School of Culinary Arts-Boulder, Mayo Clinic College of Medicine and Science, Jersey College.

| Region | Schools | Exclusively distance | In state | Other US state | Out-of-state share |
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

All counted schools: 78.4% out of state. The four largest out-of-state enrollments (Western Governors University, Southern New Hampshire University, University of Phoenix-Arizona, American Public University System) account for 89.6% of all out-of-state exclusively-distance students. Without them: 31.0%. Median school: 18.0%.

## Slip: WKT written latitude first

Points inside some state polygon: 0 of 45 (in the CSV state: 0). Pairs within 50 km: 15 instead of 25 (13 of them correct, 12 missing; wrongly included, with true distance: DePaul University / Rose-Hulman Institute of Technology (267.1 km); Northern Virginia Community College / University of Richmond (141.9 km)). Within 25 km of Times Square: 0. Swapped points with an impossible latitude: 20 of 45 (geof:distance raises an error for these, which SPARQL treats as unbound, so no error reaches the user).
