"""
del_matrix_validation.py
DEL マトリクス（del_matrix_ms.csv / del_matrix_mm82.csv）の入力検査と、結果ファイルの安全な書き込み。
mm82_06_calibrate_weights.py と 07_del_ratio_statistics.py が共通に使う（判定を1か所に置くため）。
作成: Claude Code 2026-11-16（Codex レビュー codex-02 の指摘5・6・10 への対応）
"""

import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

# 05ms_extract_del_multiseed.py / mm82_05_extract_del.py と同じ格子
V_GRID = [4, 6, 8, 10, 12, 14, 16, 18]
TI_GRID = [0.08, 0.12, 0.14, 0.16, 0.20]
N_SEEDS = 6


def snap_to_grid(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """V・TI が数値で有限、かつ格子値から 1e-6 以内にあることを確かめ、格子値（V は整数）に置き換えた写しを返す。
    入力行列（load_del_matrix）と照合先の csv（07_del_ratio_statistics.compare）の両方がこの関数を通る。
    （Codex codex-03 指摘1・2：置き換えの前に有限性と距離を確かめる。NaN を最寄りの格子値に補わない）"""
    out = df.copy()
    v = pd.to_numeric(out["V"], errors="coerce").to_numpy(dtype=float)
    ti = pd.to_numeric(out["TI"], errors="coerce").to_numpy(dtype=float)
    if not (np.all(np.isfinite(v)) and np.all(np.isfinite(ti))):
        raise ValueError(f"{name}: V または TI に数値でない・有限でない値があります")
    ti_grid = np.array(TI_GRID)
    v_grid = np.array(V_GRID, dtype=float)
    ti_near = ti_grid[np.argmin(np.abs(ti[:, None] - ti_grid[None, :]), axis=1)]
    v_near = v_grid[np.argmin(np.abs(v[:, None] - v_grid[None, :]), axis=1)]
    if np.any(np.abs(ti - ti_near) > 1e-6):
        raise ValueError(f"{name}: 格子から外れた TI があります")
    if np.any(np.abs(v - v_near) > 1e-9):
        raise ValueError(f"{name}: 格子から外れた V があります")
    out["V"] = v_near.astype(int)
    out["TI"] = ti_near
    return out


def load_del_matrix(csv_path: Path) -> pd.DataFrame:
    """8風速 × 5TI の格子がちょうど1回ずつあり、DEL_mean が有限の正、n_seeds が 6 であることを確かめて返す。"""
    df = pd.read_csv(csv_path)
    need = {"V", "TI", "DEL_mean", "n_seeds"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"{csv_path.name}: 必要な列がありません: {sorted(missing)}")
    df = snap_to_grid(df, csv_path.name)
    keys = set(zip(df["V"], df["TI"]))
    expected = {(v, t) for v in V_GRID for t in TI_GRID}
    if df.duplicated(["V", "TI"]).any():
        raise ValueError(f"{csv_path.name}: 同じ (V, TI) が重複しています")
    if keys != expected:
        raise ValueError(f"{csv_path.name}: 格子の条件が足りないか余分です（不足 {sorted(expected - keys)[:3]}…）")
    d = pd.to_numeric(df["DEL_mean"], errors="coerce").to_numpy(dtype=float)
    if not np.all(np.isfinite(d)) or np.any(d <= 0):
        raise ValueError(f"{csv_path.name}: DEL_mean に有限の正でない値があります")
    if not (pd.to_numeric(df["n_seeds"], errors="coerce") == N_SEEDS).all():
        raise ValueError(f"{csv_path.name}: n_seeds が {N_SEEDS} でない条件があります")
    return df.sort_values(["V", "TI"]).reset_index(drop=True)


def atomic_write_text(path: Path, text: str) -> None:
    """同じフォルダの固有名の一時ファイルに書いてから置き換える。失敗時は一時ファイルを消し、元のファイルは残す。"""
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
