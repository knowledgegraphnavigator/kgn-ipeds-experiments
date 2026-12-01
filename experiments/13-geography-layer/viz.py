"""Build viz/index.html: a map and a graph of the same 45 campuses, linked.

The map is drawn from reference/us-states-simplified.geojson with an Albers
equal-area conic projection computed here (lower 48 and DC, with Alaska, Hawaii
and Puerto Rico as insets at their own scales). No tiles, no CDN.

Run after run.py.
"""

import json
import math
from pathlib import Path

from shapely.geometry import MultiPolygon, shape

from build import BEA, OUT, STATE_REGION, load, samples

HERE = Path(__file__).resolve().parent
VIZ = HERE / "viz"

SHORT = {
    "104151": "Arizona State", "132903": "UCF", "204796": "Ohio State", "236948": "U. of Washington",
    "486840": "Kennesaw State", "110565": "Cal State Fullerton", "230737": "Utah Valley", "110608": "CSU Northridge",
    "190594": "CUNY Hunter", "193900": "NYU", "123961": "USC", "135081": "Keiser Ft Lauderdale",
    "195809": "St. John's (NY)", "130697": "Wesleyan", "211291": "Bucknell", "233374": "U. of Richmond",
    "152567": "Trine", "195173": "St. Francis College", "230038": "BYU", "144740": "DePaul", "223232": "Baylor",
    "178208": "Midwestern Baptist Sem.", "484613": "U. of Phoenix", "449339": "American Public U.",
    "242972": "NUC University", "454810": "Escoffier Boulder", "150987": "Ivy Tech CC", "232946": "Northern Virginia CC",
    "228547": "Tarrant County College", "129367": "Connecticut State CC", "441371": "Ultimate Medical Academy",
    "199102": "NC A&T", "131520": "Howard", "380368": "Fond du Lac Tribal CC", "122755": "San Jose State",
    "113856": "East LA College", "173957": "Mayo Clinic College", "459736": "Touro California",
    "433387": "Western Governors", "183026": "Southern New Hampshire", "454227": "Chamberlain (IL)",
    "455196": "Jersey College", "152318": "Rose-Hulman", "436429": "LA Film School", "113193": "Cuesta College",
}

# Albers equal-area conic on a sphere: (standard parallel 1, 2, origin lat, central lon)
PARAMS = {"conus": (29.5, 45.5, 37.5, -96.0), "AK": (55.0, 65.0, 50.0, -154.0),
          "HI": (8.0, 18.0, 3.0, -157.0), "PR": (17.0, 19.0, 18.0, -66.5)}
W, H = 960, 620


def albers(lon, lat, p):
    f1, f2, f0, l0 = (math.radians(v) for v in p)
    n = (math.sin(f1) + math.sin(f2)) / 2
    c = math.cos(f1) ** 2 + 2 * n * math.sin(f1)
    r0 = math.sqrt(c - 2 * n * math.sin(f0)) / n
    r = math.sqrt(c - 2 * n * math.sin(math.radians(lat))) / n
    t = n * (math.radians(lon) - l0)
    return r * math.sin(t), r0 - r * math.cos(t)   # x east, y north (unit sphere)


def rings(geom):
    for poly in getattr(geom, "geoms", [geom]):
        yield list(poly.exterior.coords)
        for i in poly.interiors:
            yield list(i.coords)


class Projection:
    """Fit the lower 48 to the frame, then place each inset in a target box."""

    def __init__(self, states):
        conus = [xy for code, g in states.items() if code not in ("AK", "HI", "PR")
                 for ring in rings(g) for xy in ring]
        pts = [albers(x, y, PARAMS["conus"]) for x, y in conus]
        self.k = (W - 40) / (max(p[0] for p in pts) - min(p[0] for p in pts))
        self.x0, self.y1 = min(p[0] for p in pts), max(p[1] for p in pts)
        self.dx, self.dy = 20, 12
        # insets: (scale relative to the lower 48, target top-left corner)
        self.inset = {}
        for code, rel, corner in [("AK", 0.3, (24, 470)), ("HI", 1.0, (250, 532)), ("PR", 1.6, (836, 578))]:
            coords = [albers((x - 360 if x > 0 else x), y, PARAMS[code]) for ring in rings(states[code]) for x, y in ring]
            minx, maxy = min(c[0] for c in coords), max(c[1] for c in coords)
            self.inset[code] = (rel, minx, maxy, corner)

    def __call__(self, lon, lat, code):
        if code in self.inset:
            rel, minx, maxy, (cx, cy) = self.inset[code]
            x, y = albers((lon - 360 if lon > 0 else lon), lat, PARAMS[code])
            return cx + (x - minx) * self.k * rel, cy + (maxy - y) * self.k * rel
        x, y = albers(lon, lat, PARAMS["conus"])
        return self.dx + (x - self.x0) * self.k, self.dy + (self.y1 - y) * self.k


def path(geom, proj, code):
    out = []
    for ring in rings(geom):
        pts = [proj(x, y, code) for x, y in ring]
        d, last = [], None
        for x, y in pts:
            p = (round(x, 1), round(y, 1))
            if p != last:
                d.append(f"{p[0]:g},{p[1]:g}")
                last = p
        if len(d) > 2:
            out.append("M" + "L".join(d) + "Z")
    return "".join(out)


def strip_prefixes(text):
    return "\n".join(l for l in text.splitlines() if not l.startswith("@prefix")).strip() + "\n"


def main():
    schools, programs, states_fc = load()
    res = json.loads((OUT / "results.json").read_text(encoding="utf-8"))
    states = {f["properties"]["code"]: shape(f["geometry"]) for f in states_fc["features"]}
    # Draw only Hawaii's main islands; the Northwestern Hawaiian Islands would stretch the inset across the map.
    states["HI"] = MultiPolygon([p for p in states["HI"].geoms if p.bounds[0] > -161])
    names = {f["properties"]["code"]: f["properties"]["name"] for f in states_fc["features"]}
    proj = Projection(states)
    st_out, region_box = [], {}
    for code in sorted(states):
        d = path(states[code], proj, code)
        entry = {"code": code, "name": names[code], "region": STATE_REGION[code], "d": d, "inset": code in proj.inset}
        if entry["inset"]:
            xy = [proj(x, y, code) for ring in rings(states[code]) for x, y in ring]
            entry["box"] = [round(min(p[0] for p in xy), 1), round(min(p[1] for p in xy), 1),
                            round(max(p[0] for p in xy), 1), round(max(p[1] for p in xy), 1)]
        st_out.append(entry)
        if code in ("AK", "HI"):
            continue
        xs = [proj(x, y, code) for ring in rings(states[code]) for x, y in ring]
        b = region_box.setdefault(STATE_REGION[code], [1e9, 1e9, -1e9, -1e9])
        b[0], b[1] = min(b[0], min(p[0] for p in xs)), min(b[1], min(p[1] for p in xs))
        b[2], b[3] = max(b[2], max(p[0] for p in xs)), max(b[3], max(p[1] for p in xs))
    q3 = {p["unitid"]: p for p in res["q3"]["per_school"]}
    q4 = {p["unitid"]: p for p in res["q4"]["per_school"]}
    out = []
    for s in schools:
        x, y = proj(float(s["lon"]), float(s["lat"]), s["state"])
        schema_ttl, geo_ttl, jsonld = samples(schools, s["unitid"])
        out.append({"id": s["unitid"], "name": s["name"], "short": SHORT[s["unitid"]], "city": s["city"],
                    "state": s["state"], "county": s["county"], "lat": float(s["lat"]), "lon": float(s["lon"]),
                    "locale": s["locale"], "cat": s["locale_category"], "region": s["region_code"],
                    "x": round(x, 1), "y": round(y, 1), "online": s["fully_distance_programs"],
                    "de": q4[s["unitid"]], "poly": q3[s["unitid"]]["polygon_states"],
                    "jsonld": jsonld, "geo": strip_prefixes(geo_ttl)})
    data = {"W": W, "H": H, "states": st_out, "schools": out,
            "regions": [{"code": c, "name": n, "box": [round(v, 1) for v in region_box[c]]} for c, (n, _) in BEA.items()],
            "pairs": {k: [{"a": p["a"], "b": p["b"], "km": p["km"]} for p in v["pairs"]]
                      for k, v in res["q2"]["pairs"].items()},
            "points": res["q2"]["points"], "q1": res["q1"], "q3": {k: res["q3"][k] for k in ("agree", "no_state")},
            "q4": {k: v for k, v in res["q4"].items() if k != "per_school"}, "slip": res["slip_swapped_axes"],
            "fullres": res.get("fullres"), "sizes": res["sizes"], "engine": res["engine"]}
    VIZ.mkdir(exist_ok=True)
    page = (HERE / "viz_template.html").read_text(encoding="utf-8")
    page = page.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    (VIZ / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {VIZ / 'index.html'} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
