"""N-4（DEL の正規化の出し直し）の照合。
作業前の写し（引数のフォルダ）と、再生成後の作業ツリーの結果ファイルを列ごとに比べる。

期待：
  - DEL の列（単位 kN-m の量）は 新 = 旧 × c、c = (600 / T^2)^(1/10)、T = 86401 × 0.00625 = 540.00625 s
  - それ以外の列（比・重み・R2・正規化スコア・CV・件数・風速・TI）は不変

判定（列ごと）：
  same    … 全行で一致（相対差 1e-9 以内、または保存桁の丸め幅以内）
  scaled  … 全行で 新 = 旧 × c（相対誤差 1e-6 以内、または保存桁の丸め幅以内）
  OTHER   … どちらでもない（比の最小・最大を表示）
丸めて保存している列は、ファイルの文字列から小数桁数 d を読み、|新 − 旧×c| <= 10^-d を許す。

使い方: python n4_rescale_check.py <作業前の写しフォルダ>
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
BEFORE = Path(sys.argv[1])
T_ACTUAL = 86401 * 0.00625
C = (600.0 / T_ACTUAL ** 2) ** 0.1
REL = 1e-6
DEL_NAME = re.compile(r"del", re.IGNORECASE)
NOT_DEL = re.compile(r"cv|ratio|norm|err|pct|score|proxy|^n_|rank", re.IGNORECASE)
# 列名に DEL が無いが、全列が DEL（kN-m）のファイル
ALL_DEL_FILES = ("lifetime_del_stage2.csv", "lifetime_del_stage3.csv")


def decimals(series_str: pd.Series) -> int:
    d = 0
    for s in series_str.dropna().astype(str):
        if "e" in s.lower():
            return 12
        if "." in s:
            # 末尾の 0 は桁に数えない（整数に丸めた値が "602.0" と保存される列を整数として扱う）
            d = max(d, len(s.split(".")[1].rstrip("0")))
    return d


def classify(old: np.ndarray, new: np.ndarray, tol_abs: float):
    ok = np.isfinite(old) & np.isfinite(new)
    if (np.isfinite(old) != np.isfinite(new)).any():
        return "OTHER", "NaN の位置が違う"
    if not ok.any():
        return "same", "全行 NaN"
    o, n = old[ok], new[ok]
    scale = np.maximum(np.abs(o), 1e-300)
    if np.all((np.abs(n - o) <= 1e-9 * scale) | (np.abs(n - o) <= 0)):
        return "same", ""
    if np.all((np.abs(n - o * C) <= REL * np.abs(o * C)) | (np.abs(n - o * C) <= tol_abs)):
        nz = np.abs(o) > 0
        r = n[nz] / o[nz]
        return "scaled", f"比 {r.min():.7f}〜{r.max():.7f}" if nz.any() else ""
    nz = np.abs(o) > 0
    r = n[nz] / o[nz] if nz.any() else np.array([np.nan])
    same_rounded = np.all(np.abs(n - o) <= tol_abs)
    note = f"比 {np.nanmin(r):.6f}〜{np.nanmax(r):.6f}、最大絶対差 {np.max(np.abs(n - o)):.6g}"
    if same_rounded:
        return "same", "丸め幅以内 " + note
    return "OTHER", note


def check_csv(rel: Path):
    old_p, new_p = BEFORE / rel, REPO / rel
    if not new_p.exists():
        print(f"\n## {rel}\n  再生成後のファイルが無い")
        return
    old, new = pd.read_csv(old_p), pd.read_csv(new_p)
    old_s, new_s = pd.read_csv(old_p, dtype=str), pd.read_csv(new_p, dtype=str)
    print(f"\n## {rel}  ({len(old)} 行 → {len(new)} 行)")
    if old_p.read_bytes() == new_p.read_bytes():
        print("  バイト単位で同一（再生成されていないか、内容が変わらなかった）")
        return
    if list(old.columns) != list(new.columns) or len(old) != len(new):
        print(f"  列または行数が違う: 旧 {list(old.columns)} / 新 {list(new.columns)}")
        return
    res = {"same": [], "scaled": [], "OTHER": []}
    for c in old.columns:
        if not (pd.api.types.is_numeric_dtype(old[c]) and pd.api.types.is_numeric_dtype(new[c])):
            same = old[c].astype(str).equals(new[c].astype(str))
            res["same" if same else "OTHER"].append((c, "" if same else "文字列の列が違う"))
            continue
        d = min(decimals(old_s[c]), decimals(new_s[c]))
        tol = 10.0 ** (-d) if d < 12 else 0.0
        k, note = classify(old[c].to_numpy(float), new[c].to_numpy(float), tol)
        res[k].append((c, note))
    for k in ("scaled", "same", "OTHER"):
        if res[k]:
            print(f"  {k}: " + "; ".join(f"{c}" + (f" [{n}]" if n else "") for c, n in res[k]))
    # 名前からの期待と食い違う列
    for c, _ in res["same"]:
        if DEL_NAME.search(c) and not NOT_DEL.search(c):
            print(f"  !! 名前は DEL だが不変: {c}")
    for c, _ in res["scaled"]:
        if rel.name in ALL_DEL_FILES:
            continue
        if not DEL_NAME.search(c) or NOT_DEL.search(c):
            print(f"  !! DEL の名前でないが c 倍: {c}")


def check_json(rel: Path):
    old_p, new_p = BEFORE / rel, REPO / rel
    print(f"\n## {rel}")
    if not new_p.exists():
        print("  再生成後のファイルが無い")
        return
    o, n = json.loads(old_p.read_text(encoding="utf-8")), json.loads(new_p.read_text(encoding="utf-8"))
    for k in sorted(set(o) | set(n)):
        a, b = o.get(k), n.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            flag = "same" if abs(a - b) <= 1e-9 * max(abs(a), 1e-300) else f"CHANGED {a} -> {b}"
        else:
            flag = "same" if a == b else f"CHANGED {a!r} -> {b!r}"
        print(f"  {k}: {flag}")


def check_md(rel: Path):
    old_p, new_p = BEFORE / rel, REPO / rel
    if not new_p.exists():
        print(f"\n## {rel}\n  再生成後のファイルが無い")
        return
    same = old_p.read_bytes() == new_p.read_bytes()
    print(f"\n## {rel}\n  {'同一' if same else '内容が変わった（数値を含む文書。差分は別途確認）'}")


print(f"c = (600 / {T_ACTUAL}^2)^(1/10) = {C:.8f}   1/c = {1 / C:.6f}")
for p in sorted(BEFORE.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(BEFORE)
    if p.suffix == ".csv":
        check_csv(rel)
    elif p.suffix == ".json":
        check_json(rel)
    elif p.suffix == ".md":
        check_md(rel)
