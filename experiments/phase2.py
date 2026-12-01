# Lưới Pha II trên lõi Pha I v3 (cây "on" trong bộ đệm): p chuẩn cũ, compound Poisson theo đỉnh / toàn cục với
# q = 0,001; 0,01; 0,05 và kiểm định số cạnh. Cấu hình đã khóa (V3) được ghi luôn thành phủ DOT-CCM ở results/raw.
from __future__ import annotations

import argparse
import sys

import numpy as np

import settings as S
from bench import datasets, jobs
from experiments import trees

OUT = S.RESULTS / "phase2"
V3 = "cp_node_0.05"
# (tên, p-value, họ kiểm định, q)
CONFIGS = [("old", "normal", "node_all", 0.001)]
CONFIGS += [("cp_%s_%s" % (fam, q), "cpoisson", fam, q) for fam in ("node", "global") for q in (0.001, 0.01, 0.05)]
CONFIGS += [("count_node_0.001", "count", "node", 0.001)]
CANDIDATES = ["cp_%s_%s" % (f, q) for f in ("node", "global") for q in (0.001, 0.01, 0.05)]


def path(dataset, net_id):
    return OUT / dataset / ("%s.json" % net_id)


def false_adds(truth, pre, adds):
    # mức thuộc thêm là sai khi đỉnh không thuộc cộng đồng thật giao nhiều nhất với cộng đồng Pha I
    best = [max(range(len(truth)), key=lambda i: len(truth[i] & com)) if com else -1 for com in pre]
    return sum(1 for u, c in adds if best[c] < 0 or u not in truth[best[c]])


def run_one(dataset, net_id):
    S.preload_native_libs()
    import dotccm
    from bench import metrics
    from dotccm import cpoisson
    from dotccm.ccm import CCM
    tree = trees.load(dataset, net_id)
    g0, truth = datasets.load(dataset, net_id)
    g = dotccm.canonical_graph(g0)
    pre = [set(c) for c in tree["variants"]["on"]["pre_cover"]]
    cores = [set(c) for c in tree["variants"]["on"]["cores"]]
    model = CCM(g)
    member = np.zeros((len(model.nodes), len(cores)), dtype=bool)
    for c, com in enumerate(pre):
        for u in com:
            member[model.idx[u], c] = True
    overlap_truth = truth is not None and any(sum(u in t for t in truth) > 1 for u in set().union(*truth))
    v2_false = None
    if truth:
        off = tree["variants"]["off"]
        off_pre = [set(c) for c in off["pre_cover"]]
        v2_adds = [(u, c) for c, fin in enumerate(off["final"]) for u in set(fin) - off_pre[c]]
        v2_false = false_adds(truth, off_pre, v2_adds)
    pv, secs, stats = {}, {}, {}
    for m in sorted({m for _, m, _, _ in CONFIGS}):
        st = {}
        t0 = jobs.clock()
        pv[m] = dotccm.phase_two_pvalues(g, cores, {"phase2_pvalue": m, "phase2_xi": "gamma"}, model, st)[:4]
        secs[m] = jobs.clock() - t0
        stats[m] = st
    rec = {"dataset": dataset, "net_id": net_id, "status": "ok", "clock": "CLOCK_MONOTONIC_RAW", "kappa": model.kappa,
           "n_cores": len(cores), "pvalue_seconds": secs, "cpoisson_stats": stats["cpoisson"],
           "overlap_truth": overlap_truth, "v2_false_added": v2_false, "configs": {}}
    for name, method, family, q in CONFIGS:
        P, T, E, in_core = pv[method]
        t0 = jobs.clock()
        acc = cpoisson.accept(P, E, in_core, family, q) & ~member
        bh_seconds = jobs.clock() - t0
        rows, cols = np.nonzero(acc)
        adds = sorted((int(model.nodes[i]), int(c)) for i, c in zip(rows, cols))
        final = [set(c) for c in pre]
        for u, c in adds:
            final[c].add(u)
        cover = [x for x in final if x]
        v = {"pvalue": method, "family": family, "q": q, "added": len(adds),
             "nodes_with_adds": int(acc.any(axis=1).sum()), "phase2_seconds": secs[method] + bh_seconds,
             "cover": [sorted(int(x) for x in c) for c in cover], "stats": metrics.cover_stats(g, cover)}
        if truth is not None:
            v["false_added"] = false_adds(truth, pre, adds)
            v["scores"] = metrics.evaluate(dataset, g, cover, truth)
        rec["configs"][name] = v
    old = sorted(rec["configs"]["old"]["cover"])
    rec["old_matches_tree_cache"] = old == sorted(c for c in tree["variants"]["on"]["final"] if c)
    S.check_local_modules()
    jobs.write_json(path(dataset, net_id), rec)
    if dataset != datasets.APPS:
        write_v3(rec)
    print("[DONE] %s %s %s match=%s" % (dataset, net_id, " ".join(
        "%s=%d" % (k, v["added"]) for k, v in rec["configs"].items()), rec["old_matches_tree_cache"]))


def write_v3(rec):
    v = rec["configs"][V3]
    jobs.write_json(S.RAW / rec["dataset"] / "proposed" / ("%s.json" % rec["net_id"]), {
        "dataset": rec["dataset"], "net_id": rec["net_id"], "method": "proposed", "seconds": None, "status": "ok",
        "info": {"added_memberships": v["added"], "source": "results/phase2 (%s) trên cây Pha I đã lưu" % V3},
        "cover": v["cover"]})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="*", default=list(trees.SETS))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args(argv)
    todo = [(ds, d["net_id"]) for ds in a.sets for d in datasets.list_networks(ds) if trees.load(ds, d["net_id"])]
    todo = [j for j in todo if a.rerun or not jobs.read_ok(path(*j))]
    todo.sort(key=lambda j: (j[0] != datasets.LARGE, j[0] != "test3"))
    jobs.run("experiments.phase2", todo, workers=a.workers, name="phase2",
             log_of=lambda j: S.LOGS / "phase2" / j[0] / ("%s.log" % j[1]))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
