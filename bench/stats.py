from __future__ import annotations

import math
import statistics

from scipy.stats import wilcoxon


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, best = [1.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        best = max(best, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = best
    return out


# values: mỗi khóa ghép cặp ứng với danh sách (a, b); lấy trung bình (BM1: ba chế độ trọng số của một tô-pô)
def paired(values):
    xa = [statistics.mean(a for a, _ in v) for v in values.values()]
    xb = [statistics.mean(b for _, b in v) for v in values.values()]
    diff = [a - b for a, b in zip(xa, xb)]
    p = float(wilcoxon(xa, xb).pvalue) if any(abs(d) > 0 for d in diff) else 1.0
    return {"n": len(diff), "diff": statistics.mean(diff), "p": p, "win": sum(d > 1e-12 for d in diff),
            "lose": sum(d < -1e-12 for d in diff), "tie": sum(abs(d) <= 1e-12 for d in diff)}


def mean(xs):
    xs = [x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return statistics.mean(xs) if xs else None


def f3(x, nd=3):
    return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else "%.*f" % (nd, x)


def fp(x):
    return "-" if x is None or x != x else "%.2g" % x
