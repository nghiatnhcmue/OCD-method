from __future__ import annotations

from methods._baseline import run_baseline

USES_WEIGHTS = True


def scaled(g):
    # chia trọng số cho trọng số trung bình
    mean_w = sum(float(d["weight"]) for _, _, d in g.edges(data=True)) / max(g.number_of_edges(), 1)
    h = g.copy()
    for _, _, d in h.edges(data=True):
        w = float(d["weight"]) / mean_w
        d["weight"], d["weight_normalized"], d["cost"] = w, w, 1.0 / w
    return h, mean_w


def run(g):
    h, mean_w = scaled(g)
    info = {"weight_divisor": mean_w}
    return run_baseline("DANMF", h, {}, info), info
