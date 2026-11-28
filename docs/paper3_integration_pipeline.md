# Paper 3: 風車ブレード劣化予測に向けた画像・SCADA・空力シミュレーション統合パイプラインの設計とギャップ分析

**ステータス**: v5.14（v5.7 = Paper 1 案a 連動（test mAP@0.5 = 0.56、3箇所）＋ §7.3 決定論的可視化の将来拡張 → v5.8 = IEC 61400-28/LifeWind 引用追加（§1.1・参考文献 [29]、himinさん承認 2026-07-09。原文に忠実に「二大重点項目の一つ」と較正） → v5.9 = 機械的修正（表番号を出現順に付け直し・実装パス・参考文献 [8]・改訂履歴の整理。himinさん指示 2026-11-16） → v5.10 = 全文点検の未適用項目の書き直し（接続テストの数値・機序・融合仕様と検証構想・最小データ要件・w_V/w_TI・部位重み・否定形の引用・§7.1。himinさん指示 2026-11-17） → v5.11 = Paper 2 v10.6 の DEL の出し直しに合わせた整合（§3.2・§4.2・§6.2。himinさん指示 2026-11-17・手番台帳 B-005） → v5.12 = 試作のコードを本稿の仕様に合わせた改修の反映（§3.2・§4.2・§4.4・§5・§6.1・図。himinさん指示 2026-11-17・手番台帳 B-007） → v5.13 = IEC 61400-28 の「策定中」を発行済みの事実に合わせた（§1.1。himinさん指示 2026-11-27） → v5.14 = 国内の先行研究 竹下・飯田 (2026) を §2.3・§6.2 と参考文献 [30] に追加（himinさん指示 2026-11-27））
**最終更新**: 2026-11-27（v5.14）

---

## タイトル案（推奨順）

1. **Toward Multi-Modal Blade Degradation Assessment: Pipeline Design, Data Requirements, and Research Roadmap for Image–SCADA–Simulation Integration** ← 推奨（設計論・ロードマップを前面化）
2. **Architecture and Gap Analysis for Wind Turbine Blade Degradation Risk Assessment: Integrating Image-Based Damage Scores, SCADA Fatigue Indicators, and Aeroelastic Calibration**
3. **Designing an Integration Pipeline for Blade Degradation Risk Scoring: Component Summary, Gap Analysis, and Data Requirements from Public-Data Pilot Studies**

## 1文主張

> 画像損傷スコアと、空力シミュレーション（OpenFAST）のDELマトリクスでSCADAから推定する疲労荷重指標とを接続する統合パイプラインを設計し、真の統合研究に必要なデータ要件と残存ギャップを明確化した。

---

## 章立て

```
1. Introduction
   1.1 Background and Motivation
   1.2 Problem: The Integration Gap
   1.3 Objective and Scope
2. Related Work
   2.1 Single-Modality Approaches and Their Limits
   2.2 Multi-Modal Fusion and Digital Twin
   2.3 Condition-Based Maintenance Frameworks
   2.4 Summary: Research Gap
3. Component Summary
   3.1 Image-Based Damage Detection and Risk Scoring (Paper 1)
   3.2 Fatigue Load Estimation Framework (Paper 2)
   3.3 Physical Calibration via OpenFAST
4. Integration Pipeline Design
   4.1 Architecture Overview
   4.2 I/O Specification
   4.3 Fusion Logic and Weight Design
   4.4 Implementation Status
5. I/O Connection Test (Synthetic Data)
6. Gap Analysis
   6.1 What Has Been Achieved
   6.2 What Remains Unresolved
   6.3 Data Requirements for True Integration
7. Research Roadmap
   7.1 Short-Term: Same-Turbine Data Acquisition
   7.2 Medium-Term: Master's Research Design
   7.3 Long-Term: Toward Predictive Degradation Modeling
8. Conclusion
References
```

---

## Abstract

風車ブレードの劣化予測には、表面損傷の画像情報、運転荷重履歴、および物理モデルによる較正を統合するアプローチが必要とされている [9][11][12]。しかし、著者らの知る範囲では、これら複数モダリティの情報を具体的なI/O仕様で接続する設計論は十分に確立されていない。本研究では、公開データを用いた先行研究（画像損傷検出: Paper 1、疲労荷重推定基盤: Paper 2）の成果を部品として、3モダリティを接続する統合パイプラインのアーキテクチャとI/O仕様を設計した。

パイプラインは、画像由来の部位別リスクスコア（画像の行帯ごとのスコアで、Tip/Mid/Root と仮称する。スパン位置との対応は未検証）と、OpenFASTで作成したDELマトリクス（風速×TI）を用いてSCADAの風況から推定した月次疲労等価荷重（DEL: Damage Equivalent Load）を入力とし、タービン別・年月別の統合リスクスコアを出力する。統合リスクスコアは特定の事象の発生確率ではなく、相対的な優先度の指標として定義する。合成データによるI/O接続テスト（正常系と、欠損月・キーの重複などの壊す入力）でデータフローが動くことを確認したが、これはパイプライン動作の確認であり、予測性能や変数間の関係の検証ではない。また、Module B が推定する翼根の疲労荷重と Module A が検出する表面損傷の進行とを結びつける機序は確立しておらず、本研究では検証すべき仮説として扱う。

画像データ（DTU/Nordtank）とSCADAデータ（Penmanshiel/MM82）は異なるタービン・異なるサイトであり、同一タービン上での統合検証は未達である。本研究の主たる価値は、統合パイプラインの設計図、真の統合に必要なデータ要件の明確化、および修士・博士研究への段階的ロードマップの提示にある。

---

## 1. Introduction

### 1.1 Background and Motivation

風車ブレードは20年以上の運用期間を通じて、エロージョン、亀裂、雷撃損傷等の表面劣化と、繰り返し疲労荷重による構造的劣化を同時に受ける [10][11]。特に前縁エロージョン（LEE: Leading Edge Erosion）は、Mishnaevsky et al. (2021) [26] が指摘するように、気象学・空力・材料科学・計算力学にまたがる multiscale multiphysics プロセスであり、その評価と対策には複数分野の情報統合が本質的に要請される。さらに、Pryor et al. (2022) [28] は北米・欧州 6 地点の長期 disdrometer 観測を整理し、降雨強度（RR）・droplet size distribution（DSD）・雹頻度の地点間変動性と風速との同時分布が LEE 発生条件を支配することを示しており、site-specific な大気観測の重要性が再確認されている。産業側でも、EUDP LifeWind project（Natarajan et al. 2020）[29] が、当時策定中であった IEC 61400-28（寿命延長。2025年に技術仕様書 IEC TS 61400-28:2025 として発行。発行版の本文は本稿では未確認）への推奨事項として、ブレード前縁エロージョンを寿命延長期間の点検で特に焦点を当てるべき項目（ボルト締結と並ぶ二大重点項目の一つ）として明示しており、本研究が扱う画像・SCADA・物理モデル統合による劣化評価の産業意義を裏付けている。状態監視のデータの多様性に関わる課題として、センサデータと画像・映像（ドローン撮影等）・作業記録とを統合する必要性が挙げられている [13]（[9] も [13] を引いて同じ整理を示している）。一方、著者らの知る範囲では、現行のO&M実務において、定期的なドローン点検やロープアクセス点検による画像評価と、SCADAデータに基づく運転状態監視は別々の工程として運用されている。しかし、表面損傷の視覚的評価と運転荷重履歴を統合して劣化進行リスクを定量的に評価する枠組みは、まだ確立されていない [11][12]。

### 1.2 Problem: The Integration Gap

劣化予測に必要な3種の情報 ― 画像由来の損傷状態、SCADA由来の荷重履歴、物理モデルによる荷重較正 ― は独立に発展してきた。統合の主要な障壁は:

1. **データの非同一性**: 公開画像データセット（DTU等）と公開SCADAデータセット（Penmanshiel等）は異なるタービン・異なるサイトであり、同一タービンの同時期データは一般に非公開
2. **I/Oの不整合**: 画像検出の出力（バウンディングボックス、クラス、信頼度）とSCADA指標の出力（月次統計量）は粒度・形式が異なる
3. **重みの根拠不在**: 画像スコアと荷重スコアを統合する際の重み（α, β）に、データ駆動の根拠が存在しない

### 1.3 Objective and Scope

本研究の目的は、(1) Paper 1・Paper 2 の成果を接続する統合パイプラインのアーキテクチャとI/O仕様を設計し、(2) 合成データで動作を確認し、(3) 同一タービンでの真の統合研究に必要なデータ要件と残存ギャップを明確化することである。統合予測モデルの性能実証は対象外（予備研究）である。

---

## 2. Related Work

本節では、統合パイプライン設計の背景として、各モダリティの研究動向と統合の現状を整理し、本研究が対処するギャップを特定する。

### 2.1 Single-Modality Approaches and Their Limits

**SCADA**: Tautz-Weinert & Watson (2017) [7] のレビュー以降、SCADAベースの状態監視は急速に発展している。Pandit et al. (2023) [9] はSCADAデータを用いた状態監視・性能監視の最新動向を概観し、Stetco et al. (2019) [13] は機械学習手法を体系的に分類・比較した。Dao et al. (2018) [14] はSCADA信号の組み合わせによるコンポーネント故障診断を実証した。しかし、SCADAデータは10分平均という時間粒度のため故障の二次的影響を捉えるに留まり、機械系・電気系故障の根本原因を直接弁別することは困難であることが指摘されている [9]。

**画像**: Shihavuddin et al. (2019) [3] 以降、ドローン画像×深層学習によるブレード損傷検出は急速に進歩し、Gohar et al. (2025) [15] が最新動向を整理している。Liu et al. (2024) [16] はアテンション機構による軽量検出ネットワークを提案した。しかし、検出結果を運転データと統合してリスク評価に接続する枠組みは提示されていない。

**包括的レビュー**: Tchakoua et al. (2014) [10]、Memari et al. (2024) [11]、García Márquez & Peco Chacón (2020) [12] はいずれも、単一モダリティの限界と複数情報源の統合の必要性を示唆しているが、画像・SCADA・物理モデルを具体的なI/O仕様で接続する設計論は提示していない。

### 2.2 Multi-Modal Fusion and Digital Twin

マルチモーダル融合研究は主にドライブトレインに集中している。Yang et al. (2013) [17] はSCADAの複数パラメータ結合による異常検出を実証し、Castellani et al. (2024) [18] はSCADAとCMS振動データの融合でギアボックス故障を検出した。Maldonado-Correa et al. (2020) [19] はSCADAデータに基づくAIベース状態監視手法を体系的にレビューしつつ、公開データの不足を障壁として指摘した。いずれもブレード劣化に対する画像・SCADA・物理モデルの3モダリティ融合は検討していない。

ブレード LEE に特化した先行研究として、Law & Koutsos (2020) [27] は SCADA 由来の blade tip speed と気象データ由来の rainfall rate を droplet impact 物理（kinetic energy / impact force / water-hammer pressure / average rain erosion stress の 4 種類の Erosion Severity Indicators, ESI 1-4）を介して結合し、18 のオペレーショナル wind farms（UK）における LEE 発症と severity の予測を試みた。ESI は気象・運転情報の 2 モダリティを物理ベースで統合する先行例であり、本研究と方向性を共有する一方、画像由来の損傷状態は組み込まれていない。ただし、本パイプラインの3モダリティは画像・SCADA・空力シミュレーションであり、気象データは現状の入力に含まれない。したがって本パイプラインは Law & Koutsos の2モダリティに画像を加えたものではなく、共通するのは SCADA だけである。Law & Koutsos の ESI が翼端速度と降雨から表面損傷（LEE）を説明するのに対し、本パイプラインの Module B は翼根の構造疲労の指標（DEL）を扱う点でも異なる（両者の関係は §6.2 で未解決のギャップとして扱う）。気象入力を将来加えれば、ESI のような物理ベースの予測子と画像で観測した表面損傷とを照合できる可能性がある（§6.3 Table 6 の気象記録）。

なお、Pryor et al. (2022) [28] は ESI 系手法の入力となる気象観測自体の不確実性を体系的に整理しており、(a) Marshall-Palmer や Best DSD の標準近似が実観測 DSD（特に D > 0.5 mm の大粒径領域）を十分に表現しないこと、(b) RR と hub-height 風速の同時分布が地点間で桁レベルで変動すること、(c) 運動エネルギ評価には ideally 1-min 分解能の DSD/RR サンプリングが必要であることを推奨事項として挙げている。これらは Law & Koutsos の物理ベース ESI を実 wind farm に適用する際の前処理仕様に対する制約条件であり、本パイプラインの将来拡張（気象記録の取り扱い、Module B の入力前処理）における設計指針として位置づけられる。

デジタルツインの領域では、Kandemir et al. (2024) [20] が物理駆動型・データ駆動型・ハイブリッド型を整理し、Branlard et al. (2020) [21] がOpenFASTベースのリアルタイム荷重推定を提示した。Hu et al. (2025) [22] は画像由来の損傷情報をデジタルツインに反映するアプローチを示したが、SCADAとの統合は対象外である。本パイプラインは完全なデジタルツインではなく、その構成要素のI/O仕様と接続設計を整理する予備段階に位置する。

### 2.3 Condition-Based Maintenance Frameworks

CBM/RBIフレームワークは、リスク評価の入力として「状態情報」を必要とする。Nielsen & Sørensen (2011) [23] はベイズ更新による検査計画を、Florian & Sørensen (2017) [24] は疲労損傷と点検コストのトレードオフを、Yeter et al. (2020) [25] はリスク基準保全の枠組みをそれぞれ提案した。しかし、状態情報を複数モダリティから統合する方法論は十分に確立されていない。本パイプラインの統合リスクスコアは、将来的にこれらのCBM/RBI意思決定フレームワークへの入力として機能する可能性がある。

故障モードごとに影響度を一つに定める評価に対して、竹下・飯田 (2026) [30] は、損傷の程度を状態量として扱う方向を示した。同研究は、ブレード損傷を断面曲げ剛性の低下（10〜40%）として NREL 5MW モデルの1枚のブレードに与え、OpenFAST で翼根・タワー基部・ヨーベアリング等の等価疲労荷重を健全時と比べた。根元部・中間部の剛性低下では翼根エッジ方向の正規化 DEL が増え、根元部の剛性低下率 40%・剛性低下領域長さ 10.7 m の条件では、タワー基部横方向曲げモーメントの正規化 DEL の 95 パーセンタイル値（q95）が約 1.14 となった。一方、先端部の剛性低下では顕著な増加は見られず、フラップ方向の増加はエッジ方向より限られた。著者らはこれを踏まえ、点検情報と荷重応答の評価を相補的に組み合わせることを提案している。同研究はシミュレーションで、損傷から荷重への向きを扱っている。また、同研究の対応表では前縁侵食は軽微な損傷の代表例に挙げられ、その区分に対応づけられた剛性低下率 10% 未満は解析条件に含まれない。前縁侵食の程度・進行と本パイプラインの荷重指標との関係は、同研究では検証されていない（§6.2）。

### 2.4 Summary: Research Gap

以上から、以下の3つのギャップが明らかになる:

1. **モダリティ間の分断**: 画像検出、SCADA監視、物理シミュレーションは独立に発展しており、具体的なI/O仕様で接続する設計論が不足している
2. **ブレード特化の融合研究の不在**: 本稿で検討した文献では、マルチモーダル融合研究はドライブトレインを対象とするものが多く、ブレード劣化に対する画像・SCADA・空力シミュレーションの3モダリティ融合は確認できなかった（網羅的な探索に基づく結論ではない）
3. **設計から検証への橋渡し**: デジタルツインやCBMの枠組みは提示されているが、公開データを用いた段階的構築方法論と、真の統合検証に必要なデータ要件の明確化が欠けている

本研究は、これらのギャップに対し、統合パイプラインのアーキテクチャ設計・I/O仕様定義・残存課題の体系的整理を通じて、予備的な貢献を行う。

---

## 3. Component Summary

### 3.1 Image-Based Damage Detection and Risk Scoring (Paper 1)

Paper 1では、DTU公開画像のアノテーション付き301枚にYOLOv8n＋ピラミッドパッチ拡張を適用し、5損傷クラスの検出（test mAP@0.5 = 0.56）と、画像の行帯ごとのリスクスコア（Tip/Mid/Root と仮称）を算出した。既知の制約として、LE;CR検出不能（確信度 0.25 で AP = 0.00。低い確信度でしか出力されず、確信度が低い原因はクラス不均衡だけでは説明しきれない）、chord方向除外、重みはpractitioner-informed priorsである（Paper 1 §3.4）。加えて、部位スコアについて Paper 1 で次の点が確認されている。(i) 予測から計算した Tip > Mid の順位は、同じ式・同じ重みを正解ラベルに当てると逆になる（test で Tip 1.400 < Mid 2.820）。(ii) 予測の Tip スコアの約65%は誤検出に由来する。(iii) Root に対応づけた行にはアノテーションが元から存在しない。(iv) 実装上、部位スコアは確信度を 1.0 として計算されていた。(v) 画像の行帯と実際のスパン位置との対応は1組の画像の目視で確かめただけの仮定で、画像内の上下だけではスパン位置を特定できない（誤検出を減らしてもこの問題は残る）。したがって、現状の部位スコアの順位を実際の損傷分布として Module C に渡すことはできない。

**出力粒度の注記**: DTU画像は単一サイト（Nordtank）の横断的データであり、turbine_id × year_monthの時系列粒度を持たない。Table 2（Module A）の出力スキーマは実機での定期点検データ蓄積後に実現される将来仕様であり、現状は「1時点分」に相当する。

### 3.2 Fatigue Load Estimation Framework (Paper 2)

Paper 2では、NREL 5MWからSenvion MM82への幾何スケーリングと、Penmanshiel公開SCADAの10分値の風速標準偏差を用いたTI直接計測を組み合わせ、月次・年次DEL推定基盤を構築した。DELの対象は翼根フラップ方向曲げモーメントである。統合パイプラインへの出力は月次DEL推定値（kN·m）であり、タービンID × 年月の粒度を持つ。疲労リスクスコア（0–1正規化）は、この月次DELから算出する仕様である（§4.2 Table 3 †4）。Paper 2 の出力ファイル（`phase3_scada/penmanshiel_monthly_del_v2.csv`、2020年・5タービン）の `fatigue_risk_score` 列は、この仕様どおり、同じファイルの全タービン・全月の DEL_est_kNm を min-max 正規化した値である。同じファイルの `wind_proxy_score` 列は、月平均風速とTI中央値をタービンごとに min-max 正規化して w_V・w_TI で重み付けした別の量で、DEL の計算には入らない。<!-- 作業メモ（2026-11-17）: この日の改修まで、出力ファイルは風況ベースの量を `fatigue_risk_score` という名前で出していた（N-9）。改修で `wind_proxy_score` に改名し、`fatigue_risk_score` を DEL の min-max 正規化にした（`penmanshiel_del_perrecord.py`・`phase3_penmanshiel.py`）。DEL の値は変えていない。 -->既知の制約として次がある（詳細はPaper 2）。(i) MM82代理モデルはNREL 5MWの幾何縮小であり、スケーリング検証は実装の内部の一貫性の確認で、実機MM82との照合は行っていない。(ii) DLC 1.2単独での推定である。なお、DELのkN·m値は1 Hz等価DEL（解析時間 540 s）として算出されている（Paper 2 §3.4）。

### 3.3 Physical Calibration via OpenFAST

Module B の風況→DEL変換は、Paper 2 のOpenFASTで作成したDELマトリクス（8V × 5TI、6シード平均）の補間である。Paper 2 では、このマトリクスに風速とTIの線形和を当てた重み w_V/w_TI も求めている（同じ条件：6シード平均・標準Rainflow・切片なしで、NREL 5MW 0.740/0.260、MM82 0.725/0.275）。ただし、この重みは DEL の計算経路には入らない。統合パイプラインの試作（`phase4_fusion/fusion_pipeline.py`）で重みが使われるのは、DEL を使わない予備経路の固定値 0.74/0.26 だけである（§4.3）。統合層のα/β較正は補修記録が必要であり未達（§4.3で詳述）。

---

## 4. Integration Pipeline Design

### 4.1 Architecture Overview

> **注記**: 以下のアーキテクチャ図は設計仕様を表す。同一タービンのデータを用いた統合検証は未実施である。
> 正式版図: `docs/fig_paper3_architecture.png`

```
DATA SOURCES                    PIPELINE MODULES                         OUTPUT
─────────────                   ────────────────                         ──────

                        ┌──────────────────────────────────────┐
  Drone inspection  ──▶ │  Module A: Image Risk Scoring        │
  images (per turbine,  │  ● YOLOv8n detection → 5 classes     │
  per inspection date)  │  ● Row-band scoring (Tip/Mid/Root*) │
                        │  [STATUS: Implemented — Paper 1]     │
                        │  ● image_risk_total → image_risk_norm│
                        │  [STATUS: prototype, synthetic input]│
                        └──────────────┬───────────────────────┘
                                       │
                                       │  merge on [turbine_id, year_month]
                                       │  ※ Requires same-turbine data
                                       │    (INNER JOIN; see §4.2 notes)
                                       │
                        ┌──────────────▼───────────────────────┐
  10-min SCADA      ──▶ │  Module B: SCADA Fatigue Estimation  │
  (wind speed, power,   │  ● DEL matrix interpolation (8V×5TI)│
  TI, timestamps)       │    (OpenFAST, Paper 2)               │
                        │  ● Monthly DEL + fatigue_risk_score  │
                        │  [STATUS: Implemented — Paper 2]     │
                        └──────────────┬───────────────────────┘
                                       │
                                       │  weighted fusion
                                       │  α × image_risk_norm + β × fatigue_risk
                                       │
                        ┌──────────────▼───────────────────────┐
  Maintenance records ─▶│  Module C: Integration & Risk        │
  (for future α/β       │  ● Linear fusion (α=β=0.5, default) │
  calibration)          │  ● integrated_risk_norm (0–1)        │
                        │  [STATUS: prototype on synthetic     │
                        │   data; error-input tests in §5]     │
                        └──────────────┬───────────────────────┘
                                       │
                                       ▼
                          Physical Calibration Layer
                          ● DEL matrix: OpenFAST（Paper 2）
                          ● w_V/w_TI: Paper 2で算出。DEL経路では
                            不使用（予備経路の固定値のみ）
                          ● α/β: 未較正（要: 補修記録）
                          [STATUS: α/β NOT YET calibrated]
```

\* Tip/Mid/Root は画像の行帯の仮称で、スパン位置との対応は未検証（§3.1）。`image_risk_total`・`image_risk_norm` は本論文の仕様で、試作（`fusion_pipeline.py`）は合成の部位スコアを入力としてこの仕様を実装している。Paper 1 の出力には適用していない（§4.2 †2、§4.4、§5）。

**Table 1: Current State vs Target State**

| Component | Current State (2026-04) | Target State (with same-turbine data) | Gap |
|---|---|---|---|
| **Module A** | YOLOv8n trained on DTU/Nordtank images; cross-sectional scores only (1 time point); span ranking not consistent with ground-truth labels (Paper 1) | Same-turbine multi-temporal scores (turbine_id × year_month) | Same-turbine inspection images needed |
| **Module B** | DEL matrix for MM82 proxy; Penmanshiel monthly DEL estimated (Paper 2). The prototype connection test used an earlier single-turbine Kaggle series (§5) | DEL estimation for the same turbine as Module A | Same-turbine SCADA needed |
| **Module C** | I/O schema defined; prototype implements the schema and ran on synthetic data (normal cases and error-input tests, §5) | Weighted fusion with calibrated α/β on real data | Maintenance records needed for α/β calibration |
| **Merge point** | Not executed with real data (different turbines in Modules A and B); prototype joins synthetic data on [turbine_id, year_month] | Inner join on [turbine_id, year_month] with matched data | **Critical**: same-turbine data acquisition |
| **Calibration** | DEL matrix from OpenFAST (Paper 2); w_V/w_TI not used in the DEL path; α/β at equal-weight defaults | α/β calibrated via maintenance outcome regression | Maintenance records + sufficient sample size |

### 4.1.1 Design Rationale: Why a Linear Modular Pipeline?

本パイプラインは、Module A → B → C の線形モジュール構成と決定レベル融合（decision-level fusion）を採用している。この設計選択の根拠を以下に述べる。

代替案として、(1) 早期融合（early fusion: 画像特徴量とSCADA特徴量を連結して単一モデルに入力）、(2) エンドツーエンド深層学習（画像とSCADAを同時に入力するマルチモーダルネットワーク）が考えられる。しかし、本研究では以下の理由からモジュール型の線形パイプラインを選択した。第一に、**O&M実務者にとっての解釈可能性**: 各モジュールの中間出力（画像リスクスコア、疲労リスクスコア）が個別に解釈可能であることは、風車技術者による結果の検証と信頼性判断に不可欠である。第二に、**段階的開発のためのモジュール性**: 画像データのみが利用可能な場合はModule A単独で、SCADAデータのみの場合はModule B単独で動作する縮退モード（degraded mode）が可能である。第三に、**公開データの制約への適応**: 現状では画像とSCADAが異なるタービンであり、各モジュールを独立に開発・検証してからI/O仕様で接続する方が、段階的な研究進展に適している。将来、同一タービンの大規模データが利用可能になった段階で、特徴量レベル融合やエンドツーエンド手法との性能比較が研究課題となる。

### 4.2 I/O Specification

**Table 2: Module A Output Schema**

| Column | Type | Source | Description |
|---|---|---|---|
| turbine_id | str | Inspection record | タービン識別子 |
| year_month | str (YYYY-MM) | Inspection date | 年月 †1 |
| tip_score | float | Paper 1 §3.4 | Tip領域リスクスコア（部位重み適用済み） |
| mid_score | float | Paper 1 §3.4 | Mid領域リスクスコア（部位重み適用済み） |
| root_score | float | Paper 1 §3.4 | Root領域リスクスコア（部位重み適用済み） |
| image_risk_total | float | 合計 | tip + mid + root †2 |
| image_risk_norm | float | 0–1正規化 | image_risk_total の全タービン・全年月横断の min-max 正規化 †3 |

> †1 **将来仕様**: 現状のPaper 1はDTU横断的画像データから単一時点のスコアのみを生成する。`year_month`カラムによる時系列は、同一タービンに対する定期点検データの蓄積後に実現される将来仕様である。結合キーに年を含めるのは、複数年のデータで同じ月が衝突しないためである。試作（`fusion_pipeline.py`）も `[turbine_id, year_month]` をキーにしている。試作の年（2018）は、Module B の試作入力の元データの収録年に合わせた、合成データ上のラベルである。
>
> †2 **部位重みの扱い**: Paper 1 §3.4 の部位スコアは、部位重み（Tip:Mid:Root = 3:2:1、practitioner-informed priors）を掛けた後の値である。合成では追加の重みを掛けない。試作もこの合計（tip + mid + root）を実装している（試作の Module A は合成値で、Paper 1 の出力ではない）。部位重みのデータ駆動の較正は未実施である。
>
> †3 **尺度の整合**: Paper 1 の部位スコアは検出数・画像数に依存する累積値で上限が無い。一方、`fatigue_risk_score` は 0–1 に正規化されている。α・βの意味が尺度に左右されないよう、画像側も同じ範囲で正規化してから統合する（正規化の方法は Table 3 †4 と同じ min-max を暫定とする）。試作も画像側を min-max 正規化してから統合している（合成データの `image_risk_total` は 0.40–2.61）。

**Table 3: Module B Output Schema**

| Column | Type | Source | Description |
|---|---|---|---|
| turbine_id | str | SCADA record | タービン識別子 |
| year_month | str (YYYY-MM) | SCADA timestamp | 年月 |
| DEL_est_kNm | float | Paper 2 §3.7 | 月次DEL推定値（kN·m、翼根フラップ方向） |
| fatigue_risk_score | float | 0–1正規化 | DELの全タービン横断正規化 †4 |

> †4 **正規化方法**: `fatigue_risk_score` はmin-max正規化を採用する（全タービン・全年月の DEL_est_kNm の最小値を0、最大値を1にスケーリング）。min-max 正規化の結果は、DEL の kN·m 値の全体に共通の倍率を掛けても変わらない。Paper 2 の出力ファイル（`penmanshiel_monthly_del_v2.csv`、2020年・5タービン・60タービン月）の `fatigue_risk_score` 列は、この式で算出している。同じファイルの `wind_proxy_score` 列（月平均風速とTI中央値のタービン内 min-max 正規化値を w_V・w_TI で重み付けした量。`penmanshiel_del_perrecord.py`）は別の量で、DEL の大小と順序が一致しない月がある（例：T01 2020年の5月と10月。60タービン月での DEL との Spearman 順位相関は 0.94）。統合の入力には `fatigue_risk_score` を使う。この正規化は同一サイト内のタービン間相対比較を前提としており、異なるサイト間での比較にはサイト固有のスケーリングファクターが必要となる。パーセンタイル正規化やZスコア正規化は将来の代替案として検討対象である。

**Table 4: Module C Output Schema**

| Column | Type | Description |
|---|---|---|
| turbine_id | str | タービン識別子 |
| year_month | str (YYYY-MM) | 年月 |
| integrated_risk | float | α × image_risk_norm + β × fatigue_risk_score |
| integrated_risk_norm | float | 0–1正規化済み統合リスク（相対的な優先度の指標。§4.3） |

**マージ仕様**: Module AとModule Bの結合はinner joinを使用する（結合キー: `[turbine_id, year_month]`）。inner joinの選択により、画像データまたはSCADAデータの一方が欠損している月は出力から除外される。これは、統合リスクスコアが両モダリティの情報を反映することを保証するための設計判断である。画像データのみ、またはSCADAデータのみが利用可能な月に対しては、Module A単独スコアまたはModule B単独スコアを参考値として出力する縮退モード（degraded mode）を将来的に実装予定である。欠損月のimputationは現時点では行わない（欠損パターンが実データで把握されるまでimputation戦略の選択は保留する）。

### 4.3 Fusion Logic and Weight Design

統合リスクスコアは以下の線形結合で算出する:

```
integrated_risk = α × image_risk_norm + β × fatigue_risk_score
```

**「リスク」の定義**: 本論文の統合リスクスコアは、特定の事象（例：補修が必要になる、損傷が一定の段階へ進む）が特定の期間内に起きる確率ではない。同じ年月の画像スコアと荷重指標の水準を同じ尺度にそろえて重み付けした、タービン間・年月間の相対的な優先度の指標である（本定義は暫定）。確率としての解釈には、補修実績などの事象データとの較正が要る。

**水準モデルと変化量モデルの区別**: 上の式（同じ年月の水準の線形和）は優先度を表示するための指標である。一方、§6.3・§7.2 の検証構想は、点検と点検の間の画像スコアの変化量と、同じ期間の累積荷重とを補修実績と照合するもので、別のモデルである。後者には、点検日で区切った区間ごとに荷重を集約する層（区間集約）が必要で、現行のI/O仕様には含まれていない。Module B の月次 DEL は10分 DEL の算術平均（Paper 2 §3.7）であり、一般に平均の m 乗と m 乗の平均は一致しないため、月次 DEL から損傷等価の区間集約量は復元できない。区間集約の入力には、10分値の DEL、または各月の損傷和 Σ N_eq,j DEL_j^m と対応する時間・サイクル数を保持する必要がある。また、区間の長さで正規化した「区間等価荷重」と、正規化しない「累積損傷」とは別の量として区別する（どちらを用いるか、集約の式は未定）。水準モデルと変化量モデルのどちらが補修実績をよく説明するかは、同一タービンのデータを取得した後に比べる対象である（仮説）。

| Parameter | 現状値 | 根拠 | 将来の改善方向 |
|---|---|---|---|
| α (image weight) | 0.5 | 等重み（暫定） | 補修記録との照合で較正 |
| β (fatigue weight) | 0.5 | 等重み（暫定） | 同上 |

等重みは暫定設定であり、改善方向として (1) expert elicitation、(2) 補修記録との回帰分析（data-driven）、(3) AEP損失モデルとの接続（physics-informed, cf. [4]）がある。

**w_V/w_TI と α/β の区別**

本パイプラインには2層の重みが存在する。

| Parameter | Layer | Scope | Status |
|---|---|---|---|
| w_V, w_TI | Module B（DEL を使わない予備経路のみ） | DELマトリクスにおける風速とTIの相対寄与 | Paper 2で算出（同じ条件で NREL 5MW 0.740/0.260、MM82 0.725/0.275）。DEL の計算経路（マトリクスの補間）では使わない。試作の予備経路は固定値 0.74/0.26。Paper 2 の出力ファイルの風況ベースの列（Table 3 †4）は 0.725/0.275 |
| α, β | Module C（統合層） | 画像リスクスコアと疲労リスクスコアの統合重み | 未較正（等重み α=β=0.5） |

w_V/w_TIは同一物理量（風況パラメータ）間の相対重要度であり、OpenFASTシミュレーション結果から回帰的に求められた。ただし Module B の主経路はDELマトリクスの補間であり、w_V/w_TI はその経路に入らない。w_V/w_TI が使われるのは、(a) DEL を推定できない場合に、月ごとの定格風速超えの時間とTIの正規化値を重み付けして疲労リスクスコアの代わりとする試作の予備経路と、(b) Paper 2 の出力ファイルにある風況ベースの列（Table 3 †4）の2か所で、どちらも主経路のDELには入らない。一方、α/βは異種情報（画像 vs 荷重）間の相対重要度であり、較正には補修記録との照合が必要となる。この非対称性が、統合パイプラインの主要な未解決課題である。

### 4.4 Implementation Status

| Component | Status | Script | Notes |
|---|---|---|---|
| Module A: Image scoring | Paper 1で完了 | `phase1_image_risk_score/` | DTUデータのみ |
| Module B: DEL estimation | Paper 2で完了 | `phase3_scada/`, `phase5_openfast_shm/` | Penmanshielのみ |
| Module C: Fusion pipeline | 試作（§4.2・§4.3 の仕様を実装） | `phase4_fusion/fusion_pipeline.py` | 合成データで動作確認。結合キーは `[turbine_id, year_month]`、画像側は合計と min-max 正規化。正常系に加えて、壊す入力（キーの重複・片側に無い年月やID・複数年・欠損・列の欠落など）の試験を実施（§5）。実データの入力は未接続 |
| α/β calibration | **未着手** | — | 補修記録が必要 |
| Same-turbine validation | **未着手** | — | 同一タービンデータが必要 |

---

## 5. I/O Connection Test (Synthetic Data)

同一タービンのデータが存在しないため、試作（`phase4_fusion/fusion_pipeline.py`）で合成データによるI/O接続テストを実施した。試作は §4.2・§4.3 の仕様（結合キー `[turbine_id, year_month]`、`image_risk_total` と `image_risk_norm`、DEL の min-max 正規化、線形結合）を実装している。年（2018）は Module B の試作入力の元データの収録年に合わせた、合成データ上のラベルである。入力は次のとおりである。

- **Module A**: 5タービン × 12ヶ月の合成リスクスコア（seed=42）。各月の部位スコアは、季節項 0.3 sin((month − 3)π/6) + 0.5 に部位ごとの係数を掛けた値を平均とする正規乱数である。季節項を入れているため、純粋な乱数ではない。3つの部位スコアの合計を `image_risk_total`（0.40–2.61）、その min-max 正規化を `image_risk_norm` とした。
- **Module B**: Paper 2 の Penmanshiel/MM82 の出力ではなく、初期段階の公開 SCADA（Kaggle 公開の1台分・12ヶ月）の月平均風速とTIから、NREL 5MW の DEL マトリクス（6シード平均。TI の格子を 0.02 まで延長した版）の補間で求めた月次 DEL である。このTIは、Paper 2 で乱流の推定値ではない可能性を指摘したビン法の値（約0.03–0.04）である。この1台分の系列を5タービンに複製し、タービンごとに一様乱数（DEL に 0.85–1.15 倍）を掛け、全体で 0–1 に正規化して `fatigue_risk_score` とした。
- **Module C**: 等重み（α = β = 0.5）。

**Table 5: Pipeline Integration Test Results (Synthetic Data)**

| Test Item | Result | Pass/Fail |
|---|---|---|
| **型整合性**: 出力の列と型が Table 2〜4 と一致 | 13列。turbine_id・year_month は str、ほかは float | Pass |
| **マージ正常動作**: inner join on [turbine_id, year_month] | 60行入力 → 60行出力（行数保存） | Pass |
| **NULL処理**: マージ後の欠損値 | 欠損値なし（合成データのため） | Pass |
| **出力範囲**: image_risk_norm・fatigue_risk_score・integrated_risk_norm の値域 | [0, 1]。min-max 正規化のため定義上この範囲になり、計算が実行されたことの確認にとどまる | Pass |
| **式の照合**: 合計・3種類の min-max 正規化・重み付き和（α=β=0.5 と α=0.9・β=0.1） | 実装とは別に書いた再計算と差 1e-12 以内で一致。手計算の例（α=0.75・β=0.25）とも一致 | Pass |
| **欠損月**: 一方のモジュールに無い月（2か月分を片側から除く） | 50行出力（10行を除外）、欠損値なし | Pass |
| **キーの重複**: 同じ [turbine_id, year_month] が複数行（画像側・SCADA側） | エラーで停止 | Pass |
| **タービンIDの不一致**: 一方にしか無いID | 共通の4台分の48行だけを出力、欠損値なし | Pass |
| **複数年**: 同じ月が異なる年に出る入力（2年分・各60行） | 120行出力。同じ年どうしだけが結合 | Pass |
| **正規化できない入力（正規化の関数）**: 全て同じ値、1行だけ、行が無い、欠損、無限大、桁あふれする大きさの値、数値でない列 | エラーで停止（0 や欠損値を黙って返さない）。Penmanshiel 側の出力（Table 3 †4）も同じ関数を通る | Pass |
| **正規化できない入力（各モジュールの入力）**: Module A の入力が1行だけ、主経路の入力ファイルの DEL が全て 0 | エラーで停止 | Pass |
| **主経路の元の入力が同値・1行**: 入力ファイルの DEL が全て同じ正の値（500）、または1行だけ | 停止しない（60行・5行を出力）。主経路は5タービンへの複製と乱数の後に正規化するため、値が散って正規化が通る | 設計どおり（試作の複製による。実データの経路には当てはまらない） |
| **値の検査**: 負・欠損・無限大・数値でない部位スコアや DEL、0–1 の外にある正規化済みの入力、負・非有限の α・β、α＋β＝0 | エラーで停止 | Pass |
| **キーの検査**: タービンIDの欠損・空文字・前後の空白・文字列でない値、YYYY-MM でない年月（"2018-1"、末尾の改行、pandas の Period 型）、整数でない月 | エラーで停止（値を黙って直さない）。IDの大文字と小文字は同一視せず、結合しない | Pass |
| **形式の誤り**: 必要な列の欠落、共通の年月が無い | エラーで停止 | Pass |
| **予備経路**: DELの入力ファイルが無く、予備の入力（試験専用のファイル）がある場合 | 60行出力。DELは欠損、疲労スコアは実装とは別に書いた再計算と一致。経路の表示は「予備経路」で、図の横軸も DEL の正規化とは表示しない | Pass |
| **完全合成の経路**: どちらの入力ファイルも無い場合 | 60行出力。経路の表示は「完全合成」で予備経路と区別できる。スコアは全行の min-max 正規化で 0–1 | Pass |

> **補足**: 画像側は合成値、疲労側は1台分の月次系列を複製して乱数を掛けたもので、60行は独立な60観測ではない。したがって両スコアの相関値は、変数間の関係や予測性能の証拠にならないため、本論文では報告しない。

<!-- 旧版（v5.9 まで）の記載と再計算の記録（2026-11-16 全文点検 N-1・一覧1 #7）：
旧版は Table 5 に出力範囲 min=0.12・max=0.89、補足に Pearson r = 0.256・Spearman r = 0.212 を記載していた。
r = 0.256（p = 0.048）・Spearman 0.212（p = 0.104）は、重みを較正する前の予備経路（Kaggle 由来の定格風速超えの時間とビン法TIの等重み 0.5/0.5）での古い実行の値で、小数3桁まで再現した。現行コードでは主経路（Phase 3b）r = −0.412、予備経路（0.74/0.26）r = −0.176、完全合成 r = +0.192。
min 0.12・max 0.89 はどの経路でも再現しない（integrated_risk は 0.16–0.87、integrated_risk_norm は定義上 0–1）。
再計算：tools/reference_audit/scripts_2026-11-16/c4_fusion_rerun.py、記録：tools/reference_audit/paper123_review_2026-11-16.md
2026-11-17 の改修（試作を §4.2・§4.3 の仕様に合わせた）後の主経路では、image_risk_norm と fatigue_risk_score の間で Pearson r = −0.430・Spearman −0.456、integrated_risk は 0.11–0.88（いずれも合成データ。本文には載せない）。部位スコア・DEL の値は改修の前後で同じ。c4_fusion_rerun.py は改修前の列名（month・image_risk_composite）を前提にしており、改修後のコードには使えない。
改修後の照合：tools/reference_audit/scripts_2026-11-16/n10_rerun_check.py、壊す入力の試験：同 n10_fusion_break_tests.py（108件中108件通過、2026-11-17。Codex レビュー2回の指摘を受けて、入力の検査と試験を足した版。2回目の指摘への修正＝小さい整数型の桁あふれ・複素数の拒否は Codex 未確認）
疲労側の経路（主経路・予備経路・完全合成）は、出力の表の属性（attrs["fatigue_path"]）と図・コンソールの表示に出る。出力 CSV の列は Table 2〜4 のままで、経路の列は持たない。 -->


本テストの意義は「I/Oスキーマの整合性」と「マージ・正規化・統合のロジックの動作」の確認に限定される。欠損月・キーの重複・IDの不一致・複数年・正規化できない入力・範囲外の値・形式の違うキー・実数でない数値型は、合成データを加工した入力で試した（`tools/reference_audit/scripts_2026-11-16/n10_fusion_break_tests.py`。108件の試験をすべて通過、2026-11-17）。受け付ける数値は実数の整数型・浮動小数型で、計算は浮動小数にそろえてから行う。「全て同じ値・1行だけで停止する」のは正規化の対象についてであり、主経路の元の入力ファイルには当てはまらない（Table 5）。これらは合成データでの試験であり、実データで起きる欠損や不整合のパターンは確認していない。実データによる統合検証は、同一タービンのデータ取得後に初めて可能となる。

---

## 6. Gap Analysis

### 6.1 What Has Been Achieved

| Component | Achievement | Evidence |
|---|---|---|
| 画像損傷検出 | 自動検出 + 画像の行帯ごとのリスクスコア（Tip/Mid/Root と仮称。スパン位置との対応は未検証） | Paper 1: test mAP@0.5 = 0.56 |
| 疲労荷重推定 | MM82 DELマトリクス + サイト月次DEL | Paper 2: 240 MM82 cases（8V × 5TI × 6シード）。スケーリング検証は内部の一貫性の確認 |
| I/O仕様 | 統合パイプラインのI/O仕様定義 + 試作での合成データによる接続テスト | Phase 4: 合成データでのデータフローの動作確認（正常系と壊す入力の試験） |
| データ要件 | 真の統合に必要な条件の明確化 | 本論文 §6.3 |

### 6.2 What Remains Unresolved

| Gap | Description | Severity |
|---|---|---|
| **同一タービンデータの不在** | 画像とSCADAが異なるタービン。統合検証が不可能 | **Critical** |
| **α/β重みの根拠不在** | 等重みは暫定。補修記録による較正が必要 | High |
| **荷重指標と表面損傷をつなぐ機序の未確立** | Module B の DEL は翼根フラップ方向曲げの構造疲労の指標である。一方、Module A が検出する前縁エロージョン等の表面損傷について、本論文が引く文献が挙げる駆動要因は、翼端速度と降雨・大気中の粒子である [27][28]。翼根の DEL が表面損傷の進行を説明する理由は示されておらず、両者の関係は検証すべき仮説である。なお、構造的な剛性低下を与えたシミュレーション [30] のモデル・解析条件では、局所的な剛性低下に対する翼根フラップ方向の DEL の変化は、エッジ方向より限られた。ただし、この結果は Module B の損傷検出の感度を検証したものではない | High |
| **部位スコアの妥当性** | Paper 1 の予測の部位順位（Tip > Mid）は正解ラベルでは逆で、予測 Tip の多くが誤検出に由来する。Root に対応づけた行にはアノテーションが無い | High |
| **LE;CR検出不能** | Paper 1で亀裂が検出不能。統合スコアから亀裂リスクが欠落 | High |
| **chord方向の欠如** | 前縁/後縁の区別なし。エロージョンリスクの精密化に必要 | Medium |
| **月次粒度の粗さ** | 短期イベント（暴風、急激な劣化）を捉えられない | Medium |
| **Cp_max増加の原因不明** | 劣化なしの証拠か、交絡因子か判別不能 | Medium |
| **代理モデルの応答の不確実性** | MM82 代理モデルは NREL 5MW の翼型を使った幾何縮小で、実機との照合が未実施。翼型・構造・制御の近似は DEL の絶対値だけでなく V・TI への依存の形にも影響しうる（Paper 2） | Medium（条件ごとに違う誤差はタービン・月の順位にも残りうる。統合スコアへの影響は未評価） |

**ギャップ間の依存関係**: 上記のギャップは独立ではなく、以下の依存構造を持つ。

- 「同一タービンデータの不在」は他のすべてのギャップの前提条件（root dependency）である。データ取得なしにα/β較正もLE;CR検出の実機検証も不可能
- 「α/β重みの根拠不在」は「同一タービンデータ」+「補修記録」に依存する（sequential dependency）
- 「荷重指標と表面損傷をつなぐ機序の未確立」は、同一タービンの点検画像の時系列と荷重履歴が揃って初めて検証できる（sequential dependency）。検証の結果、関係が見られなければ、Module B の役割は表面損傷の説明ではなく構造疲労の別系統の指標として位置づけ直すことになる。また、表面損傷の駆動要因として文献が挙げる量（翼端速度・降雨）は現状の入力に無い。Law & Koutsos [27] は翼端速度を SCADA から、降雨を気象記録から得ており、本パイプラインでも降雨には気象記録の取得（§6.3）が前提となる
- 「部位スコアの妥当性」は、Module A の検出性能（誤検出・LE;CR）と、行と部位の対応づけの根拠に依存する。画像データの改善で並行して対処できる
- 「LE;CR検出不能」と「chord方向の欠如」は互いに独立であり、それぞれ画像データ・モデル改善で並行して対処可能（independent）
- 「月次粒度の粗さ」は同一タービンデータの取得により部分的に解消される可能性がある（SCADAの10分値は既に利用可能であり、画像の頻度が月次以上になれば粒度が改善する）が、短期イベントの画像捕捉には別途対策が必要
- 「Cp_max増加の原因不明」と「代理モデルの応答の不確実性」は、同一タービンデータの取得とは独立に、追加分析（気象記録照合、代理モデルの応答と SCADA 実測との照合、翼型データ入手）で対処する性質の課題である<!-- 作業メモ（v5.11・2026-11-17、N-4 の出し直し）: v5.10 の表にあった行「DEL の定義の共通倍率」（Paper 2 の DEL の kN·m 値が通常の 1 Hz 等価 DEL の約1.86倍となる正規化で算出されていた件。Severity Low）は、Paper 2 v10.6 で抽出スクリプトの正規化を 1 Hz 等価（N_eq = 1 Hz × 540 s）に直して値を出し直したため、表と依存関係の文から外した。§3.2 の (iii) も同じ理由で定義の説明に置き換えた。 -->

上記のうち、修士研究における first-order bottleneck は「同一タービンデータの不在」と「α/β重みの根拠不在」の2点である。前者はデータ取得（§7.1）で解消するが、後者は補修記録の質と量に依存し、サンプルサイズが小さい場合には回帰的較正が統計的に不安定になる可能性がある。この2点が解消されない限り、他のギャップ（LE;CR、chord方向等）を改善しても統合スコアの妥当性を主張できない。

### 6.3 Data Requirements for True Integration

同一タービンでの真の統合研究には、以下のデータが最低限必要である:

**Table 6: Required Data for True Integration**

| Data Type | Required Content | Minimum Scale | Priority |
|---|---|---|---|
| **点検画像** | 同一タービンの複数時点のドローン画像、ブレードID付き | 動作の最小：1タービン × 2時点。統計的な比較：独立な複数タービン × 各2時点以上（必要数は未定） | **必須** |
| **SCADA** | 同一タービンの10分値、風速標準偏差含む | 同期間（≥1年） | **必須** |
| **補修履歴** | 補修箇所、日時、損傷タイプ、補修種別 | 同一タービン | **必須** |
| **気象記録** | サイト近傍の気象データ（風況正規化用、DSD/RR 情報があれば望ましい [28]） | 同期間（≥1年） | 推奨（LEE 主軸の研究では準必須） |
| **故障/停止記録** | 計画停止/非計画停止の時刻・原因 | 同期間 | 推奨 |
| **翼型データ** | 対象機種のブレード翼型ポーラー | — | 理想的 |

**最小データ要件は、目的によって2段階に分かれる**:
- **パイプラインを動かす最小**：1タービン × 2時点の点検画像 + 同期間のSCADA + 補修履歴。画像スコアの変化量を出すには2時点が要る。この規模では「画像スコア変化量・荷重累積量・補修実績」を並べた事例研究（記述的な照合）ができるが、統合指標が単独指標より説明力が高いことを統計的に示すことはできない
- **説明力を統計的に比べる設計**：独立な複数タービンと、それぞれの点検時点・補修事例が要る。同じ風車の複数の画像・複数のブレード・複数の部位は、互いに独立な標本ではない。必要なタービン数・事例数は、効果の大きさと補修事例の数に依存するため本論文では定めず、取得できるデータの規模を見て事前に定める

---

## 7. Research Roadmap

### 7.1 Short-Term: Same-Turbine Data Acquisition

**目標**: 同一タービンの点検画像・SCADA・補修履歴を確保する

本研究シリーズは公開データで完結させることを基本方針とする。運用者が保有する実務データ（点検記録・補修履歴等）は、提供元の許可・匿名化・研究上の必要性がすべて揃う場合に限り、補助的な検証に用いる。ただし、同一タービンの点検画像・SCADA・補修履歴の組が公開されている例は、本稿で検討したデータセットでは確認できなかった（網羅的な探索に基づく結論ではない）。公開データだけでは §6.3 の要件を満たせない可能性があり、その場合は §6.3 の最小要件に届かない部分を限界として明記する。

| Action | Timeline | Feasibility |
|---|---|---|
| 公開データセットの探索と新規リリース監視（同一タービンの点検画像・SCADA・補修履歴の組） | 継続 | Zenodo, OpenFAST community 等 |
| 学術データ共有プログラムの探索 | 0–6ヶ月 | DTU, Strathclyde, ORE Catapult等 |
| 実務データによる補助検証の可否の確認 | 必要が生じた時点 | 許可・匿名化・必要性が揃う場合に限る |

### 7.1.1 Gap Resolution Priority After Data Acquisition

同一タービンデータ取得（first-order bottleneck解消）後の残存ギャップに対する推奨解決順序:

1. **α/β較正**（最優先）: 補修記録との回帰分析による統合重みの較正。これなしに統合スコアの妥当性は主張不可。M4フェーズに対応
2. **LE;CR検出改善**（高優先）: 確信度が低い原因の切り分け（Paper 1 では、LE;CR は低い確信度でしか出力されず、クラス不均衡だけでは説明しきれない反例が2つ見つかっている）と、その結果に応じた対策（focal loss、minority oversampling、追加データ等）による亀裂検出能力の獲得。α/β較正と並行して実施可能
3. **chord方向の追加**（中優先）: LE/TE弁別の実現。LE;CR改善と並行可能だが、画像品質とブレード形状への依存が大きく、データ取得後に実現可能性を再評価する
4. **月次粒度の改善**（低優先）: 点検頻度の増加またはイベント駆動型点検との組み合わせ。α/β較正の結果、月次粒度で十分な説明力が得られるかにより必要性が変わる
5. **Cp_max原因特定・翼型精度向上**（低優先）: 気象記録照合、翼型データ入手。独立に進行可能。統合スコアへの寄与の大きさは未評価で（§6.2）、「低優先」は研究上の実施順序を指し、影響が小さいことを意味しない

### 7.2 Medium-Term: Master's Research Design

**修士テーマ候補**: 「風車ブレードの表面損傷スコアと運転荷重指標を用いた補修優先順位・劣化進行リスク評価」

| Phase | Content | 依存 |
|---|---|---|
| M1 | 同一タービンデータの取得・品質評価 | §7.1の成果 |
| M2 | 画像損傷スコアの定義・算出（Paper 1手法の実機適用） | M1 |
| M3 | DEL/荷重指標の推定（Paper 2手法の実機適用） | M1 |
| M4 | 劣化進行リスクスコアの設計（α/β較正含む） | M2, M3 + 補修記録 |
| M5 | 補修要否・点検優先順位との整合性評価 | M4 |

**最小成功ライン（Minimum Viable Thesis）**

修士研究として成立する最小条件は、取得できるデータの規模によって2段階に分ける（§6.3）:

- **データ（最小）**: 1タービン × 2時点以上の点検画像 + 同期間SCADA（≥1年）+ 補修履歴
- **検証（最小）**: 画像リスクスコアの変化量、荷重累積量、補修実績（補修の有無または損傷進行度）を並べた事例研究。この規模では、統合指標と単独指標の説明力の優劣を統計的に示すことはできない
- **検証（統計的な比較に進む条件）**: 独立な複数タービンと補修事例が揃う場合に、画像リスクスコアの変化量と荷重累積量の組み合わせ（§4.3 の変化量モデル）と、いずれかの単独指標とで、補修実績の説明力を比べる。必要なタービン数・事例数はデータの規模を見て事前に定める
- **成果物**: 統合リスクスコアの定義、（統計的な比較に進めた場合）α/β較正結果と単独指標との比較評価

単独指標で十分に説明できるという結果も、それ自体が有意義な知見である。統合が単独指標を上回らない場合、その結果は統合の付加価値の限界を画定する境界条件として意味を持つ。

### 7.3 Long-Term: Toward Predictive Degradation Modeling

**博士テーマ候補**: 「風車ブレードの表面損傷・運転荷重履歴・空力応答を統合した劣化進行予測モデルの構築」

修士からの発展として、経年データ（≥3年の同一タービン追跡）の導入による劣化進行速度モデル、空力性能低下（AEP損失）への接続、および因果推論的アプローチの検討が考えられる。

将来の点検体制として、2Dスクリーニング（フリート全体の損傷候補抽出）→ 3D精密検査（候補ブレードの損傷定量化）の2段階構造が想定される。この構造では、2D検出のRecall（再現率。見逃し率は 1 − Recall）が劣化予測パイプライン全体のボトルネックとなる——2D段階で見逃された損傷は3D精密検査にも劣化予測モデルにも到達しない。本パイプラインのModule Aは、この2段階構造の第1段階として位置づけられ、Recall向上が最優先の改善課題となる。3D精密検査で得られる損傷の面積・深さ・体積は、Module Cの統合リスクスコアの精度を大幅に向上させる可能性があるが、フリート規模での3Dデータ管理コストとの兼ね合いが実用上の制約となる。

また、現場技術者への伝達手段として、パイプラインの予測出力（部位別リスクスコア・劣化進行予測）を汎用ブレードの3Dモデルまたは模式図上に描画する可視化レイヤーが将来拡張として考えられる。描画内容がすべてモデル出力に対応する決定論的可視化を基本とする。生成AIによる写実的な損傷画像の生成は、物理的裏付けのない細部まで描き予測確度以上の説得力を与えるリスクがあるため、意思決定用途には採用しない。

---

## 8. Conclusion

本研究は、風車ブレードの劣化予測に向けて、画像損傷スコア・SCADA疲労荷重指標・空力シミュレーション較正を接続する統合パイプラインのアーキテクチャを設計し、残存ギャップとデータ要件を明確化した。

主な成果:

1. **パイプライン設計**: 3モジュールのI/O仕様を定義し、重みパラメータの役割を区別した。Module B の風況→DEL変換は Paper 2 の OpenFAST による DEL マトリクスの補間であり、Paper 2 で求めた w_V/w_TI（同じ条件で NREL 5MW 0.740/0.260、MM82 0.725/0.275）はこの経路には入らず、DEL を使わない経路（試作の予備経路と、Paper 2 の出力ファイルにある風況ベースの列）でのみ使われる。統合層のα/βは等重みデフォルト（α=β=0.5）のまま未較正である。統合リスクスコアは特定事象の確率ではない相対的な優先度の指標として定義し、結合キーは年を含む `[turbine_id, year_month]` とした
2. **ギャップの明確化**: 同一タービンデータの不在、α/β重みの根拠不在、翼根の荷重指標と表面損傷をつなぐ機序の未確立、部位スコアの妥当性、LE;CR検出不能を主要な残存課題として特定した
3. **データ要件の整理**: パイプラインを動かす最小（1タービン × 2時点画像 + SCADA + 補修履歴。事例研究にとどまる）と、統合指標の説明力を統計的に比べるのに要る設計（独立な複数タービンと補修事例）とを分けて整理した
4. **研究ロードマップ**: 修士の最小成功ラインを含む段階的発展計画を提示した

本研究は設計論・ギャップ分析であり、統合予測モデルの性能実証は対象外である。同一タービンの点検画像・SCADA・補修履歴が揃った時点で、本設計図に基づく統合検証が初めて可能になる。そのデータ取得は修士研究の出発点であり、本パイプラインの価値を実証するための必要条件である（十分条件ではなく、α/βの較正、機序の検証、統計的な比較に足る補修事例数も要る）。

---

## References

[1] Paper 1: Wind Turbine Blade Surface Damage Detection and Span-wise Risk Scoring Using Drone Inspection Images with Pyramid Patch Augmentation (本研究シリーズ)
[2] Paper 2: Site-Specific Blade Fatigue Load Estimation via Reference Turbine Scaling and Public SCADA: A Penmanshiel Case Study (本研究シリーズ)
[3] Shihavuddin, A.S.M. et al. (2019): Wind turbine surface damage detection by deep learning aided drone inspection analysis. Energies, 12(4), 676. DOI: 10.3390/en12040676
[4] Malik, T.H. and Bak, C. (2025): Challenges in detecting wind turbine power loss: the effects of blade erosion, turbulence, and time averaging. Wind Energy Science, 10, 227–243. DOI: 10.5194/wes-10-227-2025
[5] Plumley, C. (2022): Penmanshiel Wind Farm Data. Zenodo. DOI: 10.5281/zenodo.5946808
[6] DTU Wind Turbine Inspection Images. Mendeley Data. DOI: 10.17632/hd96prn3nc.2
[7] Tautz-Weinert, J. and Watson, S.J. (2017): Using SCADA data for wind turbine condition monitoring — a review. IET Renewable Power Generation, 11(4), 382–394. DOI: 10.1049/iet-rpg.2016.0248
[8] Hayman, G.J. (2012): MLife Theory Manual for Version 1.00. Technical Report, revised October 19, 2012. National Renewable Energy Laboratory.
[9] Pandit, R. et al. (2023): SCADA data for wind turbine data-driven condition/performance monitoring: A review on state-of-art, challenges and future trends. Wind Engineering, 47(2), 422–441. DOI: 10.1177/0309524X221124031
[10] Tchakoua, P. et al. (2014): Wind Turbine Condition Monitoring: State-of-the-Art Review, New Trends, and Future Challenges. Energies, 7(4), 2595–2630. DOI: 10.3390/en7042595
[11] Memari, M. et al. (2024): Review on the advancements in wind turbine blade inspection: Integrating drone and deep learning technologies for enhanced defect detection. IEEE Access, 12, 33236–33282. DOI: 10.1109/ACCESS.2024.3371493
[12] García Márquez, F.P. and Peco Chacón, A.M. (2020): A review of non-destructive testing on wind turbines blades. Renewable Energy, 161, 998–1010. DOI: 10.1016/j.renene.2020.07.145
[13] Stetco, A. et al. (2019): Machine learning methods for wind turbine condition monitoring: A review. Renewable Energy, 133, 620–635. DOI: 10.1016/j.renene.2018.10.047
[14] Dao, P.B. et al. (2018): Condition monitoring and fault detection in wind turbines based on cointegration analysis of SCADA data. Renewable Energy, 116, 107–122. DOI: 10.1016/j.renene.2017.06.089
[15] Gohar, I. et al. (2025): Review of state-of-the-art surface defect detection on wind turbine blades through aerial imagery: Challenges and recommendations. Engineering Applications of Artificial Intelligence, 144, 109970. DOI: 10.1016/j.engappai.2024.109970
[16] Liu, Y.-H. et al. (2024): Defect detection of the surface of wind turbine blades combining attention mechanism. Advanced Engineering Informatics, 59, 102292. DOI: 10.1016/j.aei.2023.102292
[17] Yang, W. et al. (2013): Wind turbine condition monitoring by the approach of SCADA data analysis. Renewable Energy, 53, 365–376. DOI: 10.1016/j.renene.2012.11.030
[18] Castellani, F. et al. (2024): Wind turbine gearbox condition monitoring through the sequential analysis of industrial SCADA and vibration data. Energy Reports, 12, 750–761. DOI: 10.1016/j.egyr.2024.06.041
[19] Maldonado-Correa, J. et al. (2020): Using SCADA data for wind turbine condition monitoring: A systematic literature review. Energies, 13(12), 3132. DOI: 10.3390/en13123132
[20] Kandemir, E. et al. (2024): Predictive digital twin for wind energy systems: A literature review. Energy Informatics, 7, 68. DOI: 10.1186/s42162-024-00373-9
[21] Branlard, E. et al. (2020): A digital twin based on OpenFAST linearizations for real-time load and fatigue estimation of land-based turbines. Journal of Physics: Conference Series, 1618, 022030. DOI: 10.1088/1742-6596/1618/2/022030
[22] Hu, W. et al. (2025): Digital twin of wind turbine surface damage detection based on deep learning-aided drone inspection. Renewable Energy, 241, 122332. DOI: 10.1016/j.renene.2024.122332
[23] Nielsen, J.S. and Sørensen, J.D. (2011): On risk-based operation and maintenance of offshore wind turbine components. Reliability Engineering & System Safety, 96(1), 218–229. DOI: 10.1016/j.ress.2010.07.007
[24] Florian, M. and Sørensen, J.D. (2017): Risk-based planning of operation and maintenance for offshore wind farms. Energy Procedia, 137, 261–272. DOI: 10.1016/j.egypro.2017.10.349
[25] Yeter, B. et al. (2020): Risk-based maintenance planning of offshore wind turbine farms. Reliability Engineering & System Safety, 202, 107062. DOI: 10.1016/j.ress.2020.107062
[26] Mishnaevsky Jr., L. et al. (2021): Leading edge erosion of wind turbine blades: Understanding, prevention and protection. Renewable Energy, 169, 953–969. DOI: 10.1016/j.renene.2021.01.044
[27] Law, H. and Koutsos, V. (2020): Leading edge erosion of wind turbines: Effect of solid airborne particles and rain on operational wind farms. Wind Energy, 23(10), 1955–1965. DOI: 10.1002/we.2540
[28] Pryor, S.C.; Barthelmie, R.J.; Cadence, J.; Dellwik, E.; Hasager, C.B.; Kral, S.T.; Reuder, J.; Rodgers, M.; Veraart, M. (2022): Atmospheric Drivers of Wind Turbine Blade Leading Edge Erosion: Review and Recommendations for Future Research. Energies, 15(22), 8553. DOI: 10.3390/en15228553
[29] Natarajan, A.; Dimitrov, N.K.; William Peter, D.R.; Bergami, L.; Madsen, J.; Olesen, N. et al. (2020): Demonstration of Requirements for Life Extension of Wind Turbines Beyond Their Design Life (LifeWind). DTU Wind Energy Report No. E-0196, EUDP Project no. 64017-05114.
[30] Takeshita, R. and Iida, M. (2026): 風車ブレード損傷状態把握に向けた構造系荷重応答解析 [Structural load response analysis for wind turbine blade damage assessment]. 日本風力エネルギー学会 論文集 (Journal of JWEA), 50(2), 35–44. DOI: 10.11333/jwearonbun.50.2_35

---

## 真の統合研究に必要なデータ要件一覧

データ要件の詳細は §6.3 Table 6 を参照。以下に入手可能性の補足を示す。

| Priority | Data Type | 入手可能性 |
|---|---|---|
| **必須** | 点検画像（同一タービン複数時点） | 公開データ・学術データ共有（運用者の実務データは許可・匿名化・必要性が揃う場合の補助検証に限る） |
| **必須** | SCADA（10分値、風速σ含む） | Zenodo等公開データ（運用者の実務データは同上） |
| **必須** | 補修履歴（箇所、日時、損傷タイプ） | 運用者が保有し、一般に非公開。公開例は未確認 |
| 推奨 | 気象記録、故障/停止記録 | 気象：気象機関等の公開データ／故障・停止記録：運用者が保有（一般に非公開） |
| 理想的 | 翼型データ（ポーラー） | メーカーのみ |

---

## 研究計画書として使える要約

**研究題目**: 風車ブレードの表面損傷スコアと運転荷重指標を用いた劣化進行リスク評価

**研究の背景**: 風車ブレードの劣化予測は、点検画像による損傷状態評価と運転データによる荷重履歴推定を統合する必要があるが、著者らの知る範囲では、両者を接続する定量的枠組みは確立されていない。

**先行研究（自身の成果）**:
- 公開ドローン画像による損傷検出と部位別リスクスコアリング（Paper 1: test mAP@0.5 = 0.56）
- OpenFASTスケーリングと公開SCADAによる疲労荷重推定基盤（Paper 2: MM82 DELマトリクス, Penmanshiel月次DEL）
- 統合パイプラインのアーキテクチャ設計とギャップ分析（本論文）

**研究の問い**: 同一タービンにおける表面損傷スコアと荷重履歴指標を組み合わせることで、ブレード劣化進行リスクを実務に有用な精度で評価できるか。

**方法**: 同一タービンの点検画像・SCADA・補修履歴を用いて、画像損傷スコアの変化量と荷重累積量を補修実績と照合し、統合リスクスコアの妥当性を検証する。

**必要データ**: 最小は1タービン × 2時点以上の点検画像 + 同期間SCADA + 補修履歴（事例研究）。統合指標の説明力を統計的に比べるには、独立な複数タービンと補修事例が要る

**期待される成果**: 劣化進行リスクの定量的評価手法の提案と、補修優先順位付けへの応用可能性の実証

**今後の発展**: 経年データの拡充による進行速度モデル、空力性能低下（AEP損失）への接続

---

## まだ言えないこと一覧

| # | Statement | Reason |
|---|---|---|
| 1 | **同一タービンで画像・SCADA・補修履歴を統合して予測性能を検証した** | 画像（DTU/Nordtank）とSCADA（Penmanshiel/MM82）は異なるタービン。合成データのみで動作確認 |
| 2 | **劣化進行を定量的に予測できた** | 劣化進行の時系列データが存在しない。cross-sectionalな差異のみ観察（Paper 1 §6 Limitation 6） |
| 3 | **実運用にそのまま導入可能な統合モデルを完成させた** | α/βは等重み（暫定）、LE;CRは検出不能、chord方向なし |
| 4 | **合成データの相関が予測性能を示す** | Module A は合成値（季節項＋乱数）、Module B は1台分の月次系列の複製に乱数を掛けたもので、60行は独立な観測ではない。相関値は本文に記載しない（§5） |
| 5 | **統合重み（α/β）の最適値を決定した** | 補修記録による較正が未実施 |
| 6 | **この枠組みが他機種・他サイトに一般化できる** | 単一データセット（DTU画像 + Penmanshiel SCADA）のみで構築 |
| 7 | **Paper 1とPaper 2の結果を直接組み合わせた定量的結論を出した** | 別タービン・別サイトのため、定量的統合は未達 |
| 8 | **翼根の荷重指標（DEL）が表面損傷の進行を説明する** | 機序が示されておらず、文献が挙げる表面損傷の駆動要因（翼端速度・降雨・粒子）とは異なる量。検証すべき仮説（§6.2） |
| 9 | **画像の部位スコアの順位（Tip > Mid）が実際の損傷分布を表す** | Paper 1 で、正解ラベルから同じ式で計算した順位は逆（Tip < Mid）。予測 Tip の多くは誤検出に由来 |
| 10 | **1タービンのデータで統合指標の優位を統計的に示せる** | 同じ風車の複数画像・部位は独立な標本ではない。1タービンでは事例研究にとどまる（§6.3） |
| 11 | **統合リスクスコアは損傷・補修の発生確率である** | 相対的な優先度の指標として定義した。確率としての解釈には事象データとの較正が要る（§4.3） |

---

## 改訂履歴

| Version | Date | 内容 |
|---|---|---|
| v1.0 | 2026-04-04 | 初稿完了: 全7出力（タイトル案、1文主張、章立て、本文Introduction〜Conclusion、データ要件、研究計画書要約、まだ言えないこと） |
| v2.0 | 2026-04-04 | 設計論・研究計画書寄りに改訂: タイトルをDesign/Roadmap前面化、Abstract設計図価値前面化、§2.1 Module A将来仕様注記、§3.3 w_V/w_TI vs alpha/beta区別、§4→I/O Connection Test・Table 5削除、§6.2最小成功ライン、文献[9][10]追加 |
| v3.0 | 2026-04-04 | 最終調整: 1文主張短縮、§2圧縮、§4 Kaggle SCADA→合成DEL系列に表現調整、§5.2後にfirst-order bottlenecks段落、Conclusion最終文を条件・意義明確化、§1.2/§1.3/§3.3/§5.1の冗長部圧縮（全体約8%） |
| v4.0 | 2026-04-08 | 構造改訂: §2 Related Work新設（7小節、文献[11]–[25]追加で計25件）、§4.1アーキテクチャ図を改善（実装ステータス・マージ条件・注記追加）、Table 5 Current State vs Target State追加、§4.1.1設計根拠（なぜ線形パイプラインか）追加、Table 4をPipeline Integration Test Resultsとして再構成、Table 1/2に脚注追加（将来仕様・重み根拠・正規化方法）、マージ仕様（inner join・欠損月処理）明記、§6.1「型実装」→「I/O仕様定義」に修正、§8 Conclusion item 1でw_V/w_TIとα/βの較正ステータスを明確化、全§番号を新構造に合わせて更新 |
| v5.0 | 2026-04-10 | §2 Related Work圧縮（7小節→4小節、文献25件は維持、記述を約60%圧縮）。§7.2の英日混在文を日本語に統一 |
| v5.1 | 2026-04-26 | 参考文献検証による軽微修正：[21] Branlard 2020 のタイトル「real-time load estimation」→「real-time load and fatigue estimation」に修正（実物の正式タイトルから "and fatigue" が脱落していた。Branlard 2020 全12頁主張駆動精読で発見、本文§2.4 line 102 の主張記述は完全整合のため修正不要） |
| v5.2 | 2026-04-27 | 参考文献検証による軽微修正：§2.1 line 92 の Pandit 2023 [9] と Stetco 2019 [13] の引用文脈ハルシネーションを修正。Pandit 2023 全20頁主張駆動精読で発見：(a) 「正常挙動モデリング・異常検知・残余寿命推定の3段階を整理」という記述は Pandit 2023 本文に存在しない（実際は Regression vs Classification の2分類が主軸）→「SCADAデータを用いた状態監視・性能監視の最新動向を概観」に修正。(b) 「ブレード損傷 vs 機械的摩耗 vs 電気系統の弁別困難」のうち「ブレード損傷」は Pandit 2023 p.430 の「pitch等のSCADA検出可能」記述と矛盾→「機械系・電気系故障の根本原因の直接弁別困難」に修正。(c) 共通限界の引用 [9][13] のうち Stetco 2019 [13] には対応する明示記述がないため [9] のみに変更。Pandit 2023 p.428 の「SCADA targets secondary effects」「10 minutes averaging time」記述に整合する表現に書き換え。Stetco 2019 全16頁精読も完了（書誌情報・「機械学習手法の体系的比較」帰属は完全整合・修正不要）。García Márquez 2020 全28頁完全精読完了（line 96 の3主張すべて完全整合・修正不要） |
| v5.3 | 2026-04-27 | 参考文献検証による軽微修正：§2.2 line 100 の Maldonado-Correa et al. (2020) [19] の引用表現を精緻化。Maldonado-Correa 2020 全20頁主張駆動精読で発見：本論文の主旨は「SCADA + AI による Condition Monitoring の Systematic Literature Review」であり、Fig. 4 の Conceptual Mind Map で parametric modelling と intrusive monitoring techniques は exclusion として明示的に除外されている。本文中で「fusion」「data fusion」という用語は単一引用 [43] のみで、「fusion methods」を独立カテゴリにしたレビューではない。「データ融合手法を整理しつつ」→「SCADAデータに基づくAIベース状態監視手法を体系的にレビューしつつ」に修正（「公開データの不足を障壁として指摘した」部分は Abstract・§3.1・§4 で完全整合のため維持）。Tchakoua 2014 全36頁・Castellani 2024 全12頁・Kandemir 2024 全36頁の主張駆動精読も完了（いずれも完全整合・修正不要） |
| v5.4 | 2026-06-12 | Mishnaevsky 2021 / Law & Koutsos 2020 の主張駆動全頁精読（A9 + A11a）による §1.1 と §2.2 の補強: (1) §1.1 Background and Motivation に Mishnaevsky 2021 [26] の multiscale multiphysics 性質に関する一文を追加（複数分野統合の本質的要請を示し、本研究の整合性を裏付け）。(2) §2.2 Multi-Modal Fusion に Law & Koutsos 2020 [27] の **ESI 1-4**（kinetic energy / impact force / water-hammer pressure / average rain erosion stress）に関するパラグラフを追加。Law の枠組みは SCADA (blade tip speed) + 気象（rainfall rate）の 2 モダリティを物理ベースで結合する直接の先行例であり、本研究は **画像由来の損傷スコア（Module A）を加えた 3 モダリティ統合への拡張** として位置づけを明確化（Paper 3 の独自性の論述強化）。(3) 参考文献 [26] Mishnaevsky 2021 と [27] Law & Koutsos 2020 を追加。引用根拠の詳細は `tools/reference_audit/A9_mishnaevsky_2021_full_reading_2026-06-11.md` と `tools/reference_audit/A11a_law_koutsos_2020_full_reading_2026-06-12.md` |
| v5.5 | 2026-06-13 | Pryor et al. 2022 [28] の主張駆動全 41p 精読（A11d）による §1.1・§2.2・§6.3 の補強: (1) §1.1 Background and Motivation に Pryor 2022 [28] の北米・欧州 6 地点 disdrometer 観測レビューの結果（DSD/RR/雹頻度の地点間変動性と風速 joint 分布が LEE 発生条件を支配）を追加し、site-specific な大気観測の重要性を明示。(2) §2.2 Multi-Modal Fusion で Law & Koutsos 段落の直後に Pryor 2022 の核心的推奨事項（Marshall-Palmer/Best DSD の不十分性、地点間変動性、1-min 分解能の必要性）をパラグラフ追加し、ESI 系手法を実 wind farm に適用する際の前処理仕様への制約条件として位置づけ（Module B 入力前処理の将来拡張の設計指針として）。(3) §6.3 Table 6 で気象記録の Priority を「推奨」から「推奨（LEE 主軸の研究では準必須）」に格上げし、DSD/RR 情報があれば望ましい旨を [28] と共に追記。(4) 参考文献 [28] Pryor et al. 2022 を追加。引用根拠の詳細は `tools/reference_audit/A11d_pryor_2022_full_reading_2026-06-13.md`。Paper 3 の主軸（画像 + SCADA + 物理較正）を歪めないよう、引用は最小限・限定的位置に留めた |
| v5.6 | 2026-07-02 | Paper 1 v9.6 の実データ照合による数値訂正を反映: §3.1 の「DTU公開画像559枚」→「DTU公開画像のアノテーション付き301枚」。559 は訓練 bbox アノテーション数の誤転記だったことが Paper 1 側の実データ照合（yolo_dataset・COCO JSON）で確定（詳細は `tools/reference_audit/paper123_consistency_audit_2026-07-02.md`）。mAP@0.5 = 0.58 の表記は Paper 1 側の提示方法決定（val 最良 0.581 vs test 0.561）待ちで現状維持 |
| v5.7 | 2026-07-05 | (1) Paper 1 v9.7 の mAP 提示方法 案a（test 主指標化、himinさん 決定 2026-07-05）に連動し、§3.1・§6.1（表）・§8 の「mAP@0.5 = 0.58」3箇所を「test mAP@0.5 = 0.56」に修正。(2) §7.3 末尾に可視化レイヤーの将来拡張を追記：予測出力を汎用ブレード3Dモデル/模式図に描画する**決定論的可視化を基本**とし、生成AIによる写実的損傷画像の生成は予測確度以上の説得力を与えるリスクから意思決定用途に採用しない方針を明記（himinさん 決定 2026-07-05：形態A基本。新規文献引用は実物精読ルールに従い追加せず） |
| v5.8 | 2026-07-09 | IEC 61400-28/LifeWind 引用追加（himinさん承認による適用）: §1.1 に、EUDP LifeWind project（Natarajan et al. 2020）[29] が策定中の IEC 61400-28 への推奨事項として前縁エロージョンを寿命延長期間の点検の重点項目（ボルト締結と並ぶ二大重点項目の一つ）として明示している旨を追加し、参考文献 [29] を追加（v5.8 時点で改訂履歴の行が欠けていたため、ステータス行の記載をもとに v5.9 で補記） |
| v5.9 | 2026-11-16 | **機械的修正（全文点検 `tools/reference_audit/paper123_review_2026-11-16.md` のうち結論の強さに関わらない項目。himinさん指示）**: (1) 表番号を出現順に付け直し（旧 Table 5 Current vs Target → Table 1、旧 Table 1/2/3 Module A/B/C スキーマ → Table 2/3/4、旧 Table 4 接続テスト → Table 5。Table 6 は変更なし）。§3.1 の参照を「Table 2（Module A）」に更新。上の行の改訂履歴中の表番号は当時の番号のまま。(2) §4.4 の実装パス `phase1_damage_detection/` → `phase1_image_risk_score/`（実在するフォルダ名）。(3) 参考文献 [8] を Paper 2 [10] と同じ書誌（実物表紙どおり）に統一。(4) 改訂履歴の v5.5 行を時系列の位置へ移動し、欠けていた v5.8 行を補記。**未適用**（himinさん の採否待ち）：翼根 DEL と表面損傷の機序、融合仕様と検証構想の不一致、最小データ要件の食い違い、w_V/w_TI の記述、部位重みの二重適用、Table 5（旧 Table 4）の数値（現在の `phase4_fusion/fusion_results.csv` からは r = −0.412、出力範囲 0〜1 で、本文の r = 0.256・min 0.12/max 0.89 を再現できない）、§7.1 の自社データ交渉、§2.2 の「3モダリティ」と気象、否定形の引用文脈 |
| v5.10 | 2026-11-17 | **全文点検の未適用項目の書き直し（`tools/reference_audit/paper123_review_2026-11-16.md` の P3-1〜P3-7・N-1 と一覧1 #7。himinさん指示「原稿の書き直し」2026-11-17）**: (1) **接続テスト（N-1・P3-6・#7）**：§5 の Pearson r = 0.256・Spearman 0.212・min 0.12/max 0.89 を本文から外し、HTML コメントに旧値と再計算結果を残した（r・Spearman は重み較正前の予備経路・等重みの古い実行の値で現行出力から再現せず、min/max はどの経路でも再現しない。`c4_fusion_rerun.py`）。入力の記述を実装どおりに訂正（Module A は季節項＋正規乱数、`fusion_pipeline.py:64-73`。Module B は Paper 2 の出力ではなく Kaggle 公開の1台分・12ヶ月を NREL 5MW の延長 DEL マトリクスで補間した月次 DEL を5台に複製し乱数を掛けたもの、`fusion_pipeline.py:105-127`・`phase3b_del_lookup.py`・`del_matrix_ms_extended.csv` の V10/TI14 = 7,155.5）。出力範囲は定義上 0–1 であることを明記し、欠損月・キー重複・ID 不一致・複数年を「未試験」の行として追加。§4.4・アーキテクチャ図・Table 1・§6.1 の「I/O仕様検証済み」を「試作・合成データ・正常系のみ」に修正。(2) **機序（P3-1）**：Abstract・§2.2・§6.2 ギャップ表（新しい行）・依存関係・まだ言えないこと #8 に、翼根フラップ DEL と表面損傷をつなぐ機序が示されていないこと、文献 [27][28] が挙げる駆動要因（翼端速度・降雨・粒子。A11a・A11d 読解ノートの範囲）とは異なることを記載し、検証すべき仮説として扱った。(3) **融合仕様と検証構想（P3-2）**：§4.3 に「リスク」の定義（特定事象の確率ではない相対的な優先度の指標）と、水準モデル（仕様）と変化量モデル（検証構想）の区別・区間集約層の必要性を追記。結合キーを `[turbine_id, year_month]` に変更し、試作は `month` のみで単年の合成データでしか成り立たないことを注記。(4) **最小データ要件（P3-3）**：Table 6 の「3時点以上」と本文の「2時点」の食い違いを解消し、パイプラインを動かす最小（1タービン × 2時点、事例研究）と統計的比較に要る設計（独立な複数タービン・補修事例、必要数は未定）に分けた（§6.3・§7.2・Conclusion 3・研究計画書要約・まだ言えないこと #10）。(5) **w_V/w_TI（P3-4）**：§3.3・§4.3・図・Table 1・Conclusion 1 で、DEL の経路はマトリクスの補間で重みは予備経路の固定値 0.74/0.26 にしか使われないことを明記（`fusion_pipeline.py:139-143`、`phase3b_del_lookup.py:176-179` の重みは融合で未使用）。Paper 2 の重みは同じ条件の値（NREL 0.740/0.260・MM82 0.725/0.275）で記載し、R² 0.943 の記載を外した。(6) **画像スコア（P3-5）**：Module A の合成を部位重みを再適用しない合計 `image_risk_total` と min-max 正規化 `image_risk_norm` に変更し、試作の旧式は二重適用になることと尺度の不一致（合成データで画像 0.15–1.08、疲労 0–1。`fusion_results.csv`）を注記。(7) **P3-7 の残り**：§2.2 の「2モダリティに画像を加えた3モダリティ」を実装（気象は入力に無い）に合わせて訂正。§7.1・付表を 2026-07-05 の方針（公開データ軸で完結、実務データは許可・匿名化・必要性が揃う場合の補助検証）に合わせた。否定形の引用：Abstract と §4.1.1 末尾の [17][19] を外して「著者らの知る範囲では」とし（Yang 2013・Maldonado-Correa 2020 の読解記録と PDF の語検索で該当の主張なし）、§1.1 の [9][13] は文献の記述（状態監視でセンサデータと画像・作業記録を統合する必要性。Stetco 2019 p.6、Pandit 2023 p.6 は Stetco を引く）に合わせて書き直した。Conclusion の「唯一の条件」を「必要条件（十分条件ではない）」に。(8) **Paper 1・2 の書き直しとの整合**：§3.1 に Paper 1 の部位スコアの問題（正解ラベルでは Tip 1.400 < Mid 2.820、予測 Tip の約65%が誤検出、Root 行にアノテーションなし、確信度 1.0 で計算）と LE;CR の原因が未確定であることを、§3.2 に Paper 2 のスケーリング検証が内部の一貫性確認であること・DEL 絶対値の正規化（通常の 1 Hz 等価 DEL の約1.86倍）・TI 直接計測の表現を反映。§6.2 に「部位スコアの妥当性」の行、§7.1.1 に LE;CR の原因の切り分けを追加。**仮（himinさん 未確認の既定）**：(1) 相関値を本文に載せない扱い、(3) リスクの定義・`year_month` キー・水準モデルと変化量モデルの位置づけ、(4) 最小要件の2段階の分け方、(6) 合成を合計＋min-max 正規化とする仕様、(7) §1.1 の書き直しの文面と §7.1 の「公開例は見つかっていない」の一文。(9) **Codex レビュー（`docs/codex/codex-04-review_2026-11-17.md`）の反映**：(a) §6.2 の「翼型プロキシの絶対精度」（Low・正規化で影響しない）を、「DEL の定義の共通倍率」（Low・正規化で消える）と「代理モデルの応答の不確実性」（Medium・V・TI 依存の形に影響しうるので順位にも残りうる・未評価）の2行に分け、依存関係の記述も合わせた。(b) §4.3 の区間集約：月次 DEL は10分 DEL の算術平均で、m 乗平均の候補では損傷等価の量を復元できないため、10分値または月ごとの損傷和と時間・サイクル数を保持する仕様が要ることと、「区間等価荷重」と「累積損傷」の区別を書いた。(c) Abstract・§3.1・§6.1・図で「スパン方向リスクスコア」を「画像の行帯ごとのスコア（Tip/Mid/Root と仮称、スパン位置との対応は未検証）」に改め、§3.1 に (v) 行帯とスパンの対応の未検証を追加。(d) §2.4 の「3モダリティ融合は未探索」と §7.1 の「公開例は見つかっていない」を「本稿で検討した文献・データセットでは確認できなかった（網羅的な探索に基づく結論ではない）」に限定。(e) §7.3 の「Recall（見逃し率）」を「Recall（再現率。見逃し率は 1 − Recall）」に。図の Module A で、実装済みの検出・行帯集計と、未実装の仕様（`image_risk_total → image_risk_norm`）を分けた。**未着手**：コード（`fusion_pipeline.py`）は旧仕様のまま。未精読の文献（Dao・Liu・Nielsen・Yeter・Florian）と §1.1 の [11][12]・§2.1 の画像研究の否定形は今回触れていない |
| v5.11 | 2026-11-17 | **Paper 2 v10.6 の DEL の出し直し（N-4）に合わせた整合（himinさん指示「005 に関しては推薦のやつ」2026-11-17。手番台帳 B-005）**: (1) §3.2：制約の列挙から「DEL の値は通常の定義の約1.86倍で算出されている」を外し、「DEL の kN·m 値は1 Hz等価DEL（解析時間 540 s）として算出されている」に置き換えた。(2) §4.2 の注：共通の倍率への参照を外した。(3) §6.2：v5.10 で分けた2行のうち「DEL の定義の共通倍率」（Low）の行と、依存関係の「Paper 2 の値の出し直しで解消できる」を外した（出し直し済み。経緯は同じ箇所の HTML コメント）。「代理モデルの応答の不確実性」（Medium・未評価）の行は変えていない。本文に DEL の kN·m の値は無く、数値の差し替えは無い。試作の出力 `phase4_fusion/fusion_results.csv` は再生成した（DEL 796〜2,748 → 429〜1,480 kN·m。正規化後のスコアは上流の丸めの幅（最大 1e-4）で変わるだけ）。(4) **Codex 2回目（`docs/codex/codex-05-synthesis_2026-11-17.md`）の指摘の反映**：(a) §7.1.1 の5番「統合スコア改善への直接的寄与は限定的」を「寄与の大きさは未評価。低優先は実施順序を指し、影響が小さいことを意味しない」に改めた（§6.2 の「未評価」と食い違っていた）。(b) **同名の列の食い違い（新規発見 N-9）**：Paper 2 の出力ファイル `penmanshiel_monthly_del_v2.csv` の `fatigue_risk_score` 列は、月平均風速とTI中央値のタービン内 min-max 正規化値を w_V・w_TI（0.725/0.275）で重み付けした量（`penmanshiel_del_perrecord.py:127-131`）で、本稿の仕様（全タービン・全年月の DEL の min-max 正規化）とは別の量だった。§3.2・Table 3 †4 にその旨と「仕様の値は実データでは未算出」を書き、w_V/w_TI の使われる場所の記述（§4.3 の表と本文・Conclusion 1）に、この風況ベースの列を加えた。コードと CSV は変えていない |
| v5.12 | 2026-11-17 | **試作のコードを本稿の仕様（§4.2 Table 2〜4・§4.3）に合わせた改修の反映（himinさん指示「1から6までやってください」2026-11-17。手番台帳 B-007）**: (1) **試作 `phase4_fusion/fusion_pipeline.py` の改修**：結合キーを `[turbine_id, year_month]` に（試作の年 2018 は Module B の元データの収録年を付けた合成データ上のラベル＝仮）。画像側は `image_risk_total = tip + mid + root`（重みを掛け直さない）と min-max の `image_risk_norm`、統合は α × image_risk_norm + β × fatigue_risk_score。結合は inner join でキーの重複を止める。正規化できない入力（欠損・最大＝最小・1行だけ）は 0 や NaN を返さず例外で止める（仮）。旧式の `image_risk_composite` は廃止。(2) **N-9 の解消**：Paper 2 の月次 CSV の旧 `fatigue_risk_score` 列（風速と TI の重み付け）を `wind_proxy_score` に改名し（名前は仮）、仕様どおりの `fatigue_risk_score`（全タービン・全月の DEL の min-max。60 タービン月）を足した。(3) **壊す入力の試験**：`tools/reference_audit/scripts_2026-11-16/n10_fusion_break_tests.py` で 108 件を試し、108 件とも期待どおり（2026-11-17。内訳：正規化の関数 20、正常系と式の照合 12、結合 7、キーの検査 23、値の検査 27、数値の型 9、経路 9、結果ファイルが変わらないこと 1）。最初の版の試験は 25 件で、Codex レビュー2回（`docs/codex/codex-06-synthesis_2026-11-17.md`）の指摘を受けて、小さい整数型のまま足して桁あふれする経路と複素数を受け付ける経路を塞ぎ（2回目の指摘。この修正は Codex 未確認）、欠損・非文字列・空白つきの ID、文字列でない年月、負や範囲外・無限大の値、負の重みを例外で止める検査と、式を独立に再計算して照合する試験を足した。min-max は `phase3_scada/risk_normalize.py` の1つの関数にまとめた。未試験：実データの画像側の入力（未実装）、パワーカーブ2本と Penmanshiel 月次のスクリプト本体への壊す入力、予備経路で1タービン内の値が全部同じ場合。Table 5 は、どの段階の入力で確かめたかに分けて書き直した（主経路の元の入力が同値・1行の時は、複製と乱数の後に正規化するので止まらない）。(4) **本文の整合**：Abstract、§3.2、図、Table 1、Table 2 †1〜†3、Table 3 †4、§4.4、§5（試作の説明・Table 5・末尾の段落）、§6.1 にあった「現行の試作は旧仕様」の記述を、改修後の実装に合わせた。Module A が合成値で Paper 1 の出力ではないこと、Module B が公開 SCADA 1台分の複製であること、実データの入力は未接続であることは変えていない。試作の出力の範囲（合成の `image_risk_total` 0.40〜2.61、`integrated_risk` 0.112〜0.877）は再生成した CSV の値。相関値は本文に戻していない |
| v5.13 | 2026-11-27 | **IEC 61400-28 の記述の鮮度直し（himinさん指示 2026-11-27）**: §1.1 の「策定中の IEC 61400-28（寿命延長標準）への推奨事項」を「当時策定中であった IEC 61400-28（寿命延長。2025年に技術仕様書 IEC TS 61400-28:2025 として発行。発行版の本文は本稿では未確認）への推奨事項」に改めた。発行の事実は公開プレビューの表紙（Edition 1.0 2025-03）で確認（取得日 2026-11-27）。引用 [29] の内容と主張の強さは変えていない。IEC TS 61400-28:2025 は本文未読のため参考文献リストには加えていない |
| v5.14 | 2026-11-27 | **国内の先行研究の追加（himinさん指示「東京大学の2本については引用に加えた方がいい」2026-11-27）**: (1) §2.3 の末尾に竹下・飯田 (2026) [30]（ブレード損傷を断面曲げ剛性の低下として与えた OpenFAST 解析。根元部・中間部で翼根エッジ方向の正規化 DEL が増加、根元部 40%・10.7 m でタワー基部横方向が約 1.14、先端部では顕著な増加なし、フラップ方向はエッジ方向より限定的。著者らは点検情報と荷重応答の相補的な組合せを提案）を紹介し、損傷→荷重の向きのシミュレーションであること、前縁侵食は同研究の対応表で剛性低下 10% 未満に分類され解析範囲の外であることを書いた。(2) §6.2 の「荷重指標と表面損傷をつなぐ機序の未確立」の行に、同研究のモデル・解析条件では剛性低下に対する翼根フラップ方向の DEL の変化がエッジ方向より限られたこと、それは Module B の損傷検出の感度を検証したものではないことを足した（Severity は High のまま）。(3) 参考文献 [30] を追加。同じ著者の 2025 年の講演論文（第47回風力エネルギー利用シンポジウム p.36-39）には健全時の「5〜25倍」との記述があるが、2026 年版では高風速域の発散ケース（0.13%）を除外したと明記されている。両者の対応は文書から確認できないため、引用は 2026 年版の結果に限り、5〜25倍の値は用いない。(4) **Codex レビュー（`docs/codex/codex-08-review_2026-11-27.md`）の反映**：§2.3 の「約 1.14」に集約方法（正規化 DEL の 95 パーセンタイル値 q95）と「剛性低下領域長さ」を明記、前縁侵食の文を「対応表で軽微な損傷の代表例とされ、その区分の剛性低下率 10% 未満は解析条件に含まれない。前縁侵食の程度・進行と荷重指標の関係は同研究では検証されていない」に限定、§6.2 の1文を上の (2) の形に弱めた。全頁精読（図表を含む）は `docs/references/Takeshita_Iida_2026_blade_damage_load_response_reading_note.md`、DOI は doi.org の登録情報で題名・著者・巻号・頁の一致を確認（2026-11-27） |
