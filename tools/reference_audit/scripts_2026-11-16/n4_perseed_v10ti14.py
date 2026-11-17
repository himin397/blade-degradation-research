"""N-4：V=10 m/s・TI=14% のシード別 DEL（標準 Rainflow）を、新しい定義（1 Hz 等価）と旧い定義で並べる（読み取りのみ）。
Paper 2 Table 8 のシード別の値の差し替え用。blade-phase3 環境で実行する。
"""
from pathlib import Path

import numpy as np
import rainflow
from openfast_io.FAST_output_reader import FASTOutputFile

OF = Path(__file__).resolve().parents[3] / "phase5_openfast_shm" / "openfast_cases"
DT, M, SKIP = 0.00625, 10, int(60.0 / 0.00625)
THEORY = (41.0 / 63.0) ** 3

per_new, per_old = {}, {}
for name, folder in [("NREL", "cases_ms"), ("MM82", "cases_mm82")]:
    new, old = [], []
    for s in range(1, 7):
        df = FASTOutputFile(str(OF / folder / f"V10_TI014_S{s:02d}" / "case.outb")).toDataFrame()
        sig = np.asarray(df[next(c for c in df.columns if "RootMyb1" in c)].values[SKIP:], float)
        dmg = sum(c * (r ** M) for r, c in rainflow.count_cycles(sig))
        T = len(sig) * DT
        new.append((dmg / (1.0 * T)) ** (1 / M))      # 1 Hz 等価（N_eq = 1 Hz × T）
        old.append((dmg / (600.0 / T)) ** (1 / M))    # 旧い定義（N_eq = 600 / T）
    per_new[name], per_old[name] = np.array(new), np.array(old)
    print(f"{name} new: seeds 1-6 = {np.round(new, 1).tolist()}  mean = {np.mean(new):.1f}  SD = {np.std(new, ddof=1):.1f}")
    print(f"{name} old: seeds 1-6 = {np.round(old, 1).tolist()}  mean = {np.mean(old):.1f}  SD = {np.std(old, ddof=1):.1f}")
    print(f"{name} new/old = {np.round(np.array(new) / np.array(old), 7).tolist()}")
for tag, per in [("new", per_new), ("old", per_old)]:
    rs = per["MM82"] / per["NREL"]
    rm = per["MM82"].mean() / per["NREL"].mean()
    print(f"[{tag}] ratio of 6-seed means = {rm:.4f} ({(rm / THEORY - 1) * 100:+.2f}%) | seed-1 ratio = {rs[0]:.4f} ({(rs[0] / THEORY - 1) * 100:+.2f}%) | "
          f"per-seed ratios = {np.round(rs, 4).tolist()}")
