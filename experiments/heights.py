# Đảo độ cao gộp trên cây Pha I đã lưu: nút trong có độ cao thô lớn hơn độ cao gộp với cha. Ghi results/heights.csv.
from __future__ import annotations

import csv
import json
import statistics

import settings as S
from experiments import trees

OUT = S.RESULTS / "heights.csv"
TOL = 1e-12


def envelope(n, merges):
    H = [0.0] * n
    for a, b, h in merges:
        H.append(max(h, H[a], H[b]))
    return H


def inversion_stats(rec):
    n, merges = len(rec["leaves"]), rec["merges"]
    m = len(merges)
    birth = [0.0] * n + [h for _, _, h in merges]
    death = [None] * (n + m)
    for a, b, h in merges:
        death[a] = death[b] = h
    inverted = [i for i in range(n, n + m) if death[i] is not None and death[i] < birth[i] - TOL]
    H = envelope(n, merges)
    mags = [(birth[i] - death[i]) / birth[i] for i in inverted if birth[i] > 0]
    return {"n_internal": m, "n_inverted": len(inverted), "share_inverted": len(inverted) / m if m else 0.0,
            "n_inverted_merges": sum(1 for a, b, h in merges if h < max(H[a], H[b]) - TOL),
            "magnitude_median": statistics.median(mags) if mags else 0.0, "magnitude_max": max(mags, default=0.0)}


def rows():
    out = []
    for p in sorted(trees.OUT.glob("*/*.json")):
        rec = json.loads(p.read_text())
        if rec.get("status") == "ok":
            out.append({"dataset": rec["dataset"], "net_id": rec["net_id"], "n_nodes": rec["n_nodes"],
                        **inversion_stats(rec)})
    return out


if __name__ == "__main__":
    rs = rows()
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0]))
        w.writeheader()
        w.writerows(rs)
    print("Đã ghi %s (%d cây)" % (OUT, len(rs)))
