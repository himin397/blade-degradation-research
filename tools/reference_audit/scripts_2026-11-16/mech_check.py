"""機械的修正で書き込む値の照合（読み取りのみ）。

注意（2026-11-17）：2026-11-16 時点の確認の記録。同日以降に fusion_results.csv の列（month → year_month、
image_risk_composite → image_risk_total／image_risk_norm）と DEL の尺度（1 Hz 等価）が変わったので、
いまの作業ツリーに対して実行すると、列が無い・値が合わない箇所がある。
"""
from pathlib import Path
import csv
import statistics as st

REPO = Path(__file__).resolve().parents[3]

# Paper 1: 学習率の実ログ（lr/pg0）
for exp in ["exp001_baseline_yolov8n", "exp002_pyramid_yolov8n"]:
    rows = list(csv.DictReader(open(REPO / "experiments" / exp / "results.csv")))
    lr = [float(r["lr/pg0"]) for r in rows]
    print(exp, "lr max", max(lr), "at epoch", rows[lr.index(max(lr))]["epoch"], "| last", lr[-1])
    # 線形減衰からの基準学習率の逆算（epoch index e は 0 始まり、lrf=0.01）
    for r in rows:
        e = int(r["epoch"]) - 1
        if e >= 3:
            lf = (1 - e / 30) * (1 - 0.01) + 0.01
            print("   implied base lr from epoch", r["epoch"], "=", round(float(r["lr/pg0"]) / lf, 6))
            break

# Paper 2: Table B1 の Ratio の定義
rows = list(csv.DictReader(open(REPO / "phase5_openfast_shm/openfast_cases/results/peak_loads_dlc21.csv")))
for r in rows:
    pre_mean, pre_max, post_max, ratio = (float(r[k]) for k in ["peak_pre_mean", "peak_pre_max", "peak_post_max", "peak_ratio"])
    print(f"V={r['V']}: post_max/pre_mean={post_max/pre_mean:.3f} post_max/pre_max={post_max/pre_max:.3f} csv={ratio:.3f}")

# Paper 2: Table 13 の AEP（フリート平均比）
aep = {"T01": 6506, "T02": 6113, "T04": 6381, "T05": 6010, "T06": 6129}
m = st.mean(aep.values())
print("AEP fleet mean", m, {k: round((v / m - 1) * 100, 2) for k, v in aep.items()})

# Paper 3: §5 の相関値と出力範囲
fr = list(csv.DictReader(open(REPO / "phase4_fusion/fusion_results.csv")))
a = [float(r["image_risk_composite"]) for r in fr]
b = [float(r["fatigue_risk_score"]) for r in fr]
ma, mb = st.mean(a), st.mean(b)
cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
r = cov / (sum((x - ma) ** 2 for x in a) ** 0.5 * sum((y - mb) ** 2 for y in b) ** 0.5)
print("fusion pearson r =", round(r, 3), "n =", len(fr))
x = [float(r_["integrated_risk_norm"]) for r_ in fr]
print("integrated_risk_norm min/max", min(x), max(x))
