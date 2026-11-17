"""fusion_pipeline.py と risk_normalize.py（2026-11-17 に Paper 3 §4.2・§4.3 の仕様へ合わせた版）の試験。

方針（Codex codex-06 1回目の指摘 1〜6・8 への対応）：
  - 期待（返る値、または例外の種類）を先に書き、結果と照合する。期待と違えば失敗で、終了コードは 1。
  - 式の正しさは、手で書いた期待値と、このファイルの中で独立に書いた再計算（numpy。試験対象の関数を使わない）で確かめる。
  - 予備経路は試験専用の入力ファイルを明示的に渡し、通った経路（attrs["fatigue_path"]）も判定に入れる。
  - リポジトリの結果ファイルは書き換えない：出力は一時フォルダへ書き、最後にリポジトリ側の
    fusion_results.csv・fusion_results.png のハッシュが試験の前後で同じことを確かめる。
"""
import contextlib
import hashlib
import io
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "phase4_fusion"))
sys.path.insert(0, str(REPO / "phase3_scada"))
import fusion_pipeline as fp      # noqa: E402
import risk_normalize as rn       # noqa: E402

REPO_CSV = REPO / "phase4_fusion" / "fusion_results.csv"
REPO_PNG = REPO / "phase4_fusion" / "fusion_results.png"
TOL = 1e-12


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def mm(x):
    """独立な再計算用の min-max（試験対象の関数を使わない）。"""
    x = np.asarray(x, dtype=float)
    return (x - x.min()) / (x.max() - x.min())


def close(a, b, tol=TOL):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all(np.abs(a - b) <= tol))


results = []


def record(name, expected, ok, got):
    results.append((name, expected, "通過" if ok else "失敗", str(got)[:110]))


def expect_error(name, exc, fn, *a, **k):
    """期待した種類の例外で止まることを確かめる。別の種類の例外・例外なしは失敗。"""
    expected = f"{exc.__name__} で止まる"
    try:
        quiet(fn, *a, **k)
    except exc as e:
        record(name, expected, True, f"{type(e).__name__}: {e}")
    except Exception as e:  # 想定外の例外
        record(name, expected, False, f"想定外 {type(e).__name__}: {e}")
    else:
        record(name, expected, False, "例外が出なかった")


before = (sha(REPO_CSV), sha(REPO_PNG))
tmp = Path(tempfile.mkdtemp(prefix="n10_fusion_"))

img = quiet(fp.load_image_risk_scores)
scada = quiet(fp.load_fatigue_proxy, use_real=True)
p3b = pd.read_csv(fp.PHASE3B_PATH)
RAW_IMG_COLS = fp.KEYS + ["tip_score", "mid_score", "root_score"]
raw_img = img[RAW_IMG_COLS].copy()

# ══ A. 正規化の関数（risk_normalize.py）：手で書いた期待値 ══════════════════════
record("A1 min-max [10, 20, 40]", "[0, 1/3, 1]",
       close(rn.minmax_normalize(pd.Series([10.0, 20.0, 40.0]), "x"), [0.0, 1.0 / 3.0, 1.0]), "手計算と一致するか")
record("A2 min-max [-1, 0, 3]", "[0, 0.25, 1]",
       close(rn.minmax_normalize(pd.Series([-1.0, 0.0, 3.0]), "x"), [0.0, 0.25, 1.0]), "手計算と一致するか")
record("A3 min-max 整数 [1, 2, 3, 5]", "[0, 0.25, 0.5, 1]",
       close(rn.minmax_normalize(pd.Series([1, 2, 3, 5]), "x"), [0.0, 0.25, 0.5, 1.0]), "手計算と一致するか")
r = rn.add_fatigue_risk_score(pd.DataFrame({"DEL_est_kNm": [100.0, 150.0, 300.0]}))
record("A4 fatigue_risk_score DEL [100, 150, 300]", "[0, 0.25, 1]", close(r["fatigue_risk_score"], [0.0, 0.25, 1.0]), "手計算と一致するか")
record("A5 fusion の minmax は同じ関数", "fp.minmax_normalize is rn.minmax_normalize",
       fp.minmax_normalize is rn.minmax_normalize, fp.minmax_normalize is rn.minmax_normalize)
expect_error("A6 全部同じ値", ValueError, rn.minmax_normalize, pd.Series([500.0] * 12), "x")
expect_error("A7 1行だけ", ValueError, rn.minmax_normalize, pd.Series([3.0]), "x")
expect_error("A8 行が無い", ValueError, rn.minmax_normalize, pd.Series([], dtype=float), "x")
expect_error("A9 NaN を含む", ValueError, rn.minmax_normalize, pd.Series([1.0, np.nan, 3.0]), "x")
expect_error("A10 +inf を含む [100, 200, +inf]", ValueError, rn.minmax_normalize, pd.Series([100.0, 200.0, np.inf]), "x")
expect_error("A11 -inf を含む", ValueError, rn.minmax_normalize, pd.Series([-np.inf, 100.0, 200.0]), "x")
expect_error("A12 極端に大きい有限値 [-1e308, 0, 1e308]", ValueError, rn.minmax_normalize, pd.Series([-1e308, 0.0, 1e308]), "x")
expect_error("A13 文字列の列", TypeError, rn.minmax_normalize, pd.Series(["1", "2", "3"]), "x")
expect_error("A14 真偽値の列", TypeError, rn.minmax_normalize, pd.Series([True, False, True]), "x")
expect_error("A15 Penmanshiel 側：DEL に +inf", ValueError, rn.add_fatigue_risk_score, pd.DataFrame({"DEL_est_kNm": [100.0, 200.0, np.inf]}))
expect_error("A16 Penmanshiel 側：DEL に -inf", ValueError, rn.add_fatigue_risk_score, pd.DataFrame({"DEL_est_kNm": [-np.inf, 100.0, 200.0]}))
expect_error("A17 Penmanshiel 側：負の DEL", ValueError, rn.add_fatigue_risk_score, pd.DataFrame({"DEL_est_kNm": [-5.0, 100.0, 200.0]}))
expect_error("A18 Penmanshiel 側：DEL に NaN", ValueError, rn.add_fatigue_risk_score, pd.DataFrame({"DEL_est_kNm": [np.nan, 100.0, 200.0]}))
expect_error("A19 Penmanshiel 側：DEL の列が無い", KeyError, rn.add_fatigue_risk_score, pd.DataFrame({"x": [1.0, 2.0]}))
expect_error("A20 Penmanshiel 側：DEL が文字列", TypeError, rn.add_fatigue_risk_score, pd.DataFrame({"DEL_est_kNm": ["a", "b"]}))

# ══ B. 正常系と式（独立な再計算） ════════════════════════════════════════════
out = quiet(fp.run, out_dir=tmp / "normal")
rep = pd.read_csv(REPO_CSV)
again = pd.read_csv(tmp / "normal" / "fusion_results.csv")
record("B1 正常系の再実行", "リポジトリの CSV と同じ（60行・13列）、経路は main",
       again.equals(rep) and again.shape == (60, 13) and out.attrs.get("fatigue_path") == "main",
       f"shape {again.shape}, equals={again.equals(rep)}, path={out.attrs.get('fatigue_path')}")

cols = ["turbine_id", "year_month", "tip_score", "mid_score", "root_score", "image_risk_total", "image_risk_norm",
        "hrs_above_rated", "mean_ti", "DEL_est_kNm", "fatigue_risk_score", "integrated_risk", "integrated_risk_norm"]
record("B2 列", "Table 2〜4 どおりの13列・この順", list(out.columns) == cols, list(out.columns) == cols)
tot = out["tip_score"].to_numpy() + out["mid_score"].to_numpy() + out["root_score"].to_numpy()
record("B3 image_risk_total", "tip + mid + root（独立な再計算と差 1e-12 以内）", close(out["image_risk_total"], tot), "")
record("B4 image_risk_norm", "min-max(image_risk_total)（独立な再計算）", close(out["image_risk_norm"], mm(tot)), "")
record("B5 fatigue_risk_score", "min-max(DEL_est_kNm)（独立な再計算）", close(out["fatigue_risk_score"], mm(out["DEL_est_kNm"])), "")
integ = 0.5 * mm(tot) + 0.5 * mm(out["DEL_est_kNm"])
record("B6 integrated_risk（α=β=0.5）", "0.5×image_risk_norm + 0.5×fatigue_risk_score（独立な再計算）", close(out["integrated_risk"], integ), "")
record("B7 integrated_risk_norm", "min-max(integrated_risk)（独立な再計算）", close(out["integrated_risk_norm"], mm(integ)), "")
rng_ok = all(out[c].min() == 0 and out[c].max() == 1 for c in ["image_risk_norm", "fatigue_risk_score", "integrated_risk_norm"])
record("B8 値域", "正規化3列は最小 0・最大 1", rng_ok, rng_ok)
kinds = {c: again[c].dtype.kind for c in again.columns}
record("B9 列の型", "turbine_id・year_month は str、ほかは float",
       kinds["turbine_id"] == "O" and kinds["year_month"] == "O" and all(k == "f" for c, k in kinds.items() if c not in fp.KEYS),
       sorted(set(kinds.values())))

# 等重みでない α・β
o91 = quiet(fp.run, out_dir=tmp / "w91", make_plot=False, alpha=0.9, beta=0.1)
integ91 = 0.9 * mm(tot) + 0.1 * mm(out["DEL_est_kNm"])
record("B10 α=0.9・β=0.1", "integrated_risk と正規化値が独立な再計算と一致し、等重みの結果とは違う",
       close(o91["integrated_risk"], integ91) and close(o91["integrated_risk_norm"], mm(integ91)) and not close(o91["integrated_risk"], integ),
       f"attrs alpha={o91.attrs.get('alpha')}, beta={o91.attrs.get('beta')}")
hand = pd.DataFrame({"turbine_id": ["T01", "T02", "T03"], "year_month": ["2018-01"] * 3,
                     "image_risk_norm": [0.0, 0.5, 1.0], "fatigue_risk_score": [1.0, 0.5, 0.0]})
h = quiet(fp.calc_integrated_risk, hand, alpha=0.75, beta=0.25)
record("B11 手計算：α=0.75・β=0.25", "integrated_risk [0.25, 0.5, 0.75]、正規化 [0, 0.5, 1]",
       close(h["integrated_risk"], [0.25, 0.5, 0.75]) and close(h["integrated_risk_norm"], [0.0, 0.5, 1.0]), h["integrated_risk"].tolist())
h = quiet(fp.calc_integrated_risk, hand, alpha=1.0, beta=0.0)
record("B12 手計算：α=1・β=0", "integrated_risk は image_risk_norm と同じ [0, 0.5, 1]", close(h["integrated_risk"], [0.0, 0.5, 1.0]), h["integrated_risk"].tolist())

# ══ C. 結合 ═════════════════════════════════════════════════════════════════
expect_error("C1 キーの重複（画像側）", ValueError, fp.merge_datasets, pd.concat([img, img.iloc[[0]]], ignore_index=True), scada)
expect_error("C2 キーの重複（SCADA側）", ValueError, fp.merge_datasets, img, pd.concat([scada, scada.iloc[[5]]], ignore_index=True))
sc_part = scada[~scada["year_month"].isin(["2018-03", "2018-07"])]
m = quiet(fp.calc_integrated_risk, quiet(fp.merge_datasets, img, sc_part))
record("C3 片側に無い年月", "50行（2か月×5台を除外）、欠損なし",
       len(m) == 50 and not m[["image_risk_norm", "fatigue_risk_score", "integrated_risk"]].isna().any().any()
       and not m["year_month"].isin(["2018-03", "2018-07"]).any(), f"rows {len(m)}")
img_id = img.copy()
img_id.loc[img_id["turbine_id"] == "T05", "turbine_id"] = "T06"
m = quiet(fp.calc_integrated_risk, quiet(fp.merge_datasets, img_id, scada))
record("C4 タービンIDの不一致", "48行（共通の T01-T04 だけ）、欠損なし",
       len(m) == 48 and sorted(m["turbine_id"].unique()) == ["T01", "T02", "T03", "T04"]
       and not m[["image_risk_norm", "fatigue_risk_score", "integrated_risk"]].isna().any().any(), f"rows {len(m)}")
img_lc = img.copy()
img_lc.loc[img_lc["turbine_id"] == "T05", "turbine_id"] = "t05"
m = quiet(fp.merge_datasets, img_lc, scada)
record("C5 大文字小文字の違う ID（t05 と T05）", "同一視せず、結合しない（48行）", len(m) == 48 and "t05" not in set(m["turbine_id"]), f"rows {len(m)}")
img2 = raw_img.copy()
img2["year_month"] = img2["year_month"].str.replace("2018-", "2019-")
img2["tip_score"] = img2["tip_score"] + 10.0            # 2019年の印
sc2 = scada.copy()
sc2["year_month"] = sc2["year_month"].str.replace("2018-", "2019-")
sc2["DEL_est_kNm"] = sc2["DEL_est_kNm"] + 100000.0      # 2019年の印
both_img = fp.finalize_image_scores(pd.concat([raw_img, img2], ignore_index=True))
m2 = quiet(fp.merge_datasets, both_img, pd.concat([scada, sc2], ignore_index=True))
y19 = m2["year_month"].str.startswith("2019-")
pair_ok = (m2.loc[y19, "tip_score"] >= 10).all() and (m2.loc[y19, "DEL_est_kNm"] >= 100000).all() \
    and (m2.loc[~y19, "tip_score"] < 10).all() and (m2.loc[~y19, "DEL_est_kNm"] < 100000).all()
record("C6 同じ月で年が違う2年分", "120行、2018年どうし・2019年どうしだけが結合", len(m2) == 120 and pair_ok, f"rows {len(m2)}, 取り違え無し={pair_ok}")
expect_error("C7 共通の年月が無い（2018 と 2019）", ValueError, fp.merge_datasets, img, sc2)

# ══ D. キーの検査（指摘 1・2） ═══════════════════════════════════════════════
def with_id(df, month, value):
    d = df.copy()
    d["turbine_id"] = d["turbine_id"].astype(object)
    d.loc[(d["turbine_id"] == "T01") & (d["year_month"] == month), "turbine_id"] = value
    return d


img_none, sc_none = with_id(img, "2018-01", None), with_id(scada, "2018-01", None)
expect_error("D1 ID が両側とも None（同じ月）", ValueError, fp.merge_datasets, img_none, sc_none)
expect_error("D2 ID が None（画像側だけ）", ValueError, fp.merge_datasets, img_none, scada)
expect_error("D3 ID が NaN（SCADA側）", ValueError, fp.merge_datasets, img, with_id(scada, "2018-02", np.nan))
expect_error("D4 ID が空文字", ValueError, fp.merge_datasets, with_id(img, "2018-01", ""), scada)
expect_error("D5 ID が空白だけ", ValueError, fp.merge_datasets, with_id(img, "2018-01", "   "), scada)
expect_error("D6 ID の前に空白（' T01'）", ValueError, fp.merge_datasets, with_id(img, "2018-01", " T01"), scada)
expect_error("D7 ID の後ろに空白（'T01 '）", ValueError, fp.merge_datasets, img, with_id(scada, "2018-01", "T01 "))
expect_error("D8 ID が数値（1）", TypeError, fp.merge_datasets, with_id(img, "2018-01", 1), scada)


def with_ym(df, old, value):
    d = df.copy()
    d["year_month"] = d["year_month"].astype(object)
    d.loc[d["year_month"] == old, "year_month"] = value
    return d


expect_error("D9 year_month に pandas.Period が混ざる", TypeError, fp.merge_datasets, img, with_ym(scada, "2018-01", pd.Period("2018-01", freq="M")))
sc_period = scada.copy()
sc_period["year_month"] = pd.PeriodIndex(sc_period["year_month"], freq="M")
expect_error("D10 year_month が全部 Period 型", TypeError, fp.merge_datasets, img, sc_period)
expect_error("D11 year_month の末尾に改行（'2018-01\\n'）", ValueError, fp.merge_datasets, img, with_ym(scada, "2018-01", "2018-01\n"))
expect_error("D12 year_month の形が違う（'2018-1'）", ValueError, fp.merge_datasets, img, with_ym(scada, "2018-01", "2018-1"))
expect_error("D13 year_month の月が 13（'2018-13'）", ValueError, fp.merge_datasets, img, with_ym(scada, "2018-01", "2018-13"))
expect_error("D14 year_month が欠損", ValueError, fp.merge_datasets, img, with_ym(scada, "2018-01", None))
expect_error("D15 旧い形（year_month でなく month の列）", KeyError, fp.merge_datasets, img.rename(columns={"year_month": "month"}), scada)
expect_error("D16 to_year_month：月が 1.9", TypeError, fp.to_year_month, 2018, 1.9)
expect_error("D17 to_year_month：月が 1.0（浮動小数）", TypeError, fp.to_year_month, 2018, 1.0)
expect_error("D18 to_year_month：月が文字列 '1'", TypeError, fp.to_year_month, 2018, "1")
expect_error("D19 to_year_month：月が True", TypeError, fp.to_year_month, 2018, True)
expect_error("D20 to_year_month：月が 13", ValueError, fp.to_year_month, 2018, 13)
expect_error("D21 to_year_month：年が 2018.5", TypeError, fp.to_year_month, 2018.5, 1)
record("D22 to_year_month：numpy の整数", "'2018-03'", fp.to_year_month(np.int64(2018), np.int64(3)) == "2018-03", fp.to_year_month(np.int64(2018), np.int64(3)))
c = p3b.copy()
c["month"] = c["month"].astype(float) + 0.5
c.to_csv(tmp / "fracmonth.csv", index=False)
expect_error("D23 主経路の入力：月が整数でない（1.5）", TypeError, fp.load_fatigue_proxy, use_real=True, phase3b_path=tmp / "fracmonth.csv")

# ══ E. 値の検査（指摘 3） ════════════════════════════════════════════════════
def with_val(df, col, i, value):
    d = df.copy()
    d.loc[i, col] = value
    return d


expect_error("E1 負の部位スコア（tip）", ValueError, fp.finalize_image_scores, with_val(raw_img, "tip_score", 4, -0.3))
expect_error("E2 部位スコアに NaN", ValueError, fp.finalize_image_scores, with_val(raw_img, "mid_score", 4, np.nan))
expect_error("E3 部位スコアに +inf", ValueError, fp.finalize_image_scores, with_val(raw_img, "root_score", 4, np.inf))
bad = raw_img.copy()
bad["tip_score"] = bad["tip_score"].astype(str)
expect_error("E4 部位スコアが文字列", TypeError, fp.finalize_image_scores, bad)
expect_error("E5 極端に大きい部位スコア（1e308 が2行）", ValueError, fp.finalize_image_scores,
             with_val(with_val(raw_img, "tip_score", 4, 1e308), "mid_score", 4, 1e308))
expect_error("E6 Module A の入力が1行だけ", ValueError, fp.finalize_image_scores, raw_img.iloc[[0]])
expect_error("E7 列の欠落（画像側に root_score なし）", KeyError, fp.finalize_image_scores, raw_img.drop(columns=["root_score"]))


def p3b_file(name, mutate):
    d = p3b.copy()
    d = mutate(d)
    path = tmp / name
    d.to_csv(path, index=False)
    return path


expect_error("E8 負の DEL（主経路の入力）", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("negdel.csv", lambda d: with_val(d, "DEL_est_kNm", 2, -100.0)))
expect_error("E9 DEL に NaN（主経路の入力）", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("nan.csv", lambda d: with_val(d, "DEL_est_kNm", 3, np.nan)))
expect_error("E10 DEL に inf（主経路の入力）", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("inf.csv", lambda d: with_val(d, "DEL_est_kNm", 3, np.inf)))
expect_error("E11 DEL が全部 0（主経路の入力）", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("zero.csv", lambda d: d.assign(DEL_est_kNm=0.0)))
expect_error("E12 列の欠落（phase3b に DEL 列なし）", KeyError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("nocol.csv", lambda d: d.drop(columns=["DEL_est_kNm"])))
expect_error("E13 DEL が文字列（主経路の入力）", TypeError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=p3b_file("strdel.csv", lambda d: d.assign(DEL_est_kNm="x")))

# 主経路は複製と乱数の後に正規化するので、元の入力が同値・1行でも止まらない（設計どおり。Paper 3 §5 に明記）
same = quiet(fp.load_fatigue_proxy, use_real=True, phase3b_path=p3b_file("same500.csv", lambda d: d.assign(DEL_est_kNm=500.0)))
record("E14 元の DEL が全部 500（主経路）", "止まらない（乱数を掛けた後に正規化するため）。60行・スコアは 0〜1",
       len(same) == 60 and same["fatigue_risk_score"].min() == 0 and same["fatigue_risk_score"].max() == 1, f"rows {len(same)}")
one = quiet(fp.load_fatigue_proxy, use_real=True, phase3b_path=p3b_file("onerow.csv", lambda d: d.iloc[[0]]))
record("E15 元の入力が1行だけ（主経路）", "止まらない（5タービンに複製されるため）。5行・スコアは 0〜1",
       len(one) == 5 and one["fatigue_risk_score"].min() == 0 and one["fatigue_risk_score"].max() == 1, f"rows {len(one)}")

good = quiet(fp.merge_datasets, img, scada)
wide = good.copy()
wide["fatigue_risk_score"] = np.linspace(-2.0, 3.0, len(wide))
expect_error("E16 Module C：疲労スコアが -2〜3", ValueError, fp.calc_integrated_risk, wide)
expect_error("E17 Module C：画像スコアが 1.5", ValueError, fp.calc_integrated_risk, with_val(good, "image_risk_norm", 2, 1.5))
expect_error("E18 Module C：画像スコアが -0.1", ValueError, fp.calc_integrated_risk, with_val(good, "image_risk_norm", 2, -0.1))
expect_error("E19 Module C：画像スコアに NaN", ValueError, fp.calc_integrated_risk, with_val(good, "image_risk_norm", 2, np.nan))
expect_error("E20 Module C：疲労スコアに inf", ValueError, fp.calc_integrated_risk, with_val(good, "fatigue_risk_score", 2, np.inf))
expect_error("E21 Module C：列の欠落（image_risk_norm なし）", KeyError, fp.merge_datasets, img.drop(columns=["image_risk_norm"]), scada)
expect_error("E22 負の α（-0.5）", ValueError, fp.calc_integrated_risk, good, alpha=-0.5, beta=1.5)
expect_error("E23 負の β（-0.1）", ValueError, fp.calc_integrated_risk, good, alpha=1.1, beta=-0.1)
expect_error("E24 α・β がどちらも 0", ValueError, fp.calc_integrated_risk, good, alpha=0.0, beta=0.0)
expect_error("E25 α が NaN", ValueError, fp.calc_integrated_risk, good, alpha=float("nan"), beta=0.5)
expect_error("E26 β が inf", ValueError, fp.calc_integrated_risk, good, alpha=0.5, beta=float("inf"))
expect_error("E27 α が文字列", TypeError, fp.calc_integrated_risk, good, alpha="0.5", beta=0.5)

# ══ H. 数値の型（Codex 2回目 codex-07 の指摘 1・2・4） ═══════════════════════════
# 小さい固定幅の整数型：int8 のまま足すと 100 + 100 が -56 になり、正規化の後は順位が逆転しても正常に見える
small = pd.DataFrame({"turbine_id": ["T01", "T02"], "year_month": ["2018-01", "2018-01"],
                      "tip_score": np.array([0, 100], dtype=np.int8), "mid_score": np.array([0, 100], dtype=np.int8),
                      "root_score": np.array([0, 0], dtype=np.int8)})
h1 = fp.finalize_image_scores(small)
record("H1 int8 の部位スコア [0,100]+[0,100]+[0,0]", "合計 [0, 200]、正規化 [0, 1]（桁あふれしない）",
       close(h1["image_risk_total"], [0.0, 200.0]) and close(h1["image_risk_norm"], [0.0, 1.0]),
       f"total {h1['image_risk_total'].tolist()}, norm {h1['image_risk_norm'].tolist()}")
expect_error("H2 min-max：複素数（虚部が無限大）", TypeError, rn.minmax_normalize,
             pd.Series(np.array([complex(1, np.inf), complex(2, 0)])), "x")
expect_error("H3 min-max：複素数（虚部が有限）", TypeError, rn.minmax_normalize, pd.Series(np.array([1 + 2j, 3 + 4j])), "x")
expect_error("H4 Penmanshiel 側：DEL が複素数", TypeError, rn.add_fatigue_risk_score,
             pd.DataFrame({"DEL_est_kNm": np.array([complex(100, np.inf), complex(200, 0)])}))
cx_img = raw_img.copy()
cx_img["tip_score"] = cx_img["tip_score"].astype(complex)
expect_error("H5 Module A：部位スコアが複素数", TypeError, fp.finalize_image_scores, cx_img)
cx_good = good.copy()
cx_good["image_risk_norm"] = cx_good["image_risk_norm"].astype(complex) * 10j
expect_error("H6 Module C：画像スコアが複素数", TypeError, fp.calc_integrated_risk, cx_good)
expect_error("H7 α が複素数", TypeError, fp.calc_integrated_risk, good, alpha=0.5 + 0j, beta=0.5)
big = np.int64(2 ** 62)
h8 = fp.calc_integrated_risk(good, alpha=big, beta=big)
record("H8 α＝β＝numpy の大きい整数（2^62）", "止めない。正規化値は等重みの独立な再計算と一致",
       close(h8["integrated_risk_norm"], mm(good["image_risk_norm"].to_numpy() + good["fatigue_risk_score"].to_numpy())),
       f"max integrated_risk {h8['integrated_risk'].max():.3g}")
ints = pd.DataFrame({"turbine_id": ["T01", "T02", "T03"], "year_month": ["2018-01"] * 3,
                     "image_risk_norm": np.array([0, 1, 0], dtype=np.int8),
                     "fatigue_risk_score": np.array([1, 1, 0], dtype=np.int8)})
h9 = fp.calc_integrated_risk(ints)
record("H9 Module C：0・1 の整数型の入力（手計算）", "integrated_risk [0.5, 1.0, 0.0]、正規化 [0.5, 1, 0]",
       close(h9["integrated_risk"], [0.5, 1.0, 0.0]) and close(h9["integrated_risk_norm"], [0.5, 1.0, 0.0]),
       h9["integrated_risk"].tolist())

# ══ F. 疲労側の経路（指摘 5・8） ═════════════════════════════════════════════
record("F1 予備経路のスコアの式（手計算）", "hrs [0,50,100]・TI [0.10,0.20,0.15] → [0, 0.63, 0.87]",
       close(fp.fallback_score(pd.Series([0.0, 50.0, 100.0]), pd.Series([0.10, 0.20, 0.15])), [0.0, 0.63, 0.87]), "")

# 試験専用の予備経路の入力（リポジトリのファイルに依らない）
fb_in = pd.DataFrame({"month": range(1, 13),
                      "hrs_above_rated": [10.0 * k for k in range(1, 13)],
                      "mean_ti": [0.050, 0.062, 0.055, 0.071, 0.049, 0.066, 0.058, 0.073, 0.052, 0.069, 0.060, 0.057]})
fb_in.to_csv(tmp / "fallback_in.csv", index=False)
fb = quiet(fp.load_fatigue_proxy, use_real=True, phase3b_path=tmp / "no_such_3b.csv", phase3_path=tmp / "fallback_in.csv")
exp_rows = []
for tid in range(1, 6):   # 実装と同じ乱数の引き方を、ここで独立に書く
    np.random.seed(tid * 10)
    hh = fb_in["hrs_above_rated"].to_numpy() * np.random.uniform(0.8, 1.2, 12)
    tt = fb_in["mean_ti"].to_numpy() * np.random.uniform(0.9, 1.1, 12)
    exp_rows.append(0.74 * mm(hh) + 0.26 * mm(tt))
exp_fb = np.concatenate(exp_rows)
record("F2 予備経路（試験専用の入力を明示）", "経路は fallback、60行、DEL は全部 NaN、スコアは独立な再計算と一致",
       fb.attrs.get("fatigue_path") == "fallback" and len(fb) == 60 and fb["DEL_est_kNm"].isna().all()
       and close(fb["fatigue_risk_score"], exp_fb) and not fb.duplicated(fp.KEYS).any(),
       f"path={fb.attrs.get('fatigue_path')}, rows {len(fb)}, max|diff|={float(np.abs(fb['fatigue_risk_score'].to_numpy() - exp_fb).max()):.2g}")
m8 = quiet(fp.calc_integrated_risk, quiet(fp.merge_datasets, img, fb))
integ8 = 0.5 * img["image_risk_norm"].to_numpy() + 0.5 * exp_fb
record("F3 予備経路で統合まで通る", "経路は fallback のまま、60行、integrated_risk は独立な再計算と一致",
       m8.attrs.get("fatigue_path") == "fallback" and len(m8) == 60 and close(m8["integrated_risk"], integ8)
       and close(m8["integrated_risk_norm"], mm(integ8)), f"path={m8.attrs.get('fatigue_path')}, rows {len(m8)}")
syn = quiet(fp.load_fatigue_proxy, use_real=True, phase3b_path=tmp / "no_such_3b.csv", phase3_path=tmp / "no_such_3.csv")
record("F4 完全合成の経路（両方の入力なし）", "経路は synthetic（fallback と区別できる）、60行、スコアは最小 0・最大 1",
       syn.attrs.get("fatigue_path") == "synthetic" and len(syn) == 60 and syn["fatigue_risk_score"].min() == 0
       and syn["fatigue_risk_score"].max() == 1, f"path={syn.attrs.get('fatigue_path')}, {syn['fatigue_risk_score'].min():.3f}-{syn['fatigue_risk_score'].max():.3f}")
record("F5 主経路の表示", "経路は main", scada.attrs.get("fatigue_path") == "main" and good.attrs.get("fatigue_path") == "main", scada.attrs.get("fatigue_path"))
labels = {p: fp.fatigue_axis_label(p) for p in ["main", "fallback", "synthetic", "unknown"]}
record("F6 図の横軸のラベル", "main だけが 'min-max of DEL' と書き、ほかは DEL の正規化と書かない",
       "min-max of DEL" in labels["main"] and all("min-max of DEL" not in labels[p] for p in ["fallback", "synthetic", "unknown"])
       and len(set(labels.values())) == 4, labels["fallback"])
# 図に実際にそのラベルが付くこと（一時フォルダに描く）
orig_close = fp.plt.close
fp.plt.close = lambda *a, **k: None
try:
    quiet(fp.plot_fusion_results, m8, tmp)
    xlabel = fp.plt.gcf().axes[0].get_xlabel()
    title = fp.plt.gcf()._suptitle.get_text()
finally:
    fp.plt.close = orig_close
    fp.plt.close("all")
record("F7 予備経路の図", "横軸が予備経路のラベル、題名に 'fatigue path: fallback'",
       xlabel == labels["fallback"] and "fatigue path: fallback" in title, xlabel)
c = fb_in.copy()
c.loc[3, "mean_ti"] = np.nan
c.to_csv(tmp / "fallback_nan.csv", index=False)
expect_error("F8 予備経路の入力：TI に NaN", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=tmp / "no_such_3b.csv", phase3_path=tmp / "fallback_nan.csv")
c = fb_in.copy()
c.loc[3, "hrs_above_rated"] = -1.0
c.to_csv(tmp / "fallback_neg.csv", index=False)
expect_error("F9 予備経路の入力：負の時間", ValueError, fp.load_fatigue_proxy, use_real=True,
             phase3b_path=tmp / "no_such_3b.csv", phase3_path=tmp / "fallback_neg.csv")

# ══ G. リポジトリの結果ファイル ══════════════════════════════════════════════
after = (sha(REPO_CSV), sha(REPO_PNG))
record("G1 リポジトリの結果ファイル", "試験の前後で CSV・PNG のハッシュが同じ", before == after, f"same={before == after}")

print(f"一時フォルダ: {tmp.name}（リポジトリの外）")
print("| # 試験 | 期待 | 結果 | 得られたもの |")
print("|---|---|---|---|")
for name, exp, res, got in results:
    print(f"| {name} | {exp} | {res} | {got} |")
n_pass = sum(1 for r_ in results if r_[2] == "通過")
print(f"\n通過 {n_pass}/{len(results)}")
sys.exit(0 if n_pass == len(results) else 1)
