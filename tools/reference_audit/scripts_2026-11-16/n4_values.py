"""N-4：原稿で使われる代表値の 旧 → 新（読み取りのみ）。
旧＝作業前の写し（引数のフォルダ）、新＝再生成後の作業ツリー。
使い方: python n4_values.py <作業前の写しフォルダ>

注意（2026-11-17）：N-4 の出し直しの直後の状態に対する記録。その後の改修で fusion_results.csv の列が
変わった（month → year_month、image_risk_composite → image_risk_total／image_risk_norm）ので、
fusion_results.csv を読む節はいまの作業ツリーでは列が無くて止まる。それより前の DEL の節はそのまま使える。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
BEFORE = Path(sys.argv[1])
R = "phase5_openfast_shm/openfast_cases/results"
S = "phase3_scada"
pd.set_option("display.width", 200)


def both(rel):
    return pd.read_csv(BEFORE / rel), pd.read_csv(REPO / rel)


def cell(df, v, ti, col):
    return float(df[(df["V"] == v) & (np.isclose(df["TI"], ti))][col].iloc[0])


print("== 1. V=10, TI=0.14 の DEL（kN-m）")
for name, f, col in [("NREL 6シード平均", "del_matrix_ms.csv", "DEL_mean"), ("NREL 6シード SD", "del_matrix_ms.csv", "DEL_std"),
                     ("MM82 6シード平均", "del_matrix_mm82.csv", "DEL_mean"), ("MM82 6シード SD", "del_matrix_mm82.csv", "DEL_std"),
                     ("NREL 単一シード・簡易 Rainflow", "del_matrix.csv", "DEL_kNm"),
                     ("NREL 単一シード・標準 Rainflow", "del_single_rainflow_comparison.csv", "DEL_standard")]:
    o, n = both(f"{R}/{f}")
    print(f"  {name}: {cell(o, 10, 0.14, col):.1f} -> {cell(n, 10, 0.14, col):.1f}")

print("\n== 2. DEL マトリクスの最小・最大（kN-m）")
for name, f, col in [("NREL 6シード (del_matrix_ms)", "del_matrix_ms.csv", "DEL_mean"), ("MM82 6シード (del_matrix_mm82)", "del_matrix_mm82.csv", "DEL_mean"),
                     ("NREL 延長 (del_matrix_ms_extended)", "del_matrix_ms_extended.csv", "DEL_mean"), ("NREL 単一シード簡易 (del_matrix)", "del_matrix.csv", "DEL_kNm")]:
    o, n = both(f"{R}/{f}")
    io, i_n = o[col].idxmin(), n[col].idxmin()
    jo, j_n = o[col].idxmax(), n[col].idxmax()
    print(f"  {name}: min {o[col].min():.1f} -> {n[col].min():.1f} (V={n.loc[i_n, 'V']}, TI={n.loc[i_n, 'TI']}; 旧も同じ位置={io == i_n}) | "
          f"max {o[col].max():.1f} -> {n[col].max():.1f} (V={n.loc[j_n, 'V']}, TI={n.loc[j_n, 'TI']}; 旧も同じ位置={jo == j_n})")

print("\n== 3. 新しい DEL マトリクス（6シード平均、kN-m。旧 = 新 × 1.856370）")
for name, f in [("NREL 5MW", "del_matrix_ms.csv"), ("MM82", "del_matrix_mm82.csv"), ("NREL 延長", "del_matrix_ms_extended.csv")]:
    n = pd.read_csv(REPO / R / f)
    print(f"-- {name}")
    print(n.pivot(index="V", columns="TI", values="DEL_mean").round(1).to_string())

print("\n== 4. 長期 DEL（kN-m）")
for f in ["lifetime_del_stage2.csv", "lifetime_del_stage3.csv"]:
    o, n = both(f"{R}/{f}")
    print(f"-- {f} 旧"); print(o.round(1).to_string(index=False))
    print(f"-- {f} 新"); print(n.round(1).to_string(index=False))

print("\n== 5. DLC 1.2 対 DLC 1.3（kN-m。比は不変）")
o, n = both(f"{R}/del_comparison_dlc12_vs_dlc13.csv")
t = pd.DataFrame({"V": n["V"], "dlc13_old": o["DEL_dlc13_mean"], "dlc13_new": n["DEL_dlc13_mean"],
                  "dlc12_ti14_old": o["DEL_dlc12_ti14"], "dlc12_ti14_new": n["DEL_dlc12_ti14"],
                  "dlc12_ti08_old": o["DEL_dlc12_ti08"], "dlc12_ti08_new": n["DEL_dlc12_ti08"],
                  "ratio_ti14": n["ratio_vs_ti14"], "ratio_ti08": n["ratio_vs_ti08"]})
print(t.round(1).assign(ratio_ti14=t.ratio_ti14.round(3), ratio_ti08=t.ratio_ti08.round(3)).to_string(index=False))

print("\n== 6. DLC 2.1 対比表の DLC12_DEL_kNm（MM82・TI=0.14）")
o, n = both(f"{R}/dlc21_vs_dlc12.csv")
print(pd.DataFrame({"V": n["V"], "old": o["DLC12_DEL_kNm"], "new": n["DLC12_DEL_kNm"]}).to_string(index=False))

print("\n== 7. Penmanshiel 2020：台別の年平均（レコード別補間 v2 の月次の平均、kN-m）")
o, n = both(f"{S}/penmanshiel_monthly_del_v2.csv")
for col in ["DEL_est_kNm", "DEL_pointinterp_kNm"]:
    a, b = o.groupby("turbine_id")[col].mean(), n.groupby("turbine_id")[col].mean()
    print(f"-- {col}"); print(pd.DataFrame({"old": a.round(1), "new": b.round(1)}).T.to_string())
    print(f"   フリート平均 {a.mean():.1f} -> {b.mean():.1f} | 台間の幅 (max-min)/mean {100 * (a.max() - a.min()) / a.mean():.2f}% -> {100 * (b.max() - b.min()) / b.mean():.2f}%"
          f" | 月次の min〜max {o[col].min():.0f}〜{o[col].max():.0f} -> {n[col].min():.0f}〜{n[col].max():.0f}")

print("\n== 8. Penmanshiel 2020：フリート月次（v2、kN-m）")
o, n = both(f"{S}/penmanshiel_fleet_monthly_v2.csv")
print(pd.DataFrame({"month": n["month"], "V_mean": n["V_mean"], "TI_med": n["TI_med"], "DEL_old": o["DEL_est_kNm"], "DEL_new": n["DEL_est_kNm"],
                    "point_old": o["DEL_pointinterp_kNm"], "point_new": n["DEL_pointinterp_kNm"]}).to_string(index=False))

print("\n== 9. T01 縦断：年次（v2、kN-m）")
o, n = both(f"{S}/longitudinal_annual_del_v2.csv")
print(pd.DataFrame({"year": n["year"], "n_months": n["n_months"], "DEL_old": o["DEL_annual_kNm"], "DEL_new": n["DEL_annual_kNm"],
                    "point_old": o["DEL_annual_pointinterp_kNm"], "point_new": n["DEL_annual_pointinterp_kNm"]}).to_string(index=False))
a, b = o.set_index("year")["DEL_annual_kNm"], n.set_index("year")["DEL_annual_kNm"]
print(f"   2017→2020 の変化率（丸めた年次値から）: 旧 {100 * (a[2020] / a[2017] - 1):+.2f}% / 新 {100 * (b[2020] / b[2017] - 1):+.2f}%")

print("\n== 10. 旧方式の月次（penmanshiel_monthly_del.csv・longitudinal_del_T01.csv）の範囲（kN-m）")
for f in ["penmanshiel_monthly_del.csv", "longitudinal_del_T01.csv", "longitudinal_del_T01_v2.csv"]:
    o, n = both(f"{S}/{f}")
    print(f"  {f}: DEL_est_kNm {o['DEL_est_kNm'].min():.0f}〜{o['DEL_est_kNm'].max():.0f} -> {n['DEL_est_kNm'].min():.0f}〜{n['DEL_est_kNm'].max():.0f}")

print("\n== 11. Kaggle 1台の月次（phase3b_monthly_del.csv、kN-m）")
o, n = both(f"{S}/phase3b_monthly_del.csv")
print(pd.DataFrame({"month": n["month"], "old": o["DEL_est_kNm"], "new": n["DEL_est_kNm"]}).T.to_string(header=False))
print(f"   年平均 {o['DEL_est_kNm'].mean():.0f} -> {n['DEL_est_kNm'].mean():.0f} | 範囲 {o['DEL_est_kNm'].min():.0f}〜{o['DEL_est_kNm'].max():.0f} -> {n['DEL_est_kNm'].min():.0f}〜{n['DEL_est_kNm'].max():.0f}")
ratio_3b = (n["DEL_est_kNm"] / o["DEL_est_kNm"]).to_numpy()

print("\n== 12. fusion_results.csv")
o, n = both("phase4_fusion/fusion_results.csv")
for col in ["DEL_est_kNm", "fatigue_risk_score", "integrated_risk", "integrated_risk_norm", "image_risk_composite"]:
    print(f"  {col}: {o[col].min():.4g}〜{o[col].max():.4g} -> {n[col].min():.4g}〜{n[col].max():.4g}  最大絶対差 {np.max(np.abs(n[col] - o[col])):.3g}")
# fusion の DEL の比が、上流 phase3b_monthly_del.csv（小数1桁に丸めて保存）の月ごとの比と一致するか
r_f = (n["DEL_est_kNm"] / o["DEL_est_kNm"]).to_numpy()
exp = ratio_3b[n["month"].to_numpy(int) - 1]
print(f"  fusion の DEL の比 − 上流の月次 CSV の比：最大絶対差 {np.max(np.abs(r_f - exp)):.2e}（0 に近ければ、c からのずれは上流 CSV の丸めだけで説明できる）")
for a_col, b_col in [("image_risk_composite", "fatigue_risk_score"), ("image_risk_composite", "DEL_est_kNm")]:
    print(f"  Pearson({a_col}, {b_col}): 旧 {o[a_col].corr(o[b_col]):+.4f} / 新 {n[a_col].corr(n[b_col]):+.4f}"
          f" | Spearman: 旧 {o[a_col].corr(o[b_col], method='spearman'):+.4f} / 新 {n[a_col].corr(n[b_col], method='spearman'):+.4f}")
