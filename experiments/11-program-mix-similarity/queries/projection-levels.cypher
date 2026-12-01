// Project the school-to-program graph onto school pairs (main variant).
// A program is a CIP code at one award level, which is how IPEDS counts them,
// so two CONFERRED edges match only when CIP code and award level both match.
// Jaccard = programs both schools offer / programs either school offers.
//
// Cypher (Kuzu 0.11.3), against (:Institution)-[:CONFERRED {awardLevelCode, completions}]->(:Cip),
// one edge per row of programs-v1.0.csv. Pairs that share nothing are not returned.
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
