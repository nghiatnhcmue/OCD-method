from __future__ import annotations

import numpy as np

from dotccm.hierarchy import ROOT_FACTOR


def weighted_conductance(graph, members, total_weight):
    # C = V: phi = 1, không tính qua hiệu 2W - vol (phần dư số thực)
    if len(members) >= graph.number_of_nodes():
        return 1.0
    cut = 0.0
    vol = 0.0
    for node in members:
        for nbr in graph.neighbors(node):
            weight = float(graph[node][nbr].get("weight", 1.0))
            vol += weight
            if nbr not in members:
                cut += weight
    other = 2.0 * total_weight - vol
    denom = min(vol, other)
    if denom <= 0.0:
        return 1.0
    return min(cut / denom, 1.0)


def _dp_select(nodes, gains):
    # F(S) = max(Psi(S), F(X) + F(Y)), dựng lại từ gốc xuống
    f = [0.0] * len(nodes)
    pick_self = [True] * len(nodes)
    for idx, tree_node in enumerate(nodes):
        child_sum = sum(f[c] for c in tree_node.children)
        if tree_node.children and child_sum > gains[idx]:
            f[idx] = child_sum
            pick_self[idx] = False
        else:
            f[idx] = gains[idx]
    selected = []
    roots = set(range(len(nodes)))
    for tree_node in nodes:
        for child in tree_node.children:
            roots.discard(child)
    stack = sorted(roots, reverse=True)
    while stack:
        idx = stack.pop()
        if pick_self[idx] or not nodes[idx].children:
            if gains[idx] > 0.0 or not nodes[idx].children:
                selected.append(idx)
        else:
            stack.extend(nodes[idx].children)
    return selected


def select_psi(nodes, graph, total_weight):
    gains = []
    for tree_node in nodes:
        rho = 0.0
        if tree_node.h_death and tree_node.h_death > 0:
            rho = max(0.0, (tree_node.h_death - tree_node.h_birth) / tree_node.h_death)
        quality = 1.0 - weighted_conductance(graph, tree_node.members, total_weight)
        gains.append(rho * quality * len(tree_node.members))
    return _dp_select(nodes, gains)


def select_density(nodes, graph, total_weight):
    # biến thể bóc tách: mật độ có trọng số thay cho rho, giữ (1 - phi)|S|
    n = graph.number_of_nodes()
    w_max = max(float(d.get("weight", 1.0)) for _, _, d in graph.edges(data=True))
    gains = []
    for t in nodes:
        m = len(t.members)
        if m >= 2:
            internal = sum(float(d.get("weight", 1.0)) for _, _, d in graph.subgraph(t.members).edges(data=True))
            first = 2 * internal / (m * (m - 1) * w_max)
        else:
            first = 0.0
        phi = 0.0 if m == n else weighted_conductance(graph, t.members, total_weight)
        gains.append(first * (1.0 - phi) * len(t.members))
    return _dp_select(nodes, gains)


def select_sets(dendrogram, graph, mode="psi", monotone=False, root_factor=ROOT_FACTOR):
    nodes = dendrogram.tree_nodes(root_factor, monotone)
    W = sum(float(d.get("weight", 1.0)) for _, _, d in graph.edges(data=True))
    if mode == "psi":
        ids = select_psi(nodes, graph, W)
    elif mode == "density":
        ids = select_density(nodes, graph, W)
    else:
        raise ValueError(mode)
    sel = [set(nodes[k].members) for k in ids]
    return sel if sel else [set(graph.nodes())]


def cover_from_sets(nodes, sigs, selected, tau, m):
    soft = {}
    for node in nodes:
        sig = sigs[node]
        masses = [sum(sig.get(x, 0.0) for x in community) for community in selected]
        total = sum(masses)
        soft[node] = [x / total for x in masses] if total > 0 else [0.0] * len(selected)
    cover = [set() for _ in selected]
    for node in nodes:
        row = soft[node]
        peak = max(row) if row else 0.0
        placed = False
        for idx, value in enumerate(row):
            if peak > 0 and value >= tau * peak:
                cover[idx].add(node)
                placed = True
        if not placed and row:
            fallback = row if max(row) > 0 else soft[node]
            cover[int(np.argmax(fallback))].add(node)
    kept, dropped = [], []
    for community in cover:
        if len(community) >= m:
            kept.append(community)
        else:
            dropped.extend(community)
    if not kept:
        kept = [set(nodes)]
    for node in dropped:
        row = soft[node]
        order = np.argsort([-v for v in row])
        for idx in order:
            if len(cover[idx]) >= m and node not in kept[0]:
                target = selected[idx]
                for community in kept:
                    if community == cover[idx] or community >= target:
                        community.add(node)
                        break
                break
        else:
            kept[0].add(node)
    return kept


def extract_cores(cover, selected):
    pairs = []
    for i, c in enumerate(cover):
        for j, s in enumerate(selected):
            common = len(c & s)
            if common:
                pairs.append((-common, len(s - c), i, j))
    used_c, used_s = set(), set()
    cores = [set() for _ in cover]
    for _, _, i, j in sorted(pairs):
        if i not in used_c and j not in used_s:
            cores[i] = cover[i] & selected[j]
            used_c.add(i)
            used_s.add(j)
    return cores
