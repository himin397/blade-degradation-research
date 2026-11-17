"""#7: phase4_fusion/fusion_pipeline.py の関数を読み込み、出力ファイルを書かずに各経路で r と範囲を出す。

注意（2026-11-17）：同日に fusion_pipeline.py を Paper 3 §4.2・§4.3 の仕様に合わせた（結合キー year_month、
image_risk_total／image_risk_norm）。このスクリプトは改修前の列名（month・image_risk_composite）を前提にした
2026-11-16 時点の確認の記録で、改修後のコードと fusion_results.csv には使えない。
改修後の照合は n10_rerun_check.py、壊す入力の試験は n10_fusion_break_tests.py。
"""
from pathlib import Path
import importlib.util
import shutil
import sys
import numpy as np
import pandas as pd
from scipy import stats

REPO = Path(__file__).resolve().parents[3]
SCR = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("fp", REPO / "phase4_fusion/fusion_pipeline.py")
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)


def report(label, img, fat):
    m = fp.calc_integrated_risk(pd.merge(img, fat, on=["turbine_id", "month"]))
    r, p = stats.pearsonr(m.image_risk_composite, m.fatigue_risk_score)
    rs, ps = stats.spearmanr(m.image_risk_composite, m.fatigue_risk_score)
    print(f"{label:58s} n={len(m)} Pearson r={r:+.3f} (p={p:.3f}) Spearman={rs:+.3f} (p={ps:.3f}) "
          f"integrated_risk {m.integrated_risk.min():.2f}-{m.integrated_risk.max():.2f} "
          f"norm {m.integrated_risk_norm.min():.2f}-{m.integrated_risk_norm.max():.2f}")


img = fp.load_image_risk_scores(use_real=False)
report("(a) phase3b DEL path (current code, use_real=True)", img, fp.load_fatigue_proxy(use_real=True))

# (b) Phase 3 予備経路：phase3b を置かない作業フォルダを REPO_ROOT に見せる
fake = SCR / "c4_fake_root"
(fake / "phase3_scada").mkdir(parents=True, exist_ok=True)
shutil.copy(REPO / "phase3_scada/phase3_fatigue_proxy.csv", fake / "phase3_scada/phase3_fatigue_proxy.csv")
real_root = fp.REPO_ROOT
fp.REPO_ROOT = fake
report("(b) phase3 fallback path (weights 0.74/0.26)", img, fp.load_fatigue_proxy(use_real=True))
fp.REPO_ROOT = real_root

report("(c) fully synthetic fatigue (use_real=False)", img, fp.load_fatigue_proxy(use_real=False))

# (d) 予備経路の等重み版（06_calibrate_weights.py が書き換える前の式 0.5/0.5 を再現）
df = pd.read_csv(REPO / "phase3_scada/phase3_fatigue_proxy.csv")
parts = []
for tid in range(1, 6):
    tmp = df[["month", "hrs_above_rated", "mean_ti"]].copy()
    np.random.seed(tid * 10)
    tmp["hrs_above_rated"] *= np.random.uniform(0.8, 1.2, len(tmp))
    tmp["mean_ti"] *= np.random.uniform(0.9, 1.1, len(tmp))
    hn = (tmp.hrs_above_rated - tmp.hrs_above_rated.min()) / (tmp.hrs_above_rated.max() - tmp.hrs_above_rated.min() + 1e-9)
    tn = (tmp.mean_ti - tmp.mean_ti.min()) / (tmp.mean_ti.max() - tmp.mean_ti.min() + 1e-9)
    tmp["fatigue_risk_score"] = 0.5 * hn + 0.5 * tn
    tmp["turbine_id"] = f"T{tid:02d}"
    parts.append(tmp)
report("(d) phase3 fallback, equal weights 0.5/0.5", img, pd.concat(parts, ignore_index=True))
print("paper Table 5 (old Table 4): Pearson 0.256 (p=0.048), Spearman 0.212 (p=0.104), range min 0.12 / max 0.89")

csv = pd.read_csv(REPO / "phase4_fusion/fusion_results.csv")
r, _ = stats.pearsonr(csv.image_risk_composite, csv.fatigue_risk_score)
print(f"committed fusion_results.csv: Pearson r={r:+.3f}")
