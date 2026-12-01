# Sinh results/REPORT.md: mọi bảng và mọi con số của bài, tính lại từ results/ (không chép tay số nào).
from __future__ import annotations

import json
import math
import statistics

import pandas as pd

import settings as S
from bench import datasets, jobs
from bench.stats import f3, holm, mean, paired
from experiments import ablation, applications, heights, null, phase2, sensitivity, timing, trees

OUT = S.RESULTS / "REPORT.md"
LARGE = datasets.LARGE
V3 = phase2.V3
TIE = 0.005
METRICS = ["onmi_mgh", "onmi_lfk", "onf1", "f1", "omega"]
NAMES = dict(S.ALL_METHODS, proposed="DOT-CCM", proposed_v2="DOT-CCM v2", bigclam_k="BigCLAM†", danmf_k="DANMF†")
BASELINES = [m for m in S.METHODS if m != "proposed"] + ["bigclam_k", "danmf_k"]
SETS4 = ("test1", "test2", "test3", LARGE)
MAIN_METRIC = {"test1": "onmi_mgh", "test2": "onmi_mgh", "test3": "labeled_onmi_mgh", LARGE: "onmi_mgh"}


def fp(p):
    if p is None:
        return ""
    if p >= 0.01:
        return "%.3f" % p
    e = math.floor(math.log10(p))
    m = round(p / 10 ** e, 1)
    if m >= 10:
        m, e = 1.0, e + 1
    return "%.1fe%d" % (m, e)


def fn(x):
    return "{:,.0f}".format(x) if x >= 1000 else "%.1f" % x


def fd(d):
    return "-" if d is None else ("+0.000" if abs(d) < 0.0005 else "%+.3f" % d)


def table(header, rows, align=None):
    align = align or ["---"] + ["---:"] * (len(header) - 1)
    return ["| " + " | ".join(header) + " |", "|" + "|".join(align) + "|"] + \
        ["| " + " | ".join(str(x) for x in r) + " |" for r in rows] + [""]


def topo(ds):
    return {d["net_id"]: d.get("topology_id", d["net_id"]) for d in datasets.list_networks(ds)}


def pairs(values, ds):
    # BM1 ghép theo tô-pô (trung bình ba chế độ trọng số), các bộ khác theo mạng
    key = topo(ds) if ds == "test1" else {n: n for n in values}
    out = {}
    for n, ab in values.items():
        out.setdefault(key[n], []).append(ab)
    return out


def scores():
    runs = pd.read_csv(S.RESULTS / "scores.csv")
    runs = runs[runs.status == "ok"]
    meta = pd.DataFrame([{k: d[k] for k in ("dataset", "net_id", "topology_id", "on")}
                         for ds in datasets.MAIN + (LARGE,) + datasets.LOCKED for d in datasets.list_networks(ds)])
    return runs.merge(meta, on=["dataset", "net_id"], how="left")


def wilcoxon_table(df):
    from scipy.stats import wilcoxon
    rows = []
    for ds in ("test1", "test2"):
        d = df[df.dataset == ds]
        key = "topology_id" if ds == "test1" else "net_id"
        for metric in METRICS:
            dd = d[d["on"].astype(float) > 0] if metric == "onf1" else d
            x = dd.pivot_table(index=key, columns="method", values=metric, aggfunc="mean")
            fam = []
            for m in sorted(c for c in x.columns if c != "proposed"):
                y = x[["proposed", m]].dropna()
                diff = y["proposed"] - y[m]
                p = float(wilcoxon(y["proposed"], y[m]).pvalue) if (diff != 0).any() else 1.0
                fam.append({"dataset": ds, "metric": metric, "vs": m, "n": len(y), "win": int((diff > 0).sum()),
                            "lose": int((diff < 0).sum()), "mean_diff": float(diff.mean()), "p": p})
            for r, ph in zip(fam, holm([r["p"] for r in fam])):
                r["p_holm"] = ph
            rows += fam
    return pd.DataFrame(rows)


def table1(runs, L):
    r = runs[(runs.convention == "drop") & runs.dataset.isin(["test1", "test2"])]
    r = r[r.method.isin(["proposed", "proposed_v2"] + BASELINES)]
    w = wilcoxon_table(r)
    w.to_csv(S.RESULTS / "wilcoxon.csv", index=False)
    single = runs[runs.convention == "singletons"]
    rows = []
    for m in ["proposed"] + BASELINES + ["proposed_v2"]:
        row = [NAMES[m]]
        for ds in ("test1", "test2"):
            x = r[(r.dataset == ds) & (r.method == m)]
            ww = w[(w.dataset == ds) & (w.metric == "onmi_mgh") & (w.vs == m)]
            row += ["%.3f (%s)" % (x.onmi_mgh.mean(), ("%.3f" % x.onmi_mgh.std()).lstrip("0")), f3(x.omega.mean()),
                    f3(x[x["on"].astype(float) > 0].onf1.mean()),
                    "-" if m == "proposed" else "%d/%d, %s" % (ww.win.iloc[0], ww.lose.iloc[0], fp(ww.p_holm.iloc[0])),
                    f3(single[(single.dataset == ds) & (single.method == m)].onmi_mgh.mean())]
        rows.append(row)
    rows = [rows[0]] + sorted(rows[1:-1], key=lambda x: -float(x[1].split()[0])) + [rows[-1]]
    L += ["## Bảng 1. BM1 (108 mạng) và BM2 (50 mạng)", "",
          "ONMI = ONMI-MGH (độ lệch chuẩn theo mạng); ONF1 trung bình trên mạng có chồng lấn. Thắng/thua và p Holm: "
          "Wilcoxon theo cặp của DOT-CCM với từng dòng (BM1 theo 36 tô-pô, BM2 theo 50 mạng), Holm trên 11 phép thử. "
          "Cột cuối: ONMI khi mỗi đỉnh không được gán thành một cụm một đỉnh. Đủ 5 độ đo: `results/wilcoxon.csv`.", ""]
    head = []
    for ds in ("BM1", "BM2"):
        head += ["%s ONMI (SD)" % ds, "Omega", "ONF1", "thắng/thua, p Holm", "ONMI đơn tử"]
    L += table(["Phương pháp"] + head, rows)
    return r


def phase2_rows(sets, configs=None):
    rows = []
    for ds in sets:
        for p in sorted((phase2.OUT / ds).glob("*.json")):
            r = json.loads(p.read_text())
            tree = trees.load(ds, p.stem)
            base = {"dataset": ds, "net_id": p.stem, "overlap_truth": r["overlap_truth"]}
            rows.append(dict(base, config="v2", added=tree["variants"]["off"]["added"],
                             false_added=r["v2_false_added"], **tree["variants"]["off"]["scores_final"]))
            rows.append(dict(base, config="phase1_only", added=0, false_added=0, **tree["variants"]["on"]["scores_pre"]))
            for name, v in r["configs"].items():
                if configs is None or name in configs:
                    rows.append(dict(base, config=name, added=v["added"], false_added=v["false_added"], **v["scores"]))
    return pd.DataFrame(rows)


def selection(L):
    tune = phase2_rows(datasets.TUNE)
    g = tune[tune.config.isin(phase2.CANDIDATES)]
    t = g.groupby("config").agg(onmi=("onmi_mgh", "mean"), n=("net_id", "count"))
    t["false_disjoint"] = g[~g.overlap_truth].groupby("config").false_added.mean()
    t["q"] = [float(c.rsplit("_", 1)[1]) for c in t.index]
    near = t[t.onmi >= t.onmi.max() - TIE].sort_values(["false_disjoint", "q"])
    chosen = near.index[0]
    ref = tune[tune.config.isin(["v2", "phase1_only"])].groupby("config").onmi_mgh.mean()
    L += ["## Chọn cấu hình Pha II trên tập chọn (%d mạng)" % tune.net_id.nunique(), "",
          "Luật chọn (`results/PROTOCOL.md`): ONMI trung bình lớn nhất; hòa trong %.3f thì ít mức thuộc sai hơn trên "
          "mạng không chồng lấn, rồi q nhỏ hơn. Đối chứng: v2 %.3f, Pha I v3 không Pha II %.3f." % (
              TIE, ref["v2"], ref["phase1_only"]), ""]
    L += table(["Cấu hình", "ONMI", "Mức thuộc sai (không chồng lấn)", "Số mạng"],
               [[c + (" (chọn)" if c == chosen else ""), "%.3f" % x.onmi, "%.2f" % x.false_disjoint, int(x.n)]
                for c, x in t.sort_values("onmi", ascending=False).iterrows()])
    if chosen != V3:
        raise RuntimeError("luật chọn cho %s, khác cấu hình đã khóa %s" % (chosen, V3))


def table2(L):
    names = [(d, n, lab) for (d, n), lab in zip(null.NETS, ("BM2", "N = 5000", "Collins", "BM1 (INJ)"))]
    names = [names[3], names[0], names[1], names[2]]
    rows = []
    for ds, net, label in names:
        reps = null.load(ds, net)
        rate = lambda m, a: statistics.mean(x["rates"][m][str(a)] for x in reps)
        add = lambda m, k: statistics.mean(x["adds"][m][k] for x in reps)
        node = lambda q: 100 * statistics.mean(x["nodes_with_adds"]["cpoisson"]["node_%s" % q] for x in reps) / reps[0]["n_nodes"]
        rows.append([label, len(reps), "%.4f" % rate("normal", 0.001), "%.4f" % rate("normal", 0.05),
                     "%.4f" % rate("cpoisson", 0.001), "%.4f" % rate("cpoisson", 0.05),
                     fn(add("normal", "node_0.001")), fn(add("cpoisson", "node_0.001")),
                     fn(add("cpoisson", "node_0.05")), fn(add("cpoisson", "global_0.05")),
                     "%.1f%%" % node(0.05), "%.1f%%" % node(0.1)])
    L += ["## Bảng 2. Pha II trên đồ thị null (lõi cố định)", "",
          "Tỉ lệ p ≤ a trên mọi cặp (u, K_j) với u ∉ K_j; mức thuộc sai trung bình mỗi đồ thị (BH theo đỉnh, trừ cột "
          "global); % đỉnh nhận ít nhất một mức thuộc sai với CP.", ""]
    L += table(["Mạng", "Số đồ thị", "chuẩn a=0,001", "chuẩn 0,05", "CP 0,001", "CP 0,05", "sai: chuẩn q=0,001",
                "CP 0,001", "CP 0,05", "CP global 0,05", "% đỉnh CP q=0,05", "q=0,1"], rows)


def table3(runs, L):
    cols = ["labeled_onmi_mgh", "cx_mmr", "cx_acc", "cx_frac", "cx_coverage"]
    x = runs[(runs.dataset == "test3") & (runs.convention == "drop")]
    rows = [[NAMES[m]] + [f3(x[x.method == m][c].mean()) for c in cols]
            for m in ["proposed"] + BASELINES + ["proposed_v2"] if (x.method == m).any()]
    rows.sort(key=lambda r: -float(r[2]))
    L += ["## Bảng 3. Mạng protein nấm men (CYC2008), trung bình 4 mạng", "",
          "ONMI trên protein có nhãn; MMR, Acc, Frac, độ phủ: chỉ protein có nhãn, bỏ cụm dự đoán dưới 3 protein.", ""]
    L += table(["Phương pháp", "ONMI", "MMR", "Acc", "Frac", "Độ phủ"], rows)


def timing_runs(ds, m):
    return {x["net_id"]: x for p in (timing.OUT / ds / m).glob("*.json") if (x := jobs.read_ok(p))}


def table4(L):
    rows_def = [("BM1 (18)", "test1", None), ("BM2 (10)", "test2", None), ("Collins", "test3", "collins2007"),
                ("Gavin", "test3", "gavin2006"), ("Krogan-C", "test3", "krogan2006_core"),
                ("Krogan-E", "test3", "krogan2006_extended"), ("N = 5000 (6)", LARGE, None)]
    med = lambda v: statistics.median(v) if v else None
    f0 = lambda x: "-" if x is None else "{:,.0f}".format(x)
    rows, ratios = [], {}
    for label, ds, net in rows_def:
        pick = (lambda d: {k: v for k, v in d.items() if k == net}) if net else (lambda d: d)
        t = {m: med([x["wall_seconds"] for x in pick(timing_runs(ds, m)).values()])
             for m in ("proposed", "proposed_no_ot", "wghac", "oslom")}
        ph = med([x["info"]["step_seconds"]["F_phase2"] for x in pick(timing_runs(ds, "proposed")).values()])
        ratios[label] = t["proposed"] / t["proposed_no_ot"]
        rows.append([label, f0(t["proposed"]), f0(t["proposed_no_ot"]), f0(t["wghac"]),
                     "%.2f×" % (t["wghac"] / t["proposed"]) if t["wghac"] else "-", f0(t["oslom"]), "%.1f" % ph])
    L += ["## Bảng 4. Thời gian chạy, trung vị (s)", "",
          "Giao thức `experiments/timing.py`. Ratio = wGHAC / DOT-CCM; Ph. II: thời gian Pha II của DOT-CCM.", ""]
    L += table(["Bộ", "DOT-CCM", "Không OT", "wGHAC", "Ratio", "OSLOM", "Ph. II"], rows)
    synth = [ratios[k] for k in ("BM1 (18)", "BM2 (10)", "N = 5000 (6)")]
    L += ["DOT-CCM / không OT trên LFR: %.1f-%.1f×; trên mọi dòng: %.1f-%.1f×." % (
        min(synth), max(synth), min(ratios.values()), max(ratios.values())), ""]


def table5(L):
    full = {ds: ablation.load("base", ds) for ds in SETS4}
    rows_def = [("Bỏ Pha II", "base", "no_phase2"), ("Bỏ nén log", "no_log", "no_log"), ("Không OT", "no_ot", "no_ot"),
                ("Mật độ thay cho rho", "base", "density"), ("Pha II, ≥ 2 cạnh tới lõi", "base", "min_edges")]
    cells, wl = {}, {}
    for ds in SETS4:
        k = MAIN_METRIC[ds]
        other = {g: ablation.load(g, ds) for g in ("no_log", "no_ot")}
        tests = []
        for label, group, v in rows_def:
            src = full[ds] if group == "base" else other[group]
            vals = {n: (src[n][v]["scores"][k], fv["full"]["scores"][k]) for n, fv in full[ds].items() if n in src}
            if ds in ("test1", "test2"):
                res = paired(pairs(vals, ds))
                tests.append((label, res["p"]))
                cells[(label, ds)] = [res["diff"], None]
                wl[(label, ds)] = res
            else:
                cells[(label, ds)] = [statistics.mean(a - b for a, b in vals.values()), None]
        for (label, _), adj in zip(tests, holm([p for _, p in tests])):
            cells[(label, ds)][1] = adj
    base = {ds: statistics.mean(fv["full"]["scores"][MAIN_METRIC[ds]] for fv in full[ds].values()) for ds in SETS4}
    rows = [["Đầy đủ", "%.3f" % base["test1"], "", "%.3f" % base["test2"], "", "%.3f" % base["test3"],
             "%.3f" % base[LARGE]]]
    for label, _, _ in rows_def:
        c = [cells[(label, ds)] for ds in SETS4]
        rows.append([label, fd(c[0][0]), fp(c[0][1]), fd(c[1][0]), fp(c[1][1]), fd(c[2][0]), fd(c[3][0])])
    L += ["## Bảng 5. Bóc tách (ONMI; BM3 dùng ONMI trên protein có nhãn)", "",
          "Chênh = biến thể − đầy đủ; p Holm: Wilcoxon theo cặp, Holm trên 5 biến thể của mỗi bộ.", ""]
    L += table(["Biến thể", "BM1", "p Holm", "BM2", "p Holm", "BM3", "N = 5000"], rows)
    r = wl[("Không OT", "test2")]
    L += ["Không OT trên BM2: thắng/thua/hòa của biến thể %d/%d/%d." % (r["win"], r["lose"], r["tie"]), ""]
    for ds in ("test1", "test2"):
        x = full[ds]
        L.append("%s: ONF1 đầy đủ %.3f, không OT %.3f, bỏ Pha II %.3f (mạng có chồng lấn)." % (
            datasets.LABEL[ds], mean([v["full"]["scores"]["onf1"] for v in x.values()]),
            mean([v["no_ot"]["scores"]["onf1"] for v in ablation.load("no_ot", ds).values()]),
            mean([v["no_phase2"]["scores"]["onf1"] for v in x.values()])))
    L.append("")
    sens(L)


def sens(L):
    def from_q(ds):
        return {n: (r["configs"]["cp_node_0.1"]["scores"][MAIN_METRIC[ds]],
                    r["configs"]["cp_node_0.05"]["scores"][MAIN_METRIC[ds]]) for n, r in sensitivity.load("q", ds).items()}

    def from_p1(name):
        return lambda ds: {n: (r["variants"][name]["scores"][MAIN_METRIC[ds]],
                               r["variants"]["base"]["scores"][MAIN_METRIC[ds]])
                           for n, r in sensitivity.load("phase1", ds).items()}
    rows_def = [("q = 0,10", from_q)] + [(lab, from_p1(nm)) for lab, nm in (
        ("tau = 0,2", "tau_0.2"), ("tau = 0,4", "tau_0.4"), ("m = 3", "m_3"), ("m = 8", "m_8"),
        ("hệ số gốc 1,25", "root_1.25"), ("hệ số gốc 2", "root_2.0"))]
    rows = []
    for label, get in rows_def:
        row = [label]
        for ds in SETS4:
            vals = get(ds)
            if ds in ("test1", "test2"):
                res = paired(pairs(vals, ds))
                row += [fd(res["diff"]), fp(res["p"])]
            else:
                row.append(fd(statistics.mean(a - b for a, b in vals.values())))
        rows.append(row)
    L += ["Độ nhạy sau khi khóa cấu hình (chênh so với v3; p Wilcoxon hai phía chưa hiệu chỉnh):", ""]
    L += table(["Thay đổi", "BM1", "p", "BM2", "p", "BM3", "N = 5000"], rows)
    p1 = sensitivity.load("phase1", "test3")
    L += ["BM3, MMR trung bình: v3 %.3f, m = 3: %.3f." % (
        mean([r["variants"]["base"]["scores"]["cx_mmr"] for r in p1.values()]),
        mean([r["variants"]["m_3"]["scores"]["cx_mmr"] for r in p1.values()])), ""]


def table6(L):
    full, no = {}, {}
    for ds in ("test1", "test2"):
        meta = {d["net_id"]: d for d in datasets.list_networks(ds)}
        f, n = ablation.load("base", ds), ablation.load("no_ot", ds)
        for k, v in f.items():
            full[(ds, k)] = (meta[k], v["full"]["scores"]["onmi_mgh"])
        for k, v in n.items():
            no[(ds, k)] = v["no_ot"]["scores"]["onmi_mgh"]

    def stratum(label, ds, cond):
        keys = [k for k, (m, _) in full.items() if k[0] == ds and cond(m)]
        a, b = mean([full[k][1] for k in keys]), mean([no[k] for k in keys])
        return ["%s %s (%d)" % (datasets.LABEL[ds], label, len(keys)), "%.3f" % a, "%.3f" % b,
                ("%+.4f" if abs(a - b) < 0.001 else "%+.3f") % (a - b)]
    on = lambda m: float(m["on"] or 0)
    rows = [stratum(r, "test1", lambda m, r=r: m["regime"] == r) for r in ("INJ", "FLAT", "PERM")]
    rows += [stratum("µ=%s" % mu, "test1", lambda m, mu=mu: float(m["mu"]) == mu) for mu in (0.1, 0.3, 0.5)]
    rows += [stratum("on=%d" % o, "test1", lambda m, o=o: on(m) == o) for o in (0, 200, 400)]
    rows += [stratum("om=%d" % o, "test1", lambda m, o=o: on(m) > 0 and int(m["om"]) == o) for o in (2, 3, 4, 6)]
    rows += [stratum("(µt, µw)=(%s, %s)" % mm, "test2", lambda m, mm=mm: (float(m["mu"]), float(m["mu_w"])) == mm)
             for mm in ((0.1, 0.1), (0.3, 0.3), (0.5, 0.1), (0.5, 0.3), (0.5, 0.5))]
    rows += [stratum("on=%d" % o, "test2", lambda m, o=o: on(m) == o) for o in (0, 100, 300)]
    rows += [stratum("om=%d" % o, "test2", lambda m, o=o: on(m) > 0 and int(m["om"]) == o) for o in (2, 4)]
    L += ["## Bảng 6. ONMI theo tầng: đầy đủ và không OT", "", "Δ = đầy đủ − không OT; các tầng chồng lên nhau.", ""]
    L += table(["Tầng (số mạng)", "Đầy đủ", "Không OT", "Δ"], rows)


def held_out(runs, L):
    d = phase2_rows(datasets.LOCKED, configs=[V3])
    rows = []
    for ds in datasets.LOCKED:
        for c, lab in ((V3, "DOT-CCM"), ("v2", "DOT-CCM v2"), ("phase1_only", "Pha I, không Pha II")):
            x = d[(d.dataset == ds) & (d.config == c)]
            rows.append([lab, ds, f3(x.onmi_mgh.mean()), f3(x[x.overlap_truth].onf1.mean()), f3(x.omega.mean()),
                         "%.1f" % x.added.mean(), "%.1f" % x.false_added.mean()])
        o = runs[(runs.dataset == ds) & (runs.method == "oslom") & (runs.convention == "drop")]
        rows.append(["OSLOM", ds, f3(o.onmi_mgh.mean()), "-", f3(o.omega.mean()), "-", "-"])
    L += ["## Tập khóa (52 mạng, chạy một lần với cấu hình đã khóa)", "",
          "lock1 sinh như BM1 (27 mạng), lock2 như BM2 (25 mạng).", ""]
    L += table(["Dòng", "Bộ", "ONMI", "ONF1", "Omega", "Mức thuộc thêm (TB)", "Sai (TB)"], rows)


def n5000(runs, L):
    x = runs[(runs.dataset == LARGE) & (runs.convention == "drop")]
    v2 = phase2_rows([LARGE], configs=[])
    rows = []
    for m in ["proposed"] + [b for b in S.METHODS if b not in ("proposed", "wghac")]:
        y = x[x.method == m]
        rows.append([NAMES[m], f3(y.onmi_mgh.mean()), f3(y[y["on"].astype(float) > 0].onf1.mean())])
    rows.append([NAMES["proposed_v2"], f3(v2[v2.config == "v2"].onmi_mgh.mean()),
                 f3(v2[(v2.config == "v2") & v2.overlap_truth].onf1.mean())])
    rows.sort(key=lambda r: -float(r[1]))
    L += ["## N = 5000 (6 mạng)", "", "wGHAC không chạy: thời gian ngoại suy 16-19 giờ mỗi mạng, quá giới hạn 6 giờ.", ""]
    L += table(["Phương pháp", "ONMI", "ONF1"], rows)


def text_numbers(L):
    hs = pd.DataFrame(heights.rows())
    lfr = hs[hs.dataset.isin(["test1", "test2", LARGE])]
    brain = jobs.read_ok(applications.path("brain_coactivation", "proposed"))
    L += ["## Các số khác trong bài", "",
          "- Đảo độ cao (cây Pha I trên mọi mạng LFR đã chạy, %d cây): trung vị tỉ lệ nút trong bị đảo %.1f%%; trên mọi "
          "cây %d: %.1f%%." % (len(lfr), 100 * lfr.share_inverted.median(), len(hs), 100 * hs.share_inverted.median()),
          "- Vùng não người: DOT-CCM %.0f s; wGHAC: %s." % (brain["wall_seconds"],
                                                           applications._status("brain_coactivation", "wghac")), ""]


def checks(L):
    def count(xs):
        xs = list(xs)
        return "%d / %d" % (sum(bool(x) for x in xs), len(xs))
    abl = [r.get("matches_v3") for p in (ablation.OUT / "base").glob("*/*.json") if (r := jobs.read_ok(p))]
    p1 = [r.get("matches_v3") for ds in sensitivity.SETS for r in sensitivity.load("phase1", ds).values()]
    q = [r.get("matches_phase2") for ds in sensitivity.SETS for r in sensitivity.load("q", ds).values()]
    old = [jobs.read_ok(p).get("old_matches_tree_cache") for p in phase2.OUT.glob("*/*.json")]
    L += ["## Kiểm tra tái lập", "",
          "- Bóc tách, bản đầy đủ dựng lại từ cây trùng phủ DOT-CCM: %s mạng." % count(abl),
          "- Độ nhạy Pha I, bản gốc trùng phủ DOT-CCM: %s; độ nhạy q, q = 0,05 trùng: %s." % (count(p1), count(q)),
          "- Pha II cũ trên lõi v3 trùng bộ đệm cây: %s." % count(old), ""]


def main():
    runs = scores()
    L = ["# Kết quả của bài", "", "Sinh bằng `python3 -m experiments.report` từ `results/`. BM1 = test1, BM2 = test2, "
         "BM3 = test3 trong mã.", ""]
    selection(L)
    table1(runs, L)
    table2(L)
    table3(runs, L)
    table4(L)
    table5(L)
    table6(L)
    held_out(runs, L)
    n5000(runs, L)
    text_numbers(L)
    checks(L)
    OUT.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
