"""コードを Paper 3 の仕様に合わせた改修（2026-11-17）の照合（読み取りのみ）。
改修前の結果（git の a33facf）と作業ツリーを比べる。式は、このファイルの中で独立に再計算して
許容誤差つきで照合する（試験対象の関数は使わない）。不一致が1つでもあれば終了コード 1。
  (1) Penmanshiel の月次 CSV：列の改名（fatigue_risk_score → wind_proxy_score）と新しい fatigue_risk_score（DEL の min-max）。
      DEL とほかの列が変わっていないこと
  (2) パワーカーブ：中心 25.0 の区間を足した後、既存の区間・Cp_max・AEP_est が変わっていないこと。
      要約 CSV の Cp_max が、ビン別 CSV の中心 5〜10 m/s の最大と一致すること
  (3) fusion_results.csv：部位スコア・DEL が変わらず、列が仕様（Table 2〜4）どおりで、
      合計・3種類の min-max・重み付き和が独立な再計算と一致すること
"""
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
OLD_REV = "a33facf"
TOL = 1e-12          # 式の照合の許容誤差
TOL_1E9 = 1e-9       # 旧実装は分母に +1e-9 を足していたので、新旧の比較だけはこの幅を許す
fails = []


def check(label, ok, detail=""):
    print(f"   [{'OK' if ok else 'NG'}] {label}{(' — ' + detail) if detail else ''}")
    if not ok:
        fails.append(label)


def maxdiff(a, b):
    return float(np.abs(np.asarray(a, dtype=float) - np.asarray(b, dtype=float)).max())


def same_values(a, b):
    """
    欠損の位置が同じ時だけ、欠損でない値どうしの差の最大を返す。欠損の位置が違えば inf を返す。
    pandas の .max() は NaN を飛ばすので、値が新しく欠損になっても差 0 と判定してしまう（Codex codex-07 の指摘3）。
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape or (np.isnan(a) != np.isnan(b)).any():
        return float("inf")
    ok = ~np.isnan(a)
    return float(np.abs(a[ok] - b[ok]).max()) if ok.any() else 0.0


def mm(x):
    x = np.asarray(x, dtype=float)
    return (x - x.min()) / (x.max() - x.min())


def old(rel):
    out = subprocess.run(["git", "-C", str(REPO), "show", f"{OLD_REV}:{rel}"],
                         check=True, capture_output=True, text=True).stdout
    return pd.read_csv(io.StringIO(out))


def new(rel):
    return pd.read_csv(REPO / rel)


print("== (0) self-check of the comparison helper")
check("same_values：新しく欠損になった値は不一致（inf）", same_values([0.4, 0.5], [np.nan, 0.5]) == float("inf"))
check("same_values：欠損の位置が同じなら、残りの値の差", same_values([np.nan, 0.5], [np.nan, 0.75]) == 0.25)
check("same_values：長さが違えば不一致（inf）", same_values([0.4, 0.5], [0.4]) == float("inf"))

print("== (1) Penmanshiel monthly CSVs")
for rel in ["phase3_scada/penmanshiel_monthly_del.csv", "phase3_scada/penmanshiel_monthly_del_v2.csv"]:
    o, n = old(rel), new(rel)
    print(f"-- {rel}: rows {len(o)} -> {len(n)}")
    check("行数が同じ", len(o) == len(n))
    check("列は旧い列（fatigue_risk_score を除く）＋ wind_proxy_score ＋ fatigue_risk_score",
          list(n.columns) == [c for c in o.columns if c != "fatigue_risk_score"] + ["wind_proxy_score", "fatigue_risk_score"],
          str(list(n.columns)))
    for c in [c for c in o.columns if c != "fatigue_risk_score"]:
        if pd.api.types.is_numeric_dtype(o[c]):
            check(f"{c} は不変", maxdiff(o[c], n[c]) == 0, f"max|diff|={maxdiff(o[c], n[c]):.3g}")
        else:
            check(f"{c} は不変", (o[c].astype(str) == n[c].astype(str)).all())
    check("wind_proxy_score は旧 fatigue_risk_score と同じ", maxdiff(n["wind_proxy_score"], o["fatigue_risk_score"]) == 0)
    check("新 fatigue_risk_score ＝ min-max(DEL_est_kNm)（独立な再計算）",
          maxdiff(n["fatigue_risk_score"], mm(n["DEL_est_kNm"])) <= TOL,
          f"max|diff|={maxdiff(n['fatigue_risk_score'], mm(n['DEL_est_kNm'])):.3g}")
    check("新 fatigue_risk_score は最小 0・最大 1", n["fatigue_risk_score"].min() == 0 and n["fatigue_risk_score"].max() == 1)
    d = n["DEL_est_kNm"]
    rho = n[["DEL_est_kNm", "fatigue_risk_score", "wind_proxy_score"]].corr(method="spearman")
    print(f"   min at {n.loc[d.idxmin(), ['turbine_id', 'month']].tolist()} max at {n.loc[d.idxmax(), ['turbine_id', 'month']].tolist()}; "
          f"Spearman(DEL, fatigue_risk_score)={rho.loc['DEL_est_kNm', 'fatigue_risk_score']:.4f}; "
          f"Spearman(DEL, wind_proxy_score)={rho.loc['DEL_est_kNm', 'wind_proxy_score']:.4f}")
    check("Spearman(DEL, fatigue_risk_score) = 1", abs(rho.loc["DEL_est_kNm", "fatigue_risk_score"] - 1) <= TOL)
for rel in ["phase3_scada/penmanshiel_fleet_monthly_v2.csv", "phase3_scada/longitudinal_del_T01_v2.csv",
            "phase3_scada/longitudinal_annual_del_v2.csv"]:
    print(f"-- {rel}")
    check("改修前と同一", old(rel).equals(new(rel)))

print("== (2) power curves with the added top bin (centre 25.0)")
for rel, key in [("phase3_scada/penmanshiel_power_curves.csv", "turbine_id"),
                 ("phase3_scada/longitudinal_power_curves.csv", "year")]:
    o, n = old(rel), new(rel)
    m = o.merge(n, on=[key, "v_bin"], how="outer", suffixes=("_o", "_n"), indicator=True)
    both = m[m["_merge"] == "both"]
    added = m[m["_merge"] == "right_only"]
    lost = m[m["_merge"] == "left_only"]
    num = [c for c in o.columns if c not in (key, "v_bin") and pd.api.types.is_numeric_dtype(o[c])]
    dmax = max(same_values(both[f"{c}_o"], both[f"{c}_n"]) for c in num)
    print(f"-- {rel}: rows {len(o)} -> {len(n)}, matched {len(both)}, added {len(added)}, lost {len(lost)}")
    check("既存の区間は全部残り、値は不変（欠損の位置も同じ）", len(lost) == 0 and len(both) == len(o) and dmax == 0,
          f"max|diff|={dmax:.3g}（inf は欠損の位置の違い）")
    check("足された行は中心 25.0 の区間だけ", len(added) == 0 or (added["v_bin"] == 25.0).all(), f"added {len(added)}")
    if len(added):
        print(added[[key, "v_bin", "n_records_n", "power_mean_n"]].to_string(index=False))
for rel, pc_rel, key in [("phase3_scada/penmanshiel_performance_summary.csv", "phase3_scada/penmanshiel_power_curves.csv", "turbine_id"),
                         ("phase3_scada/longitudinal_annual_summary.csv", "phase3_scada/longitudinal_power_curves.csv", "year")]:
    o, n = old(rel), new(rel)
    print(f"-- {rel}")
    for c in [c for c in o.columns if pd.api.types.is_numeric_dtype(o[c])]:
        check(f"{c} は不変", maxdiff(o[c], n[c]) == 0)
    pc = new(pc_rel)
    peak = pc[pc["v_bin"].between(5, 10)].groupby(key)["Cp"].max()
    summ = n.set_index(key)["Cp_max"]
    peak = peak.reindex(summ.index)
    missing = int(peak.isna().sum() + summ.isna().sum())   # 比べる値が無い組（.max() は NaN を飛ばすので別に数える）
    d = float((peak - summ).abs().max())
    check("要約の Cp_max ＝ ビン別 CSV の中心 5〜10 m/s の最大（全部の組で比べられる）", missing == 0 and d <= 5e-5,
          f"比べる値が無い組 {missing}・max|diff|={d:.3g}（年別の要約は小数4桁に丸めて保存）")

print("== (3) fusion_results.csv")
o, n = old("phase4_fusion/fusion_results.csv"), new("phase4_fusion/fusion_results.csv")
cols = ["turbine_id", "year_month", "tip_score", "mid_score", "root_score", "image_risk_total", "image_risk_norm",
        "hrs_above_rated", "mean_ti", "DEL_est_kNm", "fatigue_risk_score", "integrated_risk", "integrated_risk_norm"]
check("列は Table 2〜4 どおりの13列", list(n.columns) == cols, str(list(n.columns)))
o["year_month"] = ["2018-%02d" % m_ for m_ in o["month"]]
m = o.merge(n, on=["turbine_id", "year_month"], suffixes=("_o", "_n"), validate="one_to_one")
check("60行で、改修前の行と1対1に対応", len(o) == 60 and len(n) == 60 and len(m) == 60, f"old {len(o)} / new {len(n)} / matched {len(m)}")
for c in ["tip_score", "mid_score", "root_score", "hrs_above_rated", "mean_ti", "DEL_est_kNm"]:
    check(f"{c} は不変", maxdiff(m[f"{c}_o"], m[f"{c}_n"]) == 0)
check("fatigue_risk_score は改修前と 1e-9 以内（旧実装の分母の +1e-9 の分）",
      maxdiff(m["fatigue_risk_score_o"], m["fatigue_risk_score_n"]) <= TOL_1E9,
      f"max|diff|={maxdiff(m['fatigue_risk_score_o'], m['fatigue_risk_score_n']):.3g}")
tot = n["tip_score"].to_numpy() + n["mid_score"].to_numpy() + n["root_score"].to_numpy()
check("image_risk_total ＝ tip + mid + root", maxdiff(n["image_risk_total"], tot) <= TOL)
check("image_risk_norm ＝ min-max(image_risk_total)", maxdiff(n["image_risk_norm"], mm(tot)) <= TOL)
check("fatigue_risk_score ＝ min-max(DEL_est_kNm)", maxdiff(n["fatigue_risk_score"], mm(n["DEL_est_kNm"])) <= TOL)
integ = 0.5 * mm(tot) + 0.5 * mm(n["DEL_est_kNm"])
check("integrated_risk ＝ 0.5×image_risk_norm + 0.5×fatigue_risk_score", maxdiff(n["integrated_risk"], integ) <= TOL)
check("integrated_risk_norm ＝ min-max(integrated_risk)", maxdiff(n["integrated_risk_norm"], mm(integ)) <= TOL)
for c in ["image_risk_norm", "fatigue_risk_score", "integrated_risk_norm"]:
    check(f"{c} は最小 0・最大 1", n[c].min() == 0 and n[c].max() == 1)
check("キーは一意で、欠損セルは無い", not n.duplicated(["turbine_id", "year_month"]).any() and int(n.isna().sum().sum()) == 0)
print(f"   ranges: image_risk_total {n['image_risk_total'].min():.3f}-{n['image_risk_total'].max():.3f}; "
      f"DEL {n['DEL_est_kNm'].min():.0f}-{n['DEL_est_kNm'].max():.0f}; integrated_risk {n['integrated_risk'].min():.4f}-{n['integrated_risk'].max():.4f}; "
      f"year_month {sorted(n['year_month'].unique())[0]}..{sorted(n['year_month'].unique())[-1]}; turbines {sorted(n['turbine_id'].unique())}")
print(f"   old image_risk_composite range {o['image_risk_composite'].min():.3f}-{o['image_risk_composite'].max():.3f}; "
      f"old integrated_risk range {o['integrated_risk'].min():.4f}-{o['integrated_risk'].max():.4f}")

print(f"\n不一致 {len(fails)} 件" + ("" if not fails else "：" + "; ".join(fails)))
sys.exit(1 if fails else 0)
