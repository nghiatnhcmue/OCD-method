# Giao thức đo thời gian (Bảng 4): mỗi lượt một tiến trình gắn vào một cặp nhân bằng taskset, tối đa 5 lượt cùng lúc,
# CLOCK_MONOTONIC_RAW, mỗi lượt đo một lần; máy phải rảnh trước khi đo. 32 mạng (18 BM1, 10 BM2, 4 protein) và
# 6 mạng N = 5000.
from __future__ import annotations

import argparse
import os
import random
import resource
import subprocess
import sys
import time

import settings as S
from bench import datasets, jobs

OUT = S.RESULTS / "timing"
CORES = [(2, 3), (4, 5), (6, 7), (8, 9), (10, 11)]
SEED = 2026


def path(dataset, method, net_id):
    return OUT / dataset / method / ("%s.json" % net_id)


def subset():
    nets = [d for d in datasets.list_networks("test1") if d["replicate"] == 1 and d["regime"] == "INJ"]
    nets += [d for d in datasets.list_networks("test2")
             if d["replicate"] == 1 and (d["on"] == 0 or (d["on"] == 300 and d["om"] == 4))]
    return nets + datasets.list_networks("test3")


def _cpu(r):
    return r.ru_utime + r.ru_stime


def measure(g, method):
    import dotccm
    import methods
    module = methods.load(method)
    h = dotccm.canonical_graph(g)
    s0, c0 = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = jobs.clock()
    cover, info = module.run(h)
    t1 = jobs.clock()
    s1, c1 = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    S.check_local_modules()
    cover = [sorted(int(x) for x in c) for c in cover if c]
    return {"method": method, "status": "ok", "wall_seconds": t1 - t0, "clock": "CLOCK_MONOTONIC_RAW",
            "cpu_seconds": (_cpu(s1) - _cpu(s0)) + (_cpu(c1) - _cpu(c0)),
            "max_rss_mb": max(s1.ru_maxrss, c1.ru_maxrss) / 1024.0, "affinity": sorted(os.sched_getaffinity(0)),
            "n_communities": len(cover), "cover": cover, "info": info,
            "config": module.config() if hasattr(module, "config") else None}


def run_one(dataset, method, net_id, cores):
    S.preload_native_libs()
    g, _ = datasets.load(dataset, net_id)
    rec = measure(g, method)
    jobs.write_json(path(dataset, method, net_id), dict(rec, dataset=dataset, net_id=net_id, cores=cores,
                                                        finished=time.strftime("%Y-%m-%d %H:%M:%S")))
    print("[DONE] %s %s %s %.1fs" % (dataset, method, net_id, rec["wall_seconds"]))


def busy():
    ps = subprocess.run(["pgrep", "-af", "python3 -m (bench|experiments)\\..* one"], capture_output=True,
                        text=True).stdout.splitlines()
    return [p for p in ps if "pgrep" not in p], os.getloadavg()[0]


def check_idle(skip):
    procs, load = busy()
    if (procs or load > 1.5) and not skip:
        raise SystemExit("Máy chưa rảnh (tải 1 phút %.2f; tiến trình thực nghiệm: %d). Đợi các lô khác xong rồi chạy lại.\n%s"
                         % (load, len(procs), "\n".join(procs[:10])))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=("main", "n5000", "all"), default="all")
    ap.add_argument("--methods", nargs="*", default=list(S.METHODS) + ["proposed_no_ot"])
    ap.add_argument("--workers", type=int, default=len(CORES))
    ap.add_argument("--time-limit", type=int, default=S.TIME_LIMIT)
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--skip-idle-check", action="store_true")
    a = ap.parse_args(argv)
    check_idle(a.skip_idle_check)
    nets = {"main": subset(), "n5000": datasets.list_networks(datasets.LARGE),
            "all": datasets.list_networks(datasets.LARGE) + subset()}[a.set]
    todo = [(d["dataset"], m, d["net_id"]) for d in nets for m in a.methods
            if a.rerun or not jobs.read_ok(path(d["dataset"], m, d["net_id"]))]
    random.Random(SEED).shuffle(todo)
    # mạng lớn chạy trước để lô kết thúc sớm hơn; thứ tự không ảnh hưởng thời gian từng lượt
    todo.sort(key=lambda j: (j[0] != datasets.LARGE, j[0] != "test3"))

    def failed(job, rc, seconds):
        jobs.failure(path(*job), rc, seconds, a.time_limit, dataset=job[0], method=job[1], net_id=job[2])
    jobs.run("experiments.timing", todo, workers=a.workers, name="timing", time_limit=a.time_limit,
             log_of=lambda j: S.LOGS / "timing" / j[0] / j[1] / ("%s.log" % j[2]), cores=CORES[:a.workers],
             on_fail=failed)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    else:
        main()
