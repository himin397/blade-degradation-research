"""Paper 2 の #3（TI 2方式）・#4（Table 8 のシード条件）・#5（Table 10 の重みの出どころ）。読み取りのみ。

注意（2026-11-17）：#4 の del_std() は、当時の抽出スクリプトと同じ旧い正規化（N_eq = 600 s / 解析時間）を自前で持つ。
同日に抽出スクリプトを 1 Hz 等価（N_eq = 1 Hz × 解析時間）に直して結果を出し直したので、#4 が出すシード別の DEL は
いまの結果 CSV・Paper 2 v10.6 の値の 1.8564 倍になる（比は尺度に依らず正しい）。新しい尺度のシード別の値は n4_perseed_v10ti14.py。
"""
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd
import rainflow
from openfast_io.FAST_output_reader import FASTOutputFile
from scipy.stats import pearsonr
from sklearn.linear_model import LinearRegression

REPO = Path(__file__).resolve().parents[3]
OF = REPO / "phase5_openfast_shm/openfast_cases"
RES = OF / "results"
THEORY = (41 / 63) ** 3

# ------------------------------------------------------------------ #3
print("=" * 70, "\n#3 TI: direct (sigma/V per record) vs bin method (scada_analysis.py) on the same records")
spec = importlib.util.spec_from_file_location("pdr", REPO / "phase3_scada/penmanshiel_del_perrecord.py")
pdr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pdr)


def bin_ti(v):
    """scada_analysis.py:121-127 と同じ手順（V>4、1 m/s 幅、n>=5、ビンの std/mean の平均）。"""
    v = v[v > 4.0]
    b = np.floor(v).astype(int)
    st = pd.DataFrame({"v": v, "b": b}).groupby("b")["v"].agg(["mean", "std", "count"])
    st = st[st["count"] >= 5]
    ti = st["std"] / st["mean"]
    uniform = (1 / np.sqrt(12)) / (st.index.to_numpy() + 0.5)   # ビン内一様分布なら
    return float(ti.mean()), float(uniform.mean()), len(st)


rows = []
for tid in pdr.FLEET:
    df = pdr.load_turbine_year(tid, 2020)
    for m, g in df.groupby("month"):
        b, u, nb = bin_ti(g["V"].to_numpy())
        rows.append({"turbine": f"T{tid}", "month": m, "TI_direct_med": g["TI"].median(),
                     "TI_direct_mean": g["TI"].mean(), "TI_bin": b, "TI_bin_uniform_approx": u, "n_bins": nb})
pm = pd.DataFrame(rows)
print(f"Penmanshiel 2020, 5 turbines x months = {len(pm)}")
print(pm[["TI_direct_med", "TI_direct_mean", "TI_bin", "TI_bin_uniform_approx"]].describe().round(4).to_string())
print("ratio direct_med / bin: median =", round(float((pm.TI_direct_med / pm.TI_bin).median()), 2),
      " range", round(float((pm.TI_direct_med / pm.TI_bin).min()), 2), "-", round(float((pm.TI_direct_med / pm.TI_bin).max()), 2))
print("corr(TI_bin, uniform approx) over turbine-months:", round(float(np.corrcoef(pm.TI_bin, pm.TI_bin_uniform_approx)[0, 1]), 3))

k = pd.read_csv(REPO / "data/raw/scada/T1.csv")
k.columns = ["timestamp", "power_kw", "wind_speed_ms", "theoretical_power_kwh", "wind_direction_deg"]
k["timestamp"] = pd.to_datetime(k["timestamp"], format="%d %m %Y %H:%M")
k["month"] = k["timestamp"].dt.month
k = k[(k.power_kw >= 0) & (k.power_kw <= 3600) & (k.wind_speed_ms >= 0) & (k.wind_speed_ms <= 30)]
cur = (k.theoretical_power_kwh > 0) & (k.power_kw / (k.theoretical_power_kwh + 1e-6) < 0.30) & (k.wind_speed_ms > 4.0)
k = k[~cur]
kr = []
for m, g in k.groupby("month"):
    b, u, nb = bin_ti(g["wind_speed_ms"].to_numpy())
    kr.append({"month": m, "TI_bin": b, "TI_bin_uniform_approx": u, "n_bins": nb})
kd = pd.DataFrame(kr)
print(f"\nKaggle T1 (same bin method), months = {len(kd)}")
print(kd[["TI_bin", "TI_bin_uniform_approx"]].describe().round(4).to_string())

# ------------------------------------------------------------------ #4
print("=" * 70, "\n#4 Table 8: V=10 m/s, TI=14%, per-seed standard-Rainflow DEL")


def del_std(sig, m=10, dt=0.00625, teq=600.0):
    d = sum(c * (r ** m) for r, c in rainflow.count_cycles(np.asarray(sig, float)))
    return (d / (teq / (len(sig) * dt))) ** (1 / m)


skip = int(60.0 / 0.00625)
per = {}
for name, folder in [("NREL", "cases_ms"), ("MM82", "cases_mm82")]:
    vals = []
    for s in range(1, 7):
        df = FASTOutputFile(str(OF / folder / f"V10_TI014_S{s:02d}" / "case.outb")).toDataFrame()
        col = next(c for c in df.columns if "RootMyb1" in c)
        vals.append(del_std(df[col].values[skip:]))
    per[name] = np.array(vals)
    print(f"{name}: seeds 1-6 = {np.round(vals, 1).tolist()}  mean = {np.mean(vals):.1f}")
r1 = per["MM82"][0] / per["NREL"][0]
rs = per["MM82"] / per["NREL"]
print(f"seed-1 ratio (MM82 S1 / NREL S1) = {r1:.4f}  deviation = {(r1 / THEORY - 1) * 100:+.2f}%")
print(f"paper Table 8 mix (MM82 S1 / NREL 6-seed mean) = {per['MM82'][0] / per['NREL'].mean():.4f}  "
      f"deviation = {(per['MM82'][0] / per['NREL'].mean() / THEORY - 1) * 100:+.2f}%")
print(f"ratio of 6-seed means = {per['MM82'].mean() / per['NREL'].mean():.4f}  "
      f"deviation = {(per['MM82'].mean() / per['NREL'].mean() / THEORY - 1) * 100:+.2f}%")
print(f"per-seed ratios = {np.round(rs, 4).tolist()}  (min {rs.min():.4f}, max {rs.max():.4f})")
print(f"theory (41/63)^3 = {THEORY:.4f}")

# ------------------------------------------------------------------ #5
print("=" * 70, "\n#5 Table 10: origin of weights")
dm = pd.read_csv(RES / "del_matrix.csv")
sc = pd.read_csv(RES / "del_single_rainflow_comparison.csv")
mg = dm.merge(sc, on=["V", "TI"])
print("del_matrix.csv DEL_kNm == DEL_simple (simplified rainflow, single seed)?",
      bool(np.allclose(mg.DEL_kNm, mg.DEL_simple)), f"(n={len(mg)})",
      "| == DEL_standard?", bool(np.allclose(mg.DEL_kNm, mg.DEL_standard)))


def norm(s):
    return (s - s.min()) / (s.max() - s.min())


def fit(df, ycol, intercept):
    X = np.column_stack([norm(df.V), norm(df.TI)])
    y = norm(df[ycol]).to_numpy()
    lr = LinearRegression(positive=True, fit_intercept=intercept).fit(X, y)
    w = lr.coef_ / lr.coef_.sum()
    pred = lr.predict(X)
    return w, lr.score(X, y), pearsonr(pred, y)[0]


ms = pd.read_csv(RES / "del_matrix_ms.csv")
mm = pd.read_csv(RES / "del_matrix_mm82.csv")
for label, df, col in [("NREL single-seed SIMPLE rainflow (del_matrix.csv)", dm, "DEL_kNm"),
                       ("NREL 6-seed standard (del_matrix_ms.csv)", ms, "DEL_mean"),
                       ("MM82 6-seed standard (del_matrix_mm82.csv)", mm, "DEL_mean")]:
    for ic in (True, False):
        w, r2, r = fit(df, col, ic)
        print(f"{label:48s} intercept={str(ic):5s}: w_V={w[0]:.4f} w_TI={w[1]:.4f} R2={r2:.4f} corr(pred,y)={r:.4f}")

V_RATED, N_EXP, GAMMA = 11.4, 3, 5


def proxy(V, TI):
    CT = np.where(V <= V_RATED, 0.80, 0.80 * (V_RATED / V) ** 2)
    return (V / V_RATED) ** N_EXP * CT * (1 + GAMMA * TI)


print("Pearson(proxy, DEL) NREL simple:", round(pearsonr(norm(pd.Series(proxy(dm.V, dm.TI))), norm(dm.DEL_kNm))[0], 4),
      "| NREL 6-seed:", round(pearsonr(proxy(ms.V, ms.TI), ms.DEL_mean)[0], 4),
      "| MM82 6-seed:", round(pearsonr(proxy(mm.V, mm.TI), mm.DEL_mean)[0], 4))
print("json targets: NREL w_V 0.8104 R2 0.926 proxy-r 0.9783 | MM82 w_V 0.7253 R2 0.9427 Pearson_r 0.9761")
