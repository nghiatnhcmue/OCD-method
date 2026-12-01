from __future__ import annotations

import math
from collections import Counter, defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment

import wghac.functions  # vá nf1 cho scipy >= 1.11
from cdlib import NodeClustering, evaluation

NAN = float("nan")
# phức hợp protein (Nepusz, Yu, Paccanaro 2012): bỏ cụm dưới 3 protein, Frac với omega > 0,25
MIN_PRED = 3
FRAC_THRESHOLD = 0.25


def _clustering(graph, cover):
    return NodeClustering([list(c) for c in cover if len(list(c)) > 0], graph=graph, overlap=True)


def _omega(graph, pred, true):
    all_nodes = list(set(graph.nodes()) | {u for c in pred.communities for u in c} | {u for c in true.communities for u in c})
    N = len(all_nodes)
    if N < 2:
        return 1.0
    N_pairs = N * (N - 1) // 2

    def pair_counts(communities):
        out = defaultdict(int)
        for c in communities:
            c_list = sorted(list(c))
            for i in range(len(c_list)):
                u = c_list[i]
                for j in range(i + 1, len(c_list)):
                    out[(u, c_list[j])] += 1
        return out
    pair_c1, pair_c2 = pair_counts(pred.communities), pair_counts(true.communities)
    all_pairs = set(pair_c1.keys()) | set(pair_c2.keys())
    max1 = max(pair_c1.values()) if pair_c1 else 0
    max2 = max(pair_c2.values()) if pair_c2 else 0
    max_k = min(max1, max2)
    agree = defaultdict(int)
    agree[0] = N_pairs - len(all_pairs)
    for pair in all_pairs:
        c1 = pair_c1.get(pair, 0)
        c2 = pair_c2.get(pair, 0)
        if c1 == c2:
            agree[c1] += 1
    obs = sum(agree[j] for j in range(max_k + 1)) / N_pairs
    dist1 = Counter(pair_c1.values())
    dist1[0] = N_pairs - len(pair_c1)
    dist2 = Counter(pair_c2.values())
    dist2[0] = N_pairs - len(pair_c2)
    exp = sum(dist1[j] * dist2[j] for j in range(max_k + 1)) / (N_pairs * N_pairs)
    if exp == obs == 1:
        return 1.0
    if 1 - exp == 0:
        return 1.0
    return (obs - exp) / (1 - exp)


def partition_scores(graph, pred_cover, true_cover):
    pred = _clustering(graph, pred_cover)
    true = _clustering(graph, true_cover)
    out = {}

    def _try(name, fn):
        try:
            value = fn()
            out[name] = float(getattr(value, "score", value))
        except Exception:
            out[name] = NAN
    _try("onmi_mgh", lambda: evaluation.overlapping_normalized_mutual_information_MGH(true, pred))
    _try("onmi_lfk", lambda: evaluation.overlapping_normalized_mutual_information_LFK(true, pred))
    _try("omega", lambda: _omega(graph, pred, true))
    return out


def f1_yl(pred, gt):
    a = [set(c) for c in pred]
    b = [set(c) for c in gt]
    m = np.zeros((len(a), len(b)))
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            inter = len(x & y)
            if inter:
                m[i, j] = 2.0 * inter / (len(x) + len(y))
    if m.size == 0:
        return 0.0
    return 0.5 * (float(m.max(axis=0).mean()) + float(m.max(axis=1).mean()))


def onf1(graph, cover, gt):
    # F1 trên tập đỉnh chồng lấn: 2TP / (2TP + FP + FN)
    nodes = sorted(graph)
    pred, true = {u: 0 for u in nodes}, {u: 0 for u in nodes}
    for count, cs in ((pred, cover), (true, gt)):
        for c in cs:
            for u in c:
                if u in count:
                    count[u] += 1
    tp = sum(1 for u in nodes if pred[u] > 1 and true[u] > 1)
    fp = sum(1 for u in nodes if pred[u] > 1 and not true[u] > 1)
    fn = sum(1 for u in nodes if true[u] > 1 and not pred[u] > 1)
    return 2 * tp / max(2 * tp + fp + fn, 1)


def overlap_pr(truth, pred):
    def overlapping(cover):
        count = Counter(v for c in cover for v in c)
        return {v for v, m in count.items() if m > 1}
    Vt, Vp = overlapping(truth), overlapping(pred)
    if not Vt and not Vp:
        return {"P_O": NAN, "R_O": NAN}
    hit = len(Vt & Vp)
    return {"P_O": hit / len(Vp) if Vp else 0.0, "R_O": hit / len(Vt) if Vt else 0.0}


def membership_pr(truth, pred):
    t = [set(c) for c in truth]
    p = [set(c) for c in pred]
    D = np.zeros((len(p), len(t)))
    for j, P in enumerate(p):
        for i, T in enumerate(t):
            common = len(P & T)
            if common:
                D[j, i] = 2 * common / (len(P) + len(T))
    rows, cols = linear_sum_assignment(-D)
    c = sum(len(p[j] & t[i]) for j, i in zip(rows, cols) if D[j, i] > 0)
    n_pred = sum(len(P) for P in p)
    n_true = sum(len(T) for T in t)
    return {"P_mem": c / n_pred if n_pred else NAN, "R_mem": c / n_true if n_true else NAN}


def _metrics(g, cover, truth):
    cov = [set(c) for c in cover if c]
    m = partition_scores(g, [sorted(c) for c in cov], truth)
    T = [set(str(x) for x in c) for c in truth]
    P = [set(str(x) for x in c) for c in cov]
    o, pm = overlap_pr(T, P), membership_pr(T, P)
    return {"onmi_mgh": m["onmi_mgh"], "onmi_lfk": m["onmi_lfk"], "omega": m["omega"],
            "f1": f1_yl([sorted(c) for c in cov], [sorted(c) for c in truth]), "onf1": onf1(g, cov, truth),
            "P_O": o["P_O"], "R_O": o["R_O"], "P_mem": pm["P_mem"], "R_mem": pm["R_mem"]}


def evaluate(dataset, g, cover, truth):
    scores = _metrics(g, cover, truth)
    count = {}
    for c in truth:
        for u in c:
            count[u] = count.get(u, 0) + 1
    # nhãn chuẩn không có đỉnh chồng lấn: ONF1 và R_O không xác định
    if not any(k > 1 for k in count.values()):
        scores["onf1"] = NAN
        scores["R_O"] = NAN
    # mạng protein: chấm thêm trên đồ thị con gồm các đỉnh có nhãn CYC2008
    if dataset == "test3":
        labeled = set(count)
        projected = [c for c in (set(c) & labeled for c in cover) if len(c) >= 2]
        if projected:
            m = _metrics(g.subgraph(labeled).copy(), projected, truth)
            for k in ("onmi_mgh", "onmi_lfk", "omega", "f1", "onf1"):
                scores["labeled_" + k] = m[k]
            scores["labeled_coverage"] = len(set().union(*projected)) / len(labeled)
    return scores


def cover_stats(g, cover):
    V = set(g.nodes())
    members = [u for c in cover for u in c]
    return {"n_communities": len(cover), "coverage": len(set(members) & V) / len(V),
            "mean_memberships": len(members) / len(V), "max_size": max((len(c) for c in cover), default=0),
            "nodes_outside_graph": len(set(members) - V)}


def _overlap_score(a, b):
    i = len(a & b)
    return i * i / (len(a) * len(b))


def restrict(cover, reference):
    labeled = set().union(*reference)
    return [c for c in (set(c) & labeled for c in cover) if len(c) >= MIN_PRED]


# MMR, Frac theo Nepusz và cộng sự (2012); Sn, PPV, Acc = sqrt(Sn PPV) theo Brohée và van Helden (2006)
def complex_scores(pred, reference):
    ref = [set(r) for r in reference]
    out = {"n_pred": len(pred), "n_ref": len(ref)}
    if not pred:
        return dict(out, mmr=0.0, sn=0.0, ppv=0.0, acc=0.0, frac=0.0)
    W = np.array([[_overlap_score(r, p) for p in pred] for r in ref])
    rows, cols = linear_sum_assignment(-W)
    T = np.array([[len(r & p) for p in pred] for r in ref], dtype=float)
    sn = T.max(axis=1).sum() / sum(len(r) for r in ref)
    ppv = T.max(axis=0).sum() / T.sum() if T.sum() > 0 else 0.0
    return dict(out, mmr=float(W[rows, cols].sum() / len(ref)), sn=float(sn), ppv=float(ppv),
                acc=math.sqrt(sn * ppv), frac=float((W.max(axis=1) > FRAC_THRESHOLD).mean()))
