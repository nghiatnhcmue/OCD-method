from __future__ import annotations

import json
from pathlib import Path

import networkx as nx

import settings as S

# test1 = BM1, test2 = BM2, test3 = BM3 (protein), test2_n5000 = sáu mạng N = 5000 của bài
DATA_DIRS = {"test1": "kiem_tra_1", "test2": "kiem_tra_2", "test3": "kiem_tra_3", "test2_n5000": "kiem_tra_2_thoi_gian"}
# tập chọn cấu hình và tập khóa, nằm ngoài data/ đã niêm phong
EXTRA_DIRS = {"tune1": "tune_kt1", "tune2": "tune_kt2", "lock1": "locked_kt1", "lock2": "locked_kt2"}
LARGE = "test2_n5000"
MAIN = ("test1", "test2", "test3")
TUNE = ("tune1", "tune2")
LOCKED = ("lock1", "lock2")
APPS = "applications"
APP_NETS = ("celegans_varshney", "netscience", "brain_coactivation")
LABEL = {"test1": "BM1", "test2": "BM2", "test3": "BM3", LARGE: "N = 5000", "tune1": "tune1", "tune2": "tune2",
         "lock1": "lock1", "lock2": "lock2", APPS: "ứng dụng"}
ALL = MAIN + (LARGE,) + TUNE + LOCKED


def _lfrw(dataset, d, man):
    return [{"dataset": dataset, "net_id": n["stem"], "topology_id": n["stem"], "regime": "original",
             "edges": d / ("%s.tsv" % n["stem"]), "truth": d / ("%s_gt.json" % n["stem"]),
             "mu": n["mu_t"], "mu_w": n["mu_w"], "on": n["on"], "om": n["om"] or "", "replicate": n["replicate"]}
            for n in man["networks"]]


def _lfr3(dataset, d, man, path):
    nets = []
    for t in man["topologies"]:
        for regime in ("INJ", "FLAT", "PERM"):
            nets.append({"dataset": dataset, "net_id": "%s_%s" % (t["topology_id"], regime),
                         "topology_id": t["topology_id"], "regime": regime, "edges": path(d, t["edge_files"][regime]),
                         "truth": path(d, t["gt"]), "mu": t["mu"], "mu_w": "", "on": t["on"], "om": t["om"],
                         "replicate": t["replicate"]})
    return nets


def _apps():
    d = S.DATA_EXTRA / APPS
    return [{"dataset": APPS, "net_id": n, "topology_id": n, "regime": "real", "edges": d / n / ("%s.tsv" % n),
             "truth": None, "largest_component": n == "netscience", "mu": "", "mu_w": "", "on": "", "om": "",
             "replicate": ""} for n in APP_NETS]


def _list(dataset):
    if dataset == APPS:
        return _apps()
    if dataset in EXTRA_DIRS:
        d = S.DATA_EXTRA / EXTRA_DIRS[dataset]
        man = json.loads((d / "MANIFEST.json").read_text())
        if "topologies" in man:
            return _lfr3(dataset, d, man, lambda d, p: d / Path(p).name)
        return _lfrw(dataset, d, man)
    d = S.DATA / DATA_DIRS[dataset]
    man = json.loads((d / "MANIFEST.json").read_text())
    if dataset == "test1":
        return _lfr3(dataset, d, man, lambda d, p: S.DATA / p.split("data/kiem_tra_luan_van/", 1)[-1])
    if dataset == "test3":
        return [{"dataset": "test3", "net_id": m["ten"], "topology_id": m["ten"], "regime": "ppi",
                 "edges": S.DATA / m["graph"].split("data/kiem_tra_luan_van/", 1)[-1],
                 "truth": S.DATA / m["phuc_hop"]["cyc2008"]["tep"].split("data/kiem_tra_luan_van/", 1)[-1],
                 "mu": "", "mu_w": "", "on": "", "om": "", "replicate": ""} for m in man["mang"]]
    return _lfrw(dataset, d, man)


def list_networks(dataset=None):
    if dataset is None:
        return [x for ds in MAIN for x in _list(ds)]
    return _list(dataset)


def find_network(dataset, net_id):
    for d in list_networks(dataset):
        if d["net_id"] == net_id:
            return d
    raise ValueError("Không có mạng %s trong %s" % (net_id, dataset))


def load_network(item):
    g = nx.Graph()
    for line in item["edges"].read_text().splitlines():
        f = line.split()
        if len(f) >= 3:
            g.add_edge(int(f[0]), int(f[1]), weight=float(f[2]))
    if item["truth"] is None:
        if item.get("largest_component"):
            # mạng đồng tác giả: thành phần liên thông lớn nhất, như Newman (2006) đã phân tích
            g = g.subgraph(max(nx.connected_components(g), key=len)).copy()
        return g, None
    truth = []
    for c in json.loads(item["truth"].read_text()):
        truth.append(set(int(x) for x in (c.get("dinh", []) if isinstance(c, dict) else c)))
    g.add_nodes_from(u for c in truth for u in c)
    return g, truth


def load(dataset, net_id):
    return load_network(find_network(dataset, net_id))
