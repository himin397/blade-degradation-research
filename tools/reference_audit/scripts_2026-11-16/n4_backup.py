"""N-4（DEL の正規化の出し直し）の作業前の写し。
結果ファイル（CSV・json・md）を引数のフォルダへ写す。既に写しがあれば上書きしない（作業前の状態を守る）。
使い方: python n4_backup.py <写し先フォルダ>
"""
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DST = Path(sys.argv[1])
SRC_DIRS = [
    "phase5_openfast_shm/openfast_cases/results",
    "phase5_openfast_shm",
    "phase3_scada",
    "phase4_fusion",
]
n = 0
for d in SRC_DIRS:
    for p in sorted((REPO / d).iterdir()):
        if p.is_file() and p.suffix in (".csv", ".json", ".md"):
            out = DST / d / p.name
            if out.exists():
                print("skip (exists):", out)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, out)
            n += 1
print("copied", n, "files to", DST)
