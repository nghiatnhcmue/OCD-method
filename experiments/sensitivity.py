# Độ nhạy sau khi đã khóa cấu hình, không dùng để chọn lại (khối dưới Bảng 5):
#   q: thêm q = 0,1 cho Pha II theo đỉnh và toàn cục;
#   phase1: đổi đúng một tham số chọn tập / dựng phủ của Pha I (hệ số độ cao gốc, tau, m), Pha II như v3.
from __future__ import annotations

import argparse
import hashlib
import json
import sys

import numpy as np

import settings as S
from bench import datasets, jobs
from experiments import phase2, trees

OUT = S.RESULTS / "sensitivity"
KINDS = ("q", "phase1")
SETS = datasets.TUNE + datasets.LOCKED + datasets.MAIN + (datasets.LARGE,)
Q_CONFIGS = [("cp_node_0.05", "node", 0.05), ("cp_node_0.1", "node", 0.1), ("cp_global_0.1", "global", 0.1)]
BASE = {"root_factor": 1.05, "tau_m": 0.3, "min_comm_size": 5}
PHASE1_VARIANTS = [("base", {})] + [("root_%s" % f, {"root_factor": f}) for f in (1.01, 1.25, 2.0)] + \
                  [("tau_%s" % t, {"tau_m": t}) for t in (0.2, 0.4, 0.5)] + [("m_%d" % m, {"min_comm_size": m})
                                                                           for m in (3, 8)]


def path(kind, dataset, net_id):
    return OUT / kind / dataset / ("%s.json" % net_id)


def _digest(cover):
    return hashlib.sha1(json.dumps(sorted(sorted(int(x) for x in c) for c in cover)).encode()).hexdigest()


def _setup(dataset, net_id):
    import dotccm
    from dotccm.ccm import CCM
    tree = trees.load(dataset, net_id)
    g0, truth = datasets.load(dataset, net_id)
    g = dotccm.canonical_graph(g0)
    return tree, g, truth, CCM(g)


def run_q(dataset, net_id):
    import dotccm
    from bench import metrics
    from dotccm import cpoisson
    tree, g, truth, model = _setup(dataset, net_id)
    pre = [set(c) for c in tree["variants"]["on"]["pre_cover"]]
    cores = [set(c) for c in tree["variants"]["on"]["cores"]]
    member = np.zeros((len(model.nodes), len(cores)), dtype=bool)
    for c, com in enumerate(pre):
        for u in com:
            member[model.idx[u], c] = True
    t0 = jobs.clock()
    P, T, E, in_core = dotccm.phase_two_pvalues(g, cores, {"phase2_pvalue": "cpoisson", "phase2_xi": "gamma"}, model)[:4]
    rec = {"dataset": dataset, "net_id": net_id, "status": "ok", "clock": "CLOCK_MONOTONIC_RAW", "kappa": model.kappa,
           "n_cores": len(cores), "pvalue_seconds": jobs.clock() - t0, "configs": {}}
    for name, family, q in Q_CONFIGS:
        acc = cpoisson.accept(P, E, in_core, family, q) & ~member
        rows, cols = np.nonzero(acc)
        adds = sorted((int(model.nodes[i]), int(c)) for i, c in zip(rows, cols))
        final = [set(c) for c in pre]
        for u, c in adds:
            final[c].add(u)
        cover = [x for x in final if x]
        rec["configs"][name] = {"pvalue": "cpoisson", "family": family, "q": q, "added": len(adds),
                                "nodes_with_adds": int(acc.any(axis=1).sum()),
                                "false_added": phase2.false_adds(truth, pre, adds),
                                "cover": [sorted(int(x) for x in c) for c in cover],
                                "stats": metrics.cover_stats(g, cover), "scores": metrics.evaluate(dataset, g, cover, truth)}
    ref = json.loads(phase2.path(dataset, net_id).read_text())["configs"]["cp_node_0.05"]
    mine = rec["configs"]["cp_node_0.05"]
    rec["matches_phase2"] = mine["cover"] == ref["cover"] and mine["added"] == ref["added"]
    return rec


def run_phase1(dataset, net_id):
    import dotccm
    from bench import metrics
    from dotccm import cpoisson
    from dotccm.diffusion import Profiles
    from dotccm.selection import cover_from_sets, extract_cores, select_psi
    cfg = dotccm.load_config()
    tree, g, truth, model = _setup(dataset, net_id)
    prof = Profiles(g, cfg["alpha"], cfg["eps"], cfg["s_max"])
    dendrogram = trees.dendrogram(tree, prof)
    W = sum(float(d.get("weight", 1.0)) for _, _, d in g.edges(data=True))
    pvalues = {}
    rec = {"dataset": dataset, "net_id": net_id, "status": "ok", "clock": "CLOCK_MONOTONIC_RAW", "variants": {}}
    base_cores = None
    for name, change in PHASE1_VARIANTS:
        p = dict(BASE, **change)
        t0 = jobs.clock()
        nodes = dendrogram.tree_nodes(p["root_factor"], cfg["monotone_heights"])
        selected = [set(nodes[k].members) for k in select_psi(nodes, g, W)] or [set(g.nodes())]
        cover = cover_from_sets(prof.nodes, prof.signatures, selected, p["tau_m"], p["min_comm_size"])
        cores = extract_cores([set(c) for c in cover], [set(s) for s in selected])
        key = tuple(tuple(sorted(c)) for c in cores)
        if key not in pvalues:
            pvalues[key] = dotccm.phase_two_pvalues(g, cores, cfg, model)[:4]
        P, T, E, in_core = pvalues[key]
        acc = cpoisson.accept(P, E, in_core, cfg["phase2_family"], cfg["q_bh"], cfg.get("phase2_min_core_edges", 0))
        member = [set(c) for c in cover]
        rows, cols = np.nonzero(acc)
        adds = sorted((model.nodes[i], int(c)) for i, c in zip(rows, cols) if model.nodes[i] not in member[c])
        n_false = phase2.false_adds(truth, cover, adds)
        for u, c in adds:
            member[c].add(u)
        final = [c for c in member if c]
        v = {"params": p, "n_selected": len(selected), "n_pre": len(cover), "n_cores": len(cores),
             "same_cores_as_base": base_cores is None or key == base_cores, "added": len(adds),
             "nodes_with_adds": len({u for u, _ in adds}), "false_added": n_false, "cover_sha1": _digest(final),
             "stats": metrics.cover_stats(g, final), "scores": metrics.evaluate(dataset, g, final, truth),
             "seconds": jobs.clock() - t0}
        if dataset == "test3":
            v["scores"].update({"cx_" + k: x for k, x in metrics.complex_scores(metrics.restrict(final, truth),
                                                                                truth).items()})
        if name == "base":
            base_cores = key
            ref = json.loads(phase2.path(dataset, net_id).read_text())["configs"][phase2.V3]["cover"]
            rec["matches_v3"] = sorted(sorted(int(x) for x in c) for c in final) == sorted(ref)
        rec["variants"][name] = v
    return rec


def run_one(kind, dataset, net_id):
    S.preload_native_libs()
    rec = run_q(dataset, net_id) if kind == "q" else run_phase1(dataset, net_id)
    S.check_local_modules()
    jobs.write_json(path(kind, dataset, net_id), rec)
    print("[DONE] %s %s %s" % (kind, dataset, net_id))


def load(kind, dataset):
    return {p.stem: r for p in sorted((OUT / kind / dataset).glob("*.json")) if (r := jobs.read_ok(p))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", nargs="*", default=list(KINDS))
    ap.add_argument("--sets", nargs="*", default=list(SETS))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args(argv)
    todo = [(k, ds, d["net_id"]) for k in a.kinds for ds in a.sets for d in datasets.list_networks(ds)
            if trees.load(ds, d["net_id"])]
    todo = [j for j in todo if a.rerun or not jobs.read_ok(path(*j))]
    todo.sort(key=lambda j: (j[1] != datasets.LARGE, j[1] != "test3"))
    jobs.run("experiments.sensitivity", todo, workers=a.workers, name="sensitivity",
             log_of=lambda j: S.LOGS / "sensitivity" / j[0] / j[1] / ("%s.log" % j[2]))


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
