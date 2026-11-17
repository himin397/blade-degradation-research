"""Codex codex-04 指摘1の確認：LE;CR（クラス3）の予測が低い確信度でも出ないか（読み取りのみ。blade-phase1 環境）。
EXP-001・EXP-002 の best.pt で test と val の全パッチを conf=0.001（ultralytics の val の既定と同じ下限）で推論し、
クラス別の予測数と最大確信度を数える。NMS IoU は 0.7（予測の既定）。
"""
from pathlib import Path
from collections import Counter, defaultdict
from ultralytics import YOLO

REPO = Path(__file__).resolve().parents[3]
NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]
for exp in ["exp001_baseline_yolov8n", "exp002_pyramid_yolov8n"]:
    model = YOLO(str(REPO / "experiments" / exp / "weights" / "best.pt"))
    for split in ["test", "val"]:
        n = Counter()
        mx = defaultdict(float)
        imgs = sorted((REPO / "data/processed/yolo_dataset/images" / split).glob("*.JPG"))
        for p in imgs:
            r = model.predict(str(p), imgsz=640, conf=0.001, iou=0.7, device="cpu", verbose=False, save=False)[0]
            for c, cf in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist()):
                n[NAMES[int(c)]] += 1
                mx[NAMES[int(c)]] = max(mx[NAMES[int(c)]], cf)
        print(f"{exp} {split} ({len(imgs)} patches): " + ", ".join(f"{k} n={n[k]} max_conf={mx[k]:.4f}" for k in NAMES))
