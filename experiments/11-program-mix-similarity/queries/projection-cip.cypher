// The same projection with award levels collapsed: a school "offers" a CIP
// code if it has an edge to it at any award level, so count distinct codes.
//
// Cypher (Kuzu 0.11.3), same graph as projection-levels.cypher.
MATCH (a:Institution)-[:CONFERRED]->(c:Cip)<-[:CONFERRED]-(b:Institution)
WHERE a.unitid < b.unitid
WITH a, b, count(DISTINCT c) AS shared
MATCH (a)-[:CONFERRED]->(ca:Cip)
WITH a, b, shared, count(DISTINCT ca) AS na
MATCH (b)-[:CONFERRED]->(cb:Cip)
WITH a, b, shared, na, count(DISTINCT cb) AS nb
RETURN a.unitid AS unitid_a, b.unitid AS unitid_b, shared, na, nb,
       CAST(shared AS DOUBLE) / (na + nb - shared) AS jaccard
ORDER BY jaccard DESC, unitid_a, unitid_b;
