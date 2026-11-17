"""
Phase 4: 画像リスクスコア × SCADA疲労指標 統合パイプライン（試作・合成データ）

位置づけ：
    I/O の形（列・結合キー・正規化・線形結合）が Paper 3 §4.2 Table 2〜4・§4.3 の仕様どおりに
    つながることを確かめるための試作。入力は実データの出力ではない：
      - Module A（画像側）は季節項＋正規乱数の合成値で、Paper 1 の出力ではない。
      - Module B（疲労側）は Kaggle 公開 SCADA の1台分・12か月（2018年）から求めた月次 DEL を
        5タービンに複製して一様乱数を掛けたもので、Paper 2（Penmanshiel/MM82）の出力ではない。
    したがって、ここで出る相関・順位・スコアの値は結論に使わない。

仕様（Paper 3 §4.2・§4.3。2026-11-17 に実装を仕様へ合わせた）：
    Module A: [turbine_id, year_month, tip_score, mid_score, root_score, image_risk_total, image_risk_norm]
        image_risk_total = tip_score + mid_score + root_score（部位重みを掛け直さない）
        image_risk_norm  = image_risk_total の全タービン・全年月の min-max 正規化
    Module B: [turbine_id, year_month, DEL_est_kNm, fatigue_risk_score]
        fatigue_risk_score = DEL_est_kNm の全タービン・全年月の min-max 正規化
    Module C: integrated_risk = α × image_risk_norm + β × fatigue_risk_score（α = β = 0.5、未較正）
              integrated_risk_norm = integrated_risk の min-max 正規化
    結合: inner join、キー [turbine_id, year_month]（str、YYYY-MM）。キーの重複は誤りとして止める。

入力の受け入れ条件（満たさない入力は、黙って直したり通したりせず例外で止める）：
    - turbine_id：欠損でない文字列。空文字と前後の空白は不可。大文字と小文字は同一視しない
      （"T01" と "t01" は別の ID として扱い、結合されない）。
    - year_month：文字列で、全体が YYYY-MM の形（pandas の Period などの別の型は不可）。
    - 部位スコア・DEL・予備経路の入力：数値・有限・非負。
    - Module C の入力2列（image_risk_norm・fatigue_risk_score）：有限で 0〜1。
    - α・β：有限・非負で、合計が正。
    - 正規化の対象が全部同じ値・1行だけ・欠損や無限大を含む：止める（phase3_scada/risk_normalize.py）。
      主経路は「5タービンへの複製と乱数」の後に正規化するので、元の入力ファイルの DEL が全部同じ値でも、
      1行だけでも、乱数で値が散って正規化は通る（試作の型確認用の複製による。実データの経路ではない）。

疲労側の経路（fatigue_path。DataFrame の attrs と図・表示に出す。出力 CSV の列は仕様のままで、経路の列は持たない）：
    main      … 主経路。DEL の全タービン・全年月の min-max
    fallback  … 予備経路。風況の代理値（定格風速超えの時間・TI）のタービン内 min-max の加重和。DEL は使わない
    synthetic … 完全合成。合成した代理値の全行の min-max

    旧実装（〜2026-11-16）との違い：結合キーは month（1–12）だけだった。画像側は
    (tip×3 + mid×2 + root×1)/6 の image_risk_composite を正規化せずに足していた。

環境: conda env blade-phase3
"""

from numbers import Integral
from pathlib import Path
import re
import sys

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR   = REPO_ROOT / "phase4_fusion"

# min-max 正規化は Penmanshiel の月次 DEL の出力と同じ共通部品を使う
sys.path.insert(0, str(REPO_ROOT / "phase3_scada"))
from risk_normalize import minmax_normalize, require_real_numeric  # noqa: E402

PHASE3B_PATH = REPO_ROOT / "phase3_scada" / "phase3b_monthly_del.csv"
PHASE3_PATH  = REPO_ROOT / "phase3_scada" / "phase3_fatigue_proxy.csv"

# 試作の年のラベル（仮）。Module B の元データ（Kaggle の T1.csv）の収録年が 2018 年（1〜12月）なので、
# 合成の画像スコアにも同じ年を付ける。合成データの年のラベルであり、実際の点検年ではない。
PROTOTYPE_YEAR = 2018

# 統合の重み（等重み・未較正。Paper 3 §4.3）
ALPHA, BETA = 0.5, 0.5

# 予備経路の重み（Paper 2 の NREL 5MW・6シード平均・標準Rainflow・切片なしの値を丸めた固定値）
FALLBACK_W_HRS, FALLBACK_W_TI = 0.7400, 0.2600

KEYS = ["turbine_id", "year_month"]
YEAR_MONTH_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
UNIT_TOL = 1e-12   # 0〜1 の判定の許容誤差（浮動小数の丸め）

FATIGUE_PATH_LABELS = {
    "main":      "Fatigue Risk Score (min-max of DEL)",
    "fallback":  "Fatigue Proxy Score (wind proxy, within-turbine min-max; no DEL)",
    "synthetic": "Fatigue Score (fully synthetic, min-max)",
}


# ─────────────────────────────────────────
# 共通の部品
# ─────────────────────────────────────────

def minmax(series: pd.Series, name: str) -> pd.Series:
    """min-max 正規化（phase3_scada/risk_normalize.py の共通部品をそのまま呼ぶ）。"""
    return minmax_normalize(series, name)


def to_year_month(year, month) -> str:
    """年と月（1–12）から結合キー YYYY-MM を作る。整数でない値（1.9・"1"・True）は丸めずに止める。"""
    for label, v in (("year", year), ("month", month)):
        if isinstance(v, (bool, np.bool_)) or not isinstance(v, Integral):
            raise TypeError(f"{label} が整数でない: {v!r}（{type(v).__name__}）")
    year, month = int(year), int(month)
    if not 1 <= month <= 12:
        raise ValueError(f"month が 1〜12 の範囲に無い: {month}")
    if not 0 <= year <= 9999:
        raise ValueError(f"year が 0〜9999 の範囲に無い: {year}")
    return f"{year:04d}-{month:02d}"


def require_columns(df: pd.DataFrame, cols, where: str):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"{where}: 必要な列が無い: {missing}")


def require_nonneg_finite(series: pd.Series, name: str, where: str):
    """実数の数値型・欠損なし・有限・非負であることを確かめる（部位スコア・DEL・予備経路の入力）。"""
    require_real_numeric(series, f"{where}: {name}")
    v = series.astype(float)
    if v.isna().any():
        raise ValueError(f"{where}: {name} に欠損（NaN）が {int(v.isna().sum())} 行ある")
    if not np.isfinite(v.to_numpy()).all():
        raise ValueError(f"{where}: {name} に無限大がある")
    if (v < 0).any():
        raise ValueError(f"{where}: {name} に負の値が {int((v < 0).sum())} 行ある")


def require_unit_interval(series: pd.Series, name: str, where: str):
    """実数の数値型・欠損なし・有限で 0〜1 に収まることを確かめる（Module C の入力）。"""
    require_real_numeric(series, f"{where}: {name}")
    v = series.astype(float)
    if v.isna().any():
        raise ValueError(f"{where}: {name} に欠損（NaN）が {int(v.isna().sum())} 行ある")
    if not np.isfinite(v.to_numpy()).all():
        raise ValueError(f"{where}: {name} に無限大がある")
    out = (v < -UNIT_TOL) | (v > 1 + UNIT_TOL)
    if out.any():
        raise ValueError(f"{where}: {name} が 0〜1 の範囲に無い行が {int(out.sum())} 行ある"
                         f"（最小 {v.min():.6g}・最大 {v.max():.6g}）")


def check_weights(alpha, beta):
    """α・β は実数・有限・非負で、少なくとも一方が正であること。"""
    for label, w in (("alpha", alpha), ("beta", beta)):
        if isinstance(w, (bool, np.bool_)) or not isinstance(w, (int, float, np.integer, np.floating)):
            raise TypeError(f"{label} が数値でない: {w!r}")
        if not np.isfinite(w):
            raise ValueError(f"{label} が有限でない: {w!r}")
        if w < 0:
            raise ValueError(f"{label} が負: {w!r}")
    # 合計を計算しない（固定幅の整数どうしの足し算は桁あふれして、正しい重みを誤って止めるため）
    if alpha == 0 and beta == 0:
        raise ValueError("alpha と beta の合計が正でない")


def check_keys(df: pd.DataFrame, where: str):
    """
    結合キーを確かめる。満たさない行があれば例外で止める（値を黙って直さない）。

      turbine_id：欠損でない文字列。空文字、前後に空白のある値は不可。
                  大文字と小文字は同一視しない（"T01" と "t01" は別の ID）。
      year_month：文字列で、全体が YYYY-MM（"2018-1"、"2018-01\\n"、pandas.Period は不可）。
      [turbine_id, year_month] の重複は不可。
    """
    require_columns(df, KEYS, where)

    tid = df["turbine_id"]
    if tid.isna().any():
        raise ValueError(f"{where}: turbine_id が欠損している行が {int(tid.isna().sum())} 行ある")
    not_str = [v for v in tid if not isinstance(v, str)]
    if not_str:
        raise TypeError(f"{where}: turbine_id が文字列でない行が {len(not_str)} 行ある（例: {not_str[0]!r}）")
    blank = [v for v in tid if v.strip() == ""]
    if blank:
        raise ValueError(f"{where}: turbine_id が空文字の行が {len(blank)} 行ある")
    padded = [v for v in tid if v != v.strip()]
    if padded:
        raise ValueError(f"{where}: turbine_id の前後に空白がある行が {len(padded)} 行ある（例: {padded[0]!r}）")

    ym = df["year_month"]
    if ym.isna().any():
        raise ValueError(f"{where}: year_month が欠損している行が {int(ym.isna().sum())} 行ある")
    not_str = [v for v in ym if not isinstance(v, str)]
    if not_str:
        raise TypeError(f"{where}: year_month が文字列でない行が {len(not_str)} 行ある"
                        f"（例: {not_str[0]!r}・{type(not_str[0]).__name__}）")
    bad = [v for v in ym if YEAR_MONTH_RE.fullmatch(v) is None]
    if bad:
        raise ValueError(f"{where}: year_month が YYYY-MM の形でない行が {len(bad)} 行ある（例: {bad[0]!r}）")

    dup = df.duplicated(KEYS)
    if dup.any():
        ex = df.loc[dup, KEYS].iloc[0].tolist()
        raise ValueError(f"{where}: 結合キー [turbine_id, year_month] が重複している行が {int(dup.sum())} 行ある（例: {ex}）")


def fallback_score(hrs_above_rated: pd.Series, mean_ti: pd.Series) -> pd.Series:
    """予備経路のスコア：定格風速超えの時間と TI をそれぞれ min-max 正規化し、0.74・0.26 で重み付けする。"""
    return (minmax(hrs_above_rated, "hrs_above_rated") * FALLBACK_W_HRS +
            minmax(mean_ti, "mean_ti") * FALLBACK_W_TI)


def fatigue_axis_label(path: str) -> str:
    """疲労側の経路に応じた図の横軸のラベル。知らない経路は、DEL の正規化とは書かない。"""
    return FATIGUE_PATH_LABELS.get(path, f"Fatigue Score (path: {path})")


# ─────────────────────────────────────────
# データローダー（インターフェース定義）
# ─────────────────────────────────────────

def finalize_image_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Module A の出力を仕様の形にする（合計と正規化）。"""
    require_columns(df, KEYS + ["tip_score", "mid_score", "root_score"], "Module A")
    check_keys(df, "Module A")
    for col in ["tip_score", "mid_score", "root_score"]:
        require_nonneg_finite(df[col], col, "Module A")
    df = df.copy()
    # 検査を通った部位スコアを浮動小数にそろえてから足す。小さい固定幅の整数型（int8 など）のまま足すと
    # 桁あふれして合計が負になり、正規化の後は順位が逆転しても正常な値に見える（Codex レビュー codex-07 の指摘1）
    for col in ["tip_score", "mid_score", "root_score"]:
        df[col] = df[col].astype(float)
    # 部位スコアは部位重みを適用済みの値として受け取り、ここでは重みを掛け直さない（Table 2 †2）
    df["image_risk_total"] = df["tip_score"] + df["mid_score"] + df["root_score"]
    require_nonneg_finite(df["image_risk_total"], "image_risk_total", "Module A")
    df["image_risk_norm"] = minmax(df["image_risk_total"], "image_risk_total")
    return df[KEYS + ["tip_score", "mid_score", "root_score", "image_risk_total", "image_risk_norm"]]


def load_image_risk_scores(use_real: bool = False) -> pd.DataFrame:
    """
    画像リスクスコアを読み込む。

    本番（use_real=True）では Phase 1/2 の出力CSVを読む（未実装）。
    現状（use_real=False）では合成データを返す（Paper 1 の出力ではない）。

    Returns:
        DataFrame with columns:
            [turbine_id, year_month, tip_score, mid_score, root_score, image_risk_total, image_risk_norm]
    """
    if use_real:
        # TODO: Phase 1/2 の出力CSVパスに変更
        raise NotImplementedError("実データへの切り替えは TODO: パスを設定してください")

    # 合成データ：12ヶ月 × 5タービン（乱数の引き方は旧実装と同じ＝部位スコアの値は変わらない）
    np.random.seed(42)
    rows = []
    for tid in range(1, 6):
        for month in range(1, 13):
            # 仮説に基づく季節変動を付与（冬季・夏季に損傷リスク高）
            seasonal = 0.3 * np.sin((month - 3) * np.pi / 6) + 0.5
            tip   = max(0, np.random.normal(seasonal * 1.5, 0.2))
            mid   = max(0, np.random.normal(seasonal * 1.0, 0.15))
            root  = max(0, np.random.normal(seasonal * 0.5, 0.1))
            rows.append({
                "turbine_id": f"T{tid:02d}",
                "year_month": to_year_month(PROTOTYPE_YEAR, month),
                "tip_score": tip,
                "mid_score": mid,
                "root_score": root,
            })
    return finalize_image_scores(pd.DataFrame(rows))


def load_fatigue_proxy(use_real: bool = False,
                       phase3b_path: Path = None,
                       phase3_path: Path = None) -> pd.DataFrame:
    """
    SCADA疲労指標を読み込む。

    優先順位（どの経路を通ったかは、返り値の attrs["fatigue_path"] に入る）:
        1. 主経路（main）：Phase 3b (phase3b_monthly_del.csv) が存在する場合。
           DEL_est_kNm を全タービン・全年月で min-max 正規化し fatigue_risk_score とする（Table 3 †4）。
           ※ 元データは Kaggle の1台分。ビン法の TI（0.03〜0.04）が格子の下限を下回るため、
             延長した DEL マトリクスで補間している。5タービンへの複製と乱数は型の確認用。
             正規化は複製と乱数の後に行うので、元のファイルの DEL が全部同じ値・1行だけでも通る。
        2. 予備経路（fallback）：Phase 3 (phase3_fatigue_proxy.csv) のみ存在する場合。
           hrs_above_rated × 0.740 + mean_ti × 0.260（タービン内 min-max の加重和）。DEL は使わない。
        3. 完全合成（synthetic）：どちらも存在しない場合。合成した代理値を全行で min-max 正規化する。

    Returns:
        DataFrame with columns:
            [turbine_id, year_month, hrs_above_rated, mean_ti, DEL_est_kNm, fatigue_risk_score]
        DEL_est_kNm: 主経路以外では NaN
    """
    phase3b_path = PHASE3B_PATH if phase3b_path is None else Path(phase3b_path)
    phase3_path  = PHASE3_PATH if phase3_path is None else Path(phase3_path)
    out_cols = KEYS + ["hrs_above_rated", "mean_ti", "DEL_est_kNm", "fatigue_risk_score"]

    # ── 主経路: Phase 3b DEL ルックアップ ──────────────────────────────────
    if use_real and phase3b_path.exists():
        df3b = pd.read_csv(phase3b_path)
        require_columns(df3b, ["month", "hrs_above_rated", "TI_iec", "DEL_est_kNm"], "Module B (phase3b)")
        require_nonneg_finite(df3b["DEL_est_kNm"], "DEL_est_kNm", "Module B (phase3b)")
        dfs = []
        for tid in range(1, 6):
            tmp = df3b[["month", "hrs_above_rated", "TI_iec", "DEL_est_kNm"]].copy()
            tmp = tmp.rename(columns={"TI_iec": "mean_ti"})
            # タービンごとにランダムノイズで多様性を表現（型確認用・実機では不要）
            np.random.seed(tid * 10)
            tmp["hrs_above_rated"] *= np.random.uniform(0.8, 1.2, len(tmp))
            tmp["DEL_est_kNm"] *= np.random.uniform(0.85, 1.15, len(tmp))
            tmp["turbine_id"] = f"T{tid:02d}"
            dfs.append(tmp)
        merged = pd.concat(dfs, ignore_index=True)
        merged["year_month"] = [to_year_month(PROTOTYPE_YEAR, m) for m in merged["month"]]
        check_keys(merged, "Module B (phase3b)")
        # DEL_est_kNm を全タービン・全年月で min-max 正規化 → fatigue_risk_score
        merged["fatigue_risk_score"] = minmax(merged["DEL_est_kNm"], "DEL_est_kNm")
        print("  [Phase 3b] DEL_est_kNm (kN-m) → fatigue_risk_score（全タービン・全年月の min-max 正規化）")
        print(f"  DEL範囲: {merged['DEL_est_kNm'].min():.0f}〜{merged['DEL_est_kNm'].max():.0f} kN-m")
        out = merged[out_cols].copy()
        out.attrs["fatigue_path"] = "main"
        return out

    # ── 予備経路: Phase 3 疲労代理指標（DEL を使わない） ────────────────────
    if use_real and phase3_path.exists():
        df = pd.read_csv(phase3_path)
        require_columns(df, ["month", "hrs_above_rated", "mean_ti"], "Module B (phase3 fallback)")
        for col in ["hrs_above_rated", "mean_ti"]:
            require_nonneg_finite(df[col], col, "Module B (phase3 fallback)")
        dfs = []
        for tid in range(1, 6):
            tmp = df[["month", "hrs_above_rated", "mean_ti"]].copy()
            np.random.seed(tid * 10)
            tmp["hrs_above_rated"] *= np.random.uniform(0.8, 1.2, len(tmp))
            tmp["mean_ti"] *= np.random.uniform(0.9, 1.1, len(tmp))
            tmp["fatigue_risk_score"] = fallback_score(tmp["hrs_above_rated"], tmp["mean_ti"])
            tmp["DEL_est_kNm"] = np.nan  # Phase 3b なし
            tmp["turbine_id"] = f"T{tid:02d}"
            dfs.append(tmp)
        merged = pd.concat(dfs, ignore_index=True)
        merged["year_month"] = [to_year_month(PROTOTYPE_YEAR, m) for m in merged["month"]]
        check_keys(merged, "Module B (phase3 fallback)")
        print("  [Phase 3 fallback] hrs_above_rated × 0.740 + mean_ti × 0.260 加重和を使用（DEL は使わない。"
              "正規化はタービン内）")
        out = merged[out_cols].copy()
        out.attrs["fatigue_path"] = "fallback"
        return out

    # ── 完全合成データ ────────────────────────────────────────────────────
    np.random.seed(0)
    rows = []
    for tid in range(1, 6):
        for month in range(1, 13):
            hrs = max(0, np.random.normal(60, 30))
            ti  = np.random.uniform(0.02, 0.05)
            raw = (hrs / 200 + (ti - 0.02) / 0.03) / 2
            rows.append({"turbine_id": f"T{tid:02d}",
                         "year_month": to_year_month(PROTOTYPE_YEAR, month),
                         "hrs_above_rated": hrs, "mean_ti": ti,
                         "DEL_est_kNm": np.nan,
                         "raw_score": raw})
    syn = pd.DataFrame(rows)
    # 生の式は 0〜1 に収まる保証が無いので、全行で min-max 正規化してから出す
    syn["fatigue_risk_score"] = minmax(syn["raw_score"], "synthetic raw_score")
    print("  [synthetic] 完全合成の疲労指標を使用（全行の min-max 正規化）")
    out = syn[out_cols].copy()
    out.attrs["fatigue_path"] = "synthetic"
    return out


# ─────────────────────────────────────────
# 統合・分析
# ─────────────────────────────────────────

def merge_datasets(img_df: pd.DataFrame, scada_df: pd.DataFrame) -> pd.DataFrame:
    """
    [turbine_id, year_month] で inner join する（Paper 3 §4.2 マージ仕様）。

    片側にしか無い年月は出力から除く（件数を表示する）。キーの重複は止める。
    """
    check_keys(img_df, "Module A")
    check_keys(scada_df, "Module B")
    require_columns(img_df, ["image_risk_norm"], "Module A")
    require_columns(scada_df, ["fatigue_risk_score"], "Module B")
    merged = pd.merge(img_df, scada_df, on=KEYS, how="inner", validate="one_to_one")
    only_img = len(img_df) - len(merged)
    only_scada = len(scada_df) - len(merged)
    print(f"統合テーブル: {len(merged)}行 × {len(merged.columns)}列"
          f"（画像側だけの行 {only_img}・SCADA側だけの行 {only_scada} は除外）")
    if len(merged) == 0:
        raise ValueError("Module A と Module B に共通の [turbine_id, year_month] が無い")
    merged.attrs["fatigue_path"] = scada_df.attrs.get("fatigue_path", "unknown")
    return merged


def calc_integrated_risk(merged: pd.DataFrame, alpha: float = ALPHA, beta: float = BETA) -> pd.DataFrame:
    """
    統合リスクスコアを算出する（Paper 3 §4.3）。

    integrated_risk = α × image_risk_norm + β × fatigue_risk_score
    現状は等重み（α=β=0.5、未較正）。特定の事象の確率ではなく、相対的な優先度の指標。
    入力2列は有限で 0〜1、α・β は有限・非負で合計が正であることを要求する。
    """
    require_columns(merged, ["image_risk_norm", "fatigue_risk_score"], "Module C")
    check_weights(alpha, beta)
    for col in ["image_risk_norm", "fatigue_risk_score"]:
        require_unit_interval(merged[col], col, "Module C")
    path = merged.attrs.get("fatigue_path", "unknown")
    merged = merged.copy()
    # 入力と重みを浮動小数にそろえてから計算する（整数型のままの桁あふれを避ける）
    merged["integrated_risk"] = (float(alpha) * merged["image_risk_norm"].astype(float)
                                 + float(beta) * merged["fatigue_risk_score"].astype(float))
    merged["integrated_risk_norm"] = minmax(merged["integrated_risk"], "integrated_risk")
    merged.attrs["fatigue_path"] = path
    merged.attrs["alpha"], merged.attrs["beta"] = float(alpha), float(beta)
    return merged


def analyze_correlation(merged: pd.DataFrame):
    """画像スコアと疲労スコアの相関（合成データどうしの値。結論には使わない）。"""
    r, p = stats.pearsonr(merged["image_risk_norm"], merged["fatigue_risk_score"])
    print(f"Pearson相関: r={r:.4f}, p={p:.4f}（合成データ。結論には使わない）")

    r_sp, p_sp = stats.spearmanr(merged["image_risk_norm"], merged["fatigue_risk_score"])
    print(f"Spearman相関: r={r_sp:.4f}, p={p_sp:.4f}（合成データ。結論には使わない）")
    return {"pearson_r": r, "pearson_p": p, "spearman_r": r_sp, "spearman_p": p_sp}


def plot_fusion_results(merged: pd.DataFrame, out_dir: Path = OUT_DIR):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    path = merged.attrs.get("fatigue_path", "unknown")

    # パネル1：画像スコア vs 疲労スコアの散布図
    ax = axes[0]
    for tid, grp in merged.groupby("turbine_id"):
        ax.scatter(grp["fatigue_risk_score"], grp["image_risk_norm"],
                   alpha=0.6, label=tid, s=30)
    ax.set_xlabel(fatigue_axis_label(path))
    ax.set_ylabel("Image Risk Score (min-max of total)")
    ax.set_title("Image vs Fatigue Risk")
    ax.legend(fontsize=7)
    r, _ = stats.pearsonr(merged["fatigue_risk_score"], merged["image_risk_norm"])
    ax.text(0.05, 0.95, f"r = {r:.3f} (synthetic)", transform=ax.transAxes,
            va="top", fontsize=10, color="red")
    ax.grid(alpha=0.3)

    # パネル2：年月別の統合リスクスコア（全タービン平均）
    ax = axes[1]
    monthly_avg = merged.groupby("year_month")["integrated_risk_norm"].mean().sort_index()
    ax.bar(range(len(monthly_avg)), monthly_avg.values, color="#1E88E5")
    ax.set_xticks(range(len(monthly_avg)))
    ax.set_xticklabels(monthly_avg.index, rotation=60, ha="right", fontsize=7)
    ax.set_xlabel("Year-month")
    ax.set_ylabel("Integrated Risk Score (normalized)")
    ax.set_title("Monthly Integrated Risk (avg across turbines)")
    ax.grid(axis="y", alpha=0.3)

    # パネル3：タービン別統合リスクスコア（期間平均）
    ax = axes[2]
    turbine_avg = merged.groupby("turbine_id")["integrated_risk_norm"].mean().sort_values(ascending=False)
    colors = ["#E53935" if v > turbine_avg.mean() + turbine_avg.std() else "#1E88E5"
              for v in turbine_avg.values]
    ax.bar(turbine_avg.index, turbine_avg.values, color=colors)
    ax.axhline(turbine_avg.mean(), color="gray", ls="--", lw=1, label="Average")
    ax.set_xlabel("Turbine ID")
    ax.set_ylabel("Integrated Risk Score (normalized)")
    ax.set_title("Mean Integrated Risk by Turbine")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)

    title = "Phase 4: Image × SCADA Fusion Pipeline (prototype, synthetic data)"
    if path != "main":
        title += f" — fatigue path: {path}"
    plt.suptitle(title, fontsize=13, y=1.02)
    plt.tight_layout()
    out = Path(out_dir) / "fusion_results.png"
    plt.savefig(out, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"統合結果可視化: {out.name}")


# ─────────────────────────────────────────
# メイン
# ─────────────────────────────────────────

def run(out_dir: Path = OUT_DIR, phase3b_path: Path = None, phase3_path: Path = None,
        make_plot: bool = True, alpha: float = ALPHA, beta: float = BETA) -> pd.DataFrame:
    """パイプラインを通しで実行し、統合テーブルを返す（out_dir に CSV と図を書く）。"""
    out_dir = Path(out_dir)
    out_dir.mkdir(exist_ok=True)

    print("--- 1. データ読み込み ---")
    img_df   = load_image_risk_scores(use_real=False)
    scada_df = load_fatigue_proxy(use_real=True, phase3b_path=phase3b_path, phase3_path=phase3_path)
    print(f"画像リスクスコア: {len(img_df)}行")
    print(f"SCADA疲労指標: {len(scada_df)}行（疲労側の経路: {scada_df.attrs.get('fatigue_path')}）")

    print("\n--- 2. マージ ---")
    merged = merge_datasets(img_df, scada_df)

    print("\n--- 3. 統合リスクスコア算出 ---")
    merged = calc_integrated_risk(merged, alpha=alpha, beta=beta)

    print("\n--- 4. 相関分析 ---")
    analyze_correlation(merged)

    if make_plot:
        print("\n--- 5. 可視化 ---")
        plot_fusion_results(merged, out_dir)

    print("\n--- 6. CSV出力 ---")
    merged.to_csv(out_dir / "fusion_results.csv", index=False)
    print(f"CSV保存: fusion_results.csv（疲労側の経路: {merged.attrs.get('fatigue_path')}。"
          "CSV の列は仕様のままで、経路の列は持たない）")
    return merged


if __name__ == "__main__":
    print("=== Phase 4: 統合パイプライン（試作・合成データ） ===\n")
    merged = run()

    # タービン別の順位（合成データ。結論には使わない）
    top = merged.groupby("turbine_id")["integrated_risk_norm"].mean().sort_values(ascending=False)
    print("\n=== タービン別 統合リスクの平均（合成データ） ===")
    for tid, score in top.items():
        flag = " ← 平均+1σ超" if score > top.mean() + top.std() else ""
        print(f"  {tid}: {score:.4f}{flag}")

    print("\n=== Phase 4 完了 ===")
