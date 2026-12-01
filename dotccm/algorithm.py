from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from dotccm import ccm, cpoisson
from dotccm.diffusion import Profiles, candidates, overlap
from dotccm.graph import canonical_graph
from dotccm.hierarchy import agglomerate
from dotccm.selection import cover_from_sets, extract_cores, select_sets
from dotccm.transport import GroundCost

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.json"
CONFIG_V2 = HERE / "config_v2.json"


def load_config(path=None):
    return json.loads(Path(path or CONFIG).read_text())


def no_transport(sig_a, sig_b):
    return 1.0 - overlap(sig_a, sig_b)


# Pha I, phần dựng cây; transport=False là biến thể không OT (D = 1 - khối lượng chung, beta = 0)
def phase_one(g, cfg, log_weights=True, transport=True):
    T = {}
    t0 = time.perf_counter()
    prof = Profiles(g, cfg["alpha"], cfg["eps"], cfg["s_max"], log_weights)
    T["A_signatures"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    cand = candidates(prof, cfg["knn"])
    T["B_candidates"] = time.perf_counter() - t0
    if transport:
        t0 = time.perf_counter()
        cost = GroundCost(prof, cfg["radius_hops"], cfg["eta_factor"])
        T["C_costs"] = time.perf_counter() - t0
        dissimilarity, beta = cost, cfg["beta"]
    else:
        cost, dissimilarity, beta = None, no_transport, 0.0
    t0 = time.perf_counter()
    dendrogram = agglomerate(prof, cand, dissimilarity, beta)
    T["C_merge"] = time.perf_counter() - t0
    return prof, cost, dendrogram, T


# Pha I, phần chọn tập trên cây, phủ ban đầu và lõi
def phase_one_cover(g, prof, dendrogram, cfg, T=None):
    T = {} if T is None else T
    t0 = time.perf_counter()
    selected = select_sets(dendrogram, g, cfg["tree_selection"], cfg.get("monotone_heights", False))
    T["D_select"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    cover = cover_from_sets(prof.nodes, prof.signatures, selected, cfg["tau_m"], cfg["min_comm_size"])
    cores = extract_cores([set(c) for c in cover], [set(s) for s in selected])
    T["E_cover"] = time.perf_counter() - t0
    return selected, cover, cores


def phase_two_pvalues(g, cores, cfg, model=None, stats=None):
    model = model or ccm.CCM(g)
    method = cfg.get("phase2_pvalue", "normal")
    if method == "normal":
        table, _ = ccm.node_core_table(g, cores, model)
        T, E, in_core = cpoisson.pair_stats(g, cores, model)
        P = np.ones(T.shape)
        for u, rows in table.items():
            P[model.idx[u]] = [r[3] for r in rows]
        return P, T, E, in_core, model
    law = cpoisson.make_law(g, model, cfg.get("phase2_xi", "gamma")) if method == "cpoisson" else None
    P, T, E, in_core = cpoisson.node_core_pvalues(g, cores, model, method, law, cfg.get("phase2_grid", 400), stats)
    return P, T, E, in_core, model


def _legacy(cfg):
    return (cfg.get("phase2_pvalue", "normal") == "normal" and cfg.get("phase2_family", "node_all") == "node_all"
            and not cfg.get("phase2_min_core_edges", 0))


# Pha II của v2: p chuẩn, BH theo đỉnh trên mọi lõi
def _phase_two_legacy(g, cover, cores, q):
    table, model = ccm.node_core_table(g, cores, ccm.CCM(g))
    member = [set(c) for c in cover]
    accepted = set()
    for u in list(g):
        for j in ccm.bh([table[u][c][3] for c in range(len(cores))], q):
            accepted.add((u, j))
    adds = sorted((u, c) for u, c in accepted if u not in member[c])
    for u, c in adds:
        member[c].add(u)
    return member, adds, table, model.kappa


def phase_two(g, cover, cores, cfg):
    if _legacy(cfg):
        return _phase_two_legacy(g, cover, cores, cfg["q_bh"])
    return _phase_two_tests(g, cover, cores, cfg)


# Pha II của v3: p-value theo cấu hình, BH theo họ kiểm định, chỉ thêm mức thuộc mới
def _phase_two_tests(g, cover, cores, cfg):
    P, T, E, in_core, model = phase_two_pvalues(g, cores, cfg)
    acc = cpoisson.accept(P, E, in_core, cfg.get("phase2_family", "node_all"), cfg["q_bh"],
                          cfg.get("phase2_min_core_edges", 0))
    member = [set(c) for c in cover]
    core_arr = [np.array(sorted(model.idx[v] for v in c), dtype=int) for c in cores]
    table = {}
    rows, cols = np.nonzero(acc)
    for i, c in zip(rows, cols):
        mu, var = model.moments(i, core_arr[c][core_arr[c] != i])
        table.setdefault(model.nodes[i], {})[int(c)] = (float(T[i, c]), mu, var, float(P[i, c]))
    adds = sorted((model.nodes[i], int(c)) for i, c in zip(rows, cols) if model.nodes[i] not in member[c])
    for u, c in adds:
        member[c].add(u)
    return member, adds, table, model.kappa


def run(graph, config=None, details=False, log_weights=True, transport=True):
    cfg = load_config() if config is None else dict(config)
    g = canonical_graph(graph)
    if g.number_of_nodes() < 3:
        return {"cover": [set(g.nodes())], "status": "tiny", "timing": {}, "added_memberships": 0}
    if g.number_of_edges() == 0:
        return {"cover": [set(g.nodes())], "status": "no_edges", "timing": {}, "added_memberships": 0}
    prof, cost, dendrogram, T = phase_one(g, cfg, log_weights, transport)
    selected, cover, cores = phase_one_cover(g, prof, dendrogram, cfg, T)
    t0 = time.perf_counter()
    final, adds, table, kappa = phase_two(g, cover, cores, cfg)
    T["F_phase2"] = time.perf_counter() - t0
    T["total"] = sum(T.values())
    out = {"cover": [set(c) for c in final if c], "status": "ok", "timing": T, "added_memberships": len(adds)}
    if details:
        out.update(selected=selected, pre_cover=[set(c) for c in cover], cores=cores, dendrogram=dendrogram,
                   kappa=kappa, eta=cost.eta if cost else None, c_max=cost.c_max if cost else None, adds=adds,
                   table=table)
    return out
