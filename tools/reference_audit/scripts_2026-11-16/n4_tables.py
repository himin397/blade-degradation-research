"""N-4：Paper 2 の表・本文に書く DEL の値を、再生成後の CSV から表示桁で出す（読み取りのみ）。
引数に作業前の写しフォルダを渡すと、尺度に依らない量（変化率など）の旧値も並べる。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
BEFORE = Path(sys.argv[1]) if len(sys.argv) > 1 else None
R = REPO / "phase5_openfast_shm/openfast_cases/results"
S = REPO / "phase3_scada"


def f0(x):
    return f"{x:,.0f}"


def matrix(csv):
    df = pd.read_csv(csv)
    pv = df[df["TI"] >= 0.079].pivot(index="V", columns="TI", values="DEL_mean")
    for v, row in pv.iterrows():
        print(f"| {int(v)} | " + " | ".join(f0(x) for x in row) + " |")


print("== Table 7 (NREL 5MW, del_matrix_ms.csv)"); matrix(R / "del_matrix_ms.csv")
print("== Table 9 (MM82, del_matrix_mm82.csv)"); matrix(R / "del_matrix_mm82.csv")

print("== Table 7b (lifetime_del_stage3.csv)")
lt = pd.read_csv(R / "lifetime_del_stage3.csv")
for _, r in lt.iterrows():
    print(f"| {r.iloc[0]} | " + " | ".join(f0(x) for x in r.iloc[1:]) + " |")

print("== Table 8: V10/TI14 6-seed means（シード別は n4_perseed_v10ti14.py）")
for name, f in [("NREL", "del_matrix_ms.csv"), ("MM82", "del_matrix_mm82.csv")]:
    d = pd.read_csv(R / f)
    print(f"  {name}: {float(d[(d.V == 10) & np.isclose(d.TI, 0.14)].DEL_mean.iloc[0]):.2f}")

print("== Table 12 (penmanshiel_fleet_monthly_v2.csv)")
fl = pd.read_csv(S / "penmanshiel_fleet_monthly_v2.csv")
print("  " + " | ".join(f"{int(m)}:{f0(d)}" for m, d in zip(fl.month, fl.DEL_est_kNm)))

print("== Table 13: 台別の年平均（penmanshiel_monthly_del_v2.csv の月次の単純平均）")
mv = pd.read_csv(S / "penmanshiel_monthly_del_v2.csv")
ann = mv.groupby("turbine_id")["DEL_est_kNm"].mean()
print("  " + " | ".join(f"{t}:{v:.2f}→{f0(v)}" for t, v in ann.items()))
print(f"  台間の幅 {ann.min():.1f}〜{ann.max():.1f}, (max-min)/mean = {100 * (ann.max() - ann.min()) / ann.mean():.2f}%, (max-min)/min = {100 * (ann.max() / ann.min() - 1):.2f}%")
i = mv["DEL_est_kNm"].idxmax()
print(f"  タービン別月次の最大: {mv.loc[i, 'DEL_est_kNm']} ({mv.loc[i, 'turbine_id']}, month {mv.loc[i, 'month']})")
pt = mv.groupby("turbine_id")["DEL_pointinterp_kNm"].mean()
print("  簡便法（点補間）の台別年平均: " + " | ".join(f"{t}:{v:.1f}" for t, v in pt.items()))
print(f"  簡便法/主法 − 1（年間、台別）: {100 * (pt / ann - 1).min():+.2f}%〜{100 * (pt / ann - 1).max():+.2f}%")
rel = mv["DEL_pointinterp_kNm"] / mv["DEL_est_kNm"] - 1
print(f"  簡便法/主法 − 1（タービン別月次、n={len(rel)}）: {100 * rel.min():+.2f}%〜{100 * rel.max():+.2f}%（平均 {100 * rel.mean():+.2f}%）")

print("== Table 14 (longitudinal_annual_del_v2.csv) と、月次値（小数1桁）からの年平均")
la = pd.read_csv(S / "longitudinal_annual_del_v2.csv")
lm = pd.read_csv(S / "longitudinal_del_T01_v2.csv")
am = lm.groupby("year")["DEL_est_kNm"].mean()
for _, r in la.iterrows():
    print(f"  {int(r.year)}: 表 {f0(r.DEL_annual_kNm)} | 月次からの平均 {am[int(r.year)]:.2f}")
print(f"  2017→2020: 月次からの平均で {am[2020] - am[2017]:+.1f} kN·m, {100 * (am[2020] / am[2017] - 1):+.2f}% | "
      f"表の整数値で {la.set_index('year').DEL_annual_kNm[2020] - la.set_index('year').DEL_annual_kNm[2017]:+.0f}, "
      f"{100 * (la.set_index('year').DEL_annual_kNm[2020] / la.set_index('year').DEL_annual_kNm[2017] - 1):+.2f}%")
if BEFORE:
    lo = pd.read_csv(BEFORE / "phase3_scada/longitudinal_del_T01_v2.csv")
    ao = lo.groupby("year")["DEL_est_kNm"].mean()
    print(f"  （旧）2017→2020: 月次からの平均で {ao[2020] - ao[2017]:+.1f} kN·m, {100 * (ao[2020] / ao[2017] - 1):+.2f}%（年平均 {ao[2017]:.2f} → {ao[2020]:.2f}）")
    mo = pd.read_csv(BEFORE / "phase3_scada/penmanshiel_monthly_del_v2.csv")
    ro = mo["DEL_pointinterp_kNm"] / mo["DEL_est_kNm"] - 1
    print(f"  （旧）簡便法/主法 − 1（月次）: {100 * ro.min():+.2f}%〜{100 * ro.max():+.2f}%（平均 {100 * ro.mean():+.2f}%）")
old_l = pd.read_csv(S / "longitudinal_del_T01.csv")
print(f"  旧版スクリプトの T01 2020 年平均: 点補間（phase3_penmanshiel 系）{pt['T01']:.1f} / phase_L {old_l[old_l.year == 2020].DEL_est_kNm.mean():.1f}")

print("== Table A1 (del_comparison_dlc12_vs_dlc13.csv)")
dc = pd.read_csv(R / "del_comparison_dlc12_vs_dlc13.csv")
for _, r in dc.iterrows():
    print(f"| {int(r.V)} | {f0(r.DEL_dlc13_mean)} | ×{r.ratio_vs_ti14:.1f} |")

print("== Table B1 の DLC 1.2 DEL 列 (dlc21_vs_dlc12.csv)")
d21 = pd.read_csv(R / "dlc21_vs_dlc12.csv")
print("  " + " | ".join(f"{int(v)}:{f0(x)}" for v, x in zip(d21.V, d21.DLC12_DEL_kNm)))

print("== べき平均 / 算術平均（T01 2020、a9 の試算に相当する比は尺度に依らない）: 再計算していない")
