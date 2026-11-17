"""mm82_06_calibrate_weights.py・07_del_ratio_statistics.py・del_matrix_validation.py の壊す入力試験。
本物の results/ には触らず、引数で指定したフォルダの下に新しく作る専用フォルダ（c5_XXXX）の中の写しで試す。
指定したフォルダ自体やその中の既存のものは消さない。失敗が1件でもあれば終了コード 1。
（Codex レビュー codex-02 の指摘4・5・6・10 を受けて 2026-11-16 改訂）"""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / "phase5_openfast_shm/openfast_cases/scripts"
RES = REPO / "phase5_openfast_shm/openfast_cases/results"
BASE = Path(sys.argv[1]).resolve()
if BASE == REPO or REPO in BASE.parents:
    sys.exit("試験の置き場所にリポジトリの中は指定できません")
BASE.mkdir(parents=True, exist_ok=True)
WORK = Path(tempfile.mkdtemp(prefix="c5_", dir=BASE))   # この実行が作る専用フォルダ
FILES = ["del_matrix_mm82.csv", "del_matrix_ms.csv", "del_ratio_statistics.csv", "phase4_weights_mm82.json"]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


n_case = [0]


def case_dir():
    n_case[0] += 1
    d = WORK / f"case{n_case[0]:02d}"
    d.mkdir()
    for f in FILES:
        shutil.copy(RES / f, d / f)
    return d


results = []


def record(tag, ok, msg=""):
    results.append((tag, "PASS" if ok else "FAIL", msg))


def expect_raise(tag, fn):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn()
        record(tag, False, "no error")
    except Exception as e:  # noqa: BLE001
        record(tag, True, f"{type(e).__name__}: {str(e)[:80]}")


def run_main(mod, argv):
    sys.argv = ["x"] + argv
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = mod.main()
    return code, buf.getvalue()


def edit_csv(path, fn):
    df = pd.read_csv(path)
    df = fn(df)
    df.to_csv(path, index=False)


w = load("w", "mm82_06_calibrate_weights.py")
s = load("s", "07_del_ratio_statistics.py")


def point(d):
    w.DEL_MM82, w.DEL_NREL_MS, w.OUT_JSON = d / "del_matrix_mm82.csv", d / "del_matrix_ms.csv", d / "phase4_weights_mm82.json"
    s.RESULTS, s.OUT_CSV = d, d / "del_ratio_statistics.csv"


# ---- 入力検査（両スクリプト共通の del_matrix_validation.load_del_matrix）
bad_inputs = {
    "empty file": lambda p: p.write_text(""),
    "one NaN DEL": lambda p: edit_csv(p, lambda df: df.assign(DEL_mean=df.DEL_mean.where(df.index != 3))),
    "DEL = 0 in one condition": lambda p: edit_csv(p, lambda df: df.assign(DEL_mean=df.DEL_mean.where(df.index != 3, 0.0))),
    "constant DEL column": lambda p: edit_csv(p, lambda df: df.assign(DEL_mean=1.0)),
    "missing TI column": lambda p: edit_csv(p, lambda df: df.drop(columns=["TI"])),
    "missing n_seeds column": lambda p: edit_csv(p, lambda df: df.drop(columns=["n_seeds"])),
    "n_seeds = 5 in one condition": lambda p: edit_csv(p, lambda df: df.assign(n_seeds=df.n_seeds.where(df.index != 7, 5))),
    "40 rows but one condition replaced by a duplicate": lambda p: edit_csv(p, lambda df: pd.concat([df.iloc[:-1], df.iloc[[0]]])),
    "one condition missing (39 rows)": lambda p: edit_csv(p, lambda df: df.iloc[:-1]),
    "off-grid TI (0.13)": lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.where(df.index != 2, 0.13))),
    "TI missing (NaN) in the (V=4, TI=0.08) row": lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.where(df.index != 0))),
    "V missing (NaN) in one row": lambda p: edit_csv(p, lambda df: df.assign(V=df.V.where(df.index != 0))),
    "TI is text ('abc') in one row": lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.astype(object).where(df.index != 0, "abc"))),
    "40,000 rows (duplicated)": lambda p: edit_csv(p, lambda df: pd.concat([df] * 1000)),
}
for tag, mut in bad_inputs.items():
    d = case_dir()
    mut(d / "del_matrix_mm82.csv")
    point(d)
    expect_raise(f"weights: {tag}", lambda: w.calibrate(d / "del_matrix_mm82.csv"))
    if tag == "constant DEL column":
        # 比の計算は正規化をしないので、有限の正の一定値は正しい入力（比が計算できればよい）
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                ok = bool((s.build()["DEL_ratio"] > 0).all())
            record(f"ratio  : {tag} is computable", ok)
        except Exception as e:  # noqa: BLE001
            record(f"ratio  : {tag} is computable", False, str(e))
        continue
    expect_raise(f"ratio  : {tag}", s.build)

d = case_dir()
edit_csv(d / "del_matrix_mm82.csv", lambda df: df.assign(TI=df.TI + 1e-9))
point(d)
try:
    with contextlib.redirect_stdout(io.StringIO()):
        s.build()
        w.calibrate(d / "del_matrix_mm82.csv")
    record("both: TI with 1e-9 float noise is accepted", True)
except Exception as e:  # noqa: BLE001
    record("both: TI with 1e-9 float noise is accepted", False, str(e))

# ---- 照合（既存ファイルが壊れている時に「一致」と言わない・終了コード 1）
ref_cases = {
    "json is {}": ("phase4_weights_mm82.json", lambda p: p.write_text("{}")),
    "json lacks Pearson_r": ("phase4_weights_mm82.json", lambda p: p.write_text(json.dumps({k: v for k, v in json.loads(p.read_text()).items() if k != "Pearson_r"}))),
    "json w_V is null": ("phase4_weights_mm82.json", lambda p: p.write_text(json.dumps({**json.loads(p.read_text()), "w_V": None}))),
    "json w_V off by 1e-3": ("phase4_weights_mm82.json", lambda p: p.write_text(json.dumps({**json.loads(p.read_text()), "w_V": json.loads(p.read_text())["w_V"] + 1e-3}))),
    "csv has only V/TI/DEL_ratio": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df[["V", "TI", "DEL_ratio"]])),
    "csv one condition replaced by a duplicate": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: pd.concat([df.iloc[:-1], df.iloc[[0]]]))),
    "csv one DEL_ratio is NaN": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(DEL_ratio=df.DEL_ratio.where(df.index != 4)))),
    "csv one deviation_pct off by 0.1": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(deviation_pct=df.deviation_pct.where(df.index != 4, df.deviation_pct + 0.1)))),
    "csv one condition missing": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.iloc[:-1])),
    "csv all TI shifted by +0.001": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI + 0.001))),
    "csv one TI = 0.01": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.where(df.index != 0, 0.01)))),
    "csv one TI = NaN": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.where(df.index != 0)))),
    "csv one TI = inf": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(TI=df.TI.where(df.index != 0, float("inf"))))),
    "csv one V = NaN": ("del_ratio_statistics.csv", lambda p: edit_csv(p, lambda df: df.assign(V=df.V.where(df.index != 0)))),
}
for tag, (fname, mut) in ref_cases.items():
    d = case_dir()
    mut(d / fname)
    point(d)
    mod = w if fname.endswith(".json") else s
    code, out = run_main(mod, [])
    record(f"verify: {tag} -> exit 1, not '一致'", code == 1 and "不一致" in out, f"exit={code}")

d = case_dir()
point(d)
c1, _ = run_main(w, [])
c2, _ = run_main(s, [])
record("verify: untouched copies -> exit 0", c1 == 0 and c2 == 0, f"weights exit={c1}, ratio exit={c2}")

# ---- --write（写しで実行。全列・全値が原本と同じ、一時ファイルが残らない）
d = case_dir()
point(d)
before_j = json.loads((d / "phase4_weights_mm82.json").read_text())
before_c = pd.read_csv(d / "del_ratio_statistics.csv")
run_main(w, ["--write"])
run_main(s, ["--write"])
after_j = json.loads((d / "phase4_weights_mm82.json").read_text())
after_c = pd.read_csv(d / "del_ratio_statistics.csv")
record("write: json identical (all keys and values)", before_j == after_j, str(after_j))
same_csv = list(before_c.columns) == list(after_c.columns) and before_c.shape == after_c.shape and all(
    (before_c[c] - after_c[c]).abs().max() < 1e-9 for c in before_c.columns)
record("write: csv identical (all columns, rows, values)", same_csv)
record("write: no temporary file left", not list(d.glob("*.tmp")) and not list(d.glob(".*.tmp")))

# ---- 書き込みが途中で失敗した時に元のファイルが残る
dmv = w.dmv
d = case_dir()
target = d / "phase4_weights_mm82.json"
orig = target.read_text()
real_replace = dmv.os.replace
dmv.os.replace = lambda a, b: (_ for _ in ()).throw(OSError("simulated failure before replace"))
try:
    dmv.atomic_write_text(target, "broken")
    record("write failure: exception raised", False)
except OSError:
    record("write failure: exception raised", True)
finally:
    dmv.os.replace = real_replace
record("write failure: original file kept", target.read_text() == orig)
record("write failure: temporary file removed", not list(d.glob(".*.tmp")))

for r in results:
    print(f"[{r[1]}] {r[0]} -- {r[2]}")
n_pass = sum(r[1] == "PASS" for r in results)
print(f"\n{n_pass}/{len(results)} PASS  (work folder: {WORK})")
sys.exit(0 if n_pass == len(results) else 1)
