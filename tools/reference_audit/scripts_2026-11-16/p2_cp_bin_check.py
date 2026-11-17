"""Codex codex-04 指摘3の確認：Cp_max・AEP_est のビン中心のずれ（読み取りのみ）。
penmanshiel_power_curve.py:183-186 と penmanshiel_longitudinal.py:153-155 は、区間 (c-0.25, c+0.25] に c+0.25 のラベルを付ける。
保存済みのビン別パワーカーブから、(i) 既存のラベル、(ii) 正しい中心（ラベル - 0.25）、(iii) ビン内の平均風速（fleet 側のみ保存）で
Cp_max（中心 5〜10 m/s）と AEP_est（Weibull k=2）を計算し直して並べる。Table 13（2020・5台）と Table 14（T01・年別）。

注意（2026-11-17）：このスクリプトは、修正前の結果ファイル（git の 1e4ae83 時点。v_bin が区間の上端）に対してだけ有効。
同日にコードのラベルを区間の中心に直して結果ファイルを作り直したので、いまの作業ツリーに対して実行すると 0.25 m/s を二重に引く。
修正後の照合は n7_rerun_check.py（修正前の版を git から読んで比べる）を使う。
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import gamma
from scipy.stats import weibull_min

REPO = Path(__file__).resolve().parents[3]
D = REPO / "phase3_scada"
RHO, A, BW = 1.225, np.pi * 41.0 ** 2, 0.5


def cp_max(pc, vcol):
    cp = pc["power_mean"] * 1000 / (0.5 * RHO * A * pc[vcol] ** 3)
    cp = cp.where(cp.between(0, 0.65))
    sel = pc[vcol].between(5, 10)
    return cp[sel].max()


def aep(pc, vcol, v_mean):
    c = v_mean / gamma(1 + 1 / 2.0)
    p = pc["power_mean"]
    ok = p.notna() & (p >= 0)
    return float((p[ok] * weibull_min.pdf(pc.loc[ok, vcol], 2.0, scale=c) * BW * 8760).sum() / 1000)


pc = pd.read_csv(D / "penmanshiel_power_curves.csv")
pc["v_ctr"] = pc["v_bin"] - 0.25
summ = pd.read_csv(D / "penmanshiel_performance_summary.csv").set_index("turbine_id")
print("== Table 13 (fleet 2020)")
rows = []
for tid, g in pc.groupby("turbine_id"):
    vm = summ.loc[tid, "v_mean"]
    r = dict(tid=tid, cp_rep=summ.loc[tid, "Cp_max"], cp_lab=cp_max(g, "v_bin"), cp_ctr=cp_max(g, "v_ctr"), cp_vmean=cp_max(g, "v_mean"),
             aep_rep=summ.loc[tid, "AEP_MWh"], aep_lab=aep(g, "v_bin", vm), aep_ctr=aep(g, "v_ctr", vm))
    rows.append(r)
t = pd.DataFrame(rows).set_index("tid")
t["aep_rep_vs_fleet_%"] = 100 * (t.aep_rep / t.aep_rep.mean() - 1)
t["aep_ctr_vs_fleet_%"] = 100 * (t.aep_ctr / t.aep_ctr.mean() - 1)
print(t.round(4).to_string())
print(f"Cp_max ratio corrected/reported: {(t.cp_ctr / t.cp_rep).min():.3f}-{(t.cp_ctr / t.cp_rep).max():.3f}; "
      f"AEP ratio: {(t.aep_ctr / t.aep_rep).min():.3f}-{(t.aep_ctr / t.aep_rep).max():.3f}")

lp = pd.read_csv(D / "longitudinal_power_curves.csv")
lp["v_ctr"] = lp["v_bin"] - 0.25
ls = pd.read_csv(D / "longitudinal_annual_summary.csv").set_index("year")
print("== Table 14 (T01 by year)")
rows = []
for y, g in lp.groupby("year"):
    vm = ls.loc[y, "v_mean"]
    rows.append(dict(year=y, cp_rep=ls.loc[y, "Cp_max"], cp_lab=cp_max(g, "v_bin"), cp_ctr=cp_max(g, "v_ctr"),
                     aep_rep=ls.loc[y, "AEP_MWh"], aep_ctr=aep(g, "v_ctr", vm)))
print(pd.DataFrame(rows).set_index("year").round(4).to_string())
