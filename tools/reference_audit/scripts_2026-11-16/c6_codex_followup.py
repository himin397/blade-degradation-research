"""Codex 指摘（codex-02）の現物確認。読み取りのみ（codex-03 の指摘3〜6を受けて 2026-11-17 改訂）。
(A) 指摘1：DEL の正規化。既存コードの式／時間列から求めた解析時間 × 1 Hz のサイクル数／固定 600 サイクル の3つを区別して出す
(B) 指摘9：best.pt で推論し直し、丸めない値で「確信度を掛ける」「確信度 1.0」の両方を集計（Table 6・7 との一致を確かめる）
(C) 指摘2：保存された json の w_V/w_TI をそのまま係数に使った時の R² と、再計算した重みとの一致
(D) 指摘7：直接 TI とビン法を、ビン法が実際に使うレコード（V>4・件数5以上のビン）だけで比べる。有効ビンが無い月は数えて示す
(E) 未確認事項：test の元画像がすべて 2017/2018 のどちらかのフォルダにあるか
使い方: blade-phase3 環境で A・C・D、blade-phase1 環境で B・E。引数に A/B/C/D/E を指定。

注意（2026-11-17）：(A) の「(i) existing code formula」は、修正前の抽出スクリプトの式（N_eq = 600 s / 解析時間）の再現。
同日に抽出スクリプトを 1 Hz 等価に直したので、いまの結果 CSV は (A) の「解析時間 × 1 Hz」の値に当たる。
"""
from pathlib import Path
import sys
import json
import numpy as np

REPO = Path(__file__).resolve().parents[3]
OF = REPO / "phase5_openfast_shm/openfast_cases"
part = sys.argv[1]

if part == "A":
    import rainflow
    from openfast_io.FAST_output_reader import FASTOutputFile
    df = FASTOutputFile(str(OF / "cases_mm82/V10_TI014_S01/case.outb")).toDataFrame()
    t = df[next(c for c in df.columns if "Time" in c)].to_numpy()
    y = df[next(c for c in df.columns if "RootMyb1" in c)].to_numpy()
    dt = 0.00625
    print(f"time column: start {t[0]} end {t[-1]} n={len(t)} median dt={np.median(np.diff(t)):.5f}")
    # (i) 既存コードの再現：固定 dt で 60 s 分の点を落とし、解析時間 = 点数 × dt、N_eq = 600 / 解析時間
    sig_code = y[int(60 / dt):]
    T_code = len(sig_code) * dt
    dmg_code = sum(c * r ** 10 for r, c in rainflow.count_cycles(sig_code))
    del_code = (dmg_code / (600.0 / T_code)) ** 0.1
    # (ii)(iii) 時間列から t >= 60 s を解析区間とする
    mask = t >= 60.0
    sig = y[mask]
    T_time = float(t[mask][-1] - t[mask][0])
    dmg = sum(c * r ** 10 for r, c in rainflow.count_cycles(sig))
    del_1hz_T = (dmg / (1.0 * T_time)) ** 0.1      # 1 Hz × 解析時間（≈540 サイクル）
    del_600 = (dmg / 600.0) ** 0.1                 # 本文 §3.4 の固定 600 サイクル
    print(f"(i)   existing code formula : T = {T_code:.5f} s (len*dt), N_eq = {600 / T_code:.4f}, DEL = {del_code:.1f}")
    print(f"(ii)  1 Hz x analysis time  : T = {T_time:.5f} s (time column), N_eq = {T_time:.1f} cycles, DEL = {del_1hz_T:.1f}  -> code/(ii) = {del_code / del_1hz_T:.4f}")
    print(f"(iii) fixed 600 cycles      : DEL = {del_600:.1f}  -> code/(iii) = {del_code / del_600:.4f}")

if part == "B":
    from collections import defaultdict
    from ultralytics import YOLO
    IMG = REPO / "data/processed/yolo_dataset/images/test"
    LBL = REPO / "data/processed/yolo_dataset/labels/test"
    RAW = REPO / "data/raw/DTU - Drone inspection images of wind turbine/DTU - Drone inspection images of wind turbine"
    NAMES = ["VG;MT", "LE;ER", "LR;DA", "LE;CR", "SF;PO"]
    CW = {"LE;CR": 3.0, "LE;ER": 2.0, "VG;MT": 1.5, "LR;DA": 1.5, "SF;PO": 1.0}
    RW = {0: 3.0, 1: 2.0, 2: 1.0}
    REG = {0: "Tip", 1: "Mid", 2: "Root"}
    ids17 = {f.stem.split("(")[0].strip() for f in (RAW / "Nordtank 2017").glob("*.JPG")}

    def iou(a, b):
        ax1, ay1, ax2, ay2 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2
        bx1, by1, bx2, by2 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
        inter = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
        u = a[2] * a[3] + b[2] * b[3] - inter
        return inter / u if u > 0 else 0.0

    model = YOLO(str(REPO / "experiments/exp002_pyramid_yolov8n/weights/best.pt"))
    tot = {k: defaultdict(float) for k in ("conf", "one", "one_TP")}
    yr = {"2017": defaultdict(float), "2018": defaultdict(float)}
    for p in sorted(IMG.glob("*.JPG")):
        row = int(p.stem.split("_")[2])
        reg = REG[row]
        year = "2017" if "_".join(p.stem.split("_")[:2]) in ids17 else "2018"
        r = model.predict(str(p), imgsz=640, conf=0.25, iou=0.7, device="cpu", verbose=False, save=False)[0]
        gts = []
        if (LBL / f"{p.stem}.txt").exists():
            for line in (LBL / f"{p.stem}.txt").read_text().strip().splitlines():
                s = line.split()
                gts.append((int(s[0]), *map(float, s[1:5])))
        used = set()
        preds = sorted(zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist(), r.boxes.conf.tolist()), key=lambda x: -x[2])
        for c, (cx, cy, w, h), cf in preds:
            base = w * h * CW[NAMES[int(c)]] * RW[row]       # 丸めない値
            tot["conf"][reg] += cf * base
            tot["one"][reg] += base
            yr[year][reg] += base
            best, bi = 0.0, None
            for i, g in enumerate(gts):
                if i in used or g[0] != int(c):
                    continue
                v = iou((cx, cy, w, h), g[1:5])
                if v > best:
                    best, bi = v, i
            if best >= 0.5:
                used.add(bi)
                tot["one_TP"][reg] += base
    for k, lab in (("conf", "confidence-weighted (paper formula)"), ("one", "confidence = 1.0"), ("one_TP", "confidence = 1.0, TP only")):
        print(f"{lab:38s}: " + ", ".join(f"{g}={tot[k][g]:.6f}" for g in ("Tip", "Mid", "Root")))
    for y in yr:
        print(f"  {y} confidence = 1.0: " + ", ".join(f"{g}={yr[y][g]:.6f}" for g in ("Tip", "Mid", "Root")))
    print("paper Table 7: Tip 2.512 Mid 2.232 Root 0.064 | Table 6: 2017 2.023 / 1.247 / 0.000, 2018 0.488 / 0.986 / 0.064")

if part == "C":
    import pandas as pd
    mm = pd.read_csv(OF / "results/del_matrix_mm82.csv")
    saved = json.loads((OF / "results/phase4_weights_mm82.json").read_text())
    n = lambda s: (s - s.min()) / (s.max() - s.min())
    X = np.column_stack([n(mm.V), n(mm.TI)])
    y = n(mm.DEL_mean).to_numpy()
    r2 = lambda c: 1 - ((y - X @ c) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    w_saved = np.array([saved["w_V"], saved["w_TI"]])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)       # 両係数とも正なので非負制約は効かない（下で確かめる）
    print(f"raw regression coef (unconstrained lstsq): {np.round(coef, 4).tolist()}  all positive: {bool(np.all(coef > 0))}  R2={r2(coef):.4f}")
    print(f"saved json weights used as coefficients : {w_saved.round(4).tolist()}  R2={r2(w_saved):.4f}")
    print(f"recomputed normalized weights           : {(coef / coef.sum()).round(6).tolist()}  max |diff| vs saved = {np.max(np.abs(coef / coef.sum() - w_saved)):.2e}")

if part == "D":
    import importlib.util
    import pandas as pd
    spec = importlib.util.spec_from_file_location("pdr", REPO / "phase3_scada/penmanshiel_del_perrecord.py")
    pdr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pdr)
    res, empty = [], []
    for tid in pdr.FLEET:
        d = pdr.load_turbine_year(tid, 2020)
        for m, g in d.groupby("month"):
            g4 = g[g.V > 4.0].copy()
            g4["b"] = np.floor(g4.V).astype(int)
            cnt = g4.groupby("b")["V"].transform("count")
            used = g4[cnt >= 5]                     # ビン法が実際に使うレコード
            if used.empty:
                empty.append((tid, m))
                continue
            st = used.groupby("b")["V"].agg(["mean", "std"])
            res.append((g.TI.median(), used.TI.median(), float((st["std"] / st["mean"]).mean()), len(g4) - len(used)))
    a = np.array(res)
    print(f"turbine-months used = {len(a)}, months without a valid bin = {len(empty)} {empty}")
    print(f"records dropped by the n>=5 bin rule: total {int(a[:, 3].sum())}")
    print(f"direct TI median: all QC records {np.median(a[:, 0]):.4f} | exactly the bin-method records {np.median(a[:, 1]):.4f} | bin method {np.median(a[:, 2]):.4f}")
    print(f"ratio direct(same records)/bin: median {np.median(a[:, 1] / a[:, 2]):.2f} range {np.min(a[:, 1] / a[:, 2]):.2f}-{np.max(a[:, 1] / a[:, 2]):.2f}")

if part == "E":
    base = REPO / "data/raw/DTU - Drone inspection images of wind turbine/DTU - Drone inspection images of wind turbine"
    ids = {}
    for y in ("2017", "2018"):
        ids[y] = {f.stem.split("(")[0].strip() for f in (base / f"Nordtank {y}").glob("*.JPG")}
    test = {"_".join(p.stem.split("_")[:2]) for p in (REPO / "data/processed/yolo_dataset/images/test").glob("*.JPG")}
    print("test originals:", len(test), "| in 2017 only:", len(test & ids["2017"] - ids["2018"]),
          "| in 2018 only:", len(test & ids["2018"] - ids["2017"]), "| in both:", len(test & ids["2017"] & ids["2018"]),
          "| in neither:", len(test - ids["2017"] - ids["2018"]))
