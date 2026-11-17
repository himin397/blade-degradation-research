"""#2 補足: Table 7（Tip 2.512 / Mid 2.232 / Root 0.064）を再現する推論条件を探す。"""
from pathlib import Path
from ultralytics import YOLO

REPO = Path(__file__).resolve().parents[3]
IMG = REPO / "data/processed/yolo_dataset/images/test"
NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]
CW = {"LE;CR": 3.0, "LE;ER": 2.0, "VG;MT": 1.5, "LR;DA": 1.5, "SF;PO": 1.0}
RW = {0: 3.0, 1: 2.0, 2: 1.0}
imgs = sorted(IMG.glob("*.JPG"))

for wname in ["best.pt", "last.pt"]:
    model = YOLO(str(REPO / "experiments/exp002_pyramid_yolov8n/weights" / wname))
    for imgsz in (640, 1024):
        preds = []
        for p in imgs:
            r = model.predict(str(p), imgsz=imgsz, conf=0.001, iou=0.7, device="cpu", verbose=False, save=False)[0]
            row = int(p.stem.split("_")[2])
            for c, (cx, cy, w, h), cf in zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist(), r.boxes.conf.tolist()):
                preds.append((row, int(c), w * h, cf))
        for thr in (0.001, 0.1, 0.25):
            t = {0: 0.0, 1: 0.0, 2: 0.0}
            n = 0
            for row, c, a, cf in preds:
                if cf >= thr:
                    t[row] += cf * a * CW[NAMES[c]] * RW[row]
                    n += 1
            print(f"{wname} imgsz={imgsz} conf>={thr}: n={n} Tip={t[0]:.3f} Mid={t[1]:.3f} Root={t[2]:.3f}")
print("target: Tip=2.512 Mid=2.232 Root=0.064")
