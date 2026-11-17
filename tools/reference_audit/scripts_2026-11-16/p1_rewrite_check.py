"""Paper 1 書き直し（B-002、2026-11-17）に使う値の確認。読み取りのみ。blade-phase1 環境で実行。
(a) YOLOv8s/m（exp003・exp004）の best.pt の指標と results.csv の行（Table 3b の出どころ）
(b) 注釈つき元画像の解像度（PIL でヘッダだけ読む）
(c) 配布 JSON の固有アノテーション数（split × クラス）と、ラベルのあるパッチの行・列
(d) 再推論の照合表（c2_predictions_scored.csv）の部位別 TP/FP の内訳と、正解ラベルの部位別スコア
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import json
import torch
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
ANNO = REPO / "data/raw/DTU-annotations/annotations"
RAW = REPO / "data/raw/DTU - Drone inspection images of wind turbine/DTU - Drone inspection images of wind turbine"
HERE = Path(__file__).resolve().parent

print("== (a) Table 3b")
for exp in ["exp002_pyramid_yolov8n", "exp003_pyramid_yolov8s", "exp004_pyramid_yolov8m"]:
    ck = torch.load(REPO / "experiments" / exp / "weights" / "best.pt", map_location="cpu", weights_only=False)
    tm = ck.get("train_metrics") or {}
    keys4 = ["metrics/mAP50(B)", "metrics/mAP50-95(B)", "metrics/precision(B)", "metrics/recall(B)"]
    log = list(csv.DictReader(open(REPO / "experiments" / exp / "results.csv")))
    hits = [r["epoch"] for r in log if tm and all(abs(float(r[k]) - tm[k]) < 1e-5 for k in keys4)]
    m50 = max(log, key=lambda r: float(r["metrics/mAP50(B)"]))
    print(f"{exp}: best.pt epoch={ck.get('epoch')} " + " ".join(f"{k.split('/')[1]}={tm.get(k, float('nan')):.5f}" for k in keys4)
          + f" | rows matching={hits} | rows={len(log)} | max-mAP50 row: epoch {m50['epoch']} "
          + " ".join(f"{float(m50[k]):.5f}" for k in keys4))

print("== (b) resolution of annotated originals")
sizes = Counter()
originals = set()
for split in ["train", "val", "test"]:
    js = json.loads((ANNO / f"{split}1024-s.json").read_text())
    for im in js["images"]:
        originals.add("_".join(Path(im["file_name"]).stem.split("_")[:2]))
for f in list(RAW.glob("Nordtank 201*/*.JPG")):
    oid = f.stem.split("(")[0].strip()
    if oid in originals:
        with Image.open(f) as im:
            sizes[im.size] += 1
print("originals in JSON:", len(originals), "| sizes of matching raw files:", dict(sizes))

print("== (c) unique annotations")
tot = Counter()
for split in ["train", "val", "test"]:
    js = json.loads((ANNO / f"{split}1024-s.json").read_text())
    cats = {c["id"]: c["name"] for c in js["categories"]}
    imgs = {im["id"]: Path(im["file_name"]).stem for im in js["images"]}
    c = Counter(cats[a["category_id"]] for a in js["annotations"])
    rowcol = Counter()
    for a in js["annotations"]:
        p = imgs[a["image_id"]].split("_")
        rowcol[(p[2], p[3])] += 1
    patches = len({a["image_id"] for a in js["annotations"]})
    tot.update(c)
    print(f"{split}: boxes={sum(c.values())} labelled patches={patches} originals={len({'_'.join(v.split('_')[:2]) for v in imgs.values()})} {dict(c)}")
    print(f"   boxes by row: {dict(Counter(k[0] for k in rowcol.elements()))} by col: {dict(Counter(k[1] for k in rowcol.elements()))}")
n = sum(tot.values())
print("total:", n, {k: f"{v} ({100 * v / n:.1f}%)" for k, v in tot.most_common()})

print("== (d) predicted scores by region and status (confidence = 1.0, as in Tables 6-7)")
CW = {"LE;CR": 3.0, "LE;ER": 2.0, "VG;MT": 1.5, "LR;DA": 1.5, "SF;PO": 1.0}
RW = {"Tip": 3.0, "Mid": 2.0, "Root": 1.0}
agg = defaultdict(float)
cnt = Counter()
patch_fp = defaultdict(float)
for r in csv.DictReader(open(HERE / "c2_predictions_scored.csv")):
    s = float(r["w"]) * float(r["h"]) * CW[r["class"]] * RW[r["region"]]
    agg[(r["region"], r["status"])] += s
    cnt[(r["region"], r["status"])] += 1
    if r["status"] == "FP":
        patch_fp[(r["stem"], r["region"])] += s
for g in ["Tip", "Mid", "Root"]:
    tp, fp = agg[(g, "TP")], agg[(g, "FP")]
    print(f"{g}: TP {tp:.3f} (n={cnt[(g, 'TP')]}) FP {fp:.3f} (n={cnt[(g, 'FP')]}) total {tp + fp:.3f} FP share {fp / (tp + fp) if tp + fp else 0:.2f}")
top = max(patch_fp.items(), key=lambda kv: kv[1])
print("largest FP patch:", top[0], f"{top[1]:.3f}")

gt = defaultdict(float)
for f in (REPO / "data/processed/yolo_dataset/labels/test").glob("*.txt"):
    row = int(f.stem.split("_")[2])
    g = {0: "Tip", 1: "Mid", 2: "Root"}[row]
    for line in f.read_text().strip().splitlines():
        c, x, y, w, h = line.split()[:5]
        name = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"][int(c)]
        gt[g] += float(w) * float(h) * CW[name] * RW[g]
print("ground truth (test):", {g: round(gt[g], 3) for g in ["Tip", "Mid", "Root"]})
