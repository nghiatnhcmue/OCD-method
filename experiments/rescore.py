# Chấm mọi lượt chạy trong results/raw theo hai quy ước cho đỉnh không được gán, ghi results/scores.csv.
# drop: đỉnh không được gán để ngoài phủ (như bài); singletons: mỗi đỉnh đó thành một cụm một đỉnh.
# Mạng protein có thêm MMR, Acc, Frac và ONMI trên protein có nhãn (cột cx_).
from __future__ import annotations

import argparse
import csv
import json
from multiprocessing import Pool

import settings as S
from bench import datasets

OUT = S.RESULTS / "scores.csv"
SETS = datasets.MAIN + (datasets.LARGE,) + datasets.LOCKED


def jobs(sets):
    return [(ds, p.parent.name, p.stem, str(p)) for ds in sets for p in sorted((S.RAW / ds).glob("*/*.json"))]


def one(job):
    ds, method, net_id, path = job
    try:
        S.preload_native_libs()
        import dotccm
        from bench import metrics
        r = json.loads(open(path).read())
        cover, status = r.get("cover", []), r.get("status")
        if status != "ok" or not cover:
            return [{"dataset": ds, "method": method, "net_id": net_id, "status": status}]
        g0, truth = datasets.load(ds, net_id)
        g = dotccm.canonical_graph(g0)
        cover = [set(int(x) for x in c) for c in cover if c]
        covered = set().union(*cover)
        rows = []
        for conv in ("drop", "singletons"):
            c = cover if conv == "drop" else cover + [{u} for u in g.nodes() if u not in covered]
            row = {"dataset": ds, "method": method, "net_id": net_id, "status": "ok", "convention": conv,
                   "coverage": len(covered & set(g.nodes())) / g.number_of_nodes(), "n_communities": len(c)}
            row.update(metrics.evaluate(ds, g, c, truth))
            if ds == "test3":
                pred = metrics.restrict(cover, truth)
                row.update({"cx_" + k: v for k, v in metrics.complex_scores(pred, truth).items()})
                labeled = set().union(*truth)
                if pred:
                    row["cx_onmi_mgh"] = metrics._metrics(g.subgraph(labeled).copy(), pred, truth)["onmi_mgh"]
                row["cx_coverage"] = len(set().union(*pred)) / len(labeled) if pred else 0.0
            rows.append(row)
        return rows
    except Exception as e:
        return [{"dataset": ds, "method": method, "net_id": net_id, "status": "error: %s: %s" % (type(e).__name__, e)}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--sets", nargs="*", default=list(SETS))
    a = ap.parse_args()
    js = jobs(a.sets)
    print("Chấm %d lượt, %d tiến trình" % (len(js), a.workers), flush=True)
    rows = []
    with Pool(a.workers) as pool:
        for i, rs in enumerate(pool.imap_unordered(one, js), 1):
            rows += rs
            if i % 200 == 0 or i == len(js):
                print("  %d/%d" % (i, len(js)), flush=True)
    cols = []
    for r in rows:
        cols += [k for k in r if k not in cols]
    rows.sort(key=lambda r: (r["dataset"], r["method"], r["net_id"], r.get("convention", "")))
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if r["status"] != "ok"]
    print("Đã ghi %s (%d dòng, %d không ok)" % (OUT, len(rows), len(bad)))
    for r in bad[:20]:
        print("  ", r)


if __name__ == "__main__":
    main()
