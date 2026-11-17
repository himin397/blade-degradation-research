"""Codex codex-05 指摘5の確認（2026-11-17・読み取りのみ）。
penmanshiel_power_curve.py・penmanshiel_longitudinal.py の区間の境界は V_BINS_CTR - 0.25 = 0.75, 1.25, ..., 24.75 で、
最上段の区間は (24.25, 24.75]（中心 24.5）。QC は 1.0〜25.0 m/s を残すので、24.75 < V <= 25.0 のレコードは区間に入らない。
(1) 2020年・5台で、QC 通過レコードのうち区間に入らない件数を数える
(2) その範囲を 1 区間（中心 25.0・定格出力）として足した場合の AEP_est の増分の上限を出す

注意（2026-11-17）：同日の改修で、2本のスクリプトに中心 25.0 の区間（境界 V_BIN_EDGES は 25.25 まで）を足した。
このスクリプトは境界を V_BINS_CTR - 0.25（24.75 まで）から自前で作るので、改修前の状態で「区間に入らなかった」件数を数え続ける。
改修後は、この件数は最上段の区間に入るレコードの数に当たる（3件未満なので結果からは除かれる。照合は n10_rerun_check.py）。
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import gamma
from scipy.stats import weibull_min

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "phase3_scada"))
import penmanshiel_power_curve as pc  # noqa: E402

edges = pc.V_BINS_CTR - pc.BIN_WIDTH / 2
print(f"edges: {edges[0]} ... {edges[-1]}  (n={len(edges)}), centers: {pc.V_BINS_CTR[0]} ... {pc.V_BINS_CTR[:-1][-1]}")

summ = pd.read_csv(REPO / "phase3_scada" / "penmanshiel_performance_summary.csv").set_index("turbine_id")
rows = []
for path in sorted(pc.SCADA_DIR.glob("Turbine_Data_Penmanshiel_*.csv")):
    tid = f"T{path.stem.split('_')[3]}"
    if tid not in pc.FULL_YEAR_TURBINES:
        continue
    df = pc.apply_pc_qc(pc.extract_pc_cols(pc.read_penmanshiel_csv(path), tid))
    v = df["v_adj"]
    low = int((v <= edges[0]).sum())
    high = int((v > edges[-1]).sum())
    c = summ.loc[tid, "v_mean"] / gamma(1.5)
    add = pc.P_RATED * weibull_min.pdf(25.0, 2.0, scale=c) * pc.BIN_WIDTH * 8760 / 1000
    rows.append(dict(tid=tid, n_qc=len(df), n_below_first_edge=low, n_above_last_edge=high,
                     aep=summ.loc[tid, "AEP_MWh"], aep_add_upper_MWh=add,
                     add_pct=100 * add / summ.loc[tid, "AEP_MWh"]))
t = pd.DataFrame(rows).set_index("tid")
print(t.round(4).to_string())
print(f"total QC records {t.n_qc.sum()}, outside bins: below {t.n_below_first_edge.sum()}, above {t.n_above_last_edge.sum()}")
