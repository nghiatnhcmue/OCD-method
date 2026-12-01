from __future__ import annotations

import sys

import settings as S
from bench import datasets, jobs


def raw_path(dataset, method, net_id):
    return S.RAW / dataset / method / ("%s.json" % net_id)


def run_one(dataset, method, net_id):
    S.preload_native_libs()
    import dotccm
    import methods
    from bench import metrics
    g, truth = datasets.load(dataset, net_id)
    module = methods.load(method)
    h = dotccm.canonical_graph(g)
    t0 = jobs.clock()
    if getattr(module, "USES_TRUE_K", False):
        cover, info = module.run(h, len(truth))
    else:
        cover, info = module.run(h)
    seconds = jobs.clock() - t0
    S.check_local_modules()
    cover = [sorted(int(x) for x in c) for c in cover if c]
    jobs.write_json(raw_path(dataset, method, net_id), {"dataset": dataset, "net_id": net_id, "method": method,
                                                        "seconds": seconds, "status": "ok", "info": info,
                                                        "cover": cover})
    onmi = metrics.evaluate(dataset, g, [set(c) for c in cover], truth)["onmi_mgh"] if truth else float("nan")
    print("[DONE] %s %s %s ONMI=%.4f %.1fs" % (dataset, net_id, method, onmi, seconds))


def run_dataset(method, dataset, nets=None, workers=S.WORKERS, time_limit=S.TIME_LIMIT, rerun=False):
    all_nets = [d["net_id"] for d in datasets.list_networks(dataset)]
    unknown = set(nets or []) - set(all_nets)
    if unknown:
        raise SystemExit("Không có trong %s: %s" % (dataset, ", ".join(sorted(unknown))))
    todo = [n for n in all_nets if (not nets or n in nets) and (rerun or not jobs.read_ok(raw_path(dataset, method, n)))]

    def failed(job, rc, seconds):
        ds, m, n = job
        jobs.failure(raw_path(ds, m, n), rc, seconds, time_limit, dataset=ds, net_id=n, method=m, cover=[])
    return jobs.run("bench.runner", [(dataset, method, n) for n in todo], workers=workers, name="runs",
                    log_of=lambda j: S.LOGS / "runs" / j[0] / j[1] / ("%s.log" % j[2]), time_limit=time_limit,
                    on_fail=failed)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
