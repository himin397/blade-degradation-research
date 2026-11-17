"""LE;CR の低確信度予測が正解に当たっているか、標準の val 設定（conf 0.001）での AP（読み取りのみ。blade-phase1 環境）。
使い方: python p1_lecr_ap_check.py <作業フォルダ（リポジトリ外）>   ※ model.val の出力先をリポジトリ外に向ける
(a) EXP-001・EXP-002 の best.pt で test を model.val（conf 0.25＝本文の条件、conf 0.001＝ultralytics の val の既定）し、クラス別 AP@0.5 と mAP を出す
(b) EXP-002 の test で、LE;CR の正解 11 件のうち、conf ≥ 0.001 の LE;CR 予測と IoU ≥ 0.5 で重なるものの数と、その予測の確信度
"""
from pathlib import Path
import sys
from ultralytics import YOLO

REPO = Path(__file__).resolve().parents[3]
WORK = Path(sys.argv[1]).resolve()
if WORK == REPO or REPO in WORK.parents:
    sys.exit("作業フォルダにリポジトリの中は指定できません")
YAML = REPO / "data/processed/yolo_dataset/dataset.yaml"
NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]

for exp in ["exp001_baseline_yolov8n", "exp002_pyramid_yolov8n"]:
    model = YOLO(str(REPO / "experiments" / exp / "weights" / "best.pt"))
    for conf in (0.25, 0.001):
        r = model.val(data=str(YAML), split="test", imgsz=640, conf=conf, iou=0.7, device="cpu", verbose=False,
                      plots=False, save_json=False, project=str(WORK), name=f"{exp}_c{conf}", exist_ok=True)
        ap = {NAMES[int(c)]: float(a) for c, a in zip(r.box.ap_class_index, r.box.ap50)}
        print(f"{exp} conf={conf}: mAP50={r.box.map50:.4f} mAP50-95={r.box.map:.4f} | " + ", ".join(f"{k}={ap.get(k, float('nan')):.3f}" for k in NAMES))


def iou(a, b):
    ax1, ay1, ax2, ay2 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2
    bx1, by1, bx2, by2 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    inter = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


model = YOLO(str(REPO / "experiments/exp002_pyramid_yolov8n/weights/best.pt"))
LBL = REPO / "data/processed/yolo_dataset/labels/test"
IMG = REPO / "data/processed/yolo_dataset/images/test"
hits = []
n_gt = 0
for f in sorted(LBL.glob("*.txt")):
    gts = [tuple(map(float, l.split()[1:5])) for l in f.read_text().strip().splitlines() if l.split() and int(l.split()[0]) == 3]
    if not gts:
        continue
    n_gt += len(gts)
    r = model.predict(str(IMG / f"{f.stem}.JPG"), imgsz=640, conf=0.001, iou=0.7, device="cpu", verbose=False, save=False)[0]
    preds = [(b, c) for cls, b, c in zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist(), r.boxes.conf.tolist()) if int(cls) == 3]
    for g in gts:
        best = max(((iou(b, g), c) for b, c in preds), default=(0.0, 0.0))
        hits.append((f.stem, round(best[0], 3), round(best[1], 4)))
print(f"EXP-002 test LE;CR GT = {n_gt}; best-overlapping LE;CR prediction per GT (IoU, conf):")
for h in hits:
    print("  ", h)
print("GT with an LE;CR prediction at IoU >= 0.5:", sum(1 for h in hits if h[1] >= 0.5))
