"""A small subset of GeoSPARQL filter functions for rdflib, backed by shapely and pyproj.

This is NOT a conformant GeoSPARQL engine. rdflib has no GeoSPARQL support, and
no pip-installable Python engine implements geof:distance and geof:sfWithin over
WKT (Apache Jena's GeoSPARQL module does, but it is Java). So this module
registers four functions as SPARQL custom functions:

  geof:distance(geomA, geomB, units)   POINT to POINT only; geodesic distance on the
                                       WGS84 ellipsoid (pyproj.Geod); units must be
                                       uom:metre. Returns xsd:double.
  geof:sfWithin(geomA, geomB)          shapely covered_by  (A within or on the edge of B)
  geof:sfContains(geomA, geomB)        shapely covers
  geof:sfIntersects(geomA, geomB)      shapely intersects

Only geo:wktLiteral is read, with no CRS IRI or the CRS84 IRI (longitude first).
Any other CRS, GML, GeoJSON literals, geof:buffer, the other Simple Features and
Egenhofer/RCC8 relations, query rewriting and spatial indexes are not implemented.
The topological functions work on the coordinates as given (planar lon-lat), as
most engines do for CRS84 data. geof:distance raises a SPARQL error, which the query treats
as unbound, when a latitude is outside -90..90; that is how the swapped-axis slip
in run.py shows up.

sfWithin uses shapely's covered_by rather than within, so a point exactly on a
state border counts as inside. In the OGC definition a point on the boundary is
not "within"; none of the 45 campus points sits on a border, so the results here
are the same either way.
"""

from functools import lru_cache

from pyproj import Geod
from rdflib import Literal, Namespace, URIRef
from rdflib.namespace import XSD
from rdflib.plugins.sparql.operators import register_custom_function
from rdflib.plugins.sparql.sparql import SPARQLError
from shapely import wkt

GEO = Namespace("http://www.opengis.net/ont/geosparql#")
GEOF = Namespace("http://www.opengis.net/def/function/geosparql/")
UOM = Namespace("http://www.opengis.net/def/uom/OGC/1.0/")
CRS84 = "<http://www.opengis.net/def/crs/OGC/1.3/CRS84>"

_GEOD = Geod(ellps="WGS84")


@lru_cache(maxsize=None)
def parse(lexical):
    """wktLiteral lexical form -> shapely geometry. Accepts an optional CRS84 IRI."""
    s = lexical.strip()
    if s.startswith("<"):
        iri, s = s.split(">", 1)
        if iri + ">" != CRS84:
            raise SPARQLError(f"unsupported CRS {iri}>")
    return wkt.loads(s)


def _geom(term):
    if not isinstance(term, Literal) or term.datatype != GEO.wktLiteral:
        raise SPARQLError("expected a geo:wktLiteral")
    return parse(str(term))


def distance(a, b, units):
    ga, gb = _geom(a), _geom(b)
    if ga.geom_type != "Point" or gb.geom_type != "Point":
        raise SPARQLError("geof:distance is implemented for POINT to POINT only")
    if URIRef(units) != UOM.metre:
        raise SPARQLError("only uom:metre is supported")
    for p in (ga, gb):
        if not -90 <= p.y <= 90:
            raise SPARQLError(f"latitude {p.y} out of range: are the axes swapped?")
    _, _, metres = _GEOD.inv(ga.x, ga.y, gb.x, gb.y)
    return Literal(metres, datatype=XSD.double)


def sf_within(a, b):
    return Literal(_geom(a).covered_by(_geom(b)))


def sf_contains(a, b):
    return Literal(_geom(a).covers(_geom(b)))


def sf_intersects(a, b):
    return Literal(_geom(a).intersects(_geom(b)))


FUNCTIONS = {GEOF.distance: distance, GEOF.sfWithin: sf_within,
             GEOF.sfContains: sf_contains, GEOF.sfIntersects: sf_intersects}


def register():
    for uri, fn in FUNCTIONS.items():
        register_custom_function(uri, fn, override=True)
    return sorted(str(u).rsplit("/", 1)[1] for u in FUNCTIONS)
