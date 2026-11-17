"""Paper 1 の本文数値とラベル実体の照合（読み取りのみ）。"""
from pathlib import Path
from collections import Counter, defaultdict

REPO = Path(__file__).resolve().parents[3]
LBL = REPO / "data/processed/yolo_dataset/labels"
NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]
CW = {"LE;CR": 3.0, "LE;ER": 2.0, "VG;MT": 1.5, "LR;DA": 1.5, "SF;PO": 1.0}
RW = {0: 3.0, 1: 2.0, 2: 1.0}


def read(p):
    out = []
    for line in p.read_text().strip().splitlines():
        s = line.split()
        if len(s) >= 5:
            out.append((int(s[0]), float(s[1]), float(s[2]), float(s[3]), float(s[4])))
    return out


def is_pyr(stem):
    return stem.endswith("_p67") or stem.endswith("_p33")


bases = {}
for split in ["train", "val", "test"]:
    d = LBL / split
    files = sorted(d.glob("*.txt"))
    base_files = [f for f in files if not is_pyr(f.stem)]
    pyr_files = [f for f in files if is_pyr(f.stem)]
    imgs = {"_".join(f.stem.split("_")[:2]) for f in base_files}
    bases[split] = imgs
    cls_base = Counter()
    cls_all = Counter()
    rows = Counter()
    cols = Counter()
    row_cls = defaultdict(Counter)
    patches_with = Counter()
    nonempty = 0
    for f in files:
        labs = read(f)
        for c, *_ in labs:
            cls_all[NAMES[c]] += 1
    for f in base_files:
        labs = read(f)
        parts = f.stem.split("_")
        r, co = int(parts[2]), int(parts[3])
        rows[r] += 1
        cols[co] += 1
        if labs:
            nonempty += 1
        seen = set()
        for c, cx, cy, w, h in labs:
            cls_base[NAMES[c]] += 1
            row_cls[r][NAMES[c]] += 1
            seen.add(NAMES[c])
        for n in seen:
            patches_with[n] += 1
    print(f"== {split}: label files={len(files)} (base {len(base_files)}, pyramid {len(pyr_files)}), "
          f"unique original images={len(imgs)}, non-empty base patches={nonempty}")
    print("   annotations base :", dict(cls_base), "total", sum(cls_base.values()))
    print("   annotations all  :", dict(cls_all), "total", sum(cls_all.values()))
    print("   base patches containing class:", dict(patches_with))
    print("   row index counts:", dict(sorted(rows.items())), " col index counts:", dict(sorted(cols.items())))
    for r in sorted(row_cls):
        print(f"   GT by row {r}:", dict(row_cls[r]), "total", sum(row_cls[r].values()))

print()
for a in ["train", "val", "test"]:
    for b in ["train", "val", "test"]:
        if a < b:
            print(f"overlap of original images {a}&{b}:", len(bases[a] & bases[b]))

# GT ベースのスパン別スコア（conf=1）: 全 split の base パッチ
print()
for label, splits in [("test only", ["test"]), ("all splits", ["train", "val", "test"])]:
    raw = Counter()
    wtd = Counter()
    cnt = Counter()
    for split in splits:
        for f in (LBL / split).glob("*.txt"):
            if is_pyr(f.stem):
                continue
            r = int(f.stem.split("_")[2])
            for c, cx, cy, w, h in read(f):
                raw[r] += w * h * CW[NAMES[c]]
                wtd[r] += w * h * CW[NAMES[c]] * RW[r]
                cnt[r] += 1
    print(f"GT-based score ({label}):")
    for r in sorted(cnt):
        print(f"   row {r}: n_boxes={cnt[r]}, class-weighted area (no region weight)={raw[r]:.3f}, with region weight={wtd[r]:.3f}")

# 予測ラベルが残っていれば、領域重み抜きの値も出す
cands = [
    REPO / "runs/detect/data/processed/exp002/predictions/labels",
]
for pred in cands:
    print()
    print("prediction dir exists:", pred.exists(), pred)
