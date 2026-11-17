"""#2: EXP-002 best.pt で test 810 パッチを再推論し、部位別リスクスコアを予測と正解で対比する。
出力はスクラッチパッドのみ（リポジトリには書かない）。"""
from pathlib import Path
from collections import defaultdict
import csv
import sys

from ultralytics import YOLO

REPO = Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
IMG = REPO / "data/processed/yolo_dataset/images/test"
LBL = REPO / "data/processed/yolo_dataset/labels/test"
W = REPO / "experiments/exp002_pyramid_yolov8n/weights/best.pt"
RAW_2017 = REPO / "data/raw/DTU - Drone inspection images of wind turbine/DTU - Drone inspection images of wind turbine/Nordtank 2017"
NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]
CW = {"LE;CR": 3.0, "LE;ER": 2.0, "VG;MT": 1.5, "LR;DA": 1.5, "SF;PO": 1.0}
RW = {"Tip": 3.0, "Mid": 2.0, "Root": 1.0}
TABLE7 = {"Tip": 2.512, "Mid": 2.232, "Root": 0.064}
TABLE6 = {"2017": {"Tip": 2.023, "Mid": 1.247, "Root": 0.000}, "2018": {"Tip": 0.488, "Mid": 0.986, "Root": 0.064}}

ids_2017 = {f.stem.split("(")[0].strip() for f in RAW_2017.glob("*.JPG")}


def region(stem):
    r = int(stem.split("_")[2])
    return "Tip" if r == 0 else ("Mid" if r == 1 else "Root")


def year(stem):
    return "2017" if "_".join(stem.split("_")[:2]) in ids_2017 else "2018"


def iou(a, b):
    ax1, ay1, ax2, ay2 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2
    bx1, by1, bx2, by2 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    iw, ih = max(0, min(ax2, bx2) - max(ax1, bx1)), max(0, min(ay2, by2) - max(ay1, by1))
    inter = iw * ih
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


def load_gt(stem):
    p = LBL / f"{stem}.txt"
    out = []
    if p.exists():
        for line in p.read_text().strip().splitlines():
            s = line.split()
            if len(s) >= 5:
                out.append((int(s[0]), *map(float, s[1:5])))
    return out


imgs = sorted(IMG.glob("*.JPG"))
print("test patches:", len(imgs))
model = YOLO(str(W))

results_by_cfg = {}
for nms_iou in (0.7, 0.5):
    preds = {}
    for p in imgs:
        r = model.predict(str(p), imgsz=640, conf=0.25, iou=nms_iou,
                          device="cpu", verbose=False, save=False)[0]
        stem = p.stem
        b = r.boxes
        preds[stem] = [(int(c), *map(float, xywh), float(cf))
                       for c, xywh, cf in zip(b.cls.tolist(), b.xywhn.tolist(), b.conf.tolist())]
    tot = defaultdict(float)
    by_year = defaultdict(lambda: defaultdict(float))
    for stem, ps in preds.items():
        reg = region(stem)
        for c, cx, cy, w, h, cf in ps:
            s = cf * w * h * CW[NAMES[c]] * RW[reg]
            tot[reg] += s
            by_year[year(stem)][reg] += s
    results_by_cfg[nms_iou] = preds
    print(f"\n[NMS iou={nms_iou}] n_pred={sum(len(v) for v in preds.values())} "
          f"totals: " + ", ".join(f"{k}={tot[k]:.3f}" for k in RW) + f"  (Table 7: {TABLE7})")
    for y in ("2017", "2018"):
        print(f"   {y}: " + ", ".join(f"{k}={by_year[y][k]:.3f}" for k in RW) + f"  (Table 6: {TABLE6[y]})")

# 以下、Table 7 に近い方の設定で詳細分析
best_cfg = min(results_by_cfg, key=lambda k: abs(sum(
    cf * w * h * CW[NAMES[c]] * RW[region(st)]
    for st, ps in results_by_cfg[k].items() for c, cx, cy, w, h, cf in ps if region(st) == "Tip") - TABLE7["Tip"]))
preds = results_by_cfg[best_cfg]
print(f"\n=== detail with NMS iou={best_cfg} ===")

# 予測を正解と照合（同クラス・IoU>=0.5、conf 降順で貪欲に1対1）
rows = []
pred_parts = defaultdict(lambda: defaultdict(float))   # region -> TP/FP -> score
pred_cls = defaultdict(lambda: defaultdict(float))     # region -> class -> score
gt_cls = defaultdict(lambda: defaultdict(float))
gt_tot = defaultdict(float)
n_tp = n_fp = 0
for stem in [p.stem for p in imgs]:
    reg = region(stem)
    gts = load_gt(stem)
    used = set()
    for c, cx, cy, w, h in gts:
        s = w * h * CW[NAMES[c]] * RW[reg]
        gt_tot[reg] += s
        gt_cls[reg][NAMES[c]] += s
    for c, cx, cy, w, h, cf in sorted(preds.get(stem, []), key=lambda x: -x[5]):
        best, bi = 0.0, None
        for i, g in enumerate(gts):
            if i in used or g[0] != c:
                continue
            v = iou((cx, cy, w, h), g[1:5])
            if v > best:
                best, bi = v, i
        status = "TP" if best >= 0.5 else "FP"
        if status == "TP":
            used.add(bi)
            n_tp += 1
        else:
            n_fp += 1
        s = cf * w * h * CW[NAMES[c]] * RW[reg]
        pred_parts[reg][status] += s
        pred_cls[reg][NAMES[c]] += s
        rows.append({"stem": stem, "year": year(stem), "region": reg, "class": NAMES[c], "conf": round(cf, 4),
                     "w": round(w, 4), "h": round(h, 4), "area": round(w * h, 5), "best_iou_same_class": round(best, 3),
                     "status": status, "score": round(s, 5)})

print(f"matched TP={n_tp}  FP={n_fp}")
print("\nregion | pred total | of which TP | of which FP | GT total (conf=1)")
for reg in RW:
    p = pred_parts[reg]
    print(f"{reg:5s} | {p['TP'] + p['FP']:.3f} | {p['TP']:.3f} | {p['FP']:.3f} | {gt_tot[reg]:.3f}")
print("\nclass breakdown (score incl. region weight):")
for reg in RW:
    print(f"  {reg}: pred {dict((k, round(v, 3)) for k, v in pred_cls[reg].items())}")
    print(f"  {reg}: GT   {dict((k, round(v, 3)) for k, v in gt_cls[reg].items())}")

rows.sort(key=lambda r: -r["score"])
print("\nTop 12 prediction contributions:")
for r in rows[:12]:
    print("  ", r)
tip = [r for r in rows if r["region"] == "Tip"]
tip_total = sum(r["score"] for r in tip)
acc = 0
for k, r in enumerate(tip, 1):
    acc += r["score"]
    if acc >= 0.5 * tip_total:
        print(f"\nTip: {k} of {len(tip)} predictions account for 50% of Tip score ({tip_total:.3f})")
        break
imgs_tip = defaultdict(float)
for r in tip:
    imgs_tip["_".join(r["stem"].split("_")[:2])] += r["score"]
top_imgs = sorted(imgs_tip.items(), key=lambda x: -x[1])[:5]
print("Tip score by original image (top 5):", [(k, round(v, 3)) for k, v in top_imgs])

with open(OUT / "c2_predictions_scored.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wr.writeheader()
    wr.writerows(rows)
print("\nsaved:", OUT / "c2_predictions_scored.csv")
