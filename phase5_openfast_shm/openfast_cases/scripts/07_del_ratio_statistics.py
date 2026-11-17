"""
07_del_ratio_statistics.py
Phase I: MM82 / NREL 5MW の DEL 比を全40条件で集計する（Paper 2 Table 8b・§4.4）

背景:
  results/del_ratio_statistics.csv を出力したスクリプトがリポジトリに無かったため、
  同じ表を再現する手順をここに置く（2026-11-16、Claude Code）。

手順:
  1. results/del_matrix_ms.csv（NREL 5MW）と results/del_matrix_mm82.csv（MM82）を読み、
     8風速×5TI の格子・DEL が有限の正・6シードを検査する（del_matrix_validation.py）
  2. DEL_mean（いずれも6シード平均・標準 Rainflow）を V・TI で1対1に結合する
  3. DEL_ratio = MM82 / NREL、deviation_pct = (DEL_ratio / (41/63)^3 − 1) × 100
  4. Table 8b の統計量（平均・中央値・標本標準偏差・最小・最大・平均偏差）を表示する

注意:
  DEL の絶対値は抽出スクリプトの正規化に依存する。2026-11-17（N-4）に 1 Hz 等価
  （N_eq = 1 Hz × 解析時間）へ直した。旧版（N_eq = 600 s / 解析時間）の値は約 1.856 倍だった。
  2機種とも解析時間が同じなので、比（DEL_ratio・deviation_pct）には共通の倍率として打ち消され、
  修正の前後で変わらない。DEL_mean_nrel・DEL_mean_mm82 の列だけが変わる。

使い方（blade-phase3 環境）:
  python 07_del_ratio_statistics.py          # 計算して既存 csv と照合するだけ（書き込まない。不一致なら終了コード 1）
  python 07_del_ratio_statistics.py --write  # csv を上書き保存する
"""

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).parent
RESULTS = SCRIPT_DIR.parent / "results"
OUT_CSV = RESULTS / "del_ratio_statistics.csv"
R_NREL, R_MM82 = 63.0, 41.0
THEORY = (R_MM82 / R_NREL) ** 3
COLS = ["V", "TI", "DEL_mean_nrel", "DEL_mean_mm82", "DEL_ratio", "deviation_pct"]

_spec = importlib.util.spec_from_file_location("del_matrix_validation", SCRIPT_DIR / "del_matrix_validation.py")
dmv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dmv)


def build() -> pd.DataFrame:
    nrel = dmv.load_del_matrix(RESULTS / "del_matrix_ms.csv")[["V", "TI", "DEL_mean"]]
    mm82 = dmv.load_del_matrix(RESULTS / "del_matrix_mm82.csv")[["V", "TI", "DEL_mean"]]
    df = nrel.merge(mm82, on=["V", "TI"], how="inner", suffixes=("_nrel", "_mm82"), validate="one_to_one")
    if len(df) != len(dmv.V_GRID) * len(dmv.TI_GRID):
        raise ValueError(f"結合後の条件が {len(df)} です")
    df["DEL_ratio"] = df["DEL_mean_mm82"] / df["DEL_mean_nrel"]
    df["deviation_pct"] = (df["DEL_ratio"] / THEORY - 1.0) * 100.0
    return df[COLS].sort_values(["V", "TI"]).reset_index(drop=True)


def compare(old: pd.DataFrame, new: pd.DataFrame) -> bool:
    """列の集合が同じ、(V, TI) が1対1で全行そろう、全数値が有限で差 1e-6 未満なら True。"""
    if set(old.columns) != set(COLS):
        print(f"  列が違います: 既存 {list(old.columns)}")
        return False
    try:
        # 入力行列と同じ関数で V・TI の有限性と格子への距離を確かめる（Codex codex-03 指摘1）
        old = dmv.snap_to_grid(old, "既存 csv")
        m = old.merge(new, on=["V", "TI"], how="outer", suffixes=("_old", "_new"),
                      validate="one_to_one", indicator=True)
    except Exception as e:  # noqa: BLE001
        print(f"  既存 csv の (V, TI) が不正か1対1になりません: {e}")
        return False
    if not (m["_merge"] == "both").all() or len(m) != len(new):
        print(f"  (V, TI) の集合が一致しません（両方にある {int((m['_merge'] == 'both').sum())} / {len(new)}）")
        return False
    ok = True
    for c in COLS[2:]:
        a, b = m[f"{c}_old"].to_numpy(float), m[f"{c}_new"].to_numpy(float)
        if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
            print(f"  {c}: 有限でない値があります")
            ok = False
        elif np.max(np.abs(a - b)) >= 1e-6:
            print(f"  {c}: 最大絶対差 {np.max(np.abs(a - b)):.3e}")
            ok = False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="csv を上書き保存する")
    args = ap.parse_args()

    df = build()
    r = df["DEL_ratio"]
    print(f"theory (41/63)^3 = {THEORY:.4f}")
    print(f"mean {r.mean():.4f} | median {r.median():.4f} | std {r.std(ddof=1):.4f} | "
          f"min {r.min():.4f} (V={df.loc[r.idxmin(), 'V']}, TI={df.loc[r.idxmin(), 'TI']}) | "
          f"max {r.max():.4f} (V={df.loc[r.idxmax(), 'V']}, TI={df.loc[r.idxmax(), 'TI']}) | "
          f"mean deviation {(r.mean() / THEORY - 1) * 100:+.2f}%")

    status = 0
    if OUT_CSV.exists():
        if compare(pd.read_csv(OUT_CSV), df):
            print("既存 csv と一致（40/40 条件・全数値列）")
        else:
            print("既存 csv と不一致")
            status = 1
    else:
        print("既存 csv がありません")
        status = 1

    if args.write:
        dmv.atomic_write_text(OUT_CSV, df.to_csv(index=False))
        print("保存:", OUT_CSV)
        status = 0
    return status


if __name__ == "__main__":
    sys.exit(main())
