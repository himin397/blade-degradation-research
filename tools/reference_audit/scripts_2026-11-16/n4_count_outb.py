"""N-4：再抽出の前に、各ケース群の case.outb の数を数える（読み取りのみ）。"""
from pathlib import Path

BASE = Path(__file__).resolve().parents[3] / "phase5_openfast_shm" / "openfast_cases"
for d in ["cases", "cases_ms", "cases_mm82", "cases_loti", "cases_dlc13", "cases_dlc21", "cases_dlc22"]:
    dirs = [p for p in (BASE / d).iterdir() if p.is_dir()]
    n = sum(1 for p in dirs if (p / "case.outb").exists() and (p / "case.outb").stat().st_size > 0)
    others = sorted({q.name for p in dirs for q in p.glob("*.outb")} - {"case.outb"})
    print(f"{d}: dirs={len(dirs)} case.outb={n} other_outb_names={others[:5]}")
