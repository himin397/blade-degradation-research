"""Paper 2・3 の本文数値と CSV の照合（読み取りのみ）。

注意（2026-11-17）：2026-11-16 時点の確認の記録。同日以降に fusion_results.csv の列（month → year_month、
image_risk_composite → image_risk_total／image_risk_norm）と DEL の尺度（1 Hz 等価）が変わったので、
いまの作業ツリーに対して実行すると、列が無い・値が合わない箇所がある。
"""
from pathlib import Path
import csv
import statistics as st

REPO = Path(__file__).resolve().parents[3]
RES = REPO / "phase5_openfast_shm/openfast_cases/results"

rows = list(csv.DictReader(open(RES / "del_ratio_statistics.csv")))
for r in rows:
    for k in r:
        r[k] = float(r[k])

print("== DEL ratio (MM82/NREL), 6-seed means ==")
allr = [r["DEL_ratio"] for r in rows]
print(f"all 40: mean={st.mean(allr):.4f} median={st.median(allr):.4f} sd={st.stdev(allr):.4f} min={min(allr):.4f} max={max(allr):.4f}")
hi = [r["DEL_ratio"] for r in rows if r["V"] >= 8]
print(f"V>=8 cells: n={len(hi)} min={min(hi):.4f} max={max(hi):.4f}")
for v in sorted({r["V"] for r in rows}):
    x = [r["DEL_ratio"] for r in rows if r["V"] == v]
    print(f"  V={v:>4}: mean={st.mean(x):.4f} pstdev={st.pstdev(x):.4f} min={min(x):.4f} max={max(x):.4f}")
for ti in sorted({r["TI"] for r in rows}):
    x = [r["DEL_ratio"] for r in rows if r["TI"] == ti]
    print(f"  TI={ti:.2f}: mean={st.mean(x):.4f} sd={st.stdev(x):.4f} min={min(x):.4f} max={max(x):.4f}")
c = [r for r in rows if r["V"] == 10 and abs(r["TI"] - 0.14) < 1e-9][0]
print("V=10,TI=0.14 (6-seed means):", round(c["DEL_mean_nrel"], 1), round(c["DEL_mean_mm82"], 1), round(c["DEL_ratio"], 4), round(c["deviation_pct"], 2))


def fit(vals, intercept):
    """最小二乗（係数は今回どちらも正なので制約は効かない前提。負なら表示で分かる）。"""
    import numpy as np
    V = np.array([r["V"] for r in rows]); TI = np.array([r["TI"] for r in rows]); y = np.array(vals)
    n = lambda a: (a - a.min()) / (a.max() - a.min())
    X = np.column_stack([n(V), n(TI)])
    yn = n(y)
    if intercept:
        A = np.column_stack([X, np.ones(len(yn))])
    else:
        A = X
    coef, *_ = np.linalg.lstsq(A, yn, rcond=None)
    pred = A @ coef
    ss_res = ((yn - pred) ** 2).sum(); ss_tot = ((yn - yn.mean()) ** 2).sum()
    wv, wti = coef[0], coef[1]
    return wv / (wv + wti), wti / (wv + wti), 1 - ss_res / ss_tot, coef


try:
    for name, key in [("NREL", "DEL_mean_nrel"), ("MM82", "DEL_mean_mm82")]:
        for ic in (True, False):
            wv, wti, r2, coef = fit([r[key] for r in rows], ic)
            print(f"weights {name} intercept={ic}: w_V={wv:.3f} w_TI={wti:.3f} R2={r2:.3f} raw={[round(float(x), 3) for x in coef]}")
except ImportError:
    print("numpy not available; weight refit skipped")

print()
print("== phase4 fusion_results.csv ==")
f = REPO / "phase4_fusion/fusion_results.csv"
fr = list(csv.DictReader(open(f)))
x = [float(r["integrated_risk_norm"]) for r in fr]
print("rows", len(fr), "integrated_risk_norm min/max", round(min(x), 4), round(max(x), 4))
print("columns:", list(fr[0].keys()))
im = [float(r["image_risk_composite"]) for r in fr]
fa = [float(r["fatigue_risk_score"]) for r in fr]
print("image_risk_composite min/max", round(min(im), 3), round(max(im), 3), "| fatigue_risk_score min/max", round(min(fa), 3), round(max(fa), 3))

print()
print("== rainflow comparison csv ==")
rf = list(csv.DictReader(open(RES / "del_single_rainflow_comparison.csv")))
print("rows", len(rf), "columns", list(rf[0].keys()))
