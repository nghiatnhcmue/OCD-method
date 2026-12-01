# Bóc tách DOT-CCM (Bảng 5, 6). Nhóm base dựng lại cây từ bộ đệm Pha I và cho các biến thể full, no_phase2,
# density, min_edges; nhóm no_log và no_ot dựng cây mới rồi chọn tập và chạy Pha II như v3.
from __future__ import annotations

import argparse
import json
import sys

import settings as S
from bench import datasets, jobs
from experiments import phase2, trees

OUT = S.RESULTS / "ablation"
GROUPS = ("base", "no_ot", "no_log")
SETS = ("test1", "test2", "test3", datasets.LARGE)
VARIANTS = {"full": "Đầy đủ (v3)", "no_phase2": "Bỏ Pha II", "density": "Mật độ thay cho rho",
            "no_log": "Bỏ nén log", "no_ot": "Bỏ vận tải tối ưu", "min_edges": "Pha II cần ít nhất 2 cạnh tới lõi"}


def path(group, dataset, net_id):
    return OUT / group / dataset / ("%s.json" % net_id)


def _finish(g, prof, tree, cfg, mode="psi"):
    import dotccm
    from dotccm.selection import cover_from_sets, extract_cores, select_sets
    selected = select_sets(tree, g, mode, cfg["monotone_heights"])
    cover = cover_from_sets(prof.nodes, prof.signatures, selected, cfg["tau_m"], cfg["min_comm_size"])
    cores = extract_cores([set(c) for c in cover], [set(s) for s in selected])
    return cover, cores, dotccm.phase_two(g, cover, cores, cfg)[0]


def run_one(group, dataset, net_id):
    S.preload_native_libs()
    import dotccm
    from bench import metrics
    from dotccm.diffusion import Profiles
    cfg = dotccm.load_config()
    g0, truth = datasets.load(dataset, net_id)
    g = dotccm.canonical_graph(g0)
    t0 = jobs.clock()
    rec = {"group": group, "dataset": dataset, "net_id": net_id, "status": "ok", "config": cfg, "variants": {}}
    if group == "base":
        prof = Profiles(g, cfg["alpha"], cfg["eps"], cfg["s_max"])
        tree = trees.dendrogram(trees.load(dataset, net_id), prof)
        cover, cores, final = _finish(g, prof, tree, cfg)
        floor = dotccm.phase_two(g, cover, cores, dict(cfg, phase2_min_core_edges=2))[0]
        covers = {"full": final, "no_phase2": cover, "min_edges": floor,
                  "density": _finish(g, prof, tree, cfg, "density")[2]}
        ref = json.loads(phase2.path(dataset, net_id).read_text())["configs"][phase2.V3]["cover"]
        rec["matches_v3"] = sorted(sorted(int(x) for x in c) for c in final if c) == sorted(ref)
    else:
        out = dotccm.run(g0, cfg, log_weights=group != "no_log", transport=group != "no_ot")
        covers = {group: out["cover"]}
    rec["seconds"] = jobs.clock() - t0
    for name, cover in covers.items():
        cover = [sorted(int(x) for x in c) for c in cover if c]
        sets = [set(c) for c in cover]
        rec["variants"][name] = {"cover": cover, "cover_stats": metrics.cover_stats(g, sets),
                                 "scores": metrics.evaluate(dataset, g, sets, truth) if sets else {}}
    S.check_local_modules()
    jobs.write_json(path(group, dataset, net_id), rec)
    print("[DONE] %s %s %s %.1fs matches_v3=%s" % (group, dataset, net_id, rec["seconds"], rec.get("matches_v3")))


def load(group, dataset):
    out = {}
    for p in sorted((OUT / group / dataset).glob("*.json")):
        r = jobs.read_ok(p)
        if r:
            out[p.stem] = r["variants"]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", nargs="*", default=list(GROUPS))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--large-workers", type=int, default=2)
    ap.add_argument("--time-limit", type=int, default=S.TIME_LIMIT)
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args(argv)
    todo = [(grp, ds, d["net_id"]) for grp in a.groups for ds in SETS for d in datasets.list_networks(ds)]
    todo = [j for j in todo if a.rerun or not jobs.read_ok(path(*j))]

    def failed(job, rc, seconds):
        jobs.failure(path(*job), rc, seconds, a.time_limit, group=job[0], dataset=job[1], net_id=job[2])
    jobs.run("experiments.ablation", todo, workers=a.workers, name="ablation", time_limit=a.time_limit,
             log_of=lambda j: S.LOGS / "ablation" / j[0] / j[1] / ("%s.log" % j[2]),
             heavy=lambda j: j[1] in (datasets.LARGE, "test3"), large_workers=a.large_workers, on_fail=failed)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
