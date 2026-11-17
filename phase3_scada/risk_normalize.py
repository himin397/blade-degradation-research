"""
min-max 正規化の共通部品（2026-11-17）。

Paper 3 §4.2 Table 2〜4 の正規化（image_risk_norm・fatigue_risk_score・integrated_risk_norm）を、
統合の試作（phase4_fusion/fusion_pipeline.py）と Penmanshiel の月次 DEL の出力
（penmanshiel_del_perrecord.py・phase3_penmanshiel.py）が同じ関数で計算するために置く。

正規化できない入力は、黙って 0 や NaN を返さずに例外で止める。
"""

import numpy as np
import pandas as pd


def require_real_numeric(series: pd.Series, label: str):
    """
    実数の数値型（整数・浮動小数）の列だけを通す。真偽値・複素数・文字列などは TypeError。

    複素数を止める理由：float への変換で虚部が黙って捨てられ、虚部の無限大や範囲外の値が
    検査をすり抜けるため（2026-11-17 Codex レビュー codex-07 の指摘2）。
    """
    if (pd.api.types.is_bool_dtype(series) or pd.api.types.is_complex_dtype(series)
            or not pd.api.types.is_numeric_dtype(series)):
        raise TypeError(f"{label}: 実数の数値型でない（dtype={series.dtype}）")


def minmax_normalize(series: pd.Series, name: str) -> pd.Series:
    """
    min-max 正規化（最小を 0、最大を 1）。

    止める条件（例外）：
      - 行が無い（ValueError）
      - 実数の数値型でない（TypeError）。真偽値・複素数の列も数値として扱わない
      - 欠損（NaN）を含む（ValueError）：欠損が統合スコアと、その後の正規化の最小・最大に黙って広がるため
      - 無限大を含む（ValueError）：結果が 0 と NaN になり、正常な値に見えてしまうため
      - 最大＝最小（全部同じ値・1行だけ）（ValueError）：相対的な優先度を表せず、0 を返すと「最も低い」と読めるため
      - 結果が有限にならない（ValueError）：極端に大きい値どうしの差が桁あふれする場合
    """
    if not isinstance(series, pd.Series):
        raise TypeError(f"{name}: pandas.Series を渡す必要がある（{type(series).__name__} が渡された）")
    if len(series) == 0:
        raise ValueError(f"{name}: 行が無いので正規化できない")
    require_real_numeric(series, name)
    values = series.astype(float)
    if values.isna().any():
        raise ValueError(f"{name}: 欠損（NaN）が {int(values.isna().sum())} 行あるので正規化できない")
    if not np.isfinite(values.to_numpy()).all():
        raise ValueError(f"{name}: 無限大を含むので正規化できない")
    mn, mx = float(values.min()), float(values.max())
    if mx == mn:
        raise ValueError(f"{name}: 最大と最小が同じ（{mn}）で、min-max 正規化が定義できない")
    with np.errstate(over="ignore", invalid="ignore"):
        out = (values - mn) / (mx - mn)
    if not np.isfinite(out.to_numpy()).all():
        raise ValueError(f"{name}: 正規化の結果が有限にならない（値の幅が大きすぎて桁あふれした）")
    return out


def add_fatigue_risk_score(monthly: pd.DataFrame, del_col: str = "DEL_est_kNm") -> pd.DataFrame:
    """
    fatigue_risk_score（Paper 3 §4.2 Table 3 †4）を足した写しを返す。

    渡された表に含まれる全タービン・全年月の DEL（del_col）を min-max 正規化する。
    DEL は数値・有限・非負であることを要求する（負の DEL は定義上ありえない）。
    """
    if del_col not in monthly.columns:
        raise KeyError(f"fatigue_risk_score: 必要な列が無い: {del_col}")
    d = monthly[del_col]
    require_real_numeric(d, del_col)
    if (d.astype(float) < 0).any():
        raise ValueError(f"{del_col}: 負の値が {int((d.astype(float) < 0).sum())} 行ある")
    out = monthly.copy()
    out["fatigue_risk_score"] = minmax_normalize(d, del_col)
    return out
