# Ba mạng ứng dụng (nơ-ron C. elegans, đồng tác giả khoa học mạng, vùng não người), đo theo giao thức thời gian,
# kèm 10 bản bỏ 5% cạnh mỗi mạng để xem độ ổn định.
#   python3 -m experiments.applications prepare   dựng tệp cạnh từ tệp tải về (data_extra/applications)
#   python3 -m experiments.applications run
#   python3 -m experiments.applications summary
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import statistics
import sys
import time
import zipfile
from collections import defaultdict

import numpy as np

import settings as S
from bench import datasets, jobs
from experiments import timing

D = S.DATA_EXTRA / datasets.APPS
OUT = S.RESULTS / "applications"
METHODS = ("proposed", "wghac")
DROP = 0.05
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def path(net, method, r=0):
    r = int(r)
    return OUT / net / ("%s.json" % method) if r == 0 else OUT / "stability" / net / method / ("r%d.json" % r)


# bản nhiễu r (r >= 1): bỏ ngẫu nhiên 5% số cạnh, trừ cạnh mà bỏ đi thì một đầu mút không còn cạnh nào
def perturb(g, r):
    edges = sorted((min(u, v), max(u, v)) for u, v in g.edges())
    k = int(round(DROP * len(edges)))
    deg = dict(g.degree())
    removed = []
    for i in np.random.default_rng(timing.SEED + r).permutation(len(edges)):
        u, v = edges[i]
        if deg[u] > 1 and deg[v] > 1:
            removed.append((u, v))
            deg[u] -= 1
            deg[v] -= 1
            if len(removed) == k:
                break
    if len(removed) != k:
        raise RuntimeError("Chỉ bỏ được %d/%d cạnh" % (len(removed), k))
    h = g.copy()
    h.remove_edges_from(removed)
    return h, sorted(removed)


def run_one(net, method, r, cores):
    S.preload_native_libs()
    r = int(r)
    g, _ = datasets.load(datasets.APPS, net)
    extra = {}
    if r:
        g, removed = perturb(g, r)
        extra = {"seed": timing.SEED + r, "removed_edges": len(removed)}
    rec = timing.measure(g, method)
    jobs.write_json(path(net, method, r), dict(rec, net=net, perturbation=r, n_nodes=g.number_of_nodes(),
                                               n_edges=g.number_of_edges(), cores=cores, **extra,
                                               finished=time.strftime("%Y-%m-%d %H:%M:%S")))
    print("[DONE] %s %s r%d %.1fs" % (net, method, r, rec["wall_seconds"]))


def run(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", nargs="*", default=list(METHODS))
    ap.add_argument("--perturbations", type=int, default=10)
    ap.add_argument("--workers", type=int, default=len(timing.CORES))
    ap.add_argument("--time-limit", type=int, default=S.TIME_LIMIT)
    ap.add_argument("--rerun", action="store_true")
    ap.add_argument("--skip-idle-check", action="store_true")
    a = ap.parse_args(argv)
    timing.check_idle(a.skip_idle_check)

    def failed(job, rc, seconds):
        jobs.failure(path(*job[:3]), rc, seconds, a.time_limit, net=job[0], method=job[1], perturbation=int(job[2]))
    for rs in ([0], range(1, a.perturbations + 1)):
        todo = [(n, m, r) for n in datasets.APP_NETS for m in a.methods for r in rs
                if (r == 0 or jobs.read_ok(path(n, m))) and (a.rerun or not jobs.read_ok(path(n, m, r)))]
        jobs.run("experiments.applications", todo, workers=a.workers, name="applications", time_limit=a.time_limit,
                 log_of=lambda j: S.LOGS / "applications" / path(*j[:3]).relative_to(OUT).with_suffix(".log"),
                 cores=timing.CORES[:a.workers], on_fail=failed)


def _status(net, method):
    p = path(net, method)
    if not p.exists():
        return "chưa chạy"
    d = json.loads(p.read_text())
    if d["status"] == "ok":
        return "%.0f s" % d["wall_seconds"]
    log = S.LOGS / "applications" / net / ("%s.log" % method)
    last = log.read_text().strip().splitlines()[-1] if log.exists() else d["status"]
    mem = re.search(r"Unable to allocate ([\d.]+ \w+) for an array with shape \((\d+), (\d+)\)", last)
    return "thiếu bộ nhớ (mảng %s x %s, %s)" % (mem.group(2), mem.group(3), mem.group(1)) if mem else d["status"]


def summary():
    from bench import metrics

    def cover(d):
        return [sorted(c) for c in sorted((set(c) for c in d["cover"]), key=lambda c: (-len(c), min(c)))]
    L = ["| Mạng | Đỉnh | Cạnh | DOT-CCM | wGHAC | Cộng đồng DOT-CCM | ONMI gốc - bản nhiễu, trung vị (min-max) | Mốc xáo nhãn |",
         "|---|---:|---:|---|---|---:|:---:|---:|"]
    for net in datasets.APP_NETS:
        g, _ = datasets.load(datasets.APPS, net)
        nodes = sorted(g)
        d0 = jobs.read_ok(path(net, "proposed"))
        c0 = cover(d0)
        runs = [d for p in sorted((OUT / "stability" / net / "proposed").glob("r*.json")) if (d := jobs.read_ok(p))]
        on = [metrics.partition_scores(g, c0, cover(d))["onmi_mgh"] for d in runs]
        rng = np.random.default_rng(timing.SEED)
        base = []
        for _ in range(10):
            m = dict(zip(nodes, (int(x) for x in rng.permutation(nodes))))
            base.append(metrics.partition_scores(g, c0, [sorted(m[u] for u in c) for c in c0])["onmi_mgh"])
        L.append("| %s | %d | %d | %s | %s | %d | %.3f (%.3f-%.3f) | %.3f |" % (
            net, g.number_of_nodes(), g.number_of_edges(), _status(net, "proposed"), _status(net, "wghac"), len(c0),
            statistics.median(on), min(on), max(on), statistics.median(base)))
    return L


def prepare():
    def zip_csv(p, name):
        with zipfile.ZipFile(p) as z:
            rows = list(csv.reader(io.StringIO(z.read(name).decode("utf-8"))))
        return [[c.strip() for c in r] for r in rows[1:]]

    def add(edges, u, v, w):
        if u == v:
            return False
        edges[(min(u, v), max(u, v))] += w
        return True

    def write(net, edges, nodes, cols):
        with (D / net / ("%s.tsv" % net)).open("w") as f:
            for (u, v), w in sorted(edges.items()):
                f.write("%d\t%d\t%r\n" % (u, v, w))
        with (D / net / ("%s_nodes.tsv" % net)).open("w", newline="") as f:
            wr = csv.writer(f, delimiter="\t", lineterminator="\n")
            wr.writerow(["id"] + cols)
            for i in sorted(nodes):
                wr.writerow([i] + nodes[i])
        print("%s: %d đỉnh, %d cạnh" % (net, len(nodes), len(edges)))

    z = D / "netscience" / "netscience.csv.zip"
    edges = defaultdict(float)
    for s, t, w in (r[:3] for r in zip_csv(z, "edges.csv")):
        add(edges, int(s), int(t), float(w))
    write("netscience", edges, {int(r[0]): [r[1]] for r in zip_csv(z, "nodes.csv")}, ["name"])

    z = D / "brain_coactivation" / "coactivation.csv.zip"
    nodes = {}
    for r in zip_csv(z, "nodes.csv"):
        xyz = NUMBER.findall(r[1])
        if len(xyz) != 3:
            raise ValueError("Tọa độ không đủ 3 số: %r" % r[1])
        nodes[int(r[0])] = xyz
    edges = defaultdict(float)
    for s, t, w in (r[:3] for r in zip_csv(z, "edges.csv")):
        add(edges, int(s), int(t), float(w))
    write("brain_coactivation", edges, nodes, ["x", "y", "z"])

    # khớp hóa học S, Sp ghi ở phía gửi (R, Rp là cùng khớp ở phía nhận); khớp điện EJ ghi cả hai chiều; bỏ NMJ.
    # một bản ghi viết tên bằng chữ thường (avfl, avfr), nên tên được viết hoa trước khi tra.
    import pandas as pd
    d = D / "celegans_varshney"
    con = pd.read_excel(d / "NeuronConnect.xls")
    typ = pd.read_excel(d / "NeuronType.xls")
    con.columns = [c.strip() for c in con.columns]
    typ.columns = [c.strip() for c in typ.columns]
    names = sorted(str(x).strip() for x in typ["Neuron"])
    idx = {n: i for i, n in enumerate(names)}
    send, gap = defaultdict(int), defaultdict(int)
    for a, b, t, n in con[["Neuron 1", "Neuron 2", "Type", "Nbr"]].itertuples(index=False):
        a, b, t, n = str(a).strip().upper(), str(b).strip().upper(), str(t).strip(), int(n)
        if t in ("NMJ", "R", "Rp"):
            continue
        if a not in idx or b not in idx:
            raise ValueError("Nơ-ron không có trong NeuronType.xls: %s %s" % (a, b))
        if t in ("S", "Sp"):
            send[(a, b)] += n
        elif t == "EJ":
            gap[(a, b)] += n
        else:
            raise ValueError("Loại khớp lạ: %s" % t)
    asym = sorted(k for k in gap if gap[k] != gap.get((k[1], k[0]), 0))
    if asym:
        raise ValueError("Khớp điện ghi không đối xứng: %s" % asym[:10])
    edges = defaultdict(int)
    for (a, b), n in send.items():
        add(edges, idx[a], idx[b], n)
    for (a, b), n in gap.items():
        if a < b:
            add(edges, idx[a], idx[b], n)
    t = typ.set_index(typ["Neuron"].astype(str).str.strip())
    nodes = {idx[n]: [n, str(t.at[n, "Soma Region"]).strip(), "%g" % float(t.at[n, "Soma Position"]),
                      str(t.at[n, "AY Ganglion Designation"]).strip()] for n in names}
    write("celegans_varshney", edges, nodes, ["name", "soma_region", "soma_position", "ganglion"])

    rows = [[p.relative_to(D).as_posix(), p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()]
            for p in sorted(D.rglob("*")) if p.is_file() and p.name != "checksums.csv"]
    with (D / "checksums.csv").open("w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["path", "size", "sha256"])
        wr.writerows(rows)


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "one":
        run_one(*sys.argv[2:])
    elif sys.argv[1:2] == ["prepare"]:
        prepare()
    elif sys.argv[1:2] == ["run"]:
        run(sys.argv[2:])
    elif sys.argv[1:2] == ["summary"]:
        print("\n".join(summary()))
    else:
        sys.exit("python3 -m experiments.applications prepare | run | summary")
