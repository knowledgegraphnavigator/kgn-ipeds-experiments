"""Download US state boundaries and write the small, simplified copy this experiment commits.

Source: Natural Earth 1:10m admin-1 states and provinces, version 5.1.2, from the
nvkelso/natural-earth-vector repository on GitHub. Natural Earth is public domain
(see reference/README.md). The file is pinned by tag and checked by SHA-256.

  - keeps the 50 states, DC and Puerto Rico (52 features)
  - simplifies each state on its own with shapely (Douglas-Peucker, topology
    preserved inside each state, not between neighbors)
  - rounds coordinates to 3 decimals (about 100 m)
  - writes reference/us-states-simplified.geojson
  - tests the 45 campus points against the full-resolution and the simplified
    polygons and writes output/states-fullres-check.json

You only need this to rebuild the committed file. run.py uses the committed copy.

Usage:
    python fetch_states.py
"""

import csv
import hashlib
import json
import urllib.request
from pathlib import Path

from shapely.geometry import Point, mapping, shape

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
WORK = HERE / ".work"
REF = HERE / "reference"
OUT = HERE / "output"

URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/"
       "geojson/ne_10m_admin_1_states_provinces.geojson")
SHA256 = "22d0e3ad85eb3e27f17cabf8ba2d50e554fbc27a87796ff891d958185da62fb5"
FULL = WORK / "ne_10m_admin_1_states_provinces.geojson"
SIMPLE = REF / "us-states-simplified.geojson"
TOLERANCE = 0.02   # degrees, about 2 km
DECIMALS = 3


def download():
    WORK.mkdir(exist_ok=True)
    if not FULL.exists():
        print(f"Downloading {URL}")
        with urllib.request.urlopen(URL) as r:
            FULL.write_bytes(r.read())
    digest = hashlib.sha256(FULL.read_bytes()).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"SHA-256 mismatch for {FULL}: {digest}")
    return json.loads(FULL.read_text(encoding="utf-8"))


def us_states(fc):
    out = {}
    for f in fc["features"]:
        p = f["properties"]
        if p.get("adm0_a3") not in ("USA", "PRI"):
            continue
        code = p["iso_3166_2"].split("-")[1]   # US-AZ -> AZ, US-PR -> PR
        out[code] = (p["name"], shape(f["geometry"]))
    return out


def rounded(geom):
    def r(coords):
        if isinstance(coords[0], (int, float)):
            return [round(coords[0], DECIMALS), round(coords[1], DECIMALS)]
        return [r(c) for c in coords]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


def contains(states, lon, lat):
    pt = Point(lon, lat)
    return sorted(code for code, (_, g) in states.items() if g.covers(pt))


def main():
    full = us_states(download())
    simple = {}
    feats = []
    for code in sorted(full):
        name, g = full[code]
        s = g.simplify(TOLERANCE, preserve_topology=True)
        gj = rounded(s)
        simple[code] = (name, shape(gj).buffer(0))   # buffer(0) repairs any self-touching rings after rounding
        feats.append({"type": "Feature", "properties": {"code": code, "name": name},
                      "geometry": rounded(simple[code][1])})
    REF.mkdir(exist_ok=True)
    SIMPLE.write_text(json.dumps({
        "type": "FeatureCollection",
        "source": URL, "source_sha256": SHA256, "license": "Public domain (Natural Earth)",
        "processing": f"US states, DC and PR only; shapely simplify({TOLERANCE}, preserve_topology=True) per state; "
                      f"coordinates rounded to {DECIMALS} decimals; lon-lat order (RFC 7946)",
        "features": feats}, separators=(",", ":")), encoding="utf-8")

    rows = list(csv.DictReader(open(DATA / "institutions-v1.0.csv", newline="", encoding="utf-8")))
    check = []
    for r in rows:
        lon, lat = float(r["longitude"]), float(r["latitude"])
        check.append({"unitid": r["UNITID"], "name": r["name"], "csv_state": r["state"],
                      "full": contains(full, lon, lat), "simplified": contains(simple, lon, lat)})
    n_full = sum(c["full"] == [c["csv_state"]] for c in check)
    n_simple = sum(c["simplified"] == [c["csv_state"]] for c in check)
    verts = lambda geoms: sum(len(g.exterior.coords) + sum(len(i.coords) for i in g.interiors)
                              for _, G in geoms.values() for g in getattr(G, "geoms", [G]))
    summary = {"source": URL, "sha256": SHA256, "states": len(full), "tolerance_deg": TOLERANCE,
               "vertices_full": verts(full), "vertices_simplified": verts(simple),
               "bytes_full": FULL.stat().st_size, "bytes_simplified": SIMPLE.stat().st_size,
               "agree_full": n_full, "agree_simplified": n_simple, "institutions": len(check),
               "points": check}
    OUT.mkdir(exist_ok=True)
    (OUT / "states-fullres-check.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"{len(full)} states; vertices {summary['vertices_full']:,} -> {summary['vertices_simplified']:,}; "
          f"{summary['bytes_full']:,} -> {summary['bytes_simplified']:,} bytes")
    print(f"Points in the CSV state: full resolution {n_full}/{len(check)}, simplified {n_simple}/{len(check)}")
    for c in check:
        if c["full"] != [c["csv_state"]] or c["simplified"] != [c["csv_state"]]:
            print(f"  {c['name']}: CSV {c['csv_state']}, full {c['full']}, simplified {c['simplified']}")


if __name__ == "__main__":
    main()
