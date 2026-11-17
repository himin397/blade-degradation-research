"""#1: best.pt の中身と results.csv の2系列の対応を調べる（読み取りのみ）。"""
from pathlib import Path
import csv
import torch

REPO = Path(__file__).resolve().parents[3]


def fitness(r):
    # ultralytics 8.4.33 の checkpoint の train_metrics では fitness = mAP50-95（EXP-001・002 の best/last の4つで一致）。
    # 旧版の 0.1*mAP50 + 0.9*mAP50-95 ではない（Codex codex-02 指摘8で修正。結論は両式で同じ）
    return float(r["metrics/mAP50-95(B)"])


for exp in ["exp001_baseline_yolov8n", "exp002_pyramid_yolov8n"]:
    print("=" * 70)
    print(exp)
    for w in ["best.pt", "last.pt"]:
        ck = torch.load(REPO / "experiments" / exp / "weights" / w, map_location="cpu", weights_only=False)
        print(f"-- {w}: keys={sorted(ck.keys())}")
        for k in ["epoch", "best_fitness", "date", "version"]:
            print(f"   {k} = {ck.get(k)}")
        tm = ck.get("train_metrics")
        if tm:
            print("   train_metrics:", {k: (round(v, 5) if isinstance(v, float) else v) for k, v in tm.items()})
            # checkpoint の4指標と一致する results.csv の行を直接探す
            log = list(csv.DictReader(open(REPO / "experiments" / exp / "results.csv")))
            keys4 = ["metrics/mAP50(B)", "metrics/mAP50-95(B)", "metrics/precision(B)", "metrics/recall(B)"]
            hits = [r for r in log if all(abs(float(r[k]) - tm[k]) < 1e-5 for k in keys4)]
            print("   rows matching all 4 metrics:", [(r["epoch"], round(float(r["time"]), 1)) for r in hits])
        tr = ck.get("train_results")
        if tr:
            n = len(tr.get("epoch", []))
            print(f"   train_results: {n} rows; epochs={tr.get('epoch')}")
            if "time" in tr:
                print("   time:", [round(t, 1) for t in tr["time"]])
            if "metrics/mAP50(B)" in tr:
                print("   mAP50:", [round(x, 5) for x in tr["metrics/mAP50(B)"]])

    rows = list(csv.DictReader(open(REPO / "experiments" / exp / "results.csv")))
    print("-- results.csv: rows =", len(rows))
    # 系列の分離：time が単調に増える並びごとに分ける
    series = {"A": [], "B": []}
    if exp.startswith("exp002"):
        for r in rows:
            ep, t = int(r["epoch"]), float(r["time"])
            # epoch 1-10 は1行ずつ。11 以降は同じ epoch が2行
            series["A"].append(r) if ep <= 10 else None
        seen = {}
        for r in rows:
            ep = int(r["epoch"])
            if ep > 10:
                seen.setdefault(ep, []).append(r)
        for ep, rs in sorted(seen.items()):
            rs = sorted(rs, key=lambda x: float(x["time"]))
            series["B"].append(rs[0])   # time が小さい方（再開後に time が振り直された系列）
            series["A"].append(rs[1])   # time が大きい方（epoch 10 から time が続く系列）
    else:
        series["A"] = rows
        series["B"] = []
    for name, rs in series.items():
        if not rs:
            continue
        best = max(rs, key=fitness)
        best50 = max(rs, key=lambda r: float(r["metrics/mAP50(B)"]))
        last = rs[-1]
        print(f"   series {name}: n={len(rs)} epochs {rs[0]['epoch']}..{rs[-1]['epoch']}")
        for lab, r in [("max fitness", best), ("max mAP50", best50), ("last", last)]:
            print(f"      {lab:11s}: epoch {r['epoch']:>2} time {float(r['time']):>8.0f} "
                  f"mAP50={float(r['metrics/mAP50(B)']):.5f} mAP50-95={float(r['metrics/mAP50-95(B)']):.5f} "
                  f"P={float(r['metrics/precision(B)']):.5f} R={float(r['metrics/recall(B)']):.5f} fit={fitness(r):.5f}")
