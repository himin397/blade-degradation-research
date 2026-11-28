# Automated Detection of Wind Turbine Blade Surface Damage and Span-wise Risk Scoring Using Drone Inspection Images with Pyramid Patch Augmentation

**Document type**: Graduation-thesis-style draft (English version)
**Source document**: `paper1_blade_damage_detection.md` v9.12 (after the full-text review rewrite and Codex review fixes of 2026-11-17)
**Created**: 2026-07-03 (synchronized with v9.8 on 2026-07-05 → synchronized with v9.12 on 2026-11-17: data split, annotation counts, patch set, evaluated checkpoint, comparison conditions behind +46%, LE;CR wording, region scores vs. ground-truth annotations, explanation of the gap to Gohar et al., training settings, class names, IEC 61400-28 citation)
**Note**: All numerical values follow the v9.12 source text. Detection performance is reported with an explicit distinction between the *validation set* (used during training) and the *held-out test set* (final evaluation). Disclosure of AI assistance follows `ai_assisted_workflow_disclosure.md` (decision pending).

---

## Abstract

As wind power expands worldwide, detecting surface damage on turbine blades early and deciding which repairs to prioritize has become a central task in operation and maintenance (O&M). Drone-based inspection produces large volumes of high-resolution imagery, yet the step from raw images to repair decisions still relies on manual interpretation and individual experience. This study builds a single, reproducible pipeline that combines (1) deep-learning-based detection of surface damage in publicly available drone inspection images, and (2) a scheme that aggregates the detections into risk scores for three horizontal image bands, provisionally labelled tip, mid-span, and root; the output is then checked against the ground-truth annotations.

For detection, we use the lightweight object detector YOLOv8n. High-resolution images are sliced into 1,024-pixel patches, and we apply *pyramid patch augmentation*, which presents each training patch at multiple scales. Experiments use the 301 annotated images of the public DTU inspection dataset of the Nordtank turbine (796 bounding boxes; 13,050 patches after slicing and augmentation), with the image-level train/validation/test split distributed with the annotations (212/44/45 images). Unlike Gohar et al., who kept only patches containing at least one defect, we used all 18 patches of each image, so 89% of the patches carry no annotation.

In a single-run comparison, the held-out test mAP@0.5 improved from 0.38 (baseline) to 0.56 (+46%); the augmented configuration also processed three times as many training patches per epoch and used a larger batch size. Of the gain, 63% came from one class (LR;DA, 6 test instances), and the mean AP@0.5 of the three most frequent classes rose from 0.64 to 0.75 (+17%). On the validation set, the improvement at the evaluated checkpoints was 0.34 to 0.56 (+62%). Four of the five damage classes reached test AP@0.5 between 0.56 and 0.78, while leading-edge cracks (LE;CR) yielded AP = 0.00 at the 0.25 confidence threshold: the model output LE;CR boxes only at low confidence (maximum 0.20), although about half of the test instances were localized. Class imbalance alone does not account for this (the rarer LR;DA class was detected, and Gohar et al. reported crack detection with YOLOv5 on the same annotations). Why the confidence stays low has not been identified.

The detections were aggregated into region-wise risk scores over three horizontal image bands. The bands are called tip, mid, and root, but this correspondence is an assumption that was checked on a single image pair. The predicted scores ranked tip > mid > root, but the same scoring applied to the ground-truth annotations of the test set ranked mid above tip (tip 1.40, mid 2.82); 65% of the predicted tip score came from detections without a matching annotation, and the bottom band contains no annotations at all. The predicted ranking therefore cannot be used as evidence of where damage concentrates. Under ±50% weight perturbation, the predicted tip–mid order inverted in 2 of the 6 substantive scenarios. Year-wise score differences cannot be attributed to damage progression, because the imaged blade sections, inspection conditions, sample sizes, and detection errors differ between years and are confounded. The main contribution of this work is an end-to-end pipeline from detection outputs to region-wise scores, built entirely from public data, together with a diagnosis of where its current inputs fail.

**Keywords**: wind turbine blade, surface damage detection, deep learning, YOLOv8, class imbalance, risk scoring, drone inspection

---

## Chapter 1 Introduction

### 1.1 Background

Wind power is a major renewable energy source with continuing global deployment. Over an operating life of twenty years or more, turbine blades are exposed to wind, rain, and airborne particles, and various forms of surface damage accumulate. Leading-edge erosion (LEE) — the gradual wearing away of the blade's leading edge by droplet and particle impacts — is nearly universal on aging blades and is increasingly studied as a multiscale, multiphysics process spanning meteorology, aerodynamics, materials science, and computational mechanics [17].

Field data confirm the practical importance of the problem. An inspection of 201 rotor blades after 14 years of operation found visible erosion on 87% (174 blades), with 50% classified as severe (survey cited in [18]). The economic impact is substantial: estimates put the cost to the European offshore wind sector at 56–75 million euros per year [17], and the UK-wide impact in 2019 alone at 76.5 million pounds [18]. Reported annual energy production (AEP) losses range from 1.75% for medium erosion to 4.93% for the worst-affected turbine [18]. Industry recommendations made in 2020 toward the then-forthcoming IEC 61400-28 document on lifetime extension (EUDP LifeWind project [21]) name leading-edge erosion of blades as one of two items that the inspection plan for the life-extension period should focus on; the other is sufficient bolt tension at major component interfaces in the primary load path. IEC 61400-28 has since been published as IEC TS 61400-28:2025, whose text was not examined in this study.

Drone-based imaging is used for blade inspection and generates large sets of high-resolution images, but converting those images into the practical judgment — *which blade region should be repaired first?* — still depends on manual work by inspectors.

### 1.2 Problem statement

Deep-learning-based damage detection is a promising field with a growing body of results on public datasets [1][2]. Two gaps remain.

First, **limited data and class imbalance**. Public drone inspection datasets are small, and the frequency of damage types is highly skewed. Damage datasets tend to be imbalanced because certain damage types (such as cracks) are rarer than others (such as erosion).

Second, **the gap between detection and maintenance decisions**. Most prior work aims at maximizing detection accuracy (mAP) and does not connect detections to the downstream question of repair prioritization.

### 1.3 Objectives

This study has two objectives:

1. To build a detection pipeline that combines patch slicing with multi-scale training augmentation (pyramid patch augmentation) for public drone inspection images, quantify the change in performance under limited data, and narrow down candidate causes for a class that was not detected at the operating confidence threshold.
2. To design a scheme that aggregates detections into risk scores for horizontal image bands used as proxies for span regions (tip/mid/root), and to check the resulting scores against the ground-truth annotations and against weight perturbations.

The intended long-term context is a two-stage inspection regime in which 2D image screening selects candidates for detailed 3D assessment. In that context, recall — the ability to avoid missed detections — becomes a metric that governs the reliability of the entire monitoring pipeline.

### 1.4 Thesis outline

Chapter 2 reviews the technical background and related work. Chapter 3 describes the dataset and the proposed methods. Chapter 4 reports the experimental results. Chapter 5 discusses interpretation, comparison with prior work, and limitations. Chapter 6 concludes and outlines future work.

---

## Chapter 2 Background and Related Work

### 2.1 Blade surface damage and inspection

Following the annotation scheme of the dataset [2], this study considers five damage classes:

| Class | Name | Description |
|---|---|---|
| LE;ER | Leading-edge erosion | Surface wear of the leading edge caused by droplet/particle impacts |
| VG;MT | Vortex generator: missing teeth | Missing teeth of the vortex generators (aerodynamic add-ons) |
| LR;DA | Lightning receptor damage | Damage to lightning receptors |
| LE;CR | Leading-edge crack | Cracks at the leading edge |
| SF;PO | Surface: paint-off | Peeling of the surface paint |

Among these, LE;CR is one of the structurally critical damage types, and our scoring scheme assigns it the highest class weight (3.0). In this study this class was not detected at the operating confidence threshold (Section 4.2).

### 2.2 Deep-learning object detection

Object detection is the task of simultaneously estimating the location (a rectangular *bounding box*) and the class of objects in an image. This study uses the YOLO (You Only Look Once) family of one-stage detectors, which process the whole image in a single forward pass and are therefore fast and widely used in industrial applications. We use YOLOv8n [5], the smallest member of the YOLOv8 family (3.2M parameters), which can be trained and run on modest hardware.

For very high-resolution images, *patch-based detection* — slicing the image into smaller tiles before detection — is standard in industrial inspection, because downscaling a full image would shrink small defects to a few pixels. Patch-based training has been applied to steel surface defects [7], photovoltaic cell cracks [8], and concrete cracks [9]. The SAHI framework [16] offers a general-purpose pipeline that combines slicing-aided fine-tuning (training-time patch augmentation) with slicing-aided inference and merging of overlapping detections.

### 2.3 Evaluation metrics

We briefly introduce the standard metrics (formulas in plain text):

- **IoU (Intersection over Union)**: overlap between a predicted and a ground-truth box; IoU = (intersection area) / (union area). A detection counts as correct when IoU reaches a threshold (0.5 in this study).
- **Precision**: P = TP / (TP + FP), the fraction of predictions that are correct.
- **Recall**: R = TP / (TP + FN), the fraction of ground-truth objects that are found; high recall means few missed detections.
- **AP (Average Precision)**: the area under the precision–recall curve for one class, swept over confidence thresholds.
- **mAP (mean Average Precision)**: the mean of AP over all classes. mAP@0.5 uses an IoU threshold of 0.5; mAP@0.5:0.95 averages over IoU thresholds from 0.5 to 0.95 in steps of 0.05.

Here TP, FP, and FN denote true positives (correct detections), false positives (spurious detections), and false negatives (missed objects), respectively.

### 2.4 Related work

**Damage detection.** Shihavuddin et al. [1] released the DTU drone inspection dataset (Nordtank turbine, 701 public images) and applied Faster R-CNN with several backbones; their best reported figure, mAP = 81.1%, was obtained at IoU = 0.3 on the non-public EasyInspect dataset (4 classes) and is not directly comparable to this study. Gohar et al. [2] re-annotated the public DTU dataset for five defect classes and reported mAP@0.5 = 81.3% (YOLOv5) and 73.2% (Faster-RCNN) under patch-based inference. More recent architecture-modification studies include YOLO-Wind [12] (83.9% on DTU), DMR-YOLO [13] (82.2% on DTU), and DCW-YOLO [14] (93.7%) / AUD-YOLO [15] (92%) on an independently collected 600-image dataset. These works maximize detection accuracy; the mapping from detections to maintenance-relevant prioritization has received less attention. Beyond box-level detection, Aird et al. [20] compared Mask R-CNN with unsupervised pixel-thresholding methods on 140 confidential field images, identifying about 65% of the total damage area (a pixel-level evaluation not directly comparable to bounding-box mAP).

**Class imbalance.** Known countermeasures in detection include focal loss [4], which down-weights well-classified examples, and oversampling of minority classes.

**Risk scoring and industry standards.** Several studies propose severity classification, but few map detections onto span positions to produce region-wise risk profiles. Along the blade span, the relative inflow velocity increases toward the tip because the rotational velocity component grows in proportion to the radius. Malik & Bak [3] used aeroelastic simulations with leading-edge erosion modelled as aerofoil roughness on the outer 15% of the blade and reported AEP losses of 0.82% (mild), 1.46% (severe), and up to 2.14% under high turbulence, supporting the focus on outer-span erosion. As an industry standard, IEA Wind Task 46 [19] defines a four-criterion, six-level severity classification; the risk scoring in this study operates at the pre-classification detection stage relative to that system.

---

## Chapter 3 Dataset and Methods

The pipeline (Figure 1, `reports/fig_pipeline_overview.png`) proceeds from raw images through patch slicing, augmentation, detection, region mapping, and risk scoring.

### 3.1 Dataset

We use the public "DTU Wind Turbine Inspection Images" dataset [6] of the Nordtank NTK 500 turbine in Denmark. The public release contains 701 images (303 from 2017, 398 from 2018) at 5,280 × 2,970 pixels. Annotations follow the five-class re-annotation by Gohar et al. [2], which covers 301 of the original images (57 from 2017 and 244 from 2018); this study uses those 301 annotated images.

There are 796 bounding boxes, located on 598 patches of 1,024 pixels (1,914 boxes after tripling the training set by pyramid augmentation, Section 3.3). The class distribution (796 boxes) is skewed: LE;ER accounts for 42.5% and VG;MT for 33.2%, followed by SF;PO (11.6%), LE;CR (10.3%), and LR;DA (2.5%).

Gohar et al. ([2], p. 4) describe selecting 324 images with 889 defect instances from 589 images of 5,280 × 2,890 pixels. The distributed 1,024-pixel annotation files used here contain 301 original images and 796 boxes on 598 patches; the patch and box counts equal the K = 1,024 row of their Table 1(a) (p. 8). The image files themselves are 5,280 × 2,970 pixels.

### 3.2 Preprocessing and data split

**Patch slicing.** Each image was sliced into a 3 × 6 grid of 1,024-pixel patches (18 patches per image; 301 × 18 = 5,418 base patches).

**Split.** We used the split distributed with the annotations of Gohar et al. [2] (`train1024-s.json`, `val1024-s.json`, `test1024-s.json`; reported as 70:15:15 on p. 7) as is. It partitions the 301 annotated images into training (212 images, 70.4%), validation (44 images, 14.6%), and test (45 images, 15.0%), and no original image appears in more than one split. Because all 18 patches derived from an image belong to the same split as that image, patch-level leakage between splits cannot occur. Only this single split was evaluated; stability across alternative splits has not been assessed (Limitation 8, Section 5.5). In addition, the dataset provides no blade identifiers, so different photographs of the same physical blade may appear in different splits (Limitation 2). This potential overlap cannot be quantified with the available metadata and may moderately inflate the reported performance.

**Patch set.** Gohar et al. kept only patches containing at least one defect and removed background-only patches ([2], p. 5). We kept all 18 patches of every image. Of the 5,418 base patches, 598 (11%) carry at least one annotation (train 423 of 3,816; validation 82 of 792; test 93 of 810). In the distributed annotations, boxes occur only in the top two patch rows (rows 0–1) and the first five patch columns; the bottom row (row 2) and the last column contain no annotation in any split. These are the rows and columns that extend beyond the image and are partly filled with black padding (3 × 1,024 px > 2,970 px; 6 × 1,024 px > 5,280 px). Whether their image content is free of damage or was not annotated cannot be determined from the distributed files.

**Patch and annotation counts per split:**

| Split | Images | Patches | Patches with ≥1 annotation | Ground-truth boxes |
|---|---:|---:|---:|---:|
| Train | 212 | 3,816 (11,448 with augmentation) | 423 | 559 (1,677 with augmentation) |
| Validation | 44 | 792 | 82 | 113 |
| Test | 45 | 810 | 93 | 124 |
| **Total** | **301** | **5,418 (13,050)** | **598** | **796 (1,914)** |

### 3.3 Pyramid patch augmentation

Pyramid patch augmentation, as used in this study, presents each training patch not only at its original scale (1.0×) but also rescaled to 0.67× and 0.33×, tripling the training set from 3,816 to 11,448 patches. Each downscaled patch is placed at the top-left corner of a black 1,024 × 1,024-pixel canvas, and its normalized bounding-box coordinates are multiplied by the same scale factor (`pyramid_augment.py`). Since apparent object size affects detector performance, showing each damage instance at several scales is intended to make the model robust to size variation. The network architecture is unchanged, and inference remains standard single-scale — which distinguishes this approach from SAHI's slicing-aided *inference* [16]. Validation and test patches are not augmented.

### 3.4 Training configuration

| Item | Setting |
|---|---|
| Model | YOLOv8n (3.2M parameters) |
| Framework | ultralytics 8.4.33 (pinned in the supplementary requirements_phase1.txt) |
| Input size | 640 × 640 pixels |
| Epochs | 30 (no early stopping) |
| Batch size | 8 (EXP-001), 16 (EXP-002) |
| Optimizer | Auto (AdamW). lr0 = 0.01 in `args.yaml`; the logged learning rate corresponds to a base rate of 0.00111, reaching 0.00104 at the end of the 3-epoch warm-up |
| Final learning rate | Linear decay with lrf = 0.01; logged value at epoch 30: 4.8 × 10⁻⁵ |
| Default augmentation | mosaic=1.0, HSV jitter, horizontal flip (mosaic disabled for the final 10 epochs, i.e., from epoch 21) |
| Hardware | Apple M-series (MPS backend) |

Two experiments were run: **EXP-001 (baseline)** with standard 1,024-pixel patches only, and **EXP-002 (pyramid)** adding the 0.67×/0.33× augmentation. Because pyramid augmentation triples the number of training patches, EXP-002 also processed three times as many training patches per epoch as EXP-001 (11,448 vs. 3,816) over the same 30 epochs, and it used batch size 16 instead of 8. The comparison therefore reflects the augmentation together with these differences. Each configuration was trained once (training seed 0).

**Evaluated checkpoint.** All test-set results use each experiment's `best.pt`, which ultralytics selects as the epoch with the highest validation mAP@0.5:0.95, not the highest validation mAP@0.5. For EXP-001 this is epoch 27. EXP-002 was resumed from a saved checkpoint, and its log (`results.csv`) contains two series of rows for epochs 11–30; `best.pt` matches epoch 30 of one series and `last.pt` epoch 30 of the other. How the two series arose was not reconstructed.

Training curves are shown in Figure 6. The evaluated checkpoints fall at epoch 27 (EXP-001) and epoch 30 (EXP-002), near the end of the fixed 30-epoch budget; whether longer training would change the results was not tested.

Because the MPS backend may order floating-point operations differently from CUDA, exact numerical reproduction on CUDA is not guaranteed; in the model-scale comparison (Section 5.4), YOLOv8s and YOLOv8m were trained on CUDA T4.

### 3.5 Region-wise risk scoring

Each detection is assigned to one of three horizontal bands of the original image by its patch row, and the bands are labelled as span regions: row 0 (top of image) = tip, row 1 = mid, row 2 = root.

This correspondence is an assumption. It was checked by visually comparing one pair of patches from a single image (DJI_0615, rows 0 and 2: the row-0 patch shows sky only, the row-2 patch shows ground and black padding), and by noting that LE;ER annotations concentrate in row 0. The second check is not independent evidence, because it uses the expected outcome (most severe erosion near the tip) to support the mapping. The vertical position within a drone image depends on the camera pose and does not by itself identify which part of the blade span is imaged. The region labels should therefore be read as image bands that serve as proxies for span regions. In addition, row 2 contains no annotations in the distributed data (Section 3.2), so root scores can only arise from detections that have no matching annotation.

Chord-wise classification (leading vs. trailing edge) was excluded because the blade runs diagonally within patches, making a fixed-coordinate rule unreliable (Limitation 3).

The risk score of each detection i retained at confidence ≥ 0.25 (NMS IoU 0.7) is:

```
score_i = area_ratio_i × class_weight_i × region_weight_i
```

where area_ratio is the box area relative to the patch. Detection confidence is not used as a multiplier in the reported scores. The scores in Tables 5 and 6 are reproduced (to within 1.3 × 10⁻⁶) only when every retained detection enters with confidence 1, which is what the analysis script (`week1_analysis.py`) does when a prediction file contains no confidence column. Multiplying each detection by its confidence gives test-set region scores of tip 1.151, mid 1.038, and root 0.047, with the same ordering as the Table 6 baseline.

The class weights (LE;CR: 3.0, LE;ER: 2.0, VG;MT and LR;DA: 1.5, SF;PO: 1.0) follow a structural severity ranking by blade repair practitioners. The region weights (tip: 3.0, mid: 2.0, root: 1.0) were set in line with the relative inflow velocity increasing toward the tip (Section 2.4) and the outer-span erosion focus of Malik & Bak [3]. Both weight sets are *practitioner-informed priors*; they have not been calibrated against repair-outcome data (Limitation 4). The region score is the sum of all detection scores within that region.

### 3.6 Sensitivity analysis design

To assess how the weight choices affect the ranking, region weights and class weights were perturbed by ±50%, individually and jointly, giving eight scenarios; we checked whether the baseline ranking (tip > mid > root) was preserved. Note that the two scenarios scaling *all* class weights jointly multiply every score by a constant and therefore cannot change the ranking by construction; this is made explicit in Section 4.4.

To check whether the predicted ranking reflects the annotated damage, we also applied the same scoring (confidence 1) to the ground-truth annotations of the test set, and decomposed the predicted scores into detections matched to an annotation of the same class (IoU ≥ 0.5, greedy matching in order of confidence) and detections without such a match.

---

## Chapter 4 Results

### 4.1 Detection performance

Performance is reported separately for (a) the **validation set**, used during training, and (b) the held-out **test set**, used for the final evaluation. Test-set results were evaluated with the `best.pt` checkpoint of each experiment (highest validation mAP@0.5:0.95; Section 3.4). The validation set was used for model and epoch selection only.

**(a) Validation set (Table 1).** In the validation metrics of the evaluated checkpoints (`best.pt`; EXP-001 epoch 27, EXP-002 epoch 30), mAP@0.5 rose from 0.344 to 0.558, a **+62%** gain, and mAP@0.5:0.95 from 0.179 to 0.314 (+76%). Precision rose from 0.704 to 0.823 (+17%) and recall from 0.328 to 0.492 (+50%): on the validation set, the improvement came mainly from recall (on the test set, as shown below, both precision and recall improved).

**Table 1: Validation-set evaluation (values of the evaluated checkpoints; EXP-001 vs. EXP-002)**

| Metric | EXP-001 (baseline) | EXP-002 (pyramid) | Change |
|---|---:|---:|---:|
| mAP@0.5 | 0.344 | **0.558** | +62% |
| mAP@0.5:0.95 | 0.179 | **0.314** | +76% |
| Precision | 0.704 | 0.823 | +17% |
| Recall | 0.328 | 0.492 | +50% |

**(b) Test set (Tables 2 and 3).** On the test set (45 images, 810 patches, 124 ground-truth boxes), the five-class mAP@0.5 was **0.561**; the mean over the four classes excluding LE;CR (a supplementary indicator) was 0.701. Four classes reached AP@0.5 between 0.556 and 0.784, while LE;CR had no prediction at confidence ≥ 0.25 (AP = 0.000).

**Table 2: Per-class test-set counts (EXP-002, IoU = 0.5, confidence threshold 0.25)**

| Class | GT | TP | FP | FN |
|---|---:|---:|---:|---:|
| LE;ER | 58 | 41 | 16 | 17 |
| VG;MT | 39 | 20 | 4 | 19 |
| SF;PO | 10 | 6 | 2 | 4 |
| LR;DA | 6 | 2 | 0 | 4 |
| LE;CR | 11 | 0 | 0 | 11 |
| **Total** | **124** | **69** | **22** | **55** |

The baseline (EXP-001) totals were TP 51 / FP 36 / FN 73; EXP-002 has more true positives and fewer false positives. In the between-experiment comparison on the test set, mAP@0.5 rose from 0.383 (EXP-001) to 0.561 (EXP-002), a **+46%** gain, and mAP@0.5:0.95 from 0.192 to 0.305 (+59%). Precision improved from 0.424 to 0.691 (+63%) and recall from 0.285 to 0.425 (+49%) — both improved, unlike the recall-driven pattern observed on the validation set.

**Table 3: Per-class test-set AP (EXP-002)**

| Class | AP@0.5 | AP@0.5:0.95 |
|---|---:|---:|
| LE;ER | 0.784 | 0.434 |
| VG;MT | 0.756 | 0.410 |
| SF;PO | 0.706 | 0.568 |
| LR;DA | 0.556 | 0.111 |
| LE;CR | 0.000 | 0.000 |
| **5-class mean (primary)** | **0.561** | **0.305** |
| 4-class mean (supplementary) | 0.701 | 0.381 |

**Metric provenance.** Table 3 and the test-set mAP, precision, and recall quoted above are computed with ultralytics `model.val()` on the test split with a confidence filter of 0.25 (identical configuration for both experiments). AP is derived from the precision–recall curve over the retained predictions; the reported precision and recall correspond to the F1-optimal point of that curve, not to a fixed threshold. Table 2 reports raw TP/FP/FN counts at a fixed confidence threshold of 0.25. Table 1 reports the training-time validation metrics stored in each evaluated checkpoint (`best.pt`).

**Composition of the gain.** The increase in five-class test mAP@0.5 (0.383 → 0.561, +0.178) is concentrated in LR;DA, whose AP rose from 0.000 to 0.556 on 6 test instances (2 detected). This single class contributes 0.556 / 5 = 0.111 of the increase (63%). For the three most frequent classes (LE;ER, VG;MT, SF;PO), the mean AP@0.5 rose from 0.638 to 0.749 (+17%). The baseline (EXP-001) per-class test AP@0.5 was 0.538 (LE;ER), 0.704 (VG;MT), 0.672 (SF;PO), and 0.000 for both LR;DA and LE;CR.

The validation-based improvement (+62%) is larger than the test-based improvement (+46%), as expected when the checkpoint is selected on the validation set. Hereafter, test-set values are used as the primary performance claims.

### 4.2 Diagnosis of the LE;CR detection failure

LE;CR was the only class with AP = 0.00. Table 4 summarizes the hypotheses examined in turn. Training patches containing at least one LE;CR annotation number 132 of 11,448 (1.2%; 44 of 3,816 base patches). LR;DA is rarer still: 12 base training patches contain it.

**Table 4: Differential diagnosis of LE;CR AP = 0**

| Hypothesis | Evidence | Verdict |
|---|---|---|
| LE;CR absent from the test set | 11 GT instances (8.9% of test boxes) | Rejected |
| Confidence of LE;CR outputs | No LE;CR box reaches the 0.25 threshold used for the test-set metrics and Tables 2–3. Below it, both models output LE;CR boxes (test set, confidence ≥ 0.001: EXP-001 1,246 boxes, maximum confidence 0.200; EXP-002 1,566 boxes, maximum 0.201). For 6 of the 11 test instances, an LE;CR box of EXP-002 overlaps the annotation with IoU ≥ 0.5, at confidence 0.006–0.069. With the ultralytics default confidence floor of 0.001 (NMS IoU 0.7), LE;CR AP@0.5 is 0.036 (EXP-002) and 0.014 (EXP-001) | Immediate cause of AP = 0 at the reported threshold; performance remains very low below it |
| IoU threshold too strict | 6 of the 11 instances are overlapped at IoU ≥ 0.5 by low-confidence LE;CR boxes | Not supported for these 6 instances |
| Boxes too small to detect | Median box area 0.00452 (comparable to LE;ER: 0.00473) | Not supported by box area; effects of the thin shape of cracks after downscaling are not excluded |
| Confusion with another class | At the 0.25 threshold, all 11 LE;CR test instances fall in the background column of the confusion matrix; none is predicted as LE;ER | Not observed at the 0.25 threshold |
| Class imbalance alone | LE;CR is in 1.2% of training patches and has about 1/4 of the LE;ER count. However, the rarer LR;DA (12 vs. 44 base training patches) was detected (AP@0.5 = 0.556), and YOLOv5 trained by Gohar et al. on the same annotations reached a crack (CR) mAP@0.5:0.95 of 27.0 (Scenario I; [2], Table 4, p. 9) | Not sufficient on its own |

*Low-confidence outputs were counted by re-inference with `best.pt` on CPU (imgsz 640); LE;CR boxes also appear on the validation set with similar maximum confidence (0.18–0.21). AP values at the 0.001 floor are given only to show that the class is not entirely absent from the model output; they are not comparable with Table 3, which uses the 0.25 filter.*

The immediate reason for AP = 0 is therefore that the model assigns low confidence to LE;CR: about half of the test instances are localized, but none of these boxes passes the operating threshold. Why the confidence stays low remains unidentified. Imbalance may contribute, but it does not explain the failure by itself. Candidate explanations that were not tested (hypotheses) include: the training-set composition, in which 89% of patches carry no annotation whereas Gohar et al. trained only on patches with defects; the loss of thin crack features when 1,024-pixel patches are downscaled to the 640-pixel input; and the short training budget for a nano-scale model. Distinguishing these requires targeted experiments, for example training on defect-containing patches only, a larger input size, class-balanced sampling, or focal loss. These were not run because the primary aim was the detection-to-risk-scoring pipeline rather than optimizing per-class detection performance.

**Finding.** At the 0.25 confidence threshold, the model produced no LE;CR predictions in either experiment, on the test or validation set. Below this threshold, LE;CR boxes are produced, and 6 of the 11 test instances have an LE;CR prediction with IoU ≥ 0.5 (confidence 0.006–0.069). Why the confidence stays low is unidentified; these observations do not by themselves determine how well the class was learned. The bounding-box area distribution by class (Figure 9) shows no marked smallness of LE;CR boxes in terms of median area (comparable to LE;ER); the effects of box size distribution, the thin shape of cracks, and downscaling on detection were not evaluated.

(Figure 7: representative LE;CR ground-truth patches with no model output at the 0.25 threshold.)

### 4.3 Region-wise risk scores

**Table 5: Cumulative risk scores by region (EXP-002, test set)**

| Year | Tip | Mid | Root | Patches |
|---|---:|---:|---:|---:|
| 2017 | 2.023 | 1.247 | 0.000 | 180 |
| 2018 | 0.488 | 0.986 | 0.064 | 630 |
| Combined | 2.512 | 2.232 | 0.064 | 810 |

"Patches" is the total number of test-set patches for that year (each original image yields 18 patches; 2017: 10 test images × 18 = 180, 2018: 35 test images × 18 = 630). Year-wise scores are cross-sectional comparisons, not longitudinal tracking of the same damage sites (Limitation 6). Differences between years cannot be attributed to damage progression: the imaged blade sections, inspection conditions, patch counts (180 vs. 630), and detection errors differ between years and are confounded. LE;CR contributes nothing to the scores (no LE;CR detection at confidence ≥ 0.25). Scores were computed as defined in Section 3.5, without using confidence as a multiplier. Root scores come only from detections without a matching annotation, because row 2 contains no annotations (Section 3.2).

**Table 5b: Predicted vs. ground-truth region scores (EXP-002, test set, same weights, confidence 1)**

| Source | Tip | Mid | Root |
|---|---:|---:|---:|
| Predicted, all detections (= Table 6 baseline) | 2.51 | 2.23 | 0.06 |
| — detections matched to an annotation (IoU ≥ 0.5, same class) | 0.87 | 1.47 | 0.00 |
| — detections without a matching annotation | 1.64 | 0.76 | 0.06 |
| Ground-truth annotations | 1.40 | 2.82 | 0.00 |

The predicted ordering tip > mid is not reproduced when the same scoring is applied to the ground-truth annotations (tip 1.40 < mid 2.82), nor when the predicted scores are restricted to detections matched to an annotation (tip 0.87 < mid 1.47). Of the predicted tip score, 65% (11 of 47 tip detections) comes from detections without a matching annotation; four such detections in a single 2017 patch (DJI_0624, row 0) contribute 1.06, i.e., 42% of the tip score. These detections are false positives with respect to the annotations; whether some of them correspond to unannotated damage was not examined.

*Prediction sets.* Tables 5, 5b, and 6 are based on predictions retained at confidence ≥ 0.25 after NMS with IoU 0.7 (the ultralytics prediction default; the tables are reproduced by re-inference under these settings): 97 detections, of which 69 match an annotation and 28 do not. Table 2 counts 91 detections (69 TP, 22 FP); the evaluation script (`week1_analysis.py`) uses an IoU threshold of 0.5, so the two tables are based on different prediction sets. The number of matched detections (69) is the same. The same pattern appears in Table 5: in 2018 (35 images) the predicted mid score exceeds the tip score, and the overall tip > mid ordering is driven by the 10 test images from 2017.

### 4.4 Sensitivity analysis

**Table 6: Sensitivity analysis (EXP-002, test set, ±50% perturbation, 8 scenarios)**

| Scenario | Tip | Mid | Root | Ranking | Inversion |
|---|---:|---:|---:|---|---|
| Baseline | 2.512 | 2.232 | 0.064 | Tip > Mid > Root | — |
| Region weight, Tip ×1.5 | 3.767 | 2.232 | 0.064 | Tip > Mid > Root | No |
| Region weight, Tip ×0.5 | 1.256 | 2.232 | 0.064 | Mid > Tip > Root | **Yes** |
| Region weight, Mid ×1.5 | 2.512 | 3.349 | 0.064 | Mid > Tip > Root | **Yes** |
| Region weight, Mid ×0.5 | 2.512 | 1.116 | 0.064 | Tip > Mid > Root | No |
| Region weight, Root ×1.5 | 2.512 | 2.232 | 0.096 | Tip > Mid > Root | No |
| Region weight, Root ×0.5 | 2.512 | 2.232 | 0.032 | Tip > Mid > Root | No |
| Class weights, all ×1.5 | 3.767 | 3.349 | 0.096 | Tip > Mid > Root | No* |
| Class weights, all ×0.5 | 1.256 | 1.116 | 0.032 | Tip > Mid > Root | No* |

\* Scaling all class weights jointly multiplies every score by the same constant, so the ranking is preserved trivially. The substantive sensitivity test therefore consists of the six individual region-weight scenarios, of which four preserved the ranking.

Inversions occurred in two scenarios: when the tip weight was halved and when the mid weight was increased by 50% (Figure 5). The tip–mid margin of the predicted scores (0.280; tip/mid = 1.13) is narrow: lowering the tip weight by about 11% or raising the mid weight by about 12.5% would invert it. The root score is an order of magnitude smaller and does not affect the ranking. Because the predicted ordering itself is not supported by the ground-truth annotations (Table 5b), this analysis characterizes the sensitivity of the scoring scheme to its weights, not the robustness of a damage ranking.

---

## Chapter 5 Discussion

### 5.1 Effect of pyramid patch augmentation

EXP-002 improved test mAP@0.5 from 0.38 to 0.56 (+46%), with both precision (+63%) and recall (+49%) improving. Counted at the fixed confidence threshold of 0.25, false negatives on the test set fell from 73 to 55 and false positives from 36 to 22 (Table 2 and the baseline totals). On the validation set the gain was mainly in recall (+50% recall vs. +17% precision, Table 1). Per class, TP counts rose for LE;ER, VG;MT, and LR;DA, and FP counts fell for every class that had false positives in the baseline (LE;ER, VG;MT, SF;PO).

Three points limit how far this result can be attributed to the augmentation. First, the two experiments also differ in training volume (three times as many training patches per epoch) and batch size (8 vs. 16), so the effect of multi-scale presentation is not separated from that of more training iterations. Second, 63% of the mAP gain comes from LR;DA, which went from TP = 0 to TP = 2 out of 6 test instances; for the three most frequent classes the gain is +17% in mean AP@0.5. Third, each configuration was trained once and evaluated on one split, so run-to-run variation is not estimated. A comparison at matched training iterations and over several training seeds would be needed to isolate the augmentation effect.

### 5.2 Class imbalance and the LE;CR detection failure

As shown in Section 4.2, LE;CR yielded no predictions at the 0.25 threshold in either experiment; the model outputs LE;CR boxes only at low confidence (maximum about 0.20), although about half of the test instances are localized. Class imbalance is present (1.2% of training patches), but two observations show that it does not explain the failure on its own: the rarer LR;DA class was detected, and YOLOv5 trained by Gohar et al. on the same annotations detected cracks. Why the confidence stays low remains unidentified; the candidate explanations listed in Section 4.2 are hypotheses.

This has two implications. First, leading-edge cracks are structurally critical — our own scoring scheme assigns them the highest class weight (3.0) — and the inability to detect this class is a significant limitation for practical deployment. Second, the result does not show that public drone inspection datasets are insufficient for crack detection, because the same annotations supported crack detection in Gohar et al.; it shows only that, under the present training configuration, LE;CR predictions did not reach the operating threshold. Targeted experiments (Section 4.2) are needed before choosing among data collection, class-aware loss functions (e.g., focal loss), minority oversampling, or changes to the patch set and input size.

### 5.3 Interpreting the risk scores

The predicted region scores showed the ordering tip > mid > root. This matches the prior expectation that motivated the region weights — higher relative inflow velocity toward the tip, and the outer-span erosion focus of Malik & Bak [3], who applied leading-edge erosion to the outer 15% of the blade and quantified AEP losses. The agreement is, however, not evidence for the ordering:

1. **Ground truth ranks mid above tip**: the same scoring applied to the test-set annotations gives tip 1.40 < mid 2.82, and the predicted scores restricted to matched detections give tip 0.87 < mid 1.47 (Table 5b).
2. **Dependence on unmatched detections**: 65% of the predicted tip score comes from detections without a matching annotation, 42% from a single patch.
3. **Annotation coverage**: the root band (row 2) contains no annotations, so its low score reflects the coverage of the distributed annotations, not the absence of damage.
4. **Band-to-span correspondence**: the mapping of image rows to span regions was checked on one image pair (Section 3.5).

The current scores therefore demonstrate the output format of the pipeline; they do not indicate where damage concentrates along the span. Further caveats apply:

1. **LE;CR exclusion**: current scores omit LE;CR contributions, because no LE;CR prediction reaches the 0.25 threshold.
2. **Weight subjectivity**: the class and region weights are practitioner-informed priors (Limitation 4). Within the ±50% perturbations of Section 4.4, the predicted tip–mid order inverts when the tip weight is halved or the mid weight is increased by 50%.
3. **Absolute values**: cumulative scores depend on image count and detection count; cross-dataset comparison of absolute values is not meaningful.

The scoring framework outputs region-wise scores in a format compatible with O&M decision-making — for example, ranking blade regions or comparing damage profiles across turbines. However, specific thresholds and practical utility remain unvalidated; this study demonstrates that detection outputs can be structured into this format, not that the format improves maintenance outcomes. Validation against repair records from operating wind farms is required before any O&M application can be claimed.

### 5.4 Comparison with prior work

Our test mAP@0.5 of 0.56 is lower than recent results on related datasets, but a strict like-for-like comparison is not possible because evaluation protocols differ across studies. On the public DTU dataset (Gohar et al. annotations, 5 classes, IoU = 0.5), Gohar et al. [2] reported mAP@0.5 of 81.3% (YOLOv5) and 73.2% (Faster-RCNN) under patch-based inference. Shihavuddin et al. [1] reported mAP = 81.1%, but at IoU = 0.3 on the non-public EasyInspect dataset (4 classes), which is not directly comparable to ours. YOLO-Wind [12] reports 83.9% and DMR-YOLO [13] 82.2% on the DTU dataset, while DCW-YOLO [14] (93.7%) and AUD-YOLO [15] (92%) report results on an independently collected dataset of 600 images rather than DTU.

For Gohar et al., the protocol is close to ours: the same annotations, the same five classes, the same image-level split, and IoU = 0.5. The gap to their 81.3% therefore cannot be attributed to protocol differences of the kind that separate our results from Shihavuddin et al. The concrete differences are: (i) the patch set — Gohar et al. trained and evaluated (Scenario I) only on patches containing at least one defect ([2], p. 5), whereas we used all patches, 89% of which carry no annotation (Section 3.2); (ii) model size — YOLOv5 with 7.2M parameters ([2], p. 11) vs. YOLOv8n with 3.2M; and (iii) training settings — SGD with a learning rate of 10⁻² and batch size 8 ([2], p. 8) vs. the automatic AdamW setting with batch size 16, 30 epochs, and a 640-pixel input here. Their individual contributions were not isolated. For YOLO-Wind and DMR-YOLO on DTU, and DCW-YOLO and AUD-YOLO on other data, differences in dataset version, class taxonomy, and split, as well as architectural modifications, also apply. The detection module here uses unmodified YOLOv8 to keep the pipeline simple and reproducible, rather than maximizing detection accuracy through architectural changes.

To examine whether model capacity limits performance, YOLOv8s (11.1M parameters) and YOLOv8m (25.9M) were trained on the same pyramid-augmented data with the same training settings (30 epochs, batch size 16, training seed 0). YOLOv8s and YOLOv8m were trained on CUDA (T4), whereas YOLOv8n (EXP-002) was trained on Apple MPS. Validation mAP@0.5 at the evaluated checkpoints (`best.pt`: n epoch 30, s epoch 29, m epoch 30) was 0.558 (YOLOv8n), 0.553 (YOLOv8s), and 0.416 (YOLOv8m); mAP@0.5:0.95 was 0.314, 0.314, and 0.226, respectively. YOLOv8s matched YOLOv8n, and YOLOv8m was lower. Each model was trained once and evaluated on 44 validation images, so a difference of the size between n and s cannot be distinguished from run-to-run variation. Within this training budget, increasing capacity from 3.2M to 11.1M parameters did not improve validation mAP. This is consistent with model capacity not being the main limitation, but it does not identify the bottleneck: data characteristics (class imbalance, 301 annotated original images, the patch set), the training budget, and the training device (MPS for n, CUDA for s and m) remain confounded. The lower YOLOv8m result may reflect an insufficient 30-epoch budget for a 25.9M-parameter model (hypothesis). Because the scoring framework is independent of the detection backbone, adopting improvements such as YOLO-Wind would change the detection inputs without requiring changes to the scoring pipeline.

If 2D detection serves as the first stage of a two-stage inspection regime, recall becomes the most critical metric. The current test-set recall is 0.43 (class-averaged, at the F1-optimal confidence). At the fixed 0.25 confidence threshold, 55 of 124 ground-truth instances (44%) were missed (Table 2) and would not be flagged for 3D follow-up. Improving recall is therefore a precondition for deploying 2D screening in a two-stage inspection regime.

### 5.5 Limitations

1. **LE;CR detection failure**: AP = 0.00 at the 0.25 threshold. The model outputs LE;CR boxes only at low confidence, and why the confidence stays low is not identified; class imbalance (1.2% of training patches) does not explain it on its own (Section 4.2). LE;CR-related damage assessment is not possible with the current model. Targeted experiments (defect-only patches, larger input size, focal loss, oversampling) were not run.
2. **Blade-level independence**: no blade identifiers exist, so images of the same physical blade may cross splits, potentially inflating performance; this cannot be quantified with the available metadata.
3. **Chord-wise exclusion**: leading/trailing-edge classification was unreliable; only row-band (tip/mid/root) scoring was adopted.
4. **Weight subjectivity**: class and region weights are practitioner-informed priors, not calibrated against repair outcomes. The tip–mid margin is narrow and inverts under ±50% tip-weight perturbation (Section 4.4).
5. **Single dataset and annotation dependency**: only the DTU/Nordtank dataset (one turbine type, 301 annotated images) was used; generalization to other turbine types and imaging conditions is untested. Detection results are also bounded by the annotation quality of Gohar et al. [2], for which inter-annotator agreement was not assessed. Validation on other public datasets is left for future work.
6. **No temporal tracking**: 2017 and 2018 images lack spatial correspondence; year-wise score differences (Table 5) are cross-sectional, not longitudinal.
7. **Model scale and architecture scope**: three YOLO variants were tested (YOLOv8n/s/m, 3.2M–25.9M parameters), each trained once; YOLOv8s matched YOLOv8n and YOLOv8m was lower (Section 5.4). This suggests that capacity was not the main limitation within the 30-epoch budget, but it does not identify the bottleneck. Architectural modifications [12]–[15] reporting mAP@0.5 of 0.82–0.94 (YOLO-Wind and DMR-YOLO on the DTU dataset; DCW-YOLO and AUD-YOLO on an independently collected dataset) were not replicated. Whether the gap to these results and to Gohar et al. can be closed by architecture design, training settings, or the patch set (Section 5.4) was not tested.
8. **Single split and single training runs**: the single image-level split distributed with the annotations was used, and each configuration was trained once (training seed 0). EXP-001 and EXP-002 also differ in training volume and batch size (Section 3.4). Given the small test set (45 images, 124 boxes), metric estimates and the +46% difference may have non-negligible sampling and training variance, which was not estimated.
9. **Industry-standard alignment**: the detection classes do not map directly onto the IEA Wind Task 46 severity classification [19]; standard-compliant reporting would require additional severity-thresholding logic.
10. **Region mapping and annotation coverage**: the tip/mid/root labels are image-row bands whose correspondence to span positions was checked on one image pair (Section 3.5). The bottom row and last column of patches contain no annotations in the distributed data, so region scores cannot be compared with annotated damage in those areas, and the predicted tip > mid ordering is reversed when the annotations themselves are scored (Table 5b).

---

## Chapter 6 Conclusion and Future Work

This study built a reproducible pipeline from public drone inspection images to region-wise blade risk scores. The detection backbone is deliberately simple (unmodified YOLOv8n) and separable from the scoring framework. The main findings are:

1. Pyramid patch augmentation, together with the larger training volume and batch size it entailed, improved held-out test mAP@0.5 from 0.38 to 0.56 in a single-run comparison (+46%; on the validation set, at the evaluated checkpoints, 0.34 to 0.56, +62%), with both precision and recall improving on the test set. The gain is concentrated in one rare class (63% from LR;DA, 6 test instances); for the three most frequent classes, mean AP@0.5 rose by 17%. Isolating the effect of multi-scale presentation requires a comparison at matched training iterations and over several seeds.
2. Four of five damage classes reached AP@0.5 of 0.56–0.78, while leading-edge cracks (LE;CR) were not detected at the 0.25 threshold (AP = 0.00). The model output LE;CR boxes only at low confidence (maximum about 0.20), and 6 of the 11 test instances had an LE;CR prediction with IoU ≥ 0.5. Class imbalance alone does not explain this: the rarer LR;DA class was detected, and YOLOv5 trained on the same annotations by Gohar et al. detected cracks. Why the confidence stays low remains to be identified by targeted experiments.
3. The pipeline converts detections into region-wise scores, but the predicted tip > mid > root ordering is not supported by the annotations. Scoring the ground-truth annotations with the same weights gives mid above tip (1.40 vs. 2.82), 65% of the predicted tip score comes from detections without a matching annotation, and the root band contains no annotations. Under ±50% weight perturbation, the predicted tip–mid order inverted in 2 of the 6 substantive scenarios. The scores demonstrate the output format, not a damage distribution along the span.
4. Leading-edge cracks are among the structurally critical damage types, so the LE;CR failure carries practical implications: the current model cannot be used to assess them. Whether this reflects a limitation of public drone inspection data or of the present training configuration is not resolved, since the same annotations supported crack detection in prior work.

Future work includes: identifying the cause of the LE;CR failure through targeted experiments; verifying the correspondence between image bands and span positions on more images or with span metadata; validating the risk scores against the annotations and, ultimately, against repair records from operating wind farms; improving recall toward practical deployment as the first stage of a 2D-screening → 3D-assessment inspection regime; and testing generalization across turbine types and sites.

---

## Acknowledgments

(To be completed upon submission.)

---

## References

1. Shihavuddin, A.S.M. et al. (2019): "Wind Turbine Surface Damage Detection by Deep Learning Aided Drone Inspection Analysis," Energies, 12(4), 676. DOI: 10.3390/en12040676
2. Gohar, I. et al. (2023): "Slice-Aided Defect Detection in Ultra High-Resolution Wind Turbine Blade Images," Machines, 11(10), 953. DOI: 10.3390/machines11100953
3. Malik, T.H. & Bak, C. (2025): "Challenges in detecting wind turbine power loss: the effects of blade erosion, turbulence, and time averaging," Wind Energy Science, 10, 227–243. DOI: 10.5194/wes-10-227-2025
4. Lin, T.-Y. et al. (2017): "Focal Loss for Dense Object Detection," ICCV 2017. arXiv:1708.02002
5. Ultralytics (2023): "YOLOv8," github.com/ultralytics/ultralytics
6. DTU Wind Turbine Inspection Images: Mendeley Data, DOI: 10.17632/hd96prn3nc.2
7. Konovalenko, I. et al. (2022): "Research of U-Net-Based CNN Architectures for Metal Surface Defect Detection," Machines, 10(5), 327. DOI: 10.3390/machines10050327
8. Deitsch, S. et al. (2019): "Automatic Classification of Defective Photovoltaic Module Cells in Electroluminescence Images," Solar Energy, 185, 455–468. DOI: 10.1016/j.solener.2019.02.067
9. Cha, Y.-J. et al. (2017): "Deep Learning-Based Crack Damage Detection Using Convolutional Neural Networks," Computer-Aided Civil and Infrastructure Engineering, 32(5), 361–378. DOI: 10.1111/mice.12263
10. Memari, M. et al. (2024): "Review on the Advancements in Wind Turbine Blade Inspection: Integrating Drone and Deep Learning Technologies for Enhanced Defect Detection," IEEE Access. DOI: 10.1109/ACCESS.2024.3371493
11. Masita, K. et al. (2025): "Deep Learning in Defect Detection of Wind Turbine Blades: A Review," IEEE Access. DOI: 10.1109/ACCESS.2025.3569799
12. Zhao, Z. & Li, T. (2025): "Enhancing wind turbine blade damage detection with YOLO-Wind," Scientific Reports, 15, 18667. DOI: 10.1038/s41598-025-03639-8
13. Shi, L. et al. (2026): "DMR-YOLO: An Improved Wind Turbine Blade Surface Damage Detection Method Based on YOLOv8," Applied Sciences, 16(3), 1333. DOI: 10.3390/app16031333
14. Zou, L. et al. (2024): "DCW-YOLO: An Improved Method for Surface Damage Detection of Wind Turbine Blades," Applied Sciences, 14(19), 8763. DOI: 10.3390/app14198763
15. Zou, L. et al. (2025): "An improved method of AUD-YOLO for surface damage detection of wind turbine blades," Scientific Reports, 15, 5833. DOI: 10.1038/s41598-025-89864-7
16. Akyon, F.C. et al. (2022): "Slicing Aided Hyper Inference and Fine-Tuning for Small Object Detection," IEEE ICIP, 966–970. DOI: 10.1109/ICIP46576.2022.9897990
17. Mishnaevsky Jr., L. et al. (2021): "Leading edge erosion of wind turbine blades: Understanding, prevention and protection," Renewable Energy, 169, 953–969. DOI: 10.1016/j.renene.2021.01.044
18. Law, H. & Koutsos, V. (2020): "Leading edge erosion of wind turbines: Effect of solid airborne particles and rain on operational wind farms," Wind Energy, 23(10), 1955–1965. DOI: 10.1002/we.2540
19. Maniaci, D. et al. (2022): "Leading Edge Erosion Classification System," IEA Wind Task 46 Technical Report, SAND2023-11986R.
20. Aird, J.A. et al. (2023): "Automated Quantification of Wind Turbine Blade Leading Edge Erosion from Field Images," Energies, 16, 2820. DOI: 10.3390/en16062820
21. Natarajan, A. et al. (2020): "Demonstration of Requirements for Life Extension of Wind Turbines Beyond Their Design Life (LifeWind)," DTU Wind Energy Report No. E-0196, EUDP Project no. 64017-05114.

---

## Appendix A Reproducibility

- **Data**: DTU Wind Turbine Inspection Images (Mendeley, DOI: 10.17632/hd96prn3nc.2) with public annotations by Gohar et al. [2]
- **Code**: preprocessing (`slice_images.py`, `pyramid_augment.py`), evaluation, and figure-generation scripts; training was executed via the ultralytics API/CLI, with the training configuration preserved in each experiment's `args.yaml`
- **Configuration**: YOLOv8n training configuration (`args.yaml`, training seed 0) with all hyperparameters, and the split files distributed with the annotations (`train1024-s.json`, `val1024-s.json`, `test1024-s.json`)
- **Trained weights**: model weights for EXP-001 and EXP-002
- **Risk scoring**: Tables 5 and 6 from `week1_analysis.py` (region mapping in `region_mapper.py`); Table 5b is reproduced by the audit scripts `c2_predict_scores.py` and `p1_rewrite_check.py`
- **Hardware**: Apple M-series (MPS); YOLOv8s/m in the model-scale comparison on CUDA T4
- No proprietary data or commercial software is used anywhere in the pipeline

## Appendix B List of Figures

| No. | Content | File |
|---|---|---|
| Fig. 1 | Pipeline overview | `reports/fig_pipeline_overview.png` |
| Fig. 2 | Detection examples (TP/FP/FN) | `reports/fig_detection_examples_en.png` |
| Fig. 3 | Normalized confusion matrix | `pyramid_yolov8n/confusion_matrix_normalized.png` |
| Fig. 4 | Precision–recall curves | `pyramid_yolov8n/BoxPR_curve.png` |
| Fig. 5 | Sensitivity analysis | `reports/fig_sensitivity_bars_en.png` |
| Fig. 6 | Training curves | `reports/training_curves.png` |
| Fig. 7 | Missed LE;CR examples | `reports/fig_lecr_missed.png` |
| Fig. 8 | Normalized risk scores | `reports/fig_risk_scores_normalized.png` |
| Fig. 9 | Bounding-box area distribution | `reports/fig_bbox_area_distribution.png` |
