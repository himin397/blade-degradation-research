"""
08_fig_del_ratio_distribution.py
Paper 2 の DEL 比（MM82 / NREL 5MW）の分布図 fig_del_ratio_distribution.png を作る。

経緯（2026-11-17）：この図を作ったスクリプトがリポジトリに残っていなかったので、
既存の図（2パネル：(a) 40 条件の比のヒストグラム、(b) 風速別の箱ひげ図）に合わせて書き直した。
入力は 07_del_ratio_statistics.py --write が出す results/del_ratio_statistics.csv（V・TI・DEL_ratio）。
比は DEL の尺度（正規化）に依らないので、DEL を 1 Hz 等価に出し直しても図の中身は変わらない。

既存の図との違い：V = 4 m/s の注記「Low-TSR instability」に「(hypothesis)」を付けた
（Paper 2 v10.5 以降、偏差の要因は仮説として書いているため）。

環境: conda env blade-phase3
使い方: python 08_fig_del_ratio_distribution.py [出力先の PNG]（省略時は results/fig_del_ratio_distribution.png）
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
CSV = BASE / "results" / "del_ratio_statistics.csv"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "results" / "fig_del_ratio_distribution.png"

R_MM82, R_NREL = 41.0, 63.0            # ロータ半径 (m)
THEORY = (R_MM82 / R_NREL) ** 3        # 幾何相似の理論比 λ_R^3 = 0.276

df = pd.read_csv(CSV)
need = {"V", "TI", "DEL_ratio"}
if not need.issubset(df.columns):
    raise SystemExit(f"{CSV} に必要な列がありません: {sorted(need - set(df.columns))}")
if df["DEL_ratio"].isna().any():
    raise SystemExit("DEL_ratio に欠損があります。07_del_ratio_statistics.py --write を先に実行してください")

ratio = df["DEL_ratio"]
n_ti = df.groupby("V")["TI"].nunique()

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1, 1.3]})

# (a) ヒストグラム
ax1.hist(ratio, bins=15, color="#5B7DB8", alpha=0.9, edgecolor="white")
ax1.axvline(THEORY, color="red", ls="--", lw=1.5, label=f"Theoretical R³ = {THEORY:.3f}")
ax1.axvline(ratio.mean(), color="#2CA02C", lw=1.5, label=f"Mean = {ratio.mean():.3f}")
ax1.set_xlabel("DEL Ratio (MM82 / NREL 5MW)")
ax1.set_ylabel("Count (V×TI conditions)")
ax1.set_title(f"(a) Distribution of DEL Ratio\n({len(df)} conditions, 6-seed mean each)")
ax1.legend(fontsize=9)

# (b) 風速別の箱ひげ図
speeds = sorted(df["V"].unique())
data = [df.loc[df["V"] == v, "DEL_ratio"].values for v in speeds]
bp = ax2.boxplot(data, positions=speeds, widths=1.2, patch_artist=True,
                 medianprops=dict(color="black", lw=1.5))
for box in bp["boxes"]:
    box.set(facecolor="#5B7DB8", alpha=0.65)
ax2.axhline(THEORY, color="red", ls="--", lw=1.5, label=f"Theoretical R³ = {THEORY:.3f}")
ax2.set_xticks(speeds)
ax2.set_xticklabels([f"{v:g}" for v in speeds])
ax2.set_xlim(min(speeds) - 1, max(speeds) + 1)
pad = 0.03
ax2.set_ylim(ratio.min() - pad, ratio.max() + pad)
ax2.set_xlabel("Wind Speed V (m/s)")
ax2.set_ylabel("DEL Ratio (MM82 / NREL 5MW)")
ti_note = f"{n_ti.iloc[0]} TI levels per box" if n_ti.nunique() == 1 else "TI levels per box vary"
ax2.set_title(f"(b) DEL Ratio by Wind Speed\n({ti_note})")
ax2.legend(fontsize=9)
v_low = min(speeds)
ax2.text(v_low, df.loc[df["V"] == v_low, "DEL_ratio"].min() - 0.004, "Low-TSR instability\n(hypothesis)",
         ha="center", va="top", fontsize=7, color="gray")

fig.tight_layout()
fig.savefig(OUT, dpi=200)
plt.close()
print(f"n = {len(df)}, mean = {ratio.mean():.4f}, min = {ratio.min():.4f}, max = {ratio.max():.4f}, theory = {THEORY:.4f}")
print(f"Saved: {OUT}")
