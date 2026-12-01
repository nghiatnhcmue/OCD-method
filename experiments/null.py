# Pha II trên đồ thị null (Bảng 2): lõi và phủ Pha I v3 lấy từ mạng gốc, 20 đồ thị sinh từ CCM đã khớp (xi ~ Gamma),
# CCM khớp lại trên từng đồ thị null. Mọi mức thuộc được thêm trên đồ thị null đều sai.
from __future__ import annotations

import argparse
import sys

import numpy as np

import settings as S
from bench import datasets, jobs
from experiments import trees

OUT = S.RESULTS / "null"
NETS = (("test2", "lfrw_n1000_mut0.3_muw0.3_on0_omx_seed1"), ("test2_n5000", "lfrw_n5000_mut0.3_muw0.3_on0_omx_seed1"),
        ("test3", "collins2007"), ("test1", "KT1_997000100_INJ"))
METHODS = ("normal", "cpoisson")
FAMILIES = ("node_all", "node", "global")
ALPHAS = (0.001, 0.01, 0.05, 0.1)
QS = (0.001, 0.01, 0.05, 0.1)
REPS = 20
SEED = 42


def path(dataset, net_id, r):
    return OUT / dataset / net_id / ("rep%02d.json" % int(r))


def null_graph(model, rng):
    import networkx as nx
    n = len(model.nodes)
    edges = []
    for i in range(n - 1):
        j = np.arange(i + 1, n)
        p = np.minimum(1.0, model.d[i] * model.d[j] / model.dT)
        hit = rng.random(j.size) < p
        if not hit.any():
            continue
        jj = j[hit]
        f = model.s[i] * model.s[jj] / model.sT / p[hit]
        z = rng.gamma(1.0 / model.kappa, model.kappa, size=jj.size) if model.kappa > 0 else np.ones(jj.size)
        edges += [(model.nodes[i], model.nodes[k], w) for k, w in zip(jj, f * z)]
    h = nx.Graph()
    h.add_nodes_from(model.nodes)
    h.add_weighted_edges_from(edges)
    return h


def run_one(dataset, net_id, r):
    S.preload_native_libs()
    import dotccm
    from dotccm import cpoisson
    from dotccm.ccm import CCM
    r = int(r)
    tree = trees.load(dataset, net_id)
    cover = [set(c) for c in tree["variants"]["on"]["pre_cover"]]
    cores = [set(c) for c in tree["variants"]["on"]["cores"]]
    g = dotccm.canonical_graph(datasets.load(dataset, net_id)[0])
    model0 = CCM(g)
    t0 = jobs.clock()
    h = dotccm.canonical_graph(null_graph(model0, np.random.default_rng(SEED + r)))
    model = CCM(h)
    member = np.zeros((len(model.nodes), len(cores)), dtype=bool)
    for c, com in enumerate(cover):
        for u in com:
            member[model.idx[u], c] = True
    rec = {"dataset": dataset, "net_id": net_id, "status": "ok", "rep": r, "seed": SEED + r, "n_nodes": len(model0.nodes),
           "n_cores": len(cores), "n_edges": h.number_of_edges(), "kappa": model.kappa, "rates": {}, "adds": {},
           "nodes_with_adds": {}, "seconds": {}, "clock": "CLOCK_MONOTONIC_RAW"}
    for m in METHODS:
        t1 = jobs.clock()
        P, T, E, in_core, _ = dotccm.phase_two_pvalues(h, cores, {"phase2_pvalue": m, "phase2_xi": "gamma"}, model)
        rec["seconds"][m] = jobs.clock() - t1
        pf = P[~in_core]
        rec["n_family_pairs"] = int(pf.size)
        rec["rates"][m] = {str(a): float((pf <= a).mean()) for a in ALPHAS}
        for family in FAMILIES:
            for q in QS:
                acc = cpoisson.accept(P, E, in_core, family, q) & ~member
                key = "%s_%s" % (family, q)
                rec["adds"].setdefault(m, {})[key] = int(acc.sum())
                rec["nodes_with_adds"].setdefault(m, {})[key] = int(acc.any(axis=1).sum())
    rec["seconds"]["total"] = jobs.clock() - t0
    S.check_local_modules()
    jobs.write_json(path(dataset, net_id, r), rec)
    print("[DONE] %s %s rep %d cp_node_0.05=%d %.0fs" % (dataset, net_id, r, rec["adds"]["cpoisson"]["node_0.05"],
                                                       rec["seconds"]["total"]))


def load(dataset, net_id):
    return [x for p in sorted((OUT / dataset / net_id).glob("rep*.json")) if (x := jobs.read_ok(p))]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args(argv)
    todo = [(ds, n, r) for ds, n in NETS for r in range(a.reps)]
    todo = [j for j in todo if a.rerun or not jobs.read_ok(path(*j))]
    todo.sort(key=lambda j: (j[0] != datasets.LARGE, j[2]))
    jobs.run("experiments.null", todo, workers=a.workers, name="null",
             log_of=lambda j: S.LOGS / "null" / j[0] / j[1] / ("rep%02d.log" % int(j[2])))


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
