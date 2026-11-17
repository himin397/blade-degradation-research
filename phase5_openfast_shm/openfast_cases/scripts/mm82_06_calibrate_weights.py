"""
mm82_06_calibrate_weights.py
Phase I MM82: DEL マトリクスから w_V / w_TI を較正する（Paper 2 Table 10 の MM82 列）

背景:
  results/phase4_weights_mm82.json を出力したスクリプトがリポジトリに無かったため、
  同じ値を再現する手順をここに置く（2026-11-16、Claude Code）。
  再現の根拠: 以下の手順で json の全値（w_V 0.72528, w_TI 0.27472, R2 0.9427,
  Pearson_r 0.9761）が一致することを確認した。

手順:
  1. results/del_matrix_mm82.csv（6シード平均・標準 Rainflow、8風速×5TI）を読み、格子・値を検査する
  2. V・TI・DEL_mean をそれぞれ min-max 正規化する
  3. LinearRegression(positive=True, fit_intercept=False) で DEL_norm ~ V_norm + TI_norm を当てる
  4. 係数を和が1になるよう割って w_V / w_TI とする
  5. R2 = 手順3の回帰（正規化前の係数）の決定係数（sklearn の score、平均まわり）
     Pearson_r = corr(手順3の当てはめ値, DEL_norm)

読み方の注意:
  - json の R2 と Pearson_r は「正規化前の回帰係数」のモデルの値。保存した w_V / w_TI
    （和が1）をそのまま係数として使った重み付きスコアの R2 は別の値（0.9131）で、実行時に表示する。
  - Paper 2 Table 10 の NREL 5MW 列（0.810 / 0.190、R2 0.926、Pearson 0.978）は
    06_calibrate_weights.py が del_matrix.csv（単一シード・簡易 Rainflow）に切片ありで当てた値で、
    Pearson も「簡易代理式と DEL の相関」であり、本スクリプトの値とは条件も指標も違う。
    同条件の値は --nrel で表示する（del_matrix_ms.csv に同じ手順を当てる）。

使い方（blade-phase3 環境）:
  python mm82_06_calibrate_weights.py          # 計算して既存 json と照合するだけ（書き込まない。不一致なら終了コード 1）
  python mm82_06_calibrate_weights.py --nrel   # 同じ手順で NREL 5MW（6シード平均）の値も表示
  python mm82_06_calibrate_weights.py --write  # json を上書き保存する
"""

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr
from sklearn.linear_model import LinearRegression

SCRIPT_DIR = Path(__file__).parent
RESULTS = SCRIPT_DIR.parent / "results"
DEL_MM82 = RESULTS / "del_matrix_mm82.csv"
DEL_NREL_MS = RESULTS / "del_matrix_ms.csv"
OUT_JSON = RESULTS / "phase4_weights_mm82.json"
KEYS = ("w_V", "w_TI", "R2", "Pearson_r")

_spec = importlib.util.spec_from_file_location("del_matrix_validation", SCRIPT_DIR / "del_matrix_validation.py")
dmv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dmv)


def normalize(s):
    mn, mx = s.min(), s.max()
    if mx <= mn:
        raise ValueError(f"min-max 正規化できません（値が一定）: {s.name}")
    return (s - mn) / (mx - mn)


def calibrate(csv_path: Path) -> dict:
    df = dmv.load_del_matrix(csv_path)
    X = np.column_stack([normalize(df["V"]), normalize(df["TI"])])
    y = normalize(df["DEL_mean"]).to_numpy()
    lr = LinearRegression(positive=True, fit_intercept=False).fit(X, y)
    if lr.coef_.sum() <= 0:
        raise ValueError("係数がすべて 0 です")
    w = lr.coef_ / lr.coef_.sum()
    score_w = X @ w
    r2_w = 1 - ((y - score_w) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return {
        "w_V": float(w[0]),
        "w_TI": float(w[1]),
        "R2": round(float(lr.score(X, y)), 4),
        "Pearson_r": round(float(pearsonr(lr.predict(X), y)[0]), 4),
        "_raw_coef": [float(c) for c in lr.coef_],
        "_R2_of_normalized_weights": round(float(r2_w), 4),
    }


def compare(old: dict, new: dict) -> bool:
    """必須4キーがすべてあり、有限で、差が 1e-6 未満なら True。"""
    ok = True
    for k in KEYS:
        if k not in old:
            print(f"  既存 json に {k} がありません")
            ok = False
            continue
        try:
            a, b = float(old[k]), float(new[k])
        except (TypeError, ValueError):
            print(f"  {k}: 数値ではありません（{old[k]!r}）")
            ok = False
            continue
        if not (math.isfinite(a) and math.isfinite(b)) or abs(a - b) >= 1e-6:
            print(f"  {k}: 既存 {a} / 再計算 {b}")
            ok = False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="json を上書き保存する")
    ap.add_argument("--nrel", action="store_true", help="同じ手順で NREL 5MW（6シード平均）の値も表示する")
    args = ap.parse_args()

    res = calibrate(DEL_MM82)
    out = {"w_V": res["w_V"], "w_TI": res["w_TI"],
           "source": "OpenFAST DLC1.2 MM82 proxy (Phase I)",
           "R2": res["R2"], "Pearson_r": res["Pearson_r"]}
    print("MM82 (del_matrix_mm82.csv):", json.dumps(out, ensure_ascii=False))
    print(f"  回帰係数（正規化前）= {np.round(res['_raw_coef'], 4).tolist()}、"
          f"保存した重みをそのまま係数に使った R2 = {res['_R2_of_normalized_weights']}")

    status = 0
    if OUT_JSON.exists():
        old = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        if compare(old, out):
            print("既存 json と一致")
        else:
            print("既存 json と不一致")
            status = 1
    else:
        print("既存 json がありません")
        status = 1

    if args.nrel:
        n = calibrate(DEL_NREL_MS)
        print("NREL 5MW (del_matrix_ms.csv, 同じ手順):",
              json.dumps({k: n[k] for k in KEYS}, ensure_ascii=False))

    if args.write:
        dmv.atomic_write_text(OUT_JSON, json.dumps(out, ensure_ascii=False, indent=2))
        print("保存:", OUT_JSON)
        status = 0
    return status


if __name__ == "__main__":
    sys.exit(main())
