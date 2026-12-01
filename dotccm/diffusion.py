from __future__ import annotations

from collections import defaultdict

import numpy as np


def push_ppr(adjacency, weights, u, alpha, eps):
    p = defaultdict(float)
    r = defaultdict(float)
    r[u] = 1.0
    queue = [u]
    in_queue = {u}
    while queue:
        v = queue.pop()
        in_queue.discard(v)
        degree = weights[v]
        if degree <= 0.0 or r[v] <= eps * max(len(adjacency[v]), 1):
            continue
        mass = r[v]
        r[v] = 0.0
        p[v] += alpha * mass
        share = (1.0 - alpha) * mass
        for nbr, w in adjacency[v]:
            r[nbr] += share * (w / degree)
            if nbr not in in_queue and r[nbr] > eps * max(len(adjacency[nbr]), 1):
                queue.append(nbr)
                in_queue.add(nbr)
    return dict(p)


def cap_normalize(signature, s_max):
    if len(signature) > s_max:
        top = sorted(signature.items(), key=lambda kv: (-kv[1], str(kv[0])))
        signature = dict(top[:s_max])
    total = sum(signature.values())
    if total <= 0.0:
        return signature
    return {k: v / total for k, v in signature.items()}


def overlap(sig_a, sig_b):
    if len(sig_a) > len(sig_b):
        sig_a, sig_b = sig_b, sig_a
    return sum(min(v, sig_b[k]) for k, v in sig_a.items() if k in sig_b)


# hồ sơ PPR cắt top-s của mọi đỉnh, đi trên trọng số ln(1 + w)
class Profiles:
    def __init__(self, graph, alpha, eps, s_max, log_weights=True):
        self.graph = graph
        self.nodes = sorted(graph.nodes(), key=str)
        self.s_max = s_max
        self.adjacency, self.wdeg = {}, {}
        for node in self.nodes:
            entries = []
            for nbr in graph.neighbors(node):
                w = float(graph[node][nbr].get("weight", 1.0))
                w = np.log1p(w) if log_weights else w
                if w > 0:
                    entries.append((nbr, w))
            self.adjacency[node] = entries
            self.wdeg[node] = sum(x for _, x in entries)
        self.signatures = {}
        for node in self.nodes:
            self.signatures[node] = cap_normalize(push_ppr(self.adjacency, self.wdeg, node, alpha, eps), s_max)


def candidates(profiles, knn):
    # k cặp có khối lượng chung lớn nhất cho mỗi đỉnh, tìm qua chỉ mục ngược
    sigs = profiles.signatures
    inverted = defaultdict(list)
    for node in profiles.nodes:
        for key in sigs[node]:
            inverted[key].append(node)
    ov_acc = defaultdict(float)
    for node in profiles.nodes:
        sig = sigs[node]
        seen = {}
        for key, mass in sig.items():
            for other in inverted[key]:
                if str(other) <= str(node):
                    continue
                seen[other] = seen.get(other, 0.0) + min(mass, sigs[other][key])
        for other, ov in seen.items():
            ov_acc[(node, other)] = ov
    neighbor_lists = defaultdict(list)
    for (u, v), ov in ov_acc.items():
        neighbor_lists[u].append((ov, v))
        neighbor_lists[v].append((ov, u))
    cand = set()
    for node in profiles.nodes:
        top = sorted(neighbor_lists[node], key=lambda t: (-t[0], str(t[1])))[:knn]
        for _, other in top:
            cand.add(tuple(sorted((node, other), key=str)))
    return cand
