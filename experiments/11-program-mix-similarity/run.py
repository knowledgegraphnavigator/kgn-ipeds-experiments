"""Run the experiment: project, cluster, compare with Carnegie and the strata.

For each variant in build.VARIANTS:
  1. bipartite graph institution -> program, projected onto institution pairs
     (Jaccard or cosine),
  2. kNN graph: each school keeps its K most similar schools,
  3. Louvain communities (networkx, fixed seed), checked over 100 seeds,
  4. agreement with Carnegie 2021 basic classes, Carnegie top-level groups and
     the sample strata: adjusted Rand index (ARI), normalized mutual
     information (NMI), contingency tables and a permutation test.

Then it runs the same projection as Cypher in Kuzu and checks that every pair
matches the Python numbers.

Writes output/results.json and output/results.md. Exits 0 when all checks pass.

Usage:
    python run.py
"""

import json
import math
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import networkx as nx

from build import (GROUP_ORDER, K, MAIN, OUT, SEED, VARIANTS, bipartite, cip_titles, get, knn_graph,
                   kuzu_db, load_institutions, load_programs, similarity, threshold_graph)

HERE = Path(__file__).resolve().parent
Q = HERE / "queries"
SEEDS = range(100)  # stability check
PERMUTATIONS = 2000  # permutation test for ARI
K_RANGE = (3, 4, 5, 6, 8, 10)
ONLINE = ["484613", "449339", "433387", "183026"]  # Phoenix, APUS, WGU, SNHU

LEVEL_SHORT = {2: "cert 1-2 yr", 3: "associate's", 4: "cert 2-4 yr", 5: "bachelor's",
               6: "postbacc cert", 7: "master's", 8: "post-master's cert", 17: "doctorate (research)",
               18: "doctorate (professional)", 19: "doctorate (other)", 20: "cert <12 wk", 21: "cert 12 wk-1 yr"}


# ---------- agreement scores (written out so there is no extra dependency) ----------

def comb2(n):
    return n * (n - 1) / 2


def contingency(a, b):
    t = defaultdict(int)
    for x, y in zip(a, b):
        t[(x, y)] += 1
    return t


def ari(a, b):
    """Adjusted Rand index (Hubert and Arabie 1985). 1 = identical, about 0 = chance."""
    n = len(a)
    t = contingency(a, b)
    sum_ij = sum(comb2(v) for v in t.values())
    sum_a = sum(comb2(v) for v in Counter(a).values())
    sum_b = sum(comb2(v) for v in Counter(b).values())
    expected = sum_a * sum_b / comb2(n)
    maximum = (sum_a + sum_b) / 2
    return 1.0 if maximum == expected else (sum_ij - expected) / (maximum - expected)


def nmi(a, b):
    """Normalized mutual information, arithmetic-mean normalization (scikit-learn's default)."""
    n = len(a)
    ca, cb, t = Counter(a), Counter(b), contingency(a, b)
    h = lambda c: -sum(v / n * math.log(v / n) for v in c.values())
    mi = sum(v / n * math.log(v * n / (ca[x] * cb[y])) for (x, y), v in t.items())
    ha, hb = h(ca), h(cb)
    if ha == 0 and hb == 0:
        return 1.0
    return mi / ((ha + hb) / 2) if (ha + hb) else 0.0


# ---------- communities ----------

def louvain(g, seed):
    comms = nx.community.louvain_communities(g, weight="weight", seed=seed)
    comms = sorted((sorted(c) for c in comms), key=lambda c: (-len(c), c[0]))
    return {u: f"C{i + 1}" for i, c in enumerate(comms) for u in c}, comms


def canonical(part):
    groups = defaultdict(list)
    for u, c in part.items():
        groups[c].append(u)
    return tuple(sorted(tuple(sorted(m)) for m in groups.values()))


def modal_partition(g):
    """Run Louvain with every seed in SEEDS and keep the partition found most often.

    Ties go to the partition first reached by the lower seed. The reported seed
    is the smallest seed that produces it, so the result can be reproduced with
    one call. The rule never looks at Carnegie classes or strata.
    """
    seen, first, runs = Counter(), {}, []
    for s in SEEDS:
        p, comms = louvain(g, s)
        key = canonical(p)
        seen[key] += 1
        first.setdefault(key, (s, p, comms))
        runs.append(p)
    key = max(seen, key=lambda k: (seen[k], -first[k][0]))
    seed, part, comms = first[key]
    return seed, part, comms, seen, runs


def scores(ids, part, insts):
    lab = [part[u] for u in ids]
    out = {}
    for key, field in (("carnegie_basic", "carnegie_code"), ("carnegie_group", "group"), ("stratum", "stratum_id")):
        ref = [insts[u][field] for u in ids]
        out[key] = {"ari": round(ari(ref, lab), 4), "nmi": round(nmi(ref, lab), 4)}
    return out


def permutation_p(ids, part, insts, field, observed, rng):
    ref = [insts[u][field] for u in ids]
    lab = [part[u] for u in ids]
    hits = 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(lab)
        if ari(ref, lab) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (PERMUTATIONS + 1)


# ---------- what makes two schools look alike ----------

def feature_label(f, variant, titles, fam_titles):
    if variant == "levels":
        c, lvl = f.split("|")
        return {"code": c, "title": titles.get(c, c), "level": LEVEL_SHORT.get(int(lvl), lvl)}
    if variant == "family":
        return {"code": f, "title": fam_titles.get(f, f)}
    return {"code": f, "title": titles.get(f, f)}


def drivers(va, vb, metric, df, n=3):
    """The shared programs behind a similarity score.

    Jaccard: every shared program counts the same, so list the rarest shared
    ones first (offered by the fewest of the 45 schools): they are what makes
    the pair distinctive rather than just two schools with a business major.
    Cosine: each shared program contributes a_i*b_i/(|a||b|) and the parts
    add up to the score, so list the biggest contributors with their share.
    """
    shared = sorted(va.keys() & vb.keys())
    if metric == "jaccard":
        ranked = sorted(shared, key=lambda f: (df[f], f))
        return [{"f": f, "schools": df[f]} for f in ranked[:n]], len(shared)
    na = math.sqrt(sum(w * w for w in va.values()))
    nb = math.sqrt(sum(w * w for w in vb.values()))
    parts = {f: va[f] * vb[f] / (na * nb) for f in shared}
    total = sum(parts.values()) or 1.0
    ranked = sorted(shared, key=lambda f: (-parts[f], f))
    return [{"f": f, "schools": df[f], "share": round(parts[f] / total, 3)} for f in ranked[:n]], len(shared)


def characteristic(members, vec, ids, df, n=5):
    """Programs most over-represented in a community: share of members offering it minus share of others."""
    others = [u for u in ids if u not in members]
    feats = {f for u in members for f in vec[u]}
    def lift(f):
        inside = sum(1 for u in members if f in vec[u]) / len(members)
        outside = sum(1 for u in others if f in vec[u]) / len(others) if others else 0
        return inside - outside, inside
    ranked = sorted(feats, key=lambda f: (-lift(f)[0], f))
    return [{"f": f, "in": round(lift(f)[1], 3), "lift": round(lift(f)[0], 3)} for f in ranked[:n]]


# ---------- Cypher projection, run in Kuzu ----------

def cypher_check(rows, insts, sims):
    _, con = kuzu_db(rows, insts)
    out = {}
    for name, variant in (("projection-levels.cypher", "levels"), ("projection-cip.cypher", "presence")):
        text = (Q / name).read_text()
        res = con.execute(text)
        got = {}
        while res.has_next():
            a, b, shared, na, nb, j = res.get_next()
            got[(a, b)] = j
        want = {p: s for p, s in sims[variant].items() if s > 0}
        diff = max((abs(got[p] - want[p]) for p in want if p in got), default=0.0)
        out[variant] = {"query": name, "pairs_returned": len(got), "pairs_expected": len(want),
                        "same_pairs": set(got) == set(want), "max_abs_diff": diff,
                        "match": set(got) == set(want) and diff < 1e-12}
    return out


def main():
    t0 = time.perf_counter()
    insts, rows = load_institutions(), load_programs()
    ids = list(insts)
    titles = cip_titles()
    fam_titles = {r["cip2"]: r["family"] for r in rows}
    rng = random.Random(SEED)
    res = {"meta": {"institutions": len(ids), "program_rows": len(rows),
                    "cip_codes": len({r["cipcode"] for r in rows}),
                    "rows_zero_completions": sum(1 for r in rows if r["completions"] == 0),
                    "k": K, "rng_seed": SEED, "seeds_checked": len(SEEDS), "permutations": PERMUTATIONS,
                    "main": MAIN, "networkx": nx.__version__},
           "institutions": {u: {k: insts[u][k] for k in ("name", "short", "carnegie_code", "carnegie", "group",
                                                         "stratum_id", "stratum", "sector")} for u in ids},
           "variants": {}}
    sims, vecs = {}, {}
    nprog = Counter(r["unitid"] for r in rows)  # programs offered (CIP x award level) per school
    checks = {}
    for v, spec in VARIANTS.items():
        vec = bipartite(rows, v)
        vecs[v] = vec
        sim = similarity(vec, spec["metric"])
        sims[v] = sim
        df = Counter(f for u in ids for f in vec[u])
        g = knn_graph(ids, sim)
        seed, part, comms, seen, runs = modal_partition(g)
        checks[f"{v}: same seed, same partition"] = louvain(g, seed)[0] == part
        sc = scores(ids, part, insts)
        # stability over seeds
        per_seed = []
        for p in runs:
            lab = [p[u] for u in ids]
            per_seed.append({"ari_vs_reported": ari([part[u] for u in ids], lab),
                             "ari_carnegie_group": ari([insts[u]["group"] for u in ids], lab),
                             "communities": len(set(lab)),
                             "modularity": nx.community.modularity(g, [[u for u in ids if p[u] == c] for c in set(lab)])})
        stats = lambda key: {"min": round(min(x[key] for x in per_seed), 4),
                             "mean": round(sum(x[key] for x in per_seed) / len(per_seed), 4),
                             "max": round(max(x[key] for x in per_seed), 4)}
        stability = {"seed": seed, "distinct_partitions": len(seen),
                     "reported_partition_seeds": seen[canonical(part)],
                     "communities": dict(sorted(Counter(x["communities"] for x in per_seed).items())),
                     "ari_vs_reported": stats("ari_vs_reported"),
                     "ari_carnegie_group": stats("ari_carnegie_group"),
                     "modularity": stats("modularity")}
        # sensitivity to k and to a similarity threshold instead of kNN
        sens = {}
        for k in K_RANGE:
            _, pk, _, _, _ = modal_partition(knn_graph(ids, sim, k))
            sens[f"knn{k}"] = {"communities": len(set(pk.values())), **scores(ids, pk, insts)}
        vals = sorted(sim.values())
        for q in (0.9, 0.95):
            t = vals[int(q * len(vals))]
            gt = threshold_graph(ids, sim, t)
            _, pt, _, _, _ = modal_partition(gt)
            sens[f"top{round((1 - q) * 100)}pct"] = {"threshold": round(t, 4), "edges": gt.number_of_edges(),
                                                     "isolated": nx.number_of_isolates(gt),
                                                     "communities": len(set(pt.values())), **scores(ids, pt, insts)}
        # neighbors and what drives them
        neighbors = {}
        for a in ids:
            ranked = sorted((b for b in ids if b != a), key=lambda b: (-get(sim, a, b), b))
            neighbors[a] = []
            for b in ranked[:3]:
                d, nshared = drivers(vec[a], vec[b], spec["metric"], df)
                neighbors[a].append({"u": b, "sim": round(get(sim, a, b), 4), "shared": nshared, "drivers": d})
        # why each school sits where it does: its most similar school inside its own community
        anchors = {}
        for a in ids:
            mates = [b for b in ids if b != a and part[b] == part[a]]
            if mates:
                b = min(mates, key=lambda b: (-get(sim, a, b), b))
                d, nshared = drivers(vec[a], vec[b], spec["metric"], df)
                anchors[a] = {"u": b, "sim": round(get(sim, a, b), 4), "shared": nshared, "drivers": d}
        communities = []
        for i, members in enumerate(comms):
            cid = f"C{i + 1}"
            gc = Counter(insts[u]["group"] for u in members)
            top_group, top_n = sorted(gc.items(), key=lambda x: (-x[1], GROUP_ORDER.index(x[0])))[0]
            sizes = sorted(nprog[u] for u in members)
            communities.append({"id": cid, "size": len(members), "members": members,
                                "median_programs": sizes[len(sizes) // 2] if len(sizes) % 2 else
                                (sizes[len(sizes) // 2 - 1] + sizes[len(sizes) // 2]) / 2,
                                "groups": {g_: gc[g_] for g_ in GROUP_ORDER if gc[g_]},
                                "plurality": top_group, "plurality_n": top_n,
                                "characteristic": characteristic(members, vec, ids, df)})
        plural = {c["id"]: c["plurality"] for c in communities}
        outliers = [u for u in ids if insts[u]["group"] != plural[part[u]]]
        weakest = sorted(ids, key=lambda u: (neighbors[u][0]["sim"], u))[:6]
        res["variants"][v] = {
            "label": spec["label"], "short": spec["short"], "metric": spec["metric"],
            "bipartite": {"features": len(df), "edges": sum(len(x) for x in vec.values())},
            "graph": {"nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
                      "components": nx.number_connected_components(g),
                      "modularity": round(nx.community.modularity(g, comms), 4)},
            "edges": [[a, b, round(d["weight"], 4)] for a, b, d in sorted(g.edges(data=True))],
            "partition": part, "communities": communities, "scores": sc, "stability": stability,
            "sensitivity": sens, "neighbors": neighbors, "anchors": anchors, "outside_plurality": outliers,
            "weakest_top_neighbor": weakest,
            "online": {f"{a}|{b}": round(get(sim, a, b), 4) for i, a in enumerate(ONLINE) for b in ONLINE[i + 1:]},
            "online_drivers": {f"{a}|{b}": dict(zip(("drivers", "shared"), drivers(vec[a], vec[b], spec["metric"], df)))
                               for i, a in enumerate(ONLINE) for b in ONLINE[i + 1:]},
            "online_rank": {a: {b: 1 + sorted((x for x in ids if x != a), key=lambda x: (-get(sim, a, x), x)).index(b)
                                for b in ONLINE if b != a} for a in ONLINE},
        }
        if v == MAIN:
            res["variants"][v]["permutation_p"] = {
                key: round(permutation_p(ids, part, insts, field, sc[key]["ari"], rng), 4)
                for key, field in (("carnegie_basic", "carnegie_code"), ("carnegie_group", "group"),
                                   ("stratum", "stratum_id"))}
        if spec["metric"] == "jaccard":
            res["variants"][v]["portfolio_size"] = {u: len(vec[u]) for u in ids}
    res["programs_offered"] = {u: nprog[u] for u in ids}
    # labels for every feature mentioned
    used = set()
    for v, r in res["variants"].items():
        for a in ids:
            for nb in r["neighbors"][a] + ([r["anchors"][a]] if a in r["anchors"] else []):
                used.update((v, d["f"]) for d in nb["drivers"])
        for c in r["communities"]:
            used.update((v, d["f"]) for d in c["characteristic"])
        for x in r["online_drivers"].values():
            used.update((v, d["f"]) for d in x["drivers"])
    res["features"] = {f"{v}:{f}": feature_label(f, v, titles, fam_titles) for v, f in sorted(used)}
    # Cypher in Kuzu
    res["cypher"] = cypher_check(rows, insts, sims)
    for v, c in res["cypher"].items():
        checks[f"Cypher projection matches Python ({v})"] = c["match"]
    checks["ARI of a partition with itself is 1"] = ari(ids, ids) == 1.0
    checks["NMI of a partition with itself is 1"] = abs(nmi([insts[u]["group"] for u in ids],
                                                            [insts[u]["group"] for u in ids]) - 1) < 1e-12
    res["checks"] = checks
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (OUT / "results.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    print(f"Done in {time.perf_counter() - t0:.1f} s")
    return all(checks.values())


def flab(res, v, f):
    x = res["features"][f"{v}:{f}"]
    return f"{x['title']} ({x['code']}" + (f", {x['level']})" if "level" in x else ")")


def report(res):
    I = res["institutions"]
    m = res["meta"]
    L = ["# Results: do program portfolios recover the Carnegie classes?", "",
         f"{m['institutions']} institutions, {m['program_rows']:,} program rows (UNITID x CIP x award level), "
         f"{m['cip_codes']:,} distinct 6-digit CIP codes. {m['rows_zero_completions']:,} rows are programs with no "
         f"completers in 2023-24; they count as offered but carry no completions weight.", "",
         f"kNN graph with k = {m['k']}; Louvain (networkx {m['networkx']}, resolution 1) run with seeds 0-{m['seeds_checked'] - 1}; "
         "the reported partition is the one found most often, reproduced by the seed shown. "
         f"Main variant: `{m['main']}`.", "",
         "## Agreement with the reference groupings", "",
         "| Variant | Seed | Communities | Modularity | ARI Carnegie basic | NMI basic | ARI Carnegie group | NMI group | ARI strata | NMI strata |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for v, r in res["variants"].items():
        s = r["scores"]
        L.append(f"| {r['label']} | {r['stability']['seed']} | {len(r['communities'])} | {r['graph']['modularity']:.3f} | "
                 f"{s['carnegie_basic']['ari']:.3f} | {s['carnegie_basic']['nmi']:.3f} | "
                 f"{s['carnegie_group']['ari']:.3f} | {s['carnegie_group']['nmi']:.3f} | "
                 f"{s['stratum']['ari']:.3f} | {s['stratum']['nmi']:.3f} |")
    mv = res["variants"][m["main"]]
    L += ["", f"Permutation test, main variant ({m['permutations']:,} shuffles of the community labels): "
          + ", ".join(f"{k} p = {p}" for k, p in mv["permutation_p"].items()) + ".", "",
          "## Stability across seeds", "",
          "| Variant | Distinct partitions | Seeds giving the reported one | Communities (seeds) | ARI vs reported (min/mean/max) | ARI Carnegie group (min/mean/max) |",
          "|---|---|---|---|---|---|"]
    for v, r in res["variants"].items():
        st = r["stability"]
        a, b = st["ari_vs_reported"], st["ari_carnegie_group"]
        L.append(f"| {r['short']} | {st['distinct_partitions']} | {st['reported_partition_seeds']} | "
                 + ", ".join(f"{k}: {n}" for k, n in st["communities"].items())
                 + f" | {a['min']:.3f} / {a['mean']:.3f} / {a['max']:.3f} | {b['min']:.3f} / {b['mean']:.3f} / {b['max']:.3f} |")
    L += ["", "## Sensitivity to the graph construction (ARI with Carnegie group)", "",
          "| Variant | " + " | ".join(mv["sensitivity"]) + " |", "|---|" + "---|" * len(mv["sensitivity"])]
    for v, r in res["variants"].items():
        L.append(f"| {r['short']} | " + " | ".join(f"{x['carnegie_group']['ari']:.3f} ({x['communities']})"
                                                   for x in r["sensitivity"].values()) + " |")
    L += ["", "Cells: ARI (number of communities), modal partition over the same seeds. `topNpct` keeps the top N% of all 990 pairs by similarity "
          "instead of a kNN graph; isolated schools become singleton communities."]
    for v, r in res["variants"].items():
        L += ["", f"## Communities: {r['label']}", "",
              f"Graph: {r['graph']['nodes']} nodes, {r['graph']['edges']} edges, {r['graph']['components']} component(s).", "",
              "| Community | Size | " + " | ".join(GROUP_ORDER) + " |", "|---|---|" + "---|" * len(GROUP_ORDER)]
        for c in r["communities"]:
            L.append(f"| {c['id']} | {c['size']} | " + " | ".join(str(c["groups"].get(g, "")) for g in GROUP_ORDER) + " |")
        L.append("")
        for c in r["communities"]:
            L.append(f"- **{c['id']}** ({c['plurality']} plurality; median {c['median_programs']:g} programs offered, CIP x level): " + ", ".join(I[u]["short"] for u in c["members"]))
            L.append("  - Characteristic programs: " + "; ".join(
                f"{flab(res, v, d['f'])} {round(d['in'] * 100)}% of members" for d in c["characteristic"][:3]))
        L += ["", "Outside their community's plurality Carnegie group (closest school inside the community, similarity): "
              + ", ".join(f"{I[u]['short']} ({I[u]['group']}, in {r['partition'][u]}; {I[r['anchors'][u]['u']]['short']} "
                          f"{r['anchors'][u]['sim']:.3f})" for u in r["outside_plurality"]) + ".",
              "", "Weakest nearest neighbor: " + ", ".join(
                  f"{I[u]['short']} -> {I[r['neighbors'][u][0]['u']]['short']} {r['neighbors'][u][0]['sim']:.3f}"
                  for u in r["weakest_top_neighbor"]) + ".", "",
              "Online institutions, pairwise similarity (shared programs; top drivers):", ""]
        for k, s_ in r["online"].items():
            a, b = k.split("|")
            od = r["online_drivers"][k]
            L.append(f"- {I[a]['short']} - {I[b]['short']}: {s_:.3f} ({od['shared']} shared; "
                     + "; ".join(flab(res, v, d["f"]) + (f" {round(d['share'] * 100)}% of score" if "share" in d else f" [{d['schools']} schools]")
                                 for d in od["drivers"]) + ")")
    L += ["", f"## Nearest neighbors, main variant ({mv['label']})", "",
          "| School | Carnegie group | Community | Nearest | Similarity | Shared | Rarest shared programs (schools offering) |",
          "|---|---|---|---|---|---|---|"]
    for u in res["institutions"]:
        nb = mv["neighbors"][u][0]
        L.append(f"| {I[u]['short']} | {I[u]['group']} | {mv['partition'][u]} | {I[nb['u']]['short']} | {nb['sim']:.3f} | "
                 f"{nb['shared']} | " + "; ".join(f"{flab(res, m['main'], d['f'])} ({d['schools']})" for d in nb["drivers"][:3]) + " |")
    L += ["", "## Cypher projection in Kuzu", ""]
    for v, c in res["cypher"].items():
        L.append(f"- `{c['query']}` ({v}): {c['pairs_returned']} pairs returned, {c['pairs_expected']} expected, "
                 f"max difference {c['max_abs_diff']:.1e}: {'match' if c['match'] else 'MISMATCH'}")
    L += ["", "## Checks", ""] + [f"- {k}: {'pass' if ok else 'FAIL'}" for k, ok in res["checks"].items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
