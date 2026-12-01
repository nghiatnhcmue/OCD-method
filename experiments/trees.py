# Bộ đệm Pha I: cây gộp của mỗi mạng, phủ Pha I và lõi khi tắt ("off") và bật ("on") bao đơn điệu.
# Pha II, độ nhạy, null và bóc tách đọc lại cây này thay vì dựng lại.
from __future__ import annotations

import argparse
import sys

import settings as S
from bench import datasets, jobs

OUT = S.RESULTS / "trees"
SETS = (datasets.APPS,) + datasets.MAIN + (datasets.LARGE,) + datasets.TUNE + datasets.LOCKED


def path(dataset, net_id):
    return OUT / dataset / ("%s.json" % net_id)


def load(dataset, net_id):
    return jobs.read_ok(path(dataset, net_id))


def dendrogram(tree, prof):
    from dotccm.hierarchy import Dendrogram
    if [int(x) for x in prof.nodes] != tree["leaves"]:
        raise RuntimeError("thứ tự lá khác bộ đệm")
    return Dendrogram(leaves=[[x] for x in prof.nodes], merges=[(a, b, h) for a, b, h in tree["merges"]])


def rho(node):
    return max(0.0, (node.h_death - node.h_birth) / node.h_death) if node.h_death and node.h_death > 0 else 0.0


def sets(cover, keep_empty=False):
    return [sorted(int(x) for x in c) for c in cover if c or keep_empty]


def run_one(dataset, net_id):
    S.preload_native_libs()
    import dotccm
    from bench import metrics
    from dotccm.selection import select_psi, weighted_conductance
    cfg = dotccm.load_config(dotccm.CONFIG_V2)
    g0, truth = datasets.load(dataset, net_id)
    g = dotccm.canonical_graph(g0)
    t0 = jobs.clock()
    prof, cost, tree, timing = dotccm.phase_one(g, cfg)
    tree_seconds = jobs.clock() - t0
    W = sum(float(x.get("weight", 1.0)) for _, _, x in g.edges(data=True))
    phi = [weighted_conductance(g, t.members, W) for t in tree.tree_nodes()]
    rec = {"dataset": dataset, "net_id": net_id, "status": "ok", "clock": "CLOCK_MONOTONIC_RAW",
           "tree_seconds": tree_seconds, "phase1_seconds": timing, "n_nodes": g.number_of_nodes(),
           "n_edges": g.number_of_edges(), "eta": cost.eta, "c_max": cost.c_max, "leaves": [int(x) for x in prof.nodes],
           "merges": [[int(a), int(b), float(h)] for a, b, h in tree.merges], "variants": {}}
    psi, rhos = {}, {}
    for name, flag in (("off", False), ("on", True)):
        c = dict(cfg, monotone_heights=flag)
        nodes = tree.tree_nodes(monotone=flag)
        rhos[name] = [rho(t) for t in nodes]
        psi[name] = [r * (1.0 - f) * len(t.members) for r, f, t in zip(rhos[name], phi, nodes)]
        t1 = jobs.clock()
        selected, cover, cores = dotccm.phase_one_cover(g, prof, tree, c)
        final, adds, _, kappa = dotccm.phase_two(g, cover, cores, c)
        v = {"selected": select_psi(nodes, g, W), "pre_cover": sets(cover, True), "cores": sets(cores, True),
             "final": sets(final), "added": len(adds), "kappa": kappa, "seconds": jobs.clock() - t1}
        if truth is not None:
            pre, fin = [set(x) for x in cover if x], [set(x) for x in final if x]
            v["scores_pre"] = metrics.evaluate(dataset, g, pre, truth)
            v["scores_final"] = metrics.evaluate(dataset, g, fin, truth)
            v["stats_final"] = metrics.cover_stats(g, fin)
        rec["variants"][name] = v
    off, on = rec["variants"]["off"], rec["variants"]["on"]
    rec["n_rho_changed"] = sum(1 for a, b in zip(rhos["off"], rhos["on"]) if abs(a - b) > 1e-12)
    rec["n_psi_changed"] = sum(1 for a, b in zip(psi["off"], psi["on"]) if abs(a - b) > 1e-12)
    rec["selected_same"] = off["selected"] == on["selected"]
    for part in ("pre_cover", "final"):
        a, b = [x for x in off[part] if x], [x for x in on[part] if x]
        rec["onmi_on_off_" + part] = 1.0 if sorted(a) == sorted(b) else metrics.partition_scores(g, b, a)["onmi_mgh"]
    v2 = jobs.read_ok(S.RAW / dataset / "proposed_v2" / ("%s.json" % net_id))
    if v2:
        rec["matches_main"] = sorted(off["final"]) == sorted(sets(v2["cover"]))
    S.check_local_modules()
    jobs.write_json(path(dataset, net_id), rec)
    print("[DONE] %s %s %.0fs matches_main=%s selected_same=%s" % (dataset, net_id, tree_seconds,
                                                                 rec.get("matches_main"), rec["selected_same"]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="*", default=list(SETS))
    ap.add_argument("--only", nargs="*", default=[], help="bộ:mạng")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--large-workers", type=int, default=2)
    ap.add_argument("--time-limit", type=int, default=S.TIME_LIMIT)
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args(argv)
    todo = [(ds, d["net_id"]) for ds in a.sets for d in datasets.list_networks(ds)]
    if a.only:
        todo = [j for j in todo if "%s:%s" % j in a.only]
    todo = [j for j in todo if a.rerun or not load(*j)]
    todo.sort(key=lambda j: j[0] != datasets.LARGE)

    def failed(job, rc, seconds):
        jobs.failure(path(*job), rc, seconds, a.time_limit, dataset=job[0], net_id=job[1])
    jobs.run("experiments.trees", todo, workers=a.workers, name="trees", time_limit=a.time_limit,
             log_of=lambda j: S.LOGS / "trees" / j[0] / ("%s.log" % j[1]),
             heavy=lambda j: j[0] in (datasets.LARGE, "test3"), large_workers=a.large_workers, on_fail=failed)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
