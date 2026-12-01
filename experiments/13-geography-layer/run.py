"""Run the spatial questions on the graph and check them against the CSVs.

  Q1  rural and town institutions that offer fully online programs (attributes only)
  Q2  institutions within N km of each other, and of a point (geof:distance),
      plus the same point question with schema.org coordinates and a lat/lon box
  Q3  which state polygon, and which BEA region polygon, contains each campus
      (geof:sfWithin), compared with the CSV state and region columns
  Q4  out-of-state share of exclusively-distance students, by home BEA region
  Slip: the same graph with WKT written latitude first

Engine: rdflib's SPARQL 1.1 engine with four GeoSPARQL functions registered from
geof.py (a subset backed by shapely and pyproj, not a conformant GeoSPARQL engine).
Every SPARQL answer is checked against the same answer computed in plain Python
from the CSVs (distances with pyproj, containment with shapely). Exit 0 = all agree.

Usage:
    python run.py
"""

import json
import math
import sys
import time
from pathlib import Path

import pyproj
import rdflib
import shapely
from pyproj import Geod
from shapely.geometry import Point, shape

import geof
from build import BEA, OUT, STATE_REGION, build, load, model_graphs

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"

PAIR_KM = [10, 25, 50, 100]
POINT_KM = [10, 25, 50, 100, 150, 300]
POINTS = [("Times Square, New York", 40.7580, -73.9855),
          ("Los Angeles City Hall", 34.0537, -118.2428)]
GEOD = Geod(ellps="WGS84")


def query(g, name, **params):
    text = (Q / f"{name}.rq").read_text(encoding="utf-8")
    for k, v in params.items():
        text = text.replace("{{" + k + "}}", str(v))
    return list(g.query(text))


def val(x):
    if x is None:
        return None
    v = x.toPython()
    return float(v) if hasattr(v, "as_integer_ratio") and not isinstance(v, (int, bool)) else v


def uid(iri):
    return str(iri).rstrip("/").split("/")[-1]


def km(a, b):
    return GEOD.inv(float(a["lon"]), float(a["lat"]), float(b["lon"]), float(b["lat"]))[2] / 1000


def bbox(lat, lon, radius):
    dlat = radius / 111.32
    dlon = radius / (111.32 * math.cos(math.radians(lat)))
    return {"LAT_MIN": round(lat - dlat, 6), "LAT_MAX": round(lat + dlat, 6),
            "LON_MIN": round(lon - dlon, 6), "LON_MAX": round(lon + dlon, 6)}


def q1(g, schools):
    got = [{"unitid": uid(r.school), "name": str(r.name), "locale": str(r.locale),
            "fully_online_programs": int(r.fullyOnlinePrograms)} for r in query(g, "q1-rural-town-online")]
    rural_town = [s for s in schools if s["locale_code"] >= 31]
    truth = sorted(({"unitid": s["unitid"], "name": s["name"], "locale": s["locale"],
                     "fully_online_programs": s["fully_distance_programs"]}
                    for s in rural_town if s["fully_distance_programs"] > 0),
                   key=lambda x: (x["locale"], x["name"]))
    return {"answer": got, "ok": sorted(got, key=lambda x: x["unitid"]) == sorted(truth, key=lambda x: x["unitid"]),
            "rural_town_all": [{"unitid": s["unitid"], "name": s["name"], "locale": s["locale"],
                                "fully_online_programs": s["fully_distance_programs"]} for s in rural_town],
            "rural": sum(s["locale_category"] == "Rural" for s in schools),
            "town": sum(s["locale_category"] == "Town" for s in schools)}


def q2(g, schools):
    by = {s["unitid"]: s for s in schools}
    out = {"pairs": {}, "points": [], "ok": True}
    for n in PAIR_KM:
        rows = query(g, "q2a-pairs-within", KM=n)
        got = sorted((tuple(sorted((uid(r.a), uid(r.b)))), round(float(r.km), 3)) for r in rows)
        truth = sorted((tuple(sorted((a["unitid"], b["unitid"]))), round(km(a, b), 3))
                       for i, a in enumerate(schools) for b in schools[i + 1:] if km(a, b) <= n)
        ok = got == truth
        out["ok"] &= ok
        out["pairs"][str(n)] = {"ok": ok, "pairs": [{"a": a, "b": b, "km": d, "names": [by[a]["name"], by[b]["name"]]}
                                                    for (a, b), d in sorted(got, key=lambda x: x[1])]}
    for label, lat, lon in POINTS:
        here = {"lat": lat, "lon": lon}
        for n in POINT_KM:
            got = sorted((uid(r.school), round(float(r.km), 3)) for r in query(g, "q2b-near-point", KM=n, LAT=lat, LON=lon))
            truth = sorted((s["unitid"], round(km(here, s), 3)) for s in schools if km(here, s) <= n)
            box = sorted(uid(r.school) for r in query(g, "q2c-near-point-schema-bbox", **bbox(lat, lon, n)))
            within = {u for u, _ in got}
            ok = got == truth
            out["ok"] &= ok
            out["points"].append({
                "point": label, "lat": lat, "lon": lon, "km": n, "ok": ok,
                "geosparql": [{"unitid": u, "name": by[u]["name"], "km": d} for u, d in sorted(got, key=lambda x: x[1])],
                "bbox": box,
                "bbox_extra": [{"unitid": u, "name": by[u]["name"], "km": round(km(here, by[u]), 3)}
                               for u in box if u not in within],
                "bbox_missed": sorted(within - set(box))})
    return out


def q3(g, schools, states):
    polys = {f["properties"]["code"]: shape(f["geometry"]) for f in states["features"]}
    rows = query(g, "q3-state-containment")
    got = {}
    for r in rows:
        got.setdefault(uid(r.school), set())
        if r.state is not None:
            got[uid(r.school)].add(str(r.state))
    truth = {s["unitid"]: {c for c, p in polys.items() if p.covers(Point(float(s["lon"]), float(s["lat"])))}
             for s in schools}
    per = []
    for s in schools:
        found = sorted(got[s["unitid"]])
        per.append({"unitid": s["unitid"], "name": s["name"], "csv_state": s["state"], "polygon_states": found,
                    "agrees": found == [s["state"]]})
    regions = {}
    for r in query(g, "q3b-region-containment"):
        regions.setdefault(uid(r.school), {"ipeds": int(uid(r.ipedsRegion)), "found": set()})
        if r.region is not None:
            regions[uid(r.school)]["found"].add(int(uid(r.region)))
    reg = [{"unitid": u, "ipeds_region": v["ipeds"], "polygon_regions": sorted(v["found"]),
            "agrees": sorted(v["found"]) == [v["ipeds"]]} for u, v in regions.items()]
    return {"ok": got == truth, "per_school": per, "agree": sum(p["agrees"] for p in per),
            "no_state": [p["name"] for p in per if not p["polygon_states"]],
            "several_states": [p["name"] for p in per if len(p["polygon_states"]) > 1],
            "other_state": [p["name"] for p in per if p["polygon_states"] and s_mismatch(p)],
            "regions": {"agree": sum(r["agrees"] for r in reg), "rows": sorted(reg, key=lambda r: r["unitid"]),
                        "no_region": [r["unitid"] for r in reg if not r["polygon_regions"]]}}


def s_mismatch(p):
    return p["csv_state"] not in p["polygon_states"]


def q4(g, schools):
    rows = query(g, "q4-out-of-state-by-region")
    got = [{"region_code": int(uid(r.region)), "region": str(r.regionName), "schools": int(r.schools),
            "exclusive": int(r.exclusive), "in_state": int(r.inState), "out_of_state": int(r.outOfState),
            "out_share_pct": round(100 * float(r.outShare), 1)} for r in rows]
    agg = {}
    for s in schools:
        if s["de_in_state"] is None or s["de_out_of_state"] is None or s["de_in_state"] + s["de_out_of_state"] == 0:
            continue
        a = agg.setdefault(s["region_code"], {"schools": 0, "exclusive": 0, "in_state": 0, "out_of_state": 0})
        a["schools"] += 1
        a["exclusive"] += s["de_exclusive"]
        a["in_state"] += s["de_in_state"]
        a["out_of_state"] += s["de_out_of_state"]
    truth = sorted(({"region_code": c, "region": BEA[c][0], **a,
                     "out_share_pct": round(100 * a["out_of_state"] / (a["in_state"] + a["out_of_state"]), 1)}
                    for c, a in agg.items()), key=lambda x: x["region_code"])
    ok = sorted(got, key=lambda x: x["region_code"]) == truth
    per = []
    for s in schools:
        if s["de_in_state"] is None or s["de_out_of_state"] is None or s["de_in_state"] + s["de_out_of_state"] == 0:
            per.append({"unitid": s["unitid"], "out_share_pct": None, "exclusive": s["de_exclusive"]})
            continue
        per.append({"unitid": s["unitid"], "exclusive": s["de_exclusive"], "in_state": s["de_in_state"],
                    "out_of_state": s["de_out_of_state"],
                    "out_share_pct": round(100 * s["de_out_of_state"] / (s["de_in_state"] + s["de_out_of_state"]), 1)})
    counted = [s for s in schools if s["de_in_state"] is not None and s["de_out_of_state"] is not None
               and s["de_in_state"] + s["de_out_of_state"] > 0]
    top4 = sorted(counted, key=lambda s: -s["de_out_of_state"])[:4]
    tot_in = sum(s["de_in_state"] for s in counted)
    tot_out = sum(s["de_out_of_state"] for s in counted)
    rest_in = tot_in - sum(s["de_in_state"] for s in top4)
    rest_out = tot_out - sum(s["de_out_of_state"] for s in top4)
    shares = sorted(p["out_share_pct"] for p in per if p["out_share_pct"] is not None)
    mid = len(shares) // 2
    median = shares[mid] if len(shares) % 2 else round((shares[mid - 1] + shares[mid]) / 2, 2)
    return {"ok": ok, "regions": got, "per_school": per, "schools_counted": len(counted),
            "schools_left_out": [s["name"] for s in schools if s not in counted],
            "overall_out_share_pct": round(100 * tot_out / (tot_in + tot_out), 1),
            "top4_out_of_state": [{"unitid": s["unitid"], "name": s["name"], "out_of_state": s["de_out_of_state"]}
                                  for s in top4],
            "top4_share_of_all_out_of_state_pct": round(100 * (tot_out - rest_out) / tot_out, 1),
            "without_top4_out_share_pct": round(100 * rest_out / (rest_in + rest_out), 1),
            "median_school_out_share_pct": median}


def slip(schools, programs, states):
    """WKT written latitude first: the most common GeoSPARQL mistake."""
    g = build(schools, programs, states, swap=True)
    rows = query(g, "q3-state-containment")
    in_state = sum(1 for r in rows if r.state is not None)
    in_csv = sum(1 for r in rows if r.state is not None and str(r.state) == str(r.csvState))
    pairs = {tuple(sorted((uid(r.a), uid(r.b)))) for r in query(g, "q2a-pairs-within", KM=50)}
    by = {s["unitid"]: s for s in schools}
    true_pairs = {tuple(sorted((a["unitid"], b["unitid"]))) for i, a in enumerate(schools)
                  for b in schools[i + 1:] if km(a, b) <= 50}
    near = len(query(g, "q2b-near-point", KM=25, LAT=POINTS[0][1], LON=POINTS[0][2]))
    bad_lat = sum(1 for s in schools if not -90 <= float(s["lon"]) <= 90)
    return {"points_in_some_state": in_state, "points_in_csv_state": in_csv, "pairs_within_50km": len(pairs),
            "pairs_within_50km_also_true": len(pairs & true_pairs), "pairs_within_50km_true": len(true_pairs),
            "pairs_within_50km_missing": len(true_pairs - pairs),
            "pairs_within_50km_spurious": sorted(" / ".join(by[u]["name"] for u in p) + f" ({km(by[p[0]], by[p[1]]):.1f} km)"
                                                 for p in pairs - true_pairs),
            "near_times_square_25km": near, "latitude_out_of_range": bad_lat}


def main():
    t0 = time.perf_counter()
    funcs = geof.register()
    schools, programs, states = load()
    g = build(schools, programs, states)
    sg, gg = model_graphs(schools, states)
    t_build = time.perf_counter() - t0
    res = {"engine": {"rdflib": rdflib.__version__, "shapely": shapely.__version__, "pyproj": pyproj.__version__,
                      "functions": funcs},
           "sizes": {"full_graph_triples": len(g), "schema_layer_triples": len(sg), "geosparql_layer_triples": len(gg),
                     "institutions": len(schools), "programs": len(programs), "state_features": len(states["features"]),
                     "region_features": len(BEA)},
           "locales": {}, "q1": q1(g, schools), "q2": q2(g, schools), "q3": q3(g, schools, states),
           "q4": q4(g, schools), "slip_swapped_axes": slip(schools, programs, states)}
    for s in schools:
        res["locales"][s["locale_category"]] = res["locales"].get(s["locale_category"], 0) + 1
    fr = OUT / "states-fullres-check.json"
    if fr.exists():
        f = json.loads(fr.read_text())
        res["fullres"] = {k: f[k] for k in ("source", "tolerance_deg", "vertices_full", "vertices_simplified",
                                            "bytes_full", "bytes_simplified", "agree_full", "agree_simplified",
                                            "institutions")}
        res["fullres"]["disagreements"] = [p for p in f["points"]
                                           if p["full"] != [p["csv_state"]] or p["simplified"] != [p["csv_state"]]]
    res["seconds"] = round(time.perf_counter() - t0, 1)
    res["seconds_build"] = round(t_build, 1)
    ok = all(res[k]["ok"] for k in ("q1", "q2", "q3", "q4"))
    res["all_checks_pass"] = ok
    timing = {"seconds": res.pop("seconds"), "seconds_build": res.pop("seconds_build")}
    (OUT / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    report = write_report(res, schools)
    print(report)
    print(f"Ran in {timing['seconds']} s (graph build {timing['seconds_build']} s).")
    return ok


def write_report(res, schools):
    by = {s["unitid"]: s for s in schools}
    yes = lambda b: "✓" if b else "✗"
    L = ["# Results: putting the graph on a map", "",
         f"Engine: rdflib {res['engine']['rdflib']} SPARQL with custom GeoSPARQL functions "
         f"({', '.join('geof:' + f for f in res['engine']['functions'])}) backed by shapely "
         f"{res['engine']['shapely']} and pyproj {res['engine']['pyproj']}. Each SPARQL answer is checked "
         "against plain Python over the CSVs.", "",
         f"Graph: {res['sizes']['full_graph_triples']:,} triples. Location layers alone: schema.org "
         f"{res['sizes']['schema_layer_triples']:,} triples (45 campuses, with addresses, counties, locale and region "
         f"codes); GeoSPARQL {res['sizes']['geosparql_layer_triples']:,} triples (45 points, "
         f"{res['sizes']['state_features']} state polygons, {res['sizes']['region_features']} region polygons).", "",
         "Locale mix: " + ", ".join(f"{k} {v}" for k, v in sorted(res["locales"].items())) + ".", "",
         f"## Q1. Rural and town institutions with fully online programs {yes(res['q1']['ok'])}", "",
         f"{res['q1']['rural']} rural and {res['q1']['town']} town institutions in the sample.", "",
         "| Institution | Locale | Programs offered fully online |", "|---|---|---|"]
    for r in res["q1"]["rural_town_all"]:
        L.append(f"| {r['name']} | {r['locale']} | {r['fully_online_programs']:,} |")
    L += ["", f"## Q2. Within N km {yes(res['q2']['ok'])}", "", "| N | Pairs within N km |", "|---|---|"]
    for n, v in res["q2"]["pairs"].items():
        L.append(f"| {n} km | {len(v['pairs'])} |")
    L += ["", "Pairs within 25 km:", ""]
    for p in res["q2"]["pairs"]["25"]["pairs"]:
        L.append(f"- {p['names'][0]} / {p['names'][1]}: {p['km']:.1f} km")
    L += ["", "| Point | N | GeoSPARQL (geodesic) | schema.org lat/lon box | Box extras |", "|---|---|---|---|---|"]
    for p in res["q2"]["points"]:
        extra = "; ".join(f"{e['name']} ({e['km']:.1f} km)" for e in p["bbox_extra"]) or "none"
        L.append(f"| {p['point']} | {p['km']} km | {len(p['geosparql'])} | {len(p['bbox'])} | {extra} |")
    q3 = res["q3"]
    L += ["", f"## Q3. Which state contains each campus? {yes(q3['ok'])}", "",
          f"Committed simplified polygons: {q3['agree']} of {len(q3['per_school'])} points fall in the state the CSV "
          f"names. In no state: {', '.join(q3['no_state']) or 'none'}. In more than one: "
          f"{', '.join(q3['several_states']) or 'none'}. In a different state: {', '.join(q3['other_state']) or 'none'}.",
          "", f"BEA region polygons: {q3['regions']['agree']} of {len(q3['regions']['rows'])} points fall in the "
          f"region IPEDS assigns. In no region: "
          f"{', '.join(by[u]['name'] for u in q3['regions']['no_region']) or 'none'}."]
    if "fullres" in res:
        f = res["fullres"]
        L += ["", f"Full-resolution Natural Earth polygons (from fetch_states.py): {f['agree_full']} of "
              f"{f['institutions']} agree; simplified ({f['tolerance_deg']} degree tolerance, "
              f"{f['vertices_full']:,} -> {f['vertices_simplified']:,} vertices, "
              f"{f['bytes_full']:,} -> {f['bytes_simplified']:,} bytes): {f['agree_simplified']} of {f['institutions']}."]
    q4 = res["q4"]
    L += ["", f"## Q4. Out-of-state share of exclusively-distance students, by home region {yes(q4['ok'])}", "",
          f"{q4['schools_counted']} institutions report in-state or out-of-state counts. Left out (no exclusively-"
          f"distance students or no breakdown): {', '.join(q4['schools_left_out'])}.", "",
          "| Region | Schools | Exclusively distance | In state | Other US state | Out-of-state share |",
          "|---|---|---|---|---|---|"]
    for r in q4["regions"]:
        L.append(f"| {r['region']} | {r['schools']} | {r['exclusive']:,} | {r['in_state']:,} | {r['out_of_state']:,} | "
                 f"{r['out_share_pct']}% |")
    L += ["", f"All counted schools: {q4['overall_out_share_pct']}% out of state. The four largest out-of-state "
          f"enrollments ({', '.join(t['name'] for t in q4['top4_out_of_state'])}) account for "
          f"{q4['top4_share_of_all_out_of_state_pct']}% of all out-of-state exclusively-distance students. Without "
          f"them: {q4['without_top4_out_share_pct']}%. Median school: {q4['median_school_out_share_pct']}%."]
    s = res["slip_swapped_axes"]
    L += ["", "## Slip: WKT written latitude first", "",
          f"Points inside some state polygon: {s['points_in_some_state']} of 45 (in the CSV state: "
          f"{s['points_in_csv_state']}). Pairs within 50 km: {s['pairs_within_50km']} instead of {s['pairs_within_50km_true']} "
          f"({s['pairs_within_50km_also_true']} of them correct, {s['pairs_within_50km_missing']} missing; wrongly included, with true "
          f"distance: {'; '.join(s['pairs_within_50km_spurious'])}). Within 25 km of Times Square: "
          f"{s['near_times_square_25km']}. Swapped points with an impossible latitude: {s['latitude_out_of_range']} of 45 "
          "(geof:distance raises an error for these, which SPARQL treats as unbound, so no error reaches the user).", ""]
    report = "\n".join(L)
    (OUT / "results.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
