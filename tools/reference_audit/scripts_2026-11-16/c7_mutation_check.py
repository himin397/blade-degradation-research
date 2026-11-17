"""変異試験：c5 で足した TI・V の試験が、Codex 2回目（codex-03）が見た版（修正前）の誤りを捉えるか。
使い方: python c7_mutation_check.py <修正前の scripts フォルダ> <作業フォルダ>
修正前の版では「捉えた」（＝誤って一致・受理する）になり、現行版では「止めた」になることを期待する。"""
from pathlib import Path
import contextlib
import importlib.util
import io
import shutil
import sys
import tempfile
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
CUR = REPO / "phase5_openfast_shm/openfast_cases/scripts"
OLD = Path(sys.argv[1]).resolve()
BASE = Path(sys.argv[2]).resolve()
if BASE == REPO or REPO in BASE.parents:
    sys.exit("作業フォルダにリポジトリの中は指定できません")
BASE.mkdir(parents=True, exist_ok=True)
WORK = Path(tempfile.mkdtemp(prefix="c7_", dir=BASE))
RES = REPO / "phase5_openfast_shm/openfast_cases/results"


def load(scripts_dir, file, tag):
    # 07 は同じフォルダの del_matrix_validation.py を読むので、版ごとに専用フォルダへ写してから読む
    d = WORK / f"{tag}_scripts"
    if not d.exists():
        d.mkdir()
        for f in ("07_del_ratio_statistics.py", "del_matrix_validation.py"):
            shutil.copy(scripts_dir / f, d / f)
    spec = importlib.util.spec_from_file_location(f"{tag}_{file}", d / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cases = {
    "ref csv: all TI +0.001": ("ref", lambda df: df.assign(TI=df.TI + 0.001)),
    "ref csv: one TI = NaN": ("ref", lambda df: df.assign(TI=df.TI.where(df.index != 0))),
    "ref csv: one TI = inf": ("ref", lambda df: df.assign(TI=df.TI.where(df.index != 0, float("inf")))),
    "ref csv: one TI = 0.01": ("ref", lambda df: df.assign(TI=df.TI.where(df.index != 0, 0.01))),
    "input matrix: TI NaN in (V=4, TI=0.08)": ("in", lambda df: df.assign(TI=df.TI.where(df.index != 0))),
}

n = 0
for ver, sdir in (("before", OLD), ("current", CUR)):
    s = load(sdir, "07_del_ratio_statistics.py", ver)
    dmv = load(sdir, "del_matrix_validation.py", ver)
    for tag, (kind, mut) in cases.items():
        n += 1
        d = WORK / f"{ver}_{n:02d}"
        d.mkdir()
        for f in ("del_matrix_mm82.csv", "del_matrix_ms.csv", "del_ratio_statistics.csv"):
            shutil.copy(RES / f, d / f)
        if kind == "ref":
            p = d / "del_ratio_statistics.csv"
            mut(pd.read_csv(p)).to_csv(p, index=False)
            s.RESULTS, s.OUT_CSV = d, p
            sys.argv = ["x"]
            with contextlib.redirect_stdout(io.StringIO()):
                code = s.main()
            caught = code == 1
        else:
            p = d / "del_matrix_mm82.csv"
            mut(pd.read_csv(p)).to_csv(p, index=False)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    dmv.load_del_matrix(p)
                caught = False
            except Exception:  # noqa: BLE001
                caught = True
        print(f"[{ver:7s}] {tag:40s} -> {'止めた' if caught else '通した（誤り）'}")
