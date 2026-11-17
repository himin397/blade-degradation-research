"""N-7 の出し直しの照合（2026-11-17・読み取りのみ）。
penmanshiel_power_curve.py と penmanshiel_longitudinal.py のビンのラベルを区間の中心に直して再実行した結果を、
修正前の結果（git の 1e4ae83 時点）と比べる。
確かめること：
  (1) ビンごとの件数・平均出力は変わらず、ラベルだけが 0.25 m/s 下がっていること
  (2) Cp_max・AEP_est の旧→新、フリート平均比、T02 対 T04
  (3) 区間内の平均風速で Cp を計算した場合（フリート側のみ保存あり）との差
  (4) Table 14（T01・年別）の Cp_max の旧→新と、通年（10か月以上）の年次の傾き
"""
import io
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
OLD_REV = "1e4ae83"
RHO, A = 1.225, np.pi * 41.0 ** 2


def old(rel):
    out = subprocess.run(["git", "-C", str(REPO), "show", f"{OLD_REV}:{rel}"],
                         check=True, capture_output=True, text=True).stdout
    return pd.read_csv(io.StringIO(out))


def new(rel):
    return pd.read_csv(REPO / rel)


def same_bins(o, n, key):
    o = o.assign(v_bin=o["v_bin"] - 0.25)
    m = o.merge(n, on=[key, "v_bin"], how="outer", suffixes=("_o", "_n"), indicator=True)
    unmatched = int((m["_merge"] != "both").sum())
    both = m[m["_merge"] == "both"]
    dn = int((both["n_records_o"] != both["n_records_n"]).sum())
    dp = float((both["power_mean_o"] - both["power_mean_n"]).abs().max())
    return len(o), len(n), unmatched, dn, dp


print("== (1) bins: old label - 0.25 vs new label")
po, pn = old("phase3_scada/penmanshiel_power_curves.csv"), new("phase3_scada/penmanshiel_power_curves.csv")
lo, ln = old("phase3_scada/longitudinal_power_curves.csv"), new("phase3_scada/longitudinal_power_curves.csv")
for name, o, n, key in [("fleet", po, pn, "turbine_id"), ("longitudinal", lo, ln, "year")]:
    r = same_bins(o, n, key)
    print(f"  {name}: rows old {r[0]} / new {r[1]}, unmatched {r[2]}, n_records differ {r[3]}, max |power_mean diff| {r[4]:.3g}")
print("  note: rows can differ only where Cp masking is irrelevant; Cp NaN counts old/new:",
      int(po["Cp"].isna().sum()), int(pn["Cp"].isna().sum()), "(fleet)",
      int(lo["Cp"].isna().sum()), int(ln["Cp"].isna().sum()), "(longitudinal)")

print("== (2) Table 13 (fleet 2020)")
so = old("phase3_scada/penmanshiel_performance_summary.csv").set_index("turbine_id")
sn = new("phase3_scada/penmanshiel_performance_summary.csv").set_index("turbine_id")
t = pd.DataFrame({"v_mean": sn["v_mean"], "cp_old": so["Cp_max"], "cp_new": sn["Cp_max"],
                  "aep_old": so["AEP_MWh"], "aep_new": sn["AEP_MWh"]})
t["cp_ratio"] = t.cp_new / t.cp_old
t["aep_ratio"] = t.aep_new / t.aep_old
t["aep_old_vs_fleet_%"] = 100 * (t.aep_old / t.aep_old.mean() - 1)
t["aep_new_vs_fleet_%"] = 100 * (t.aep_new / t.aep_new.mean() - 1)
print(t.round(4).to_string())
print(f"  fleet mean AEP old {t.aep_old.mean():.1f} / new {t.aep_new.mean():.1f}")
print(f"  T04/T02 AEP: old {100 * (t.aep_old['T04'] / t.aep_old['T02'] - 1):+.2f}% / new {100 * (t.aep_new['T04'] / t.aep_new['T02'] - 1):+.2f}%")
print(f"  rank by Cp_max old: {list(t.cp_old.sort_values(ascending=False).index)}")
print(f"  rank by Cp_max new: {list(t.cp_new.sort_values(ascending=False).index)}")
print(f"  rank by AEP old: {list(t.aep_old.sort_values(ascending=False).index)} / new: {list(t.aep_new.sort_values(ascending=False).index)}")

print("== (3) Cp with the in-bin mean wind speed (fleet, centers 5-10 m/s)")
g = pn.assign(cp_vmean=pn["power_mean"] * 1000 / (0.5 * RHO * A * pn["v_mean"] ** 3))
g = g[g["v_bin"].between(5, 10)]
vm = g.groupby("turbine_id").apply(lambda d: pd.Series({
    "cp_center_max": d["Cp"].max(), "v_at_center_max": d.loc[d["Cp"].idxmax(), "v_bin"],
    "cp_vmean_max": d["cp_vmean"].max(), "v_at_vmean_max": d.loc[d["cp_vmean"].idxmax(), "v_bin"]}))
print(vm.round(4).to_string())
print(f"  rank by cp_vmean_max: {list(vm.cp_vmean_max.sort_values(ascending=False).index)}")
d = (pn["v_mean"] - pn["v_bin"])
print(f"  in-bin mean minus center, all fleet bins: median {d.median():+.3f}, min {d.min():+.3f}, max {d.max():+.3f} m/s")
d510 = d[pn["v_bin"].between(5, 10)]
print(f"  same, centers 5-10 m/s: median {d510.median():+.3f}, min {d510.min():+.3f}, max {d510.max():+.3f} m/s")

print("== (4) Table 14 (T01 by year)")
ao = old("phase3_scada/longitudinal_annual_summary.csv").set_index("year")
an = new("phase3_scada/longitudinal_annual_summary.csv").set_index("year")
y = pd.DataFrame({"n_months": an["n_months"], "cp_old": ao["Cp_max"], "cp_new": an["Cp_max"],
                  "aep_old": ao["AEP_MWh"], "aep_new": an["AEP_MWh"]})
y["cp_ratio"] = y.cp_new / y.cp_old
print(y.round(4).to_string())
full = y[y.n_months >= 10]
for col in ["cp_old", "cp_new"]:
    slope = np.polyfit(full.index.values.astype(float), full[col].values, 1)[0]
    print(f"  slope of {col} over full years {list(full.index)}: {slope:+.5f} per year")
print(f"  2017->2020: old {ao.loc[2017, 'Cp_max']:.3f}->{ao.loc[2020, 'Cp_max']:.3f}, new {an.loc[2017, 'Cp_max']:.3f}->{an.loc[2020, 'Cp_max']:.3f}")
