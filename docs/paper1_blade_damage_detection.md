# Paper 1: Wind Turbine Blade Surface Damage Detection and Span-wise Risk Scoring Using Drone Inspection Images with Pyramid Patch Augmentation

**ステータス**: v9.14（v9.8 = Codex レビュー反映 → v9.9 = 再現パッケージ棚卸しによる §3.3/§7 の誤記修正：ultralytics 8.3.x→**8.4.33**、シード記述の精密化、学習スクリプト記述の実態整合 → v9.10 = IEC 61400-28/LifeWind 引用追加（§1・参考文献 [21]、himinさん承認 2026-07-09） → v9.11 = 機械的修正（学習設定をログに合わせて訂正・クラス名・Recall の件数表現・Table 3b の実行環境・ピラミッド拡張の実装記述。himinさん指示 2026-11-16） → v9.12 = 全文点検の残り（B-002）の書き直し：分割・アノテーション数・パッチ集合・評価チェックポイント・+46% の比較条件・LE;CR 診断・リスク順位と正解ラベルの対比・Gohar との差の説明。himinさん指示 2026-11-17） → v9.13 = 「span-wise」を行帯の記述にそろえた（himinさん指示 2026-11-22） → v9.14 = IEC 61400-28 の「upcoming」を発行済みの事実に合わせた（§1。himinさん指示 2026-11-27）
**最終更新**: 2026-11-27（詳細は `tools/reference_audit/paper123_consistency_audit_2026-07-02.md`・`codex_review_decisions_2026-07-05.md`・`repro_package_inventory_2026-07-05.md`・`paper123_review_2026-11-16.md`）

---

## 1文主張

> 公開ドローン画像のアノテーション付き301枚にピラミッドパッチ拡張付きYOLOv8nを適用し、5損傷クラス中4クラスでAP@0.5 = 0.56–0.78（test mAP = 0.56、学習量・batch も異なる単回比較でベースライン比 +46%）を得たが、LE;CR は確信度 0.25 では検出ゼロ（低い確信度でしか出力されず、test の約半数は位置を捉えている）で、確信度が低い原因はクラス不均衡だけでは説明できず特定できていない。検出結果を画像の行帯（Tip/Mid/Root と仮置き）ごとのリスクスコアに集約するパイプラインは動作するが、予測スコアの Tip > Mid は正解アノテーションに同じ式を当てると逆転する（Tip 1.40 < Mid 2.82）ため、部位の優先順位の根拠にはならない。

---

## Abstract

Wind turbine blade surface damage detection using drone inspection images is increasingly important for condition-based maintenance planning. This study presents a reproducible pipeline for detecting surface damage and computing region-wise risk scores over horizontal image bands from publicly available drone inspection images of the DTU/Nordtank turbine.

We applied YOLOv8n with pyramid patch augmentation to the 301 annotated original images of the public DTU dataset (796 bounding boxes; 13,050 patches after slicing and augmentation) across five damage classes. We used the image-level train/validation/test split distributed with the annotations of Gohar et al. (2023) (212/44/45 images), which prevents patch-level leakage; blade-level independence cannot be guaranteed with the available metadata. Unlike Gohar et al., who kept only patches containing at least one defect, we used all 18 patches of each image, so 89% of the patches carry no annotation.

In a single-run comparison, pyramid patch augmentation improved held-out test mAP@0.5 from 0.38 (baseline) to 0.56 (+46%); the augmented configuration also processed three times as many training patches per epoch and used a larger batch size. Of the gain, 63% came from one class (LR;DA, 6 test instances), and the mean AP@0.5 of the three most frequent classes rose from 0.64 to 0.75 (+17%). On the validation set, the improvement at the evaluated checkpoints was 0.34 to 0.56 (+62%). Four of five classes achieved test AP@0.5 of 0.56–0.78, while LE;CR yielded AP = 0.00 at the 0.25 confidence threshold: the model output LE;CR boxes only at low confidence (maximum 0.20), although about half of the test instances were localized. Class imbalance alone does not account for this: the rarer LR;DA class was detected, and Gohar et al. reported non-zero crack detection for YOLOv5 on the same annotations. The four-class test mAP@0.5 (excluding LE;CR) was 0.70, reported as a supplementary indicator.

Detections were aggregated into region-wise risk scores over three horizontal image bands, labelled Tip/Mid/Root under an assumed band-to-span correspondence that was checked on a single image pair. The predicted scores ranked Tip > Mid > Root, but the same scoring applied to the ground-truth annotations of the test set ranked Mid above Tip (Tip 1.40 vs. Mid 2.82); 65% of the predicted Tip score came from detections without a matching annotation, and the bottom band contains no annotations at all. The predicted ranking therefore cannot be used as evidence of where damage concentrates. Under ±50% weight perturbation, the predicted Tip–Mid order inverted in 2 of the 6 substantive scenarios. Year-wise score differences cannot be attributed to damage progression, because the imaged blade sections, inspection conditions, sample sizes, and detection errors differ between years and are confounded. The primary contribution is the end-to-end pipeline from detection outputs to region-wise scores, together with a diagnosis of where its current inputs fail; the detection backbone can be upgraded independently. All code, configuration, and trained weights are included as supplementary materials.

---

## 1. Introduction

Leading edge erosion (LEE) is a near-universal phenomenon on aging wind turbine blades and is increasingly recognized as a multiscale, multiphysics process involving meteorology, aerodynamics, materials science, and computational mechanics (Mishnaevsky et al. 2021 [17]). Empirical surveys confirm this ubiquity: an inspection of 201 rotor blades after 14 years of operation found visible erosion on 174 blades (87%), with 50% showing severe levels of LEE (cited in Law and Koutsos 2020 [18]). The operational urgency was demonstrated by Ørsted's 2016 repair campaign at the Anholt Offshore Wind Farm (Mishnaevsky et al. 2021 [17]). The associated economic impact is substantial: leading edge erosion of blades has been estimated to cost the European offshore wind energy sector €56–75 million per year (Mishnaevsky et al. 2021 [17]), while a UK-focused study estimated the 2019 nationwide impact at £76.5 million based on observed AEP losses of 1.75% (medium erosion) to 4.93% (worst-affected turbine) across 18 operational wind farms (Law and Koutsos 2020 [18]). Industry recommendations made in 2020 toward the then-forthcoming IEC 61400-28 document on lifetime extension (EUDP LifeWind project, Natarajan et al. 2020 [21]) state that the inspection plan for the life-extension period should place special focus on two items: leading edge erosion of blades, and sufficient bolt tension at major component interfaces in the primary load path. IEC 61400-28 has since been published as the technical specification IEC TS 61400-28:2025; its published text was not examined in this study. This aligns with the present study's focus on detection-driven prioritization of blade erosion damage.

Drone-based imaging is used for wind turbine blade assessment and generates large volumes of high-resolution imagery. However, converting these images into actionable maintenance priorities remains manual and subjective. Deep learning–based damage detection has shown promise (Shihavuddin et al. 2019; Gohar et al. 2023), yet most studies focus on detection performance (mAP) without addressing the downstream question: *which blade region should be prioritized for repair?*

This study addresses two gaps:

1. **Detection with limited data**: Public drone inspection datasets are small and exhibit severe class imbalance. We investigate how pyramid patch augmentation can improve detection performance under these constraints, and examine a damage class that was not detected at the operating confidence threshold.

2. **Region-wise risk scoring**: We extend detection results into a region-wise risk scoring scheme that assigns cumulative risk to horizontal image bands used as proxies for span positions (Tip/Mid/Root), weighted by damage class severity and region. This represents a first step toward quantitative repair prioritization, and we check the resulting scores against the ground-truth annotations.

In a future inspection regime where 2D screening identifies candidates for detailed 3D assessment, the reliability of the 2D screening stage — particularly its Recall (ability to avoid missed detections) — becomes a critical bottleneck for the entire degradation monitoring pipeline.

The contributions of this paper are:

- A reproducible end-to-end pipeline from raw drone images to region-wise risk scores over horizontal image bands (labelled Tip/Mid/Root under an assumed band-to-span correspondence), designed as a screening layer in a potential 2D–3D two-stage inspection framework
- A single-run comparison in which pyramid patch augmentation, together with the larger training volume and batch size it entailed, raised test-set mAP@0.5 from 0.38 to 0.56 (+46%; validation, evaluated checkpoints: +62%), with 63% of the gain coming from one rare class
- A diagnosis of the LE;CR detection failure showing that the model outputs LE;CR boxes only at low confidence, so that none passes the operating threshold, and that class imbalance alone does not explain it
- A check of the region-wise scores against the ground-truth annotations and against ±50% weight perturbations, which shows that the predicted Tip > Mid ordering is not supported by the annotations

---

## 2. Related Work

### 2.1 Wind Turbine Blade Damage Detection

Recent surveys [10][11] highlight the rapid growth of deep learning methods for wind turbine blade inspection, particularly YOLO-based approaches on public datasets.

Shihavuddin et al. (2019) released the publicly-available DTU Drone Inspection dataset (Nordtank turbine, 701 images) and applied Faster R-CNN with multiple CNN backbones. Their best reported result (Inception-ResNet-V2 with pyramid+patching+regular augmentation) achieved mAP = 81.1% at IoU = 0.3 on the non-public EasyInspect dataset (4 classes); per-backbone results on the public DTU dataset are not reported in the same form. Gohar et al. (2023) re-annotated the publicly-available DTU dataset for 5 defect classes and reported mAP@0.5 of 81.3% (YOLOv5) and 73.2% (Faster-RCNN) under their patch-based inference scenario, both at the standard IoU = 0.5 protocol. Several recent studies have applied modified YOLOv8-based architectures to blade defect detection: YOLO-Wind [12] reported 83.9% mAP@0.5 on the DTU dataset and DMR-YOLO [13] 82.2% on the same dataset, while DCW-YOLO [14] (93.7%) and AUD-YOLO [15] (92%) were evaluated on an independently collected dataset of 600 images from Liaoning/Jiangsu wind farms. These works focus on maximizing detection accuracy through architectural changes; the downstream mapping from detections to maintenance-relevant risk prioritization has received less attention. Beyond detection, areal quantification approaches have also been explored: Aird et al. (2023) [20] compared supervised (Mask R-CNN) and unsupervised (pixel intensity thresholding and shadow ratio) methods on 140 confidential field images, classifying damage into shallow (pits, marring) and deep (gouges, delamination) categories, with both methods identifying approximately 65% of total damage area; their pixel-level evaluation is not directly comparable to bounding-box mAP metrics employed here.

### 2.2 Class Imbalance in Object Detection

Class imbalance is a well-known challenge in object detection. Focal loss (Lin et al. 2017) addresses this by down-weighting well-classified examples. Oversampling and data augmentation strategies have also been explored. In the wind energy domain, damage datasets are inherently imbalanced because certain damage types (e.g., cracks) are rarer than others (e.g., erosion). The challenge is amplified by the small size of public datasets and the inherent rarity of structurally critical damage types.

Patch-based detection is standard in high-resolution industrial inspection where defects are small relative to the full image. The SAHI framework (Akyon et al. 2022) [16] proposes a generic pipeline that combines slicing-aided fine-tuning (training-time patch augmentation) with slicing-aided inference (test-time slicing followed by NMS merging of overlapping detections). Patch-based training has been applied to small-defect detection in industrial inspection contexts, including steel surface defect detection [7], photovoltaic cell crack classification [8], and concrete crack detection [9]. These findings motivate the pyramid patch approach adopted here: input patches are presented at multiple discrete scales during training while preserving standard single-scale inference at deployment. Our approach differs from SAHI's slicing-aided fine-tuning in that patches are explicitly presented at distinct scale levels rather than slice-and-resize augmentation, and we do not employ slicing-aided inference at test time.

### 2.3 Risk Scoring and Prioritization

While several studies have proposed damage severity classification (binary or multi-level), few have attempted to map detection results onto blade span positions to generate region-wise risk profiles. Along the blade span, the relative inflow velocity increases toward the tip because the rotational velocity component grows in proportion to the radius. Malik & Bak (2025) used aeroelastic simulations with leading-edge erosion modeled as aerofoil roughness on the outer 15% of blade length and reported AEP losses of 0.82% (mild), 1.46% (severe), and up to 2.14% under high-turbulence conditions, supporting the focus on outer-span erosion.

Industry-standard severity classification frameworks have also been formalized: the IEA Wind Task 46 system (Maniaci et al. 2022 [19]) defines a four-criterion scale—Visual Condition (with/without leading-edge protection), Mass Loss, Aerodynamic Performance, and Blade Integrity—across six severity levels (0–5), with severity assigned via the rule "when 5% of blade span is in a given class the blade is considered that severity rating." The risk scoring framework developed in the present study operates at the pre-classification detection stage: it detects and prioritizes damage features for repair planning, rather than assigning standardized severity ratings to the blade as a whole. The relationship between detection-derived region scores and IEA Wind Task 46 severity categories is left as a direction for future work.

To our knowledge, no prior study on the DTU dataset has combined automated damage detection with a region-wise risk scoring framework in a single reproducible pipeline, though this claim is limited by the rapid growth of the literature. We integrate detection and prioritization to demonstrate the feasibility of end-to-end risk scoring, while explicitly delineating where the pipeline succeeds and where it fails.

---

## 3. Methods

The overall pipeline — from raw drone images through patch slicing, augmentation, detection, and region-wise risk scoring — is illustrated in Fig. 1.

### 3.1 Dataset

| Item | Description |
|---|---|
| Source | DTU Wind Turbine Inspection Images (Mendeley, DOI: 10.17632/hd96prn3nc.2) |
| Annotations | Gohar et al. 2023 (DOI: 10.3390/machines11100953) |
| Turbine | Nordtank NTK 500 (Denmark) |
| Original images (annotated) | 301 of the 701 public images (2017: 57, 2018: 244) |
| Resolution | 5,280 × 2,970 px |
| Classes (5) | VG;MT, LE;ER, LR;DA, LE;CR, SF;PO |
| Annotations | 796 bounding boxes on 598 patches of 1,024 px (1,914 boxes after tripling the training set by pyramid augmentation, §3.2) |

**Class distribution** (796 boxes): LE;ER (42.5%) and VG;MT (33.2%) dominate, while LE;CR (10.3%) and LR;DA (2.5%) are minority classes.

**Relation to the counts reported by Gohar et al.**: Gohar et al. (2023, p. 4) describe selecting 324 images with 889 defect instances from 589 images of 5,280 × 2,890 px. The distributed 1,024-px annotation files used here contain 301 original images and 796 boxes on 598 patches; the patch and box counts equal the K = 1,024 row of their Table 1(a) (p. 8). The image files themselves are 5,280 × 2,970 px.

### 3.2 Preprocessing

**Patch slicing**: Each original image was sliced into a 3×6 grid of 1,024 px patches (18 patches per image), yielding 301 × 18 = 5,418 base patches.

**Train/val/test split**: We used the split distributed with the annotations of Gohar et al. (2023) (`train1024-s.json`, `val1024-s.json`, `test1024-s.json`; reported as 70:15:15, p. 7). It partitions the 301 annotated original images into train (212 images, 70.4%), validation (44 images, 14.6%), and test (45 images, 15.0%), and no original image appears in more than one split. All 18 patches derived from an image therefore belong to the same split, ensuring no patch-level data leakage. Only this single split was evaluated; stability across alternative splits has not been assessed (see §6, Limitation 8).

**Patch set**: Gohar et al. kept only patches containing at least one defect and removed background-only patches (p. 5). We kept all 18 patches of every image. Of the 5,418 base patches, 598 (11%) carry at least one annotation (train 423 of 3,816; validation 82 of 792; test 93 of 810). In the distributed annotations, boxes occur only in the top two patch rows (rows 0–1) and the first five patch columns; the bottom row (row 2) and the last column contain no annotation in any split. These are the rows and columns that extend beyond the image and are partly filled with black padding (3 × 1,024 px > 2,970 px; 6 × 1,024 px > 5,280 px). Whether their image content is free of damage or was not annotated cannot be determined from the distributed files.

**Note on blade-level independence**: The DTU dataset lacks blade identifiers, so different images of the same blade may exist in different splits. This potential overlap cannot be quantified with the available metadata and may moderately inflate reported performance.

**Pyramid augmentation (EXP-002)**: Training patches were additionally resized to 0.67× and 0.33× scales, tripling the training set from 3,816 to 11,448 patches. Each downscaled patch was placed at the top-left corner of a black 1,024 × 1,024 px canvas, and its normalized bounding-box coordinates were multiplied by the same scale factor (`pyramid_augment.py`). Validation and test patches were not augmented.

| Split | Original images | Patches | Patches with ≥1 annotation | Annotations |
|---|---:|---:|---:|---:|
| Train | 212 | 3,816 (11,448 with augmentation) | 423 | 559 (1,677 with augmentation) |
| Val | 44 | 792 | 82 | 113 |
| Test | 45 | 810 | 93 | 124 |
| **Total** | **301** | **5,418 (13,050)** | **598** | **796 (1,914)** |

### 3.3 Model Training

| Parameter | Value |
|---|---|
| Architecture | YOLOv8n (3.2M parameters) |
| Framework | ultralytics==8.4.33 (pinned in supplementary `requirements_phase1.txt`) |
| Python | 3.11.x |
| Input size | 640 × 640 px |
| Epochs | 30 |
| Batch size | 8 (EXP-001), 16 (EXP-002) |
| Optimizer | Auto (AdamW) |
| Learning rate | lr0 = 0.01 in `args.yaml` (optimizer = auto); the logged learning rate corresponds to a base rate of 0.00111, reaching 0.00104 at the end of the 3-epoch warm-up |
| Final learning rate | Linear decay with lrf = 0.01; logged value at epoch 30: 4.8 × 10⁻⁵ |
| Weight decay | 0.0005 (ultralytics default) |
| Early stopping | Not used (fixed 30 epochs) |
| Device | Apple M-series (MPS backend) |
| Augmentation | Default YOLOv8 (mosaic, HSV jitter, horizontal flip) |

**Augmentation note**: "Default YOLOv8" augmentations vary by ultralytics version. The key augmentation parameters used were: mosaic=1.0, hsv_h=0.015, hsv_s=0.7, hsv_v=0.4, translate=0.1, scale=0.5, flipud=0.0, fliplr=0.5, close_mosaic=10 (mosaic disabled for the final 10 epochs, i.e., from epoch 21). The exact configuration is recorded in the supplementary training configuration file.

**MPS backend note**: Training was conducted on Apple MPS (Metal Performance Shaders). MPS may produce numerically different results from CUDA due to differences in floating-point operation ordering. Results should be verified on CUDA for exact reproducibility.

Training curves are shown in Fig. 6. The evaluated checkpoints fall at epoch 27 (EXP-001) and epoch 30 (EXP-002), near the end of the fixed 30-epoch budget; whether longer training would change the results was not tested.

Two experiments were conducted:
- **EXP-001** (Baseline): Standard 1,024 px patches, no pyramid augmentation
- **EXP-002** (Pyramid): With 0.67× and 0.33× pyramid augmentation on the training set

Because pyramid augmentation triples the number of training patches, EXP-002 also processed three times as many training patches per epoch as EXP-001 (11,448 vs. 3,816) over the same 30 epochs, and it used batch size 16 instead of 8. The comparison therefore reflects the augmentation together with these differences. Each configuration was trained once (training seed = 0).

**Evaluated checkpoint**: All test-set results use each experiment's `best.pt`, which ultralytics selects as the epoch with the highest validation mAP@0.5:0.95 (its fitness criterion), not the highest validation mAP@0.5. For EXP-001 this is epoch 27. EXP-002 was resumed from a saved checkpoint (`resume` in `args.yaml`), and its log (`results.csv`) contains two series of rows for epochs 11–30; `best.pt` matches epoch 30 of one series and `last.pt` epoch 30 of the other. How the two series arose was not reconstructed.

### 3.4 Region-wise Risk Scoring

Each detection is assigned to one of three horizontal bands of the original image according to its patch row, and the bands are labelled as span regions:
- row = 0 → **Tip**
- row = 1 → **Mid**
- row = 2 → **Root**

This correspondence is an assumption. It was checked by visually comparing one pair of patches from a single image (DJI_0615, rows 0 and 2: the row-0 patch shows sky only, the row-2 patch shows ground and black padding), and by noting that LE;ER annotations concentrate in row 0. The second check is not independent evidence, because it uses the expected outcome (most severe erosion near the tip) to support the mapping. The vertical position within a drone image depends on the camera pose and does not by itself identify which part of the blade span is imaged. The region labels should therefore be read as image bands that serve as proxies for span regions. In addition, row 2 contains no annotations in the distributed data (§3.2), so Root scores can only arise from detections that have no matching annotation.

**Chord-wise (LE/TE) classification was excluded** because the blade runs diagonally within each patch, making fixed cx-threshold classification unreliable (LE;ER cx distribution: 0.004–0.992, nearly uniform).

Risk score for each detection retained at confidence ≥ 0.25 (NMS IoU 0.7):
```
score_i = area_ratio_i × class_weight_i × region_weight_i
```

Detection confidence is not used as a multiplier in the reported scores. The scores in Tables 6 and 7 are reproduced (to within 1.3 × 10⁻⁶) only when every retained detection enters with confidence 1, which is what the analysis script (`week1_analysis.py`) does when a prediction file contains no confidence column. Multiplying each detection by its confidence gives test-set region scores of Tip 1.151, Mid 1.038, and Root 0.047, with the same ordering as Table 7.

| Weight type | Parameter | Values | Basis |
|---|---|---|---|
| class_weight | LE;CR: 3.0, LE;ER: 2.0, VG;MT/LR;DA: 1.5, SF;PO: 1.0 | Structural severity ranking by blade repair practitioners |
| region_weight | Tip: 3.0, Mid: 2.0, Root: 1.0 | Relative inflow velocity increasing toward the tip (§2.3). Outer-span erosion focus consistent with Malik & Bak (2025). Practitioner-informed priors |

Both weight sets are **practitioner-informed priors**, not parameters optimized against repair outcome data. Their sensitivity to perturbation is evaluated in §3.5 and §4.4.

Region score = sum of all detection scores within the same span region.

### 3.5 Sensitivity Analysis

To evaluate the sensitivity of risk rankings to weight choices, we perturbed region weights and class weights by ±50% individually and jointly (8 scenarios total). For each scenario, we computed cumulative risk scores per region and checked whether the baseline ranking (Tip > Mid > Root) was preserved.

To check whether the predicted ranking reflects the annotated damage, we also applied the same scoring (confidence 1) to the ground-truth annotations of the test set, and decomposed the predicted scores into detections matched to an annotation of the same class (IoU ≥ 0.5, greedy matching in order of confidence) and detections without such a match.

---

## 4. Results

### 4.1 Detection Performance

All headline performance figures in this paper are reported on the held-out test set (45 original images, 810 patches), evaluated with the `best.pt` checkpoint of each experiment (highest validation mAP@0.5:0.95; §3.3). The validation set was used for model and epoch selection only; validation metrics are reported in Table 1b for transparency.

**Table 1: Baseline (EXP-001) vs. Pyramid Augmentation (EXP-002), test set**

| Metric | EXP-001 (Baseline) | EXP-002 (Pyramid) | Change* |
|---|---|---|---|
| mAP@0.5 | 0.383 | **0.561** | +46% |
| mAP@0.5:0.95 | 0.192 | **0.305** | +59% |
| Precision | 0.424 | **0.691** | +63% |
| Recall | 0.285 | **0.425** | +49% |

*The Change column shows relative change from the baseline (EXP-001) metric value, computed as (EXP-002 − EXP-001) / EXP-001 × 100%.

**Table 1b: Validation metrics of the evaluated checkpoints (`best.pt`; EXP-001 epoch 27, EXP-002 epoch 30)**

| Metric | EXP-001 (Baseline) | EXP-002 (Pyramid) | Change* |
|---|---|---|---|
| mAP@0.5 | 0.344 | **0.558** | +62% |
| mAP@0.5:0.95 | 0.179 | **0.314** | +76% |
| Precision | 0.704 | **0.823** | +17% |
| Recall | 0.328 | **0.492** | +50% |

The validation-based improvement (+62% in mAP@0.5) is larger than the test-based improvement (+46%), as expected when the checkpoint is selected on the validation set. The Precision/Recall decomposition also differs between the two sets: on validation the gain is mainly in Recall (+50% Recall vs. +17% Precision), whereas on the test set both improve substantially (+63% Precision, +49% Recall; see the metric provenance note below Table 3).

**Table 2: Per-Class Detection Performance (test set, IoU threshold = 0.5)**

| Class | Description | | EXP-001 (Baseline) | | | EXP-002 (Pyramid) | | |
|---|---|---|---:|---:|---:|---:|---:|---:|
| | | GT | TP | FP | FN | TP | FP | FN |
| LE;ER | Leading edge erosion | 58 | 27 | 22 | 31 | 41 | 16 | 17 |
| VG;MT | Vortex generator: missing teeth | 39 | 18 | 7 | 21 | 20 | 4 | 19 |
| SF;PO | Surface: paint-off | 10 | 6 | 7 | 4 | 6 | 2 | 4 |
| LR;DA | Lightning receptor damage | 6 | 0 | 0 | 6 | 2 | 0 | 4 |
| LE;CR | Leading edge crack | 11 | 0 | 0 | 11 | 0 | 0 | 11 |
| **Total** | | **124** | **51** | **36** | **73** | **69** | **22** | **55** |

**Table 3: Per-Class AP (EXP-002)**

| Class | AP@0.5 | AP@0.5:0.95 |
|---|---:|---:|
| LE;ER | 0.784 | 0.434 |
| VG;MT | 0.756 | 0.410 |
| SF;PO | 0.706 | 0.568 |
| LR;DA | 0.556 | 0.111 |
| LE;CR | 0.000 | 0.000 |
| **5-class mAP** | **0.561** | **0.305** |
| *4-class mAP (excl. LE;CR)* | *0.701* | *0.381* |

*The five-class mAP@0.5 (0.561) is the primary performance metric because the model was trained on all five classes and evaluated against all ground-truth annotations. The four-class mAP@0.5 (0.701, excluding LE;CR) is reported as a supplementary indicator to show the achievable performance on classes where the model received sufficient training signal. It does not represent a separate model or evaluation; it is the same model's performance with LE;CR AP removed from the average. This metric is useful for readers assessing detection quality independent of the LE;CR failure diagnosed in §4.2.*

**Metric provenance**: Table 1 and Table 3 are computed with ultralytics `model.val()` on the test split with a confidence filter of 0.25 (identical configuration for both experiments). AP is derived from the precision–recall curve over the retained predictions; the reported Precision/Recall correspond to the F1-optimal point of that curve, not to a fixed threshold. Table 2 reports raw TP/FP/FN counts at a fixed confidence threshold of 0.25. Table 1b reports the training-time validation metrics stored in each evaluated checkpoint (`best.pt`).

Representative detection examples (true positives, false positives, and false negatives) are shown in Fig. 2. The normalized confusion matrix (Fig. 3) illustrates inter-class confusion patterns, and Precision–Recall curves for each class are presented in Fig. 4.

EXP-002 had equal or higher TP counts than EXP-001 for every class and lower FP counts for every class with FP > 0; LE;CR remained at TP = 0 in both experiments. In per-class test AP@0.5 terms, the baseline (EXP-001) achieved 0.538 (LE;ER), 0.704 (VG;MT), 0.672 (SF;PO), and 0.000 for both LR;DA and LE;CR; EXP-002 raised LE;ER to 0.784 and enabled LR;DA detection (0.556), while LE;CR remained at 0.000.

**Composition of the gain**: The increase in five-class test mAP@0.5 (0.383 → 0.561, +0.178) is concentrated in LR;DA, whose AP rose from 0.000 to 0.556 on 6 test instances (2 detected). This single class contributes 0.556 / 5 = 0.111 of the increase (63%). For the three most frequent classes (LE;ER, VG;MT, SF;PO), the mean AP@0.5 rose from 0.638 to 0.749 (+17%).

### 4.2 LE;CR Detection Failure: Diagnosis

LE;CR was the only class with AP = 0.00. We conducted a systematic diagnosis to identify the cause.

**Table 4: Class Distribution Across Splits**

| Class | Train | Train (with pyramid ×3) | Val | Test | Total | Share |
|---|---:|---:|---:|---:|---:|---|
| LE;ER | 229 | 687 | 51 | 58 | 338 | 42.5% |
| VG;MT | 196 | 588 | 29 | 39 | 264 | 33.2% |
| SF;PO | 65 | 195 | 17 | 10 | 92 | 11.6% |
| LE;CR | 57 | 171 | 14 | 11 | 82 | 10.3% |
| LR;DA | 12 | 36 | 2 | 6 | 20 | 2.5% |
| **Total** | **559** | **1,677** | **113** | **124** | **796** | 100% |

*Total and Share are computed from the 796 unique boxes (Train, Val, Test).*

Training patches containing at least one LE;CR annotation: 132 / 11,448 (1.2%; 44 of 3,816 base patches). LR;DA is rarer still: 12 base training patches contain it.

**Table 5: Differential Diagnosis of LE;CR AP = 0**

| Hypothesis | Evidence | Verdict |
|---|---|---|
| LE;CR absent from test set | 11 GT instances (8.9% of test) | Rejected |
| Confidence of LE;CR outputs | No LE;CR box reaches the 0.25 threshold used for Tables 1–3. Below it, both models output LE;CR boxes (test set, confidence ≥ 0.001: EXP-001 1,246 boxes, maximum confidence 0.200; EXP-002 1,566 boxes, maximum 0.201). For 6 of the 11 test instances, an LE;CR box of EXP-002 overlaps the annotation with IoU ≥ 0.5, at confidence 0.006–0.069. With the ultralytics default confidence floor of 0.001 (NMS IoU 0.7), LE;CR AP@0.5 is 0.036 (EXP-002) and 0.014 (EXP-001) | Immediate cause of AP = 0 at the reported threshold; performance remains very low below it |
| IoU threshold too strict | 6 of the 11 instances are overlapped at IoU ≥ 0.5 by low-confidence LE;CR boxes | Not supported for these 6 instances |
| Bounding boxes too small to detect | Median box area = 0.00452 (comparable to LE;ER: 0.00473) | Not supported by box area; effects of the thin shape of cracks after downscaling are not excluded |
| Confusion with another class | At the 0.25 threshold, all 11 LE;CR test instances fall in the background column of the confusion matrix; none is predicted as LE;ER | Not observed at the 0.25 threshold |
| Class imbalance alone | LE;CR is in 1.2% of training patches and has 1/4 of the LE;ER count. However, the rarer LR;DA (12 vs. 44 base training patches) was detected (AP@0.5 = 0.556), and YOLOv5 trained by Gohar et al. on the same annotations reached a crack (CR) mAP@0.5:0.95 of 27.0 (Scenario I; Gohar et al. 2023, Table 4, p. 9) | Not sufficient on its own |

*Low-confidence outputs were counted by re-inference with `best.pt` on CPU (imgsz 640); LE;CR boxes also appear on the validation set with similar maximum confidence (0.18–0.21). AP values at the 0.001 floor are given only to show that the class is not entirely absent from the model output; they are not comparable with Table 3, which uses the 0.25 filter.*

The immediate reason for AP = 0 is therefore that the model assigns low confidence to LE;CR: about half of the test instances are localized, but none of these boxes passes the operating threshold. Why the confidence stays low remains unidentified. Imbalance may contribute, but it does not explain the failure by itself. Candidate explanations that were not tested (hypotheses) include: the training-set composition, in which 89% of patches carry no annotation whereas Gohar et al. trained only on patches with defects; the loss of thin crack features when 1,024-px patches are downscaled to the 640-px input; and the short training budget for a nano-scale model. Distinguishing these requires targeted experiments, for example training on defect-containing patches only, a larger input size, class-balanced sampling, or focal loss. These were not run because the primary objective was to establish the detection-to-risk-scoring pipeline rather than to optimize per-class detection performance.

**Finding**: At the 0.25 confidence threshold, the model produced no LE;CR predictions in either experiment, on the test or validation set. Below this threshold, LE;CR boxes are produced, and 6 of the 11 test instances have an LE;CR prediction with IoU ≥ 0.5 (confidence 0.006–0.069). Why the confidence stays low is unidentified; these observations do not by themselves determine how well the class was learned. The bounding box area distribution by class (Fig. 9) shows no marked smallness of LE;CR boxes in terms of median area (comparable to LE;ER); the effects of box size distribution, the thin shape of cracks, and downscaling on detection were not evaluated.

*(See Fig. 7: representative LE;CR ground truth patches with no model output at the 0.25 threshold)*

### 4.3 Region-wise Risk Scores

**Table 6: Cumulative Risk Scores by Span Region and Year (EXP-002)**

| Year | Tip | Mid | Root | n_patches |
|---|---:|---:|---:|---:|
| 2017 | 2.023 | 1.247 | 0.000 | 180 |
| 2018 | 0.488 | 0.986 | 0.064 | 630 |

*Notes*: `n_patches` denotes the total number of test-set patches evaluated for that year (each original image yields 18 patches from the 3×6 grid; e.g., 2017: 10 test images × 18 = 180 patches, 2018: 35 test images × 18 = 630 patches). Year-wise scores are cross-sectional comparisons, not longitudinal tracking of the same damage sites (see §6, Limitation 6). Differences between years cannot be attributed to damage progression: the imaged blade sections, inspection conditions, patch counts (180 vs 630), and detection errors differ between years and are confounded. Scores do not include LE;CR contributions (no LE;CR detection at confidence ≥ 0.25). Risk scores were computed as defined in §3.4 (confidence not used as a multiplier). Root scores come only from detections without a matching annotation, because row 2 contains no annotations (§3.2). Normalized risk score distributions (cumulative and per-patch) are visualized in Fig. 8.

**Table 6b: Predicted vs. ground-truth region scores (EXP-002, test set, same weights, confidence 1)**

| Source | Tip | Mid | Root |
|---|---:|---:|---:|
| Predicted, all detections (= Table 7 baseline) | 2.51 | 2.23 | 0.06 |
| — detections matched to an annotation (IoU ≥ 0.5, same class) | 0.87 | 1.47 | 0.00 |
| — detections without a matching annotation | 1.64 | 0.76 | 0.06 |
| Ground-truth annotations | 1.40 | 2.82 | 0.00 |

The predicted ordering Tip > Mid is not reproduced when the same scoring is applied to the ground-truth annotations (Tip 1.40 < Mid 2.82), nor when the predicted scores are restricted to detections matched to an annotation (Tip 0.87 < Mid 1.47). Of the predicted Tip score, 65% (11 of 47 Tip detections) comes from detections without a matching annotation; four such detections in a single 2017 patch (DJI_0624, row 0) contribute 1.06, i.e., 42% of the Tip score. These detections are false positives with respect to the annotations; whether some of them correspond to unannotated damage was not examined.

*Prediction sets*: Tables 6, 6b, and 7 are based on predictions retained at confidence ≥ 0.25 after NMS with IoU 0.7 (the ultralytics prediction default; the reported tables are reproduced by re-inference under these settings): 97 detections, of which 69 match an annotation and 28 do not. Table 2 counts 91 detections (69 TP, 22 FP); the evaluation script uses an IoU threshold of 0.5 (`week1_analysis.py`), so the two tables are based on different prediction sets. The number of matched detections (69) is the same. The same pattern appears in Table 6: in 2018 (35 images) the predicted Mid score exceeds the Tip score, and the overall Tip > Mid ordering is driven by the 10 test images from 2017.

### 4.4 Sensitivity Analysis

**Table 7: Sensitivity Analysis (EXP-002, test set, ±50% perturbation)**

| Scenario | Tip | Mid | Root | Rank Order | Rank Changed |
|---|---:|---:|---:|---|---|
| **Baseline** | **2.512** | **2.232** | **0.064** | **Tip > Mid > Root** | — |
| RW: Tip ×1.5 | 3.767 | 2.232 | 0.064 | Tip > Mid > Root | No |
| RW: Tip ×0.5 | 1.256 | 2.232 | 0.064 | Mid > Tip > Root | **Yes** |
| RW: Mid ×1.5 | 2.512 | 3.349 | 0.064 | Mid > Tip > Root | **Yes** |
| RW: Mid ×0.5 | 2.512 | 1.116 | 0.064 | Tip > Mid > Root | No |
| RW: Root ×1.5 | 2.512 | 2.232 | 0.096 | Tip > Mid > Root | No |
| RW: Root ×0.5 | 2.512 | 2.232 | 0.032 | Tip > Mid > Root | No |
| CW: all ×1.5 | 3.767 | 3.349 | 0.096 | Tip > Mid > Root | No |
| CW: all ×0.5 | 1.256 | 1.116 | 0.032 | Tip > Mid > Root | No |

Rank inversion occurred in 2 of 8 scenarios (Tip weight ×0.5, Mid weight ×1.5), as visualized in Fig. 5. The Tip–Mid margin of the predicted scores (0.280; Tip/Mid = 1.13) is narrow: lowering the Tip weight by about 11% or raising the Mid weight by about 12.5% would invert it. Root scores are an order of magnitude lower and do not affect the ranking. Because the predicted ordering itself is not supported by the ground-truth annotations (Table 6b), this analysis characterizes the sensitivity of the scoring scheme to its weights, not the robustness of a damage ranking.

*Note: scaling all class weights jointly (CW all ×1.5 / ×0.5) multiplies every score by the same constant, so the ranking is preserved trivially in those two scenarios. The substantive sensitivity test therefore consists of the six individual region-weight scenarios, of which four preserved the ranking.*

---

## 5. Discussion

### 5.1 Effectiveness of Pyramid Patch Augmentation

EXP-002 improved test mAP@0.5 from 0.38 to 0.56 (+46%), with both Precision (+63%) and Recall (+49%) improving (Table 1); on the test set it reduced both false negatives (73 → 55) and false positives (36 → 22) at the fixed counting threshold of 0.25 (Table 2). On the validation set the gain was mainly in Recall (+50% Recall vs. +17% Precision, Table 1b). Per-class results (Table 2) show TP improvements for LE;ER, VG;MT, and LR;DA, and reduced FP counts for the three classes that had false positives in the baseline (LE;ER, VG;MT, and SF;PO; LR;DA had none in either experiment).

Three points limit how far this result can be attributed to the augmentation. First, the two experiments also differ in training volume (three times as many training patches per epoch) and batch size (8 vs. 16), so the effect of multi-scale presentation is not separated from that of more training iterations. Second, 63% of the mAP gain comes from LR;DA, which went from TP = 0 to TP = 2 out of 6 test instances; for the three most frequent classes the gain is +17% in mean AP@0.5. Third, each configuration was trained once and evaluated on one split, so run-to-run variation is not estimated. A comparison at matched training iterations and over several training seeds would be needed to isolate the augmentation effect.

### 5.2 Class Imbalance and LE;CR Detection Failure

As shown in §4.2, LE;CR yielded no predictions at the 0.25 threshold in either experiment; the model outputs LE;CR boxes only at low confidence (maximum about 0.20), although about half of the test instances are localized. Class imbalance is present (1.2% of training patches), but two observations show that it does not explain the failure on its own: the rarer LR;DA class was detected, and YOLOv5 trained by Gohar et al. on the same annotations detected cracks. Why the confidence stays low remains unidentified; the candidate explanations listed in §4.2 are hypotheses. This has two implications. First, in blade inspection, leading edge cracks are structurally critical — hence the highest class weight (3.0) in our scoring scheme — and the inability to detect this class represents a significant limitation for practical deployment. Second, the result does not show that public drone inspection datasets are insufficient for crack detection, because the same annotations supported crack detection in Gohar et al.; it shows only that, under the present training configuration, LE;CR predictions did not reach the operating threshold. Targeted experiments (§4.2) are needed before choosing among data collection, class-aware loss functions (e.g., focal loss), minority oversampling, or changes to the patch set and input size.

### 5.3 Risk Score Interpretation

The predicted region scores showed Tip > Mid > Root ordering. This matches the prior expectation that motivated the region weights — higher relative inflow velocity toward the tip, and the outer-span erosion focus of Malik & Bak (2025), who applied leading-edge erosion to the outer 15% of blade length and quantified AEP losses. The agreement is, however, not evidence for the ordering:

1. **Ground truth ranks Mid above Tip**: the same scoring applied to the test-set annotations gives Tip 1.40 < Mid 2.82, and the predicted scores restricted to matched detections give Tip 0.87 < Mid 1.47 (Table 6b).
2. **Dependence on unmatched detections**: 65% of the predicted Tip score comes from detections without a matching annotation, 42% from a single patch.
3. **Annotation coverage**: the Root band (row 2) contains no annotations, so its low score reflects the coverage of the distributed annotations, not the absence of damage.
4. **Band-to-span correspondence**: the mapping of image rows to span regions was checked on one image pair (§3.4).

The current scores therefore demonstrate the output format of the pipeline; they do not indicate where damage concentrates along the span. Further caveats apply:

1. **LE;CR exclusion**: Current scores omit LE;CR contributions, because no LE;CR prediction reaches the 0.25 threshold.
2. **Weight subjectivity**: class_weight and region_weight are practitioner-informed priors (see §6, Limitation 4). Within the ±50% perturbations of §4.4, the predicted Tip–Mid order inverts when the Tip weight is halved or the Mid weight is increased by 50%.
3. **Absolute values**: Cumulative scores depend on image count and detection count; cross-dataset comparison of absolute values is not meaningful.

**Potential O&M applications**: The risk scoring framework outputs region-wise scores in a format compatible with O&M decision-making — e.g., ranking blade regions by severity or comparing damage profiles across turbines. However, specific thresholds and practical utility remain unvalidated; the present study demonstrates that detection outputs can be structured into this format, not that the format improves maintenance outcomes. Validation against repair records from operational wind farms is required before any O&M application can be claimed.

The industrial relevance of detection-driven prioritization is reinforced by the empirical economic data: Law and Koutsos (2020) [18] reported average AEP losses of 1.75% (medium erosion) to 4.93% (worst-affected turbine) on 18 operational UK wind farms, with a UK-wide 2019 financial impact of £76.5 million; Mishnaevsky et al. (2021) [17] reviewed comparable estimates at €56–75 million per year across the European offshore sector. Risk-scoring frameworks that prioritize repair targets by region can, in principle, support the operational decisions underlying these aggregated losses, though validation against repair-record outcomes remains an open task.

### 5.4 Comparison with Prior Work

Our test mAP@0.5 of 0.56 is lower than recent results on related datasets, but a strict apples-to-apples comparison is not possible because evaluation protocols differ across studies. On the publicly-available DTU dataset (Gohar et al. 2023 annotations, 5 classes, IoU=0.5), Gohar et al. reported mAP@0.5 of 81.3% (YOLOv5) and 73.2% (Faster-RCNN) under patch-based inference. Shihavuddin et al. (2019) reported mAP = 81.1% but at IoU = 0.3 on the non-public EasyInspect dataset (4 classes), which is not directly comparable to ours. YOLO-Wind [12] reports 83.9% and DMR-YOLO [13] 82.2% on the DTU dataset, while DCW-YOLO [14] (93.7%) and AUD-YOLO [15] (92%) report their results on an independently collected dataset of 600 images rather than DTU. For Gohar et al., the protocol is close to ours: the same annotations, the same five classes, the same image-level split, and IoU = 0.5. The gap to their 81.3% therefore cannot be attributed to protocol differences of the kind that separate our results from Shihavuddin et al. The concrete differences are: (i) the patch set — Gohar et al. trained and evaluated (Scenario I) only on patches containing at least one defect (p. 5), whereas we used all patches, 89% of which carry no annotation (§3.2); (ii) model size — YOLOv5 with 7.2M parameters (p. 11) vs. YOLOv8n with 3.2M; and (iii) training settings — SGD with a learning rate of 10⁻² and batch size 8 (p. 8) vs. the automatic AdamW setting with batch size 16, 30 epochs, and a 640-px input here. Their individual contributions were not isolated. For YOLO-Wind and DMR-YOLO on DTU, and DCW-YOLO and AUD-YOLO on other data, differences in dataset version, class taxonomy, and split, as well as architectural modifications, also apply. The detection module here uses unmodified YOLOv8 to keep the pipeline simple and reproducible, rather than maximizing detection accuracy through architectural changes.

To examine whether model capacity limits performance, we trained YOLOv8s (11.1M parameters, 3.5× larger than YOLOv8n) and YOLOv8m (25.9M) on the same pyramid-augmented dataset with the same training settings (30 epochs, batch size 16, training seed=0). YOLOv8s and YOLOv8m were trained on CUDA (T4), whereas YOLOv8n (EXP-002) was trained on the Apple MPS backend (§3.3). Table 3b summarizes the comparison.

**Table 3b: Model Scale Comparison (pyramid-augmented data, 30 epochs, batch size 16; YOLOv8n on Apple MPS, YOLOv8s/m on CUDA T4; validation set, evaluated checkpoint `best.pt`: n epoch 30, s epoch 29, m epoch 30)**

| Model | Params | mAP@0.5 | mAP@0.5:0.95 | P | R |
|---|---|---|---|---|---|
| YOLOv8n (EXP-002) | 3.2M | 0.558 | 0.314 | 0.823 | 0.492 |
| YOLOv8s | 11.1M | 0.553 | 0.314 | 0.862 | 0.511 |
| YOLOv8m | 25.9M | 0.416 | 0.226 | 0.829 | 0.338 |

YOLOv8s matched YOLOv8n (mAP@0.5 0.553 vs. 0.558; mAP@0.5:0.95 0.314 for both), and YOLOv8m was lower (mAP@0.5 0.416). Each model was trained once and evaluated on 44 validation images, so a difference of the size between n and s cannot be distinguished from run-to-run variation. Within this training budget, increasing capacity from 3.2M to 11.1M parameters did not improve validation mAP. This is consistent with model capacity not being the main limitation, but it does not identify the bottleneck: data characteristics (class imbalance, 301 annotated original images, the patch set), the training budget, and the training device (MPS for n, CUDA for s and m) remain confounded. The lower YOLOv8m result may reflect an insufficient 30-epoch budget for a 25.9M-parameter model (hypothesis). The selected YOLOv8n's held-out test mAP@0.5 is 0.56 (Table 3). The scoring framework proposed in §3.4 is independent of the detection backbone; adopting architectural improvements from YOLO-Wind, DMR-YOLO, or AUD-YOLO would change the detection inputs without requiring changes to the risk scoring pipeline.

Newer architectures (YOLOv9, YOLOv10, YOLOv11) were not tested and may offer further improvements. Evaluating these within the proposed pipeline is a direction for future work.

Direct comparison with quantification-focused works employing different evaluation paradigms is also constrained: Aird et al. (2023) [20] reported pixel-level identification accuracies of 61–66% for total damage and 65–73% for deep damage on 140 confidential field images using Mask R-CNN with Feature Pyramid Network. These metrics—percent of pixels correctly classified relative to ground-truth annotations—are not directly comparable to bounding-box mAP@0.5 employed here, since the two paradigms answer different operational questions (areal extent vs. localization-and-classification). A unified evaluation across these paradigms is a direction for future work.

**Recall as the priority metric for screening**: If 2D detection serves as the first stage of a two-stage inspection framework (2D screening → 3D detailed assessment), Recall becomes the most critical metric — missed detections at the screening stage propagate as blind spots through the entire degradation monitoring pipeline. At the current test-set Recall of 0.43 (Table 1; class-averaged at the F1-optimal confidence), 55 of 124 ground-truth damage instances (44%) were missed at the fixed 0.25 confidence threshold (Table 2) and would not be flagged for 3D follow-up, limiting the reliability of any downstream degradation prediction. Improving Recall — through class balancing, architectural changes, or additional training data — is therefore a prerequisite for integrating 2D screening into a practical inspection workflow.

---

## 6. Limitations

1. **LE;CR detection failure**: LE;CR achieved AP = 0.00 at the 0.25 threshold; the model outputs LE;CR boxes only at low confidence, and why the confidence stays low is not identified; class imbalance (1.2% of training patches) does not explain it on its own (§4.2). LE;CR-related damage assessment is not possible with the current model. Targeted experiments (defect-only patches, larger input size, focal loss, oversampling) were not run (scope limitation; see §4.2).

2. **Blade-level independence**: The DTU dataset does not include blade identifiers. Multiple images of the same physical blade may exist across splits, potentially inflating reported performance. This cannot be quantified with the available metadata.

3. **Chord-wise exclusion**: LE/TE classification was unreliable due to near-uniform cx distribution; only row-band (Tip/Mid/Root) scoring was adopted.

4. **Weight subjectivity**: class_weight and region_weight are practitioner-informed priors, not calibrated against repair outcomes. The Tip–Mid ranking margin is narrow and inverts under ±50% Tip weight perturbation (§4.4).

5. **Single dataset and annotation dependency**: Only the DTU/Nordtank dataset (one turbine type, 301 annotated images) was used. Generalization to other turbine types or imaging conditions is untested. Detection results are also bounded by the annotation quality of Gohar et al. (2023), for which inter-annotator agreement was not assessed. Cross-dataset validation on other public blade-defect datasets is left for future work.

6. **No temporal tracking**: Images from 2017 and 2018 lack spatial correspondence; year-wise score differences (Table 6) are cross-sectional, not longitudinal.

7. **Model scale and architecture scope**: Three YOLO variants were tested (YOLOv8n/s/m, 3.2M–25.9M parameters), each trained once; YOLOv8s matched YOLOv8n and YOLOv8m was lower (Table 3b). This suggests that capacity was not the main limitation within the 30-epoch budget, but it does not identify the bottleneck. Architectural modifications ([12]–[15]) achieving 0.82–0.94 mAP@0.5 — YOLO-Wind and DMR-YOLO on the DTU dataset; DCW-YOLO and AUD-YOLO on an independently collected dataset — were not replicated. Whether the gap to these results and to Gohar et al. can be closed by architecture design, training settings, or the patch set (§5.4) was not tested.

8. **Single split and single training runs**: The single image-level split distributed with the annotations was used, and each configuration was trained once (training seed 0). EXP-001 and EXP-002 also differ in training volume and batch size (§3.3). Given the small test set (45 images, 124 annotations), metric estimates and the +46% difference may have non-negligible sampling and training variance, which was not estimated.

9. **Industry-standard severity alignment**: The detection classes used here (LE;ER, VG;MT, LR;DA, LE;CR, SF;PO) derive from the DTU dataset annotations and do not directly correspond to the four-criterion, six-level severity classification system proposed by IEA Wind Task 46 (Maniaci et al. 2022 [19]). Mapping detection outputs to these standardized categories—for instance, estimating Visual Condition or Aerodynamic Performance severity from cumulative damage scores—would enable industry-aligned reporting but requires severity-thresholding logic outside the scope of this study.

10. **Region mapping and annotation coverage**: The Tip/Mid/Root labels are image-row bands whose correspondence to span positions was checked on one image pair (§3.4). The bottom row and last column of patches contain no annotations in the distributed data, so region scores cannot be compared with annotated damage in those areas, and the predicted Tip > Mid ordering is reversed when the annotations themselves are scored (Table 6b).

---

## 7. Reproducibility

The input dataset is publicly available; all code and trained weights are included as supplementary materials:

- **Dataset**: DTU Wind Turbine Inspection Images (Mendeley, DOI: 10.17632/hd96prn3nc.2) with annotations by Gohar et al. (2023)
- **Code**: Preprocessing, evaluation, and figure generation scripts; training was executed via the ultralytics API/CLI, with the complete training configuration preserved in each experiment's `args.yaml`
- **Configuration**: YOLOv8n training configuration (`args.yaml`, training seed=0), with all hyperparameters, and the split files distributed with the annotations (`train1024-s.json`, `val1024-s.json`, `test1024-s.json`)
- **Trained weights**: Model weights for EXP-001 and EXP-002
- **Risk scoring**: `week1_analysis.py` for the risk score tables and sensitivity analysis (Tables 6–7), with the region mapping in `region_mapper.py`; the predicted-vs-ground-truth comparison (Table 6b) is reproduced by the audit scripts `c2_predict_scores.py` and `p1_rewrite_check.py`

No proprietary data or commercial software was used. The pipeline runs on consumer hardware (Apple M-series, MPS backend).

---

## 8. Conclusion

This study presented a reproducible pipeline that bridges automated damage detection and region-wise risk prioritization for wind turbine blade inspection. The detection backbone is deliberately simple (unmodified YOLOv8n) and separable from the scoring framework, so that future improvements in detection accuracy directly strengthen the downstream risk scores without requiring pipeline redesign.

The main findings are:

1. **Pyramid patch augmentation**, together with the larger training volume and batch size it entailed, improved held-out test mAP@0.5 from 0.38 to 0.56 (+46%; validation, evaluated checkpoints: 0.34 to 0.56, +62%) in a single-run comparison, improving both Precision and Recall on the test set. The gain is concentrated in one rare class (63% from LR;DA, 6 test instances); for the three most frequent classes, mean AP@0.5 rose by 17%. Isolating the effect of multi-scale presentation requires a comparison at matched training iterations and over several seeds.

2. **Per-class analysis** revealed that four of five damage classes achieved AP@0.5 of 0.56–0.78, while LE;CR (leading edge crack) was not detected at the 0.25 threshold (AP = 0.00). The model output LE;CR boxes only at low confidence (maximum about 0.20), and 6 of the 11 test instances had an LE;CR prediction with IoU ≥ 0.5. Class imbalance alone does not explain this: the rarer LR;DA class was detected, and YOLOv5 trained on the same annotations by Gohar et al. detected cracks. Why the confidence stays low remains to be identified by targeted experiments.

3. **Region-wise risk scoring**: the pipeline converts detections into region-wise scores, but the predicted Tip > Mid > Root ordering is not supported by the annotations. Scoring the ground-truth annotations with the same weights gives Mid above Tip (1.40 vs. 2.82), 65% of the predicted Tip score comes from detections without a matching annotation, and the Root band contains no annotations. Under ±50% weight perturbation, the predicted Tip–Mid order inverted in 2 of the 6 substantive scenarios. The scores demonstrate the output format, not a damage distribution along the span.

4. **The LE;CR failure carries practical implications** because leading edge cracks are among the most structurally critical damage types: the current model cannot be used to assess them. Whether this reflects a limitation of public drone inspection data or of the present training configuration is not resolved, since the same annotations supported crack detection in prior work.

Future work should identify the cause of the LE;CR failure through targeted experiments, verify the correspondence between image bands and span positions on more images or with span metadata, and validate risk scores against the annotations and, ultimately, against repair records from operational wind farms. More broadly, improving Recall is a prerequisite for deploying 2D detection as a reliable screening layer in a two-stage inspection framework (2D screening → 3D detailed assessment), where missed detections at the screening stage directly limit the coverage of downstream degradation prediction.

---

## 9. References

1. Shihavuddin, A.S.M. et al. (2019): "Wind Turbine Surface Damage Detection by Deep Learning Aided Drone Inspection Analysis" — Energies, 12(4), 676. DOI: 10.3390/en12040676
2. Gohar, I. et al. (2023): "Slice-Aided Defect Detection in Ultra High-Resolution Wind Turbine Blade Images" — Machines, 11(10), 953. DOI: 10.3390/machines11100953
3. Malik, T.H. & Bak, C. (2025): "Challenges in detecting wind turbine power loss: the effects of blade erosion, turbulence, and time averaging" — Wind Energy Science, 10, 227–243. DOI: 10.5194/wes-10-227-2025
4. Lin, T.-Y. et al. (2017): "Focal Loss for Dense Object Detection" — ICCV 2017. arXiv:1708.02002
5. Ultralytics (2023): "YOLOv8" — github.com/ultralytics/ultralytics
6. DTU Wind Turbine Inspection Images: Mendeley Data, DOI: 10.17632/hd96prn3nc.2
7. Konovalenko, I. et al. (2022): "Research of U-Net-Based CNN Architectures for Metal Surface Defect Detection" — Machines, 10(5), 327. DOI: 10.3390/machines10050327
8. Deitsch, S. et al. (2019): "Automatic Classification of Defective Photovoltaic Module Cells in Electroluminescence Images" — Solar Energy, 185, 455–468. DOI: 10.1016/j.solener.2019.02.067
9. Cha, Y.-J. et al. (2017): "Deep Learning-Based Crack Damage Detection Using Convolutional Neural Networks" — Computer-Aided Civil and Infrastructure Engineering, 32(5), 361–378. DOI: 10.1111/mice.12263
10. Memari, M.; Shakya, P.; Shekaramiz, M.; Seibi, A.C.; Masoum, M.A.S. (2024): "Review on the Advancements in Wind Turbine Blade Inspection: Integrating Drone and Deep Learning Technologies for Enhanced Defect Detection" — IEEE Access. DOI: 10.1109/ACCESS.2024.3371493
11. Masita, K.; Hasan, A.N.; Shongwe, T.; Hilal, H.A. (2025): "Deep Learning in Defect Detection of Wind Turbine Blades: A Review" — IEEE Access. DOI: 10.1109/ACCESS.2025.3569799
12. Zhao, Z. & Li, T. (2025): "Enhancing wind turbine blade damage detection with YOLO-Wind" — Scientific Reports, 15, 18667. DOI: 10.1038/s41598-025-03639-8
13. Shi, L.; Wang, S.; Zhao, J.; Kuang, Z.; Wang, L.; Ma, L.; Yang, H.; Wang, H. (2026): "DMR-YOLO: An Improved Wind Turbine Blade Surface Damage Detection Method Based on YOLOv8" — Applied Sciences, 16(3), 1333. DOI: 10.3390/app16031333
14. Zou, L.; Chen, A.; Li, C.; Yang, X.; Sun, Y. (2024): "DCW-YOLO: An Improved Method for Surface Damage Detection of Wind Turbine Blades" — Applied Sciences, 14(19), 8763. DOI: 10.3390/app14198763
15. Zou, L.; Chen, A.; Yang, X.; Sun, Y. (2025): "An improved method of AUD-YOLO for surface damage detection of wind turbine blades" — Scientific Reports, 15, 5833. DOI: 10.1038/s41598-025-89864-7
16. Akyon, F.C.; Altinuc, S.O.; Temizel, A. (2022): "Slicing Aided Hyper Inference and Fine-Tuning for Small Object Detection" — IEEE International Conference on Image Processing (ICIP), 966–970. DOI: 10.1109/ICIP46576.2022.9897990
17. Mishnaevsky Jr., L.; Hasager, C.B.; Bak, C.; Tilg, A.-M.; Bech, J.I.; Doagou Rad, S.; Fæster, S. (2021): "Leading edge erosion of wind turbine blades: Understanding, prevention and protection" — Renewable Energy, 169, 953–969. DOI: 10.1016/j.renene.2021.01.044
18. Law, H.; Koutsos, V. (2020): "Leading edge erosion of wind turbines: Effect of solid airborne particles and rain on operational wind farms" — Wind Energy, 23(10), 1955–1965. DOI: 10.1002/we.2540
19. Maniaci, D.; MacDonald, H.; Paquette, J.; Clarke, R. (2022): "Leading Edge Erosion Classification System" — Technical Report from IEA Wind Task 46, Technical University of Denmark: Lyngby, Denmark. December 2022. Sandia Report SAND2023-11986R. URL: https://iea-wind.org/wp-content/uploads/2023/02/IEA-Wind-Task-46-Erosion-Classification-System-report.pdf
20. Aird, J.A.; Barthelmie, R.J.; Pryor, S.C. (2023): "Automated Quantification of Wind Turbine Blade Leading Edge Erosion from Field Images" — Energies, 16, 2820. DOI: 10.3390/en16062820
21. Natarajan, A.; Dimitrov, N.K.; William Peter, D.R.; Bergami, L.; Madsen, J.; Olesen, N. et al. (2020): "Demonstration of Requirements for Life Extension of Wind Turbines Beyond Their Design Life (LifeWind)" — DTU Wind Energy Report No. E-0196, EUDP Project no. 64017-05114.

---

## 図表一覧

| Figure/Table | Content | File | Status |
|---|---|---|---|
| Table 1 | Baseline vs Pyramid overall metrics | In text | Done |
| Table 2 | Per-class TP/FP/FN (both experiments) | In text | **New** |
| Table 3 | Per-class AP (EXP-002) | In text | Done |
| Table 4 | Class distribution across splits | In text | **New** |
| Table 5 | LE;CR differential diagnosis | In text | **New** |
| Table 6 | Risk scores by year/region | In text | Done |
| Table 6b | Predicted vs. ground-truth region scores | In text | **New (v9.12)** |
| Table 7 | Sensitivity analysis | In text | Done |
| Fig. 1 | Pipeline overview | `reports/fig_pipeline_overview.png` | **Done** |
| Fig. 2 | Representative detections (TP/FP/FN) | `reports/fig_detection_examples_en.png` | Exists |
| Fig. 3 | Normalized confusion matrix (EXP-002) | `pyramid_yolov8n/confusion_matrix_normalized.png` | Exists |
| Fig. 4 | PR curves (EXP-002) | `pyramid_yolov8n/BoxPR_curve.png` | Exists |
| Fig. 5 | Sensitivity analysis bars | `reports/fig_sensitivity_bars_en.png` | Exists |
| Fig. 6 | Training curves | `reports/training_curves.png` | Exists |
| Fig. 7 | LE;CR missed detections | `reports/fig_lecr_missed.png` | **Done** |
| Fig. 8 | Risk scores normalized (cumul. vs per-patch) | `reports/fig_risk_scores_normalized.png` | **Done** |
| Fig. 9 | BBox area distribution by class | `reports/fig_bbox_area_distribution.png` | **Done** |

---

## 査読で突っ込まれそうな論点一覧

| # | 論点 | 想定される指摘 | 現在の防御 | 追加対応候補 |
|---|---|---|---|---|
| 1 | LE;CR AP=0 | 「1クラス全滅で mAP 報告する意味は」「原因は不均衡で確定か」 | §4.2 で、AP = 0 の直接の理由は確信度が 0.25 に届かないこと（低い確信度では約半数の位置を捉えている）と示し、不均衡だけでは説明できない反例2つ（LR;DA の検出・Gohar の YOLOv5 の CR 検出）を明記。4クラス mAP 併記 | 欠陥ありパッチのみの学習・入力解像度の拡大・focal loss の切り分け実験 |
| 2 | ブレード独立性 | 「同一ブレードが split 跨ぎ」 | 原画像単位分割確認済み。ブレード ID なし | Limitations に明記済み |
| 3 | 重みの主観性 | 「客観的根拠は」 | 感度分析 ±50%、Malik & Bak 2025 引用 | 補修記録との照合で検証 |
| 4 | 先行研究との差 | 「test mAP 0.56 vs 0.82–0.94」 | §5.4でmAP gap議論、YOLO-Wind/DMR-YOLO/DCW-YOLO/AUD-YOLO引用（データセット帰属明示）、アーキテクチャ非改変を明示 | YOLOv8s/m/YOLO-Wind再現実験 |
| 5 | chord 除外 | 「前縁/後縁不明は大きい」 | cx 均一分布の証拠提示 | 幾何推定の予備実験 |
| 6 | スコア未検証 | 「補修優先度との対応は」 | 未検証と明記 | 実データがあれば大幅強化 |
| 7 | 学習設定 | 「30 epoch / nano は十分か」 | 計算資源制約を記述 | 追加 epoch 実験 |
| 8 | 年次バイアス | 「2017=180 vs 2018=630 で公平か」 | n_patches 明記、cross-sectionalと明言 | per-patch 正規化スコア併記 |
| 9 | 分割と学習の単回性 | 「配布の分割1つ・各1回の学習で結果は安定か」 | §3.2 に Gohar 配布の分割を使ったことを明記、§6 Limitation 8 に単回の学習と比較条件の違いを明記 | 複数の学習 seed・別の分割での安定性は未検証 |
| 10 | アノテーション品質 | 「Gohar et al.のアノテーションは検証済みか」 | §6 Limitation 5に統合 | 独立アノテーションによる検証 |
| 11 | 単一アーキテクチャ＋検出性能gap | 「YOLOv8nだけでtest mAP 0.56は低い」「Gohar は同じアノテーション・分割で 81.3%」 | §5.4 で Gohar との具体的な相違（パッチ集合・モデル規模・学習設定）を挙げ、§6 Limitation 7 に統合。パイプラインの主価値と分離 | 欠陥ありパッチのみでの学習・評価で Gohar の条件に寄せた再現実験 |
| 12 | リスク順位の妥当性 | 「Tip > Mid は誤検出の産物では」「行と部位の対応の根拠は」 | Table 6b で正解アノテーションのスコア（Mid > Tip）と誤検出の寄与を開示。§3.4 で行と部位の対応が1組の目視による仮定であることを明記 | 部位情報つきの画像での対応確認、アノテーションのない行2の扱い |
| 13 | +46% の帰属 | 「拡張の効果か、学習量・batch の違いか」 | §3.3・§5.1 で比較条件の違いと LR;DA への偏り（増分の63%）を開示 | 学習の反復回数をそろえた比較・複数 seed |

---

## 改訂履歴

| Version | Date | 内容 |
|---|---|---|
| v1 | 2026-04-04 | 初稿完了（Step 4/4: 弱点補強） |
| v2 | 2026-04-04 | 査読耐性改訂（Step 5/5）: 1文主張・Abstract・split記述・4-class位置づけ・重み説明・年次差解釈・Related Work・Reproducibility追加・査読論点更新 |
| v3 | 2026-04-04 | 投稿準備改訂: 1文主張短縮、§3.2 split手順明示（shuffle→split→patch→augment）、§2.2 patch-based detection文献[7]–[9]追加、§5.3 O&M実務接続追加、Limitation #8 split seed依存追加、冗長箇所短縮（Abstract・§4.1・§4.3・§5.2・§5.3） |
| v4 | 2026-04-04 | 最終表現調整: Abstract再現性表現修正（supplementary materials）、Table 6にcross-sectional注記追加、§3.4重み表にpractitioner-informed priors明示、Conclusion #4トーンダウン、全体5–10%圧縮（§1/§2.2/§2.3/§3.2/§4.2/§5.1/§5.3/§5.4/§6/§7/§8） |
| v5 | 2026-04-08 | 競合文献・再現性・制限事項追加: §2.1にYOLO-Wind/DMR-YOLO/DCW-YOLO/AUD-YOLO・サーベイ2件追加、§2.2にSAHI追加、§2.3の"To our knowledge"スコープ修正、§3.3に再現性詳細（lr/wd/early stopping/Python/ultralytics版/MPS注記）追加、§4.1に信頼度閾値明記・Fig.2-4参照追加、§4.2にFig.9参照、§4.3にFig.8参照、§4.4にFig.5参照、§5.4にmAP gap議論・YOLOv9/v10/v11言及追加、§5.3のO&M段落を559枚制約に合わせて弱化、§6にLimitation 9-11（アノテーション品質・単一アーキテクチャ・検出性能gap）追加、参考文献[10]-[16]追加、全図のbody text参照確認 |
| v6 | 2026-04-10 | 自己批判の過剰を整理: §5.4を短縮（弁明削除、貢献に再集中）、§2.1簡潔化（競合4件を1文に集約）、§2.3の競合重複削除、Limitations 11→8項目（#5にアノテーション品質統合、#7にアーキテクチャ＋性能gap統合、#10-11削除）、§5.3 O&M段落を意義と限界のバランスに再調整、Abstract・Conclusion冒頭にパイプライン主価値を明示 |
| v7 | 2026-04-12 | モデルスケール実験完了: §5.4 Table 3bにYOLOv8n/s/m 3モデル比較追加（n: 0.581, s: 0.554, m: 0.425 → モデル増大でmAP低下、データ側ボトルネック確認）。Limitation #7更新 |
| v8 | 2026-04-14 | 引用整合性修正（PDF精読による発見）: (1)§2.3 Malik 2025引用文脈修正（Tip領域の空力知識はBurton *Wind Energy Handbook*由来とし、Malik 2025はouter-span erosion focusの裏付けとして引用）、(2)§3.4 region_weightテーブルの根拠を一般空力知識+practitioner-informed priorsに修正、(3)§5.3のTip領域の表現を一般BEM理論に帰属、(4)§2.1/§5.4 AUD-YOLOのデータセットを独自収集600枚と明記（DTUと誤解を招く記述を修正）|
| v9 | 2026-04-26 | Shihavuddin 2019 引用文修正（全頁精読による発見）: Shihavuddin の最高 mAP=81.1% は (i) **IoU=0.3** での値（Paper 1 では mAP@0.5 と表記していたが論文 §2.4 で IoU=0.3 を明示使用）、(ii) **EasyInspect dataset（非公開）** での結果（公開された DTU dataset とは別物）、(iii) **Inception-ResNet-V2** backbone での結果（Faster R-CNN との表記は backbone を含めた総称として誤解を招く）。§2.1 と §5.4 の引用文を改訂し、Gohar 2023 の DTU dataset での mAP@0.5（YOLOv5: 81.3%, Faster-RCNN: 73.2%）を正しい比較対象として併記。§5.4 の「our 0.58 is substantially lower than Shihavuddin's 0.81」型の直接比較を、評価プロトコルの差異（IoU閾値・dataset・class分類）を明示する形に変更 |
| v9.1 | 2026-04-26 | Malik 2025 全17頁主張駆動精読による軽微修正: §2.3 line 62 の引用文「Malik & Bak (2025) **experimentally** applied leading-edge erosion to the outer 15%...」を「**used aeroelastic simulations with** leading-edge erosion modeled as aerofoil roughness on the outer 15%...」に修正。Malik 2025 は HAWC2 を用いたシミュレーション研究であり、wind tunnel 実験データ（Krog Kruse 2021 の P40/P400 sandpaper）は入力として参照したのみで、Malik 2025 自身が実験を実施したわけではない。Abstract も "simulated erosion" と明記。AEP 数値（0.82%/1.46%/2.14%）と outer 15% の特定は完全整合のため変更なし |
| v9.2 | 2026-04-27 | 第6・第7バッチ精読（Zou 2024/Zou 2025/Konovalenko 2022/Deitsch 2019）による引用文脈精緻化: (1) §2.1 line 52 の YOLOv8 派生モデル数値範囲「reported mAP@0.5 of 0.82–0.92」を、個別モデル・個別データセット帰属を明示する記述に変更。DCW-YOLO 93.7% は元の範囲「0.82-0.92」を超えており、また DCW-YOLO/AUD-YOLO は同一研究グループ（Dalian Jiaotong Univ.）が同じ Liaoning/Jiangsu 600-image dataset で評価した連続研究であることを明確化。修正後：「YOLO-Wind [12] reported 83.9% mAP@0.5 on the DTU dataset and DMR-YOLO [13] 82.2% on the same dataset, while DCW-YOLO [14] (93.7%) and AUD-YOLO [15] (92%) were evaluated on an independently collected dataset of 600 images from Liaoning/Jiangsu wind farms」。(2) §2.2 line 58「Multi-scale patch augmentation has improved recall in steel surface defect detection [7], photovoltaic cell crack classification [8], and concrete crack detection [9]」を「Patch-based training has been applied to small-defect detection in industrial inspection contexts, including steel surface defect detection [7], photovoltaic cell crack classification [8], and concrete crack detection [9]」に弱化。Konovalenko 2022 は 256×256 単一スケール random crop（multi-scale ではない）で Recall は補助メトリクス（DSC との相関 r=0.11）にとどまる。Deitsch 2019 では multi-scale は feature descriptor (KAZE/SIFT/SURF) の性質で、CNN augmentation は ±2% scale variation のみ。両者とも「Multi-scale patch augmentation has improved recall」の根拠としては薄いため、事実だけ残し「improved recall」の数値主張を削除 |
| v9.3 | 2026-06-12 | Mishnaevsky 2021 / Law & Koutsos 2020 の主張駆動全頁精読（A9 + A11a）に基づく動機・産業意義の補強: (1) §1 Introduction 冒頭に LEE 普遍性と産業意義の段落を追加 — Mishnaevsky 2021 [17] の multiscale multiphysics 性質と Anholt 2016 補修事例、Law 2020 [18] 経由 EDP Renewables 14年データ（87% / 50%）、Mishnaevsky 2021 [17] の欧州オフショア €56-75M/year と Law 2020 [18] の UK £76.5M (2019) / AEP 1.75-4.93% を盛り込み。(2) §5.3 Risk Score Interpretation に「Potential O&M applications」段落の後、経済意義段落を追加（実機データに基づく経済影響の集約による検出駆動 prioritization の意義づけ、ただし validation を要する旨を明示）。(3) 参考文献 [17] Mishnaevsky 2021 と [18] Law & Koutsos 2020 を追加。主張の強度は両論文の数値・記述に限定し、推測や誇張は加えない。引用根拠の詳細は `tools/reference_audit/A9_mishnaevsky_2021_full_reading_2026-06-11.md` と `tools/reference_audit/A11a_law_koutsos_2020_full_reading_2026-06-12.md` |
| v9.4 | 2026-06-12 | Maniaci 2022 IEA Wind Task 46 / Aird 2023 Energies の主張駆動全頁精読（A11c + A11b）に基づく業界文脈・先行研究厚みの補強: (1) §2.1 Related Work に Aird et al. 2023 [20] の Mask R-CNN + PTS 2 モデル比較（140 confidential field images、shallow/deep 分類、両モデル 65% damage area 識別）を追加。評価指標の差異（pixel-level vs bbox-level mAP）を明示。(2) §2.3 Risk Scoring に IEA Wind Task 46（Maniaci et al. 2022 [19]）の 4 軸 × 6 段階業界標準分類への言及を追加。本研究が pre-classification detection stage で動作することを明確化。(3) §5.4 Comparison with Prior Work 末尾に Aird 2023 の pixel-level accuracy（61-66% 総damage、65-73% deep damage）への直接比較不能性を注記。(4) §6 Limitations に項目 9 として「Industry-standard severity alignment」を追加（IEA Wind Task 46 業界標準との未対応を将来研究の課題として明示）。(5) 参考文献 [19] Maniaci 2022 IEA Wind Task 46 と [20] Aird 2023 Energies を追加。主張の強度は両論文の記述・数値に限定し、推測や誇張は加えない。引用根拠の詳細は `tools/reference_audit/A11b_aird_2023_full_reading_2026-06-12.md` と `tools/reference_audit/A11c_maniaci_2022_full_reading_2026-06-12.md` |
| v9.5 | 2026-07-02 | 内部整合性監査（Paper 1-3 全文精査）に基づく機械的修正: (1) §5.4 の「(DMR-YOLO, DCW-YOLO, AUD-YOLO) report 0.82–0.92」を個別数値・データセット帰属明示に変更（DCW-YOLO 93.7% がレンジ外である点は v9.2 で §2.1 のみ修正済みで、§5.4 は未反映だった）。(2) §6 Limitation 7 の「achieving 0.82–0.92 on the same dataset」を「0.82–0.94、YOLO-Wind/DMR-YOLO は DTU・DCW/AUD-YOLO は独立データセット」に修正（「same dataset」は v9.2 の §2.1 修正内容と矛盾していた）。(3) 査読論点表 #4 のレンジ表記を 0.82–0.94 に更新。**非機械的な数値矛盾（559 vs 301 分割、mAP 0.581 vs 0.561、Table 1 P/R と Table 2 集計の不一致、8,055 vs 11,448 分母、Table 3b s=0.575 vs 履歴 s=0.554）は実験ログ照合が必要なため未修正**。詳細は `tools/reference_audit/paper123_consistency_audit_2026-07-02.md` |
| v9.6 | 2026-07-02 | 実験環境の実データ照合による数値矛盾の解決（監査記録 A-1〜A-5 のうち事実確定分を適用）: (1) **画像数 559→301**：yolo_dataset の実ファイル数（train 212 + val 44 + test 45 = 301 元画像、パッチ 11,448/792/810）と Gohar COCO JSON（train1024-s.json 559 **annotations**・3 JSON 合計 301 unique 元画像）を照合。「559」は訓練 bbox アノテーション数の誤転記と確定（559×3 スケール = 1,677 = Table 4 train 合計とも整合）。年別内訳も「2017: 161, 2018: 398」→「2017: 57, 2018: 244」に修正（旧 398 は raw 2018 フォルダ枚数、161 は 559−398 の導出値と推定）。1文主張・Abstract・§3.1 表・§3.2 に適用。§3.2 基本パッチ数 10,062→5,418。(2) **LE;CR 訓練パッチ比率 1.6%→1.2%**：8,055 はラベルファイル総数（空 6,786 含む）であり、全訓練パッチ 11,448 を分母とする 132/11,448 = 1.2% に統一（132 はラベル走査で検証済み、クラス別 bbox 数 588/687/36/171/195 も Table 4 と完全一致）。(3) Table 6 の年別 n_patches（2017: 10 枚・2018: 35 枚）は実データと一致確認・変更なし。**mAP 0.581（val 最良エポック）vs 0.561（test per-class 平均）の提示方法と Table 1 P/R 注記（0.25 閾値記載は要再検討）は himinさん 判断待ちのため未修正**。Table 3b の 0.575 は exp003 results.csv の最良エポック値 0.57539 と一致確認（改訂履歴 v7 の「s: 0.554」が誤記） |
| v9.7 | 2026-07-05 | **mAP 提示方法 案a（test 主指標化）適用 + 修正案① SAHI 案A + B-2 脚注**（himinさん 決定 2026-07-05）: (1) **EXP-001 の test セット評価を新規実行**（`phase1_image_risk_score/src/eval_test_per_class.py`。手順検証として exp002 を同スクリプトで再評価し、公表値と完全一致（mAP@0.5 0.560519・per-class 全5クラス一致）を確認した上で実施）。EXP-001 test: mAP@0.5 0.383 / mAP@0.5:0.95 0.192 / P 0.424 / R 0.285（conf フィルタ 0.25 の model.val、P/R は ultralytics 仕様により F1 最適点の値。`reports/table_class_ap_exp001_baseline_yolov8n.csv`）。(2) **Table 1 を test 基準比較に差し替え**（mAP@0.5 +46%・mAP@0.5:0.95 +59%・P +63%・R +49%）、旧 val 値は Table 1b（best epoch・モデル/エポック選択用）として保持し、§4.1 冒頭に test 主指標の方針文を追加。Abstract・1文主張・貢献・§5.1・§5.4・Conclusion・査読論点表 #4/#11 の「0.58 / +67%」を「test 0.56 / +46%（val 併記）」に統一。(3) **§5.1「Recall 主導」を val 限定の観察に修正**：test では P +63% / R +49% の両改善（FN 73→55・FP 36→22）であり、val（R +73% / P +9%）とパターンが異なることを明示。§5.4 の「Recall of 0.49」も test 0.43 に統一。A-3 で指摘されていた §4.1 の P/R 注記の不正確さ（「Tables 1–2 とも conf 0.25」）も是正し、Metric provenance 注記（Table 1/3 = conf フィルタ 0.25 の model.val で P/R は F1 最適点、Table 2 = 固定閾値 0.25 の生カウント、Table 1b = 学習時 val 指標）に書き換え。(4) **修正案① 案A 適用**：§2.2 の SAHI 記述を SF（訓練時）+ SAHI（推論時）の二段構成として正確化し、pyramid との差別化（離散スケール提示・test-time slicing 不使用）を具体化。(5) **B-2 脚注適用**：§4.4 と Conclusion 3 に「CW 一様スケーリング2件は順位不変が自明、実質は部位重み個別6シナリオ中4で保存」を明記（卒論版 paper1_thesis_ja/en の脚注文面を移植）。(6) v9.6 で見逃された「559」残存2箇所（§5.4 Table 3b 考察・Limitation 5）を 301 に修正。Table 3b ヘッダに validation（best epoch）ラベルを明示 |
| v9.8 | 2026-07-05 | **Codex 独立レビュー（v9.7 適用直後・gpt-5.5・読み取り専用）の指摘反映**。レビュー結果：AP/mAP 転記の CSV 一致・eval スクリプトの条件一致（week1_analysis task2 と同一）・test 主指標化の消し忘れなし・Paper 3 連動 3箇所適用済みは**すべて問題なし**。指摘5件（中2・低3）を全件採用：(1) **中**：Table 1 の P/R が成果物 CSV から独立検証不可 → eval_test_per_class.py に P/R 列（クラス別 = F1最適点、全体 = mp/mr）を追加し両 CSV を再生成（exp001 mP 0.4236/mR 0.2848、exp002 mP 0.6911/mR 0.4247 = Table 1 と一致）。(2) **低**：LE;CR「confirmed ... root cause」が介入実験なしには強い → §5.2 と Conclusion 2 を「most supported explanation（代替仮説は消去済み、介入による確認は future work）」に較正（Proposal Policy 整合）。(3) **低**：Abstract の「6 of 8」に自明性の言及なし → Abstract・1文主張・貢献に「実質は部位重み個別6中4」を併記。残り2件は Paper 2 側（v10.3 参照） |
| v9.9 | 2026-07-05 | **再現パッケージ棚卸し（`tools/reference_audit/repro_package_inventory_2026-07-05.md`）による誤記修正**: (1) §3.3 の「ultralytics==8.3.x」→「**8.4.33**」。根拠 = requirements_phase1.txt の git 履歴（学習3日後の 2026-04-16 フリーズで 8.4.33）＋ 8.4.33 環境での test 再評価が公表値と完全一致。(2) §7 のシード記述を「分割 seed=42（preprocess.py）／学習 seed=0（args.yaml）」に精密化（旧記述は分割シードのみ）。(3) §7 の「training scripts」を実態（ultralytics API/CLI 実行＋args.yaml 保存）に整合。その他の §7 主張項目（データ・前処理/評価/図/リスクスコアのコード・4実験の args.yaml・重み・requirements ピン止め）は実在を確認済み |
| v9.10 | 2026-07-09 | **IEC 61400-28 / LifeWind 引用追加（himinさん承認による適用）**: §1 Introduction 第1段落末尾に、策定中の IEC 61400-28（寿命延長標準）への業界推奨が前縁エロージョンを寿命延長点検の特別重点項目として明示している旨を追加（Natarajan 2020 全110頁精読済の §8 p.106・§3.1.1 p.13 に基づく。原文に忠実に「二大重点項目の一つ（ボルト締結と並ぶ）」と表現を較正——提案文の「最重要項目」より弱く正確な側を採用）。参考文献 [21] Natarajan 2020 を新規追加。引用番号は末尾追加とし、出現順の再採番は B-4（投稿時の引用スタイル統一）で実施。提案元 = `tools/reference_audit/batch10_round1_revision_proposals.md` ボーナス節・`reference_iec61400_28_blade_erosion.md` |
| v9.11 | 2026-11-16 | **機械的修正（全文点検 `tools/reference_audit/paper123_review_2026-11-16.md` のうち結論の強さに関わらない項目。himinさん指示）**: (1) §3.3 表の Batch size を「8」→「8 (EXP-001), 16 (EXP-002)」に訂正（各 `args.yaml`）。(2) 学習率を実ログに合わせて訂正：`args.yaml` の lr0=0.01 に対し、`results.csv` の lr/pg0 は基準値 0.00111 の線形減衰（ウォームアップ後の最大 0.00104、epoch 30 で 4.8×10⁻⁵）。旧記載「初期 0.01・最終約 0.0001」は実際の学習率ではなかった。(3) close_mosaic を「20」→「10」（最後の10エポックで無効化）に訂正、translate=0.1・scale=0.5 を追記（`args.yaml`）。(4) Table 2 のクラス説明を出典の定義に訂正：VG;MT「Vortex generator / tape」→「missing teeth」、SF;PO「Surface pollution」→「paint-off」（Gohar et al. 2023 pp.4–5）。(5) §5.4 の「Recall 0.43 は損傷の半数超を見逃す」は件数では誤り（クラス平均の Recall のため）→ 件数（55/124 = 44%、Table 2）を併記する文に訂正。(6) §5.4・Table 3b の「identical conditions … CUDA T4」を訂正：YOLOv8n は Apple MPS、s/m は CUDA（3モデルとも batch 16・30エポック・学習 seed 0）。(7) §3.2 にピラミッド拡張の実装（黒い 1,024px キャンバスの左上に縮小パッチを貼り、座標を同じ倍率で縮小）を追記。**未適用**（himinさん の採否待ち）：分割手順の記述（seed=42 ではなく Gohar 配布の分割）、アノテーション総数 1,914、リスク順位と正解ラベルの対比、行と部位の対応、+46% の比較条件、EXP-002 の途中再開と Table 1b の系列混在、LE;CR 診断、§5.4 の Gohar との差の説明、Limitation 7 の語、参考文献に無い Burton・DTU Blade Defect Dataset |
| v9.12 | 2026-11-17 | **全文点検の残り（B-002）の書き直し（himinさん指示「原稿の書き直しをお願いします」2026-11-17）**。根拠は `tools/reference_audit/paper123_review_2026-11-16.md`（P1-1〜P1-12・一覧1 #1・#2・N-5）と `tools/reference_audit/scripts_2026-11-16/`（c1・c2・c6・p1_label_check・p1_rewrite_check）。(1) **分割**（P1-1）：「shuffle (seed=42) → split」を「Gohar 配布の分割 JSON 3本をそのまま使用」に訂正（`coco_to_yolo.py:133-137`。`split_dataset(seed=42)` は呼び出し0件）。Abstract・§3.2・§7・Limitation 8・査読論点 #9。(2) **アノテーション数**（P1-2）：固有の 796 件（train 559／val 113／test 124、ラベルありパッチ 598）を基準にし、1,914 は train を3倍に拡張した後の数と明記。Table 4 とクラス比を固有の数で再計算（LE;ER 42.5%・VG;MT 33.2%・SF;PO 11.6%・LE;CR 10.3%・LR;DA 2.5%）。§3.1 に Gohar 本文の 589枚・324枚・889件・5280×2890（p.4）と配布ファイル（301枚・796件、Table 1(a) K=1024 と一致、p.8）の関係、実ファイルの解像度 5,280×2,970 を記載。(3) **パッチ集合**（P1-3）：Gohar は欠陥ありパッチのみ（p.5）、本研究は全18パッチ（ラベルあり 11%）、行2・列5 にアノテーションが無く黒パディングを含む（`slice_images.py:105-117`）を §3.2 に追加。(4) **評価チェックポイント**（P1-7・#1）：best.pt は mAP@0.5:0.95 最大で選ばれ、EXP-001 は epoch 27、EXP-002 は2系列の一方の epoch 30。Table 1b を best.pt の値に差し替え（0.344/0.179/0.704/0.328 → 0.558/0.314/0.823/0.492、+62%/+76%/+17%/+50%。旧 +67%/+95%/+9%/+73% は別エポック・別系列の混在）。**Table 3b も同じ基準に統一**（今回の確認で s・m の行も mAP@0.5 最大のエポックの値だったと判明：s は epoch 28 → best.pt は epoch 29 で 0.553/0.314/0.862/0.511、m は epoch 29 → best.pt は epoch 30 で 0.416/0.226/0.829/0.338）。これにより n と s がほぼ同値になり、「モデルを大きくすると低下」「ボトルネックはデータと確認」を「n と s は同等、m は低い。容量が主制約でないことと整合するが、ボトルネックは特定できない」に弱めた（§5.4・Limitation 7 の confirming も削除）。(5) **+46% の比較条件**（P1-6）：学習量3倍・batch 8/16・各1回の学習、増分の63%が LR;DA（test 正解6件）、主要3クラスの平均 AP は +17% を §3.3・§4.1・§5.1・Abstract・貢献・Conclusion 1 に開示。§4.1 の「全クラスで TP 増」を表どおり「全クラスで TP 同等以上」に訂正。(6) **LE;CR 診断**（P1-9）：Table 5 の「Class imbalance … Supported」を「Not sufficient on its own」に改め、反例2つ（LR;DA の検出、Gohar 2023 Table 4 p.9 の YOLOv5 CR 27.0）と混同行列（11件すべて background）を追加。原因は未特定とし、候補（背景パッチ 89%・640px への縮小・学習量）は仮説と明示。1文主張・Abstract・§5.2・Limitation 1・Conclusion 2・4。Conclusion 4 の「公開データでは不十分かもしれない」は Gohar の反例と両立しないため削除。(7) **リスク順位**（P1-4・#2）：Table 6b（予測・一致した検出・一致しない検出・正解アノテーションの部位別スコア）を新設。正解では Tip 1.40 < Mid 2.82、予測 Tip の65%は一致しない検出、1パッチ（DJI_0624 行0）の4件で 1.06（42%）。§4.3・§4.4・§5.3・Abstract・1文主張・Conclusion 3 で「予測の順位は損傷の分布の根拠にならない」に改めた。(8) **行と部位の対応**（P1-5）：1組の目視（`region_mapper.py:89-95`）と循環する整合性確認であることを §3.4 に明記し、Tip/Mid/Root を「行帯（部位の代理）」と位置づけ、Limitation 10 を新設。(9) **N-5（リスクスコアの式）**：§3.4 の式から確信度を外し、表の値は確信度 1 で再現すること、確信度を掛けた場合の値（Tip 1.151 / Mid 1.038 / Root 0.047）を併記。**仮（himinさん 未確認の既定）**：本文を実装に合わせ、表の数値は出し直さない方を選んだ。(10) **§5.4 の Gohar との差**（P1-10）：Gohar は同じアノテーション・5クラス・分割・IoU 0.5 なので評価条件の差では説明できないとし、具体的な相違（パッチ集合、YOLOv5 7.2M p.11 vs YOLOv8n 3.2M、SGD lr 10⁻²・batch 8 p.8 vs AdamW 自動・batch 16・640px）に書き換えた。(11) **その他**（P1-12）：§1 の無出典文「ドローンが主流になった」を出典不要の記述に弱め、Burton *Wind Energy Handbook*（未入手・未精読）の引用を外して回転速度成分が半径に比例するという運動学の記述に置換（§2.3・§3.4 表）、未検証の DTU Blade Defect Dataset への言及を Limitation 5 から外した（**いずれも仮**：文献を入手・精読すれば戻せる）。§7 のリスクスコアの担当スクリプトを実態（`week1_analysis.py`）に訂正。査読論点 #1・#9・#11 を更新、#12・#13 を追加。(12) §3.3 の「損失と val mAP は epoch 30 前に頭打ちで、30エポックで十分」を、評価チェックポイントが epoch 27・30（予算の終わり近く）であることに合わせ「長い学習で変わるかは未試験」に弱めた（Fig. 6 の図そのものは見直していない）。(13) **Codex レビュー（`docs/codex/codex-04-review_2026-11-17.md`）の反映**：(a) **新規発見 N-8（LE;CR）**：Codex の指摘（「全確信度で予測ゼロ」の確認記録が無い）を受けて再推論した結果（`tools/reference_audit/scripts_2026-11-16/p1_lecr_lowconf.py`・`p1_lecr_ap_check.py`、best.pt・CPU・imgsz 640）、確信度 0.001 以上では EXP-001・EXP-002 とも LE;CR を出力しており（test：1,246 件・最大 0.200／1,566 件・最大 0.201。val も最大 0.18〜0.21）、EXP-002 では test の LE;CR 11件中6件に IoU ≥ 0.5 の LE;CR 予測がある（確信度 0.006〜0.069）。conf 0.001・NMS 0.7 の LE;CR AP@0.5 は 0.036（EXP-002）・0.014（EXP-001）。旧 Table 5 の「IoU never computed」「Zero predictions at all confidence levels → Rejected」と Finding の「never learned」は誤りだったため、Table 5 を書き換え（確信度が 0.25 に届かないことを AP = 0 の直接の理由とし、面積・混同は確認した条件に限った判定に）、1文主張・Abstract・貢献・§4.2・§5.2・§5.3・Limitation 1・Conclusion 2・査読論点 #1 を「低い確信度でしか出力されず、約半数の位置は捉えている（弱くしか学習されていない）」に改めた。(b) Abstract と Table 6 注の「年次差は点検条件を反映」を「撮影対象・条件・標本数・検出誤差が交絡し、劣化進行に帰属できない」に。(c) Table 6b の後に、リスクの表（NMS 0.7・97件）と Table 2（91件、評価スクリプトは IoU 0.5）で予測の集合が違うことを注記。(14) **Codex 2回目（`docs/codex/codex-05-synthesis_2026-11-17.md`）の指摘の反映**：(a) LE;CR の学習状態についての断定を外した。§1 の「the detector failed to learn」を「was not detected at the operating confidence threshold」に、§4.2 Finding・§5.2・Conclusion 2 の「learned only weakly」を、観察（0.25 以上の予測は無い。低い確信度の予測は test 11件中6件に IoU ≥ 0.5 で重なる。確信度が低い原因は未特定）だけの記述に改めた（再推論が示すのは出力の有無と位置の重なりで、学習の程度は判別していない）。(b) §4.2 Finding の「small box size does not explain the failure」を「面積の中央値では顕著な小ささは見られない。箱の大きさの分布・細い形状・縮小の影響は未評価」に改めた。(15) **卒論版の同期中に見つかった食い違い（2026-11-17）**：§5.1 の「TP improvements for LE;ER, VG;MT, and LR;DA alongside reduced FP counts」は、LR;DA の FP も減ったと読めるが、Table 2 の LR;DA の FP は両実験とも 0。FP が減ったのは LE;ER（22→16）・VG;MT（7→4）・SF;PO（7→2）と書き分けた。卒論版（paper1_thesis_ja/en）は同日に v9.12 へ同期した（照合 `tools/reference_audit/scripts_2026-11-16/thesis_sync_check.py`） |

| v9.13 | 2026-11-22 | **「span-wise」を行帯の記述にそろえた（himinさん指示 2026-11-22）**。v9.12 で Tip/Mid/Root を「画像の行帯（スパン位置との対応は仮定）」と位置づけたが、貢献の1点目・Abstract・§1 の目的・新規性の文・Fig. 1 の説明・§3.4 と §4.3 の見出し・Limitation 3・Conclusion 3 に「span-wise」が残っていた。これらを「region-wise risk scores over horizontal image bands」「Region-wise」「row-band」に改めた（貢献の1点目には対応が仮定であることも書いた）。卒論版（日英）の §3.5・§4.3 の見出しと限界 3 も同じく改めた。**題名（Paper 1・卒論版の日英・Paper 3 の参考文献 [1]）の「Span-wise」「スパン方向」は変えていない**（題名の変更は himinさん の判断） |
| v9.14 | 2026-11-27 | **IEC 61400-28 の記述の鮮度直し（himinさん指示 2026-11-27）**。§1 の「Recent industry recommendations toward the upcoming IEC 61400-28 lifetime extension standard」を、2020年の提言であること・当時は策定前であったことが分かる書き方に改め、同文書が技術仕様書 IEC TS 61400-28:2025 として発行済みである旨と、発行版の本文は本研究で確認していない旨を1文足した。発行の事実は公開プレビューの表紙（Edition 1.0 2025-03）で確認（取得日 2026-11-27）。発行版が前縁エロージョンを重点項目として残しているかは未確認（本文は有料）。引用 [21]（LifeWind 2020）の内容と主張の強さは変えていない。IEC TS 61400-28:2025 は本文未読のため参考文献リストには加えていない。卒論版（日英）の同じ箇所も改めた。**同日、Codex レビュー（`docs/codex/codex-08-review_2026-11-27.md`）の指摘で、v9.10 から残っていた引用範囲の誤りも直した**：LifeWind 2020 §8（p.106、実物で照合）の2項目は「寿命延長期間の点検計画（関連する構造要素を含む）」で特に重視する項目で、ブレード点検に限定された列挙ではない（もう一つの項目は主要な荷重伝達経路の部品接合部のボルト軸力）。「two special focus areas for blade inspection」を「the inspection plan for the life-extension period should place special focus on two items」に改め、卒論版（日英）も同じく直した。あわせて「The document」の指示先が LifeWind 報告書とも読めたため「IEC 61400-28」と明記した |
