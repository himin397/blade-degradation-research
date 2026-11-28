# Paper 2: OpenFASTスケーリングモデルと公開SCADAを用いたSenvion MM82風車の長期疲労荷重推定基盤の構築

**ステータス**: v10.9（v10.3 = Codex 独立レビュー（2026-07-05）指摘の反映 → v10.4 = 機械的修正（表題・比の定義・数値範囲・スクリプト表・参考文献 [10]・作業メモの退避。himinさん指示 2026-11-16） → v10.5 = 全文点検の残り指摘の書き直し（DEL の正規化の記述、Table 8・10・11 の比較条件、スケーリング確認・縦断分析の位置づけ、質量指数、方法の追記、規格の条項番号。himinさん指示 2026-11-17） → v10.6 = 値の出し直し（DEL を1 Hz等価の正規化で抽出し直し、Cp_max・AEP_est をビンの中心で計算し直した。himinさん指示 2026-11-17・手番台帳 B-005） → v10.7 = コードの整理に合わせた記述の更新（§3.8 の区間の範囲、§6 のスクリプト表。数値の変更なし。himinさん指示 2026-11-17・手番台帳 B-007） → v10.8 = IEC 61400-28 の「策定中」を発行済みの事実に合わせた（§2.3。himinさん指示 2026-11-27） → v10.9 = 国内の先行研究 竹下ら (2024) を §2.3 と参考文献 [23] に追加（himinさん指示 2026-11-27））
**最終更新**: 2026-11-27（詳細は `tools/reference_audit/paper123_consistency_audit_2026-07-02.md`・`tools/reference_audit/codex_review_decisions_2026-07-05.md`・`tools/reference_audit/paper123_review_2026-11-16.md`）

---

## タイトル案（確定）

**Site-Specific Blade Fatigue Load Estimation via Reference Turbine Scaling and Public SCADA: A Penmanshiel Case Study**

## 1文主張

NREL 5MW参照タービンの幾何スケーリングとTI直接計測SCADAを公開データのみで接続し、Senvion MM82相当の縮小モデルによるサイト別疲労荷重環境の相対比較を再現的に行う基盤を構築した（縮小モデルの実機に対する妥当性は未検証）。

---

## 章立て

```
1. Introduction
   1.1 Background
   1.2 Problem Statement
   1.3 Objective
   1.4 Methodological Contribution  ← v3.0追加
   1.5 Scope and Limitations
2. Related Work
3. Methods
   3.1 OpenFAST Simulation Setup (NREL 5MW Reference)
   3.2 Geometric Scaling: NREL 5MW → MM82
   3.3 DLC 1.2 Multi-Seed Design
   3.4 Rainflow Counting (ASTM E1049)
   3.5 DEL Matrix and Weight Calibration
   3.6 Penmanshiel SCADA Dataset
   3.7 Site DEL Estimation Pipeline
   3.8 Power Performance Indicators (Cp_max, AEP_est)
4. Results
   4.1 Rainflow Implementation Comparison
   4.2 Multi-Seed Reproducibility
   4.3 NREL 5MW DEL Matrix
   4.4 MM82 Scaling Consistency Check
   4.5 MM82 DEL Matrix and Weight Calibration
   4.6 Penmanshiel Site DEL (Monthly / Fleet)
   4.7 Longitudinal Analysis (T01, 2016–2021)
5. Discussion
   5.1 Validity of the Scaling Approach
   5.2 TI Measurement Methodology
   5.3 Wind Variability vs. Degradation
   5.4 Limitations
6. Reproducibility
7. Conclusion
Appendix A: DLC 1.3 (ETM) Supplementary Results
Appendix B: DLC 2.1/2.2 Ultimate Load Assessment
References
```

---

## Abstract

**何を作ったか**: 公開データのみを用いて実サイトの風車ブレード根元フラップ疲労荷重（DEL）を推定する再現可能な基盤を構築した。幾何スケーリング、10分値からのTI直接計測、および公開SCADAを一気通貫のパイプラインとして接続した点が本研究の寄与である。

**どう作ったか**: NREL 5MW参照タービンのOpenFASTシミュレーション（DLC 1.2, 240ケース, ASTM E1049 Rainflow）でDELマトリクスを作成し、Senvion MM82相当の幾何縮小モデル（λ_R = 0.651, 240ケース）で同じマトリクスを作成した。2つのモデルのDEL比が理論比 R³ と整合すること（全40条件平均の偏差−4.6%、代表条件 V=10 m/s・TI=14% の6シード平均どうしで−9.8%）を、縮小の内部一貫性の確認として示した。MM82相当のマトリクスをPenmanshiel Wind Farm（2020年通年データを持つ5台, Zenodo公開SCADA）に適用し、10分値直接計測TIに基づく月次DELを算出した。

**主要結果**: 年間平均DELは750〜771 kN·m（5台のタービン間幅、1 Hz等価DEL。§3.4）で、冬季にピークを示す季節性が見られた。6年間の縦断分析（T01）では、推定DELの年次変動（2017→2020で+9.8%）は年平均風速とTI中央値の増加と同じ向きであった。ただし推定DELは入力した風況の分布から決まる量であり、この対応は荷重を風況と独立に確かめたものではない。DELマトリクスを経由せずSCADAの出力と風速から求めた性能指標 Cp_max には、公開SCADA指標の範囲内で低下傾向は観察されなかった。

**何を主張しないか**: 本基盤は荷重環境の相対的な定量化を目的としており、縮小モデルの実機に対する妥当性、絶対荷重精度の保証、およびブレード劣化の直接検出は対象外である。

---

## 1. Introduction

### 1.1 Background

風車ブレードは20年以上の設計寿命を通じて繰り返し疲労荷重を受ける。IEC 61400-1:2019 [7] に規定されるDLC 1.2（正常乱流モデル, NTM）は疲労設計の基本ケースであり、ブレード根元のフラップ方向曲げモーメントが主要な疲労損傷チャンネルとなる。疲労等価荷重（DEL: Damage Equivalent Load）は、Rainflow計数法に基づいて算出され、材料のS-Nカーブ（Wöhler曲線）の指数mに依存する。

一方、ブレード表面の前縁エロージョン等の損傷は発電性能（AEP）の低下要因として近年注目されている [8]。エロージョンの検出は乱流強度や時間平均の扱いによって困難であり、軽度で-0.82%、重度で-1.46%、高TI条件下では-2.14%のAEP損失が報告されている [8]。本研究はまず疲労荷重の推定基盤を構築し、将来的には表面損傷（点検画像）との統合による劣化進行リスク評価を目指す（統合設計はPaper 3で議論）。

実運用では風速とTIが時々刻々変化するため、実サイトの長期DEL推定には風況統計との統合が必要である。しかし、aeroelasticシミュレーション環境の構築障壁が高く、DELマトリクスに基づくサイト固有の疲労荷重評価は普及していない。

### 1.2 Problem Statement

公開されている風車のリファレンスモデル（NREL 5MW等）は研究用途として広く利用されているが、実サイトで稼働する機種（本研究ではSenvion MM82）とはローター径・パワークラスが大きく異なる。リファレンスモデルのDELマトリクスを直接適用すると、絶対値の機種間比較が不可能であり、サイト固有の疲労荷重評価としての信頼性が低い。

加えて、SCADAデータからTIを算出する方法の違いが結果に大きく影響しうる。風速ビン内の10分平均風速の統計量から近似するアプローチ（bin-averaged TI）と、10分間の風速標準偏差を用いる直接計測では、得られるTIに数倍の差が生じうる（本研究で同じPenmanshielのレコードに両方を当てた結果: 近似値 0.027 vs. 直接計測 0.137、比の中央値 約5倍。§4.6.1）。

### 1.3 Objective

本研究の目的は以下の3点である:

1. NREL 5MW参照タービンからSenvion MM82相当への幾何スケーリングにより、MM82相当のDELマトリクスを再現可能な形で生成し、縮小の内部一貫性を確認すること
2. Penmanshiel Wind Farm（Zenodo公開SCADA）のTI直接計測値とDELマトリクスを組み合わせ、月次・年次の疲労荷重推定を実施すること
3. 6年間の縦断分析により、推定DELの年次変動を風況統計（V_mean・TI_med）と並べて記述し、DELマトリクスを経由せずSCADAの出力と風速から求めた性能指標（Cp_max）の推移を併せて確認すること。なお推定DELは入力した風況の分布から決まるため、風況との対応は荷重の独立な検証にはならない

### 1.4 Methodological Contribution

本研究の方法論的寄与は、以下の2要素の**組み合わせ**にある:

- **幾何スケーリングの内部一貫性の確認と主張範囲の限定**: 縮小モデルのDEL比が理論比 R³ と整合すること（全40条件平均−4.6%）を、縮小の実装が一貫していることの確認として示し、実機MM82に対する妥当性は主張せず、主張範囲を相対比較に限定する
- **公開データのみによる再現可能性**: 非公開データや商用ソフトウェアを一切使用せず、標準計算機で480ケースを48時間で完了可能

いずれの要素も単独では既知の手法に基づく。しかし、これらを接続することで、特定サイト・特定機種相当の月次DEL変動や台間荷重比較を公開データだけで行える——DELマトリクスのみでは季節変動を評価できず、SCADAのみでは荷重を推定できない。この統合により、第三者が追試可能な形でサイト固有の疲労荷重環境を評価する基盤を構成した。

このほか、方法上の注意点として、初期の自前実装との比較を2点報告する: (i) 簡易Rainflow（ハーフサイクルカウント）は標準Rainflowに対しDELを平均42%過小評価した（§4.1）、(ii) 風速ビン内の統計量によるTI近似は、同じレコードの直接計測TIの約1/5の値を与えた（§4.6.1）。いずれも本研究の初期実装との比較であり、主要な寄与とは位置づけない。<!-- 作業メモ（v10.4 で本文から退避）: Vera-Tudela & Kühn 2017 [20] は全頁精読済（2026-06-11）で同種の TI 方法論比較を扱っていないことを確認。既存文献での同種指摘の有無の最終確定は Dimitrov et al. 2015 [12] の全頁精読後に行う（WAKABA 待ち）。 -->

### 1.5 Scope and Limitations

本研究は「荷重環境の定量化基盤」の構築を目的としており、以下は対象外である:

- ブレード劣化の直接検出
- 縮小モデルの実機MM82に対する妥当性の検証（実機の計測との照合）
- 絶対荷重値の設計認証レベルでの精度保証
- 他機種・他サイトへの一般化

---

## 2. Related Work

### 2.1 Aeroelastic Simulation for Fatigue Assessment

OpenFASTはNRELが開発するオープンソースaeroelastic解析コードであり [1]、NREL 5MW参照タービン [2] は荷重評価研究の標準ベンチマークである。OpenFASTを含む複数の風力工学ツールはOC5プロジェクト等の第三者比較検証に参加しており、コード間の差異と実験との整合性が継続的に評価されている [16]（同プロジェクトはfloating semisubmersibleが対象で、本研究のonshore風車とは適用条件が異なる点に留意する）。Hayman (2012) はMLifeツールによるDEL算出手法（Downing & Socie (1982) のone-pass Rainflow計数、等価サイクル数正規化）を体系化した [10]。Rainflow計数法の原理はMatsuishi & Endo (1968) [13] に遡り、Downing & Socie (1982) [14] が現場データ処理向けの one-pass 実用アルゴリズム（Algorithm II）を提示した。ASTM E1049-85 [6] はRainflow計数を含むサイクル計数法を業界標準として整理した規格であり、本研究は同規格準拠のPython `rainflow` 3.2.0 [22] を使用する。ただし、荷重時系列からサイト固有の長期DELへ接続するパイプラインは標準化されておらず、TI計測精度への依存が大きい。

### 2.2 Reference Turbine Scaling

Bak et al. (2013a) はDTU 10MW参照タービンの設計報告において、線形の大型化では風車の質量がローター半径の3乗で増えることを設計上の課題として述べた [3a]。Fingersh et al. (2006) はNRELの風車設計コスト・スケーリングモデルにおいて、ブレード1枚の質量のスケーリング則としてbaseline = 0.1452 × R^2.9158、advanced = 0.4948 × R^2.53 を提示した [15]。Bak et al. (2013b) の発表資料は、商用ブレードの質量（t）と長さ（m）の回帰として glass fiber: Mass = 0.0023 × Length^2.17、carbon fiber: Mass = 9×10^-5 × Length^2.95 を示している [3b]。これらの指数はいずれもブレード**全質量**に対するもので、3より小さい（小型のブレードほど幾何相似より相対的に重い）。

本研究は、ブレードの**単位長さ質量**（kg/m）を **λ_R^2.3** で縮小した（`mm82_00_create_model.py`。コード上の注記は「経験的ブレード質量スケーリング」のみで、指数の導出根拠は残っていない）。ブレード長も λ_R で縮むため、ブレード全質量の比は λ_R^3.3 ≈ 0.242 となる。上記の経験則の指数（全質量に対し 2.17〜2.95）を同じ縮小比に当てはめた全質量比は 0.282〜0.394、幾何相似（λ_R^3）では 0.276 であり、採用値はいずれよりも軽い側にあって、経験則の傾向とは逆向きである。したがって指数2.3は引用文献の範囲内の値ではなく、本研究の仮定である（§5.4 Limitation 2）。断面剛性は λ_R^4 で縮小した（断面二次モーメントの幾何相似）。加えて、翼型データの機種固有性（メーカー独自設計で非公開の場合が多い）も不確実性要因となり、幾何スケーリングのみでは動的応答の精密な再現に限界がある。本研究はこれらの限界を前提とし、スケーリングモデルの主張範囲を相対比較に限定する。

### 2.3 SCADA-Based Fatigue Monitoring

SCADAベースの風車状態監視はTautz-Weinert & Watson (2017) [4] がレビューしている。SCADAからDELを推定するアプローチは、DELマトリクスの機種依存性とTI計測精度の問題から限定的である。Vera-Tudela & Kühn (2017) [20] はSCADA信号からの疲労荷重予測を実証し、Dimitrov et al. (2015) [12] は乱流強度が荷重に与える影響を定量化した。Colone (2018) [11] は wind farm scale で運用 SCADA（pitch alarm log）と aeroelastic simulation を組み合わせた fatigue load mapping の枠組みをPCE surrogate modelで構築し、turbulence と wake angle が blade root flapwise DEL の主要 driver であることをSobol感度解析で示した。Herp et al. (2018) [21] はベイズ推定による故障予測を試みている。DTU 主導の EUDP LifeWind project (Natarajan et al. 2020) [19] は、SCADA + aeroelastic + ML を組み合わせた寿命延長評価の体系化を行い、当時策定中であった IEC 61400-28（2025年に技術仕様書 IEC TS 61400-28:2025 として発行）への入力資料となっている。本研究は同方法論的文脈に位置づけられる。

国内では、竹下ら (2024) [23] が、東北地方の陸上風力発電所（2MW 風車9基）の SCADA 1年分の風況から TurbSim と OpenFAST で変動荷重を推定し、タワー基部の等価疲労荷重（S-N 指数 m = 4）を風車間で比べて保全の優先順位づけに用いる手法を提案した。解析には実機（ダウンウィンド型 2MW）とは異なる NREL 5MW モデルをそのまま用い、得られたグループを過去3年の停止時間の順位と比べている（1基を除く8基のうち2基でグループが食い違った）。本研究も SCADA の風況から空力弾性解析を経て風車間の疲労荷重を比べる点で同じ流れに属する。違いは、評価部位がブレード根元フラップ方向（m = 10）であること、参照機を対象機種相当に幾何縮小すること、公開データのみで構成することである。一方、本研究は停止時間などの外部の量との照合を行っていない（§5.4 Limitation 12）。

### 2.4 Penmanshiel Wind Farm Dataset

Penmanshiel Wind Farmの公開SCADAデータセット [5]（Zenodo, CC-BY 4.0）は、Senvion MM82（14台, 2.05 MW）の10分値データを2016–2021年にわたり提供する。10分間の風速標準偏差が直接記録されている点が、TIの直接計算（σ/V）を可能にする。

---

## 3. Methods

### 3.1 OpenFAST Simulation Setup

Table 1に基準シミュレーション設定を示す。

**Table 1: OpenFAST Simulation Configuration**

| Parameter | Value |
|---|---|
| Code | OpenFAST v3.5.1 |
| Reference turbine | NREL 5MW Land-Based (r-test v3.5.1) |
| Design load case | DLC 1.2 (IEC 61400-1:2019 [7], NTM) |
| Wind speed V | 4, 6, 8, 10, 12, 14, 16, 18 m/s (8 levels) |
| Turbulence intensity TI | 8%, 12%, 14%, 16%, 20% (5 levels) |
| Seeds per condition | 6 |
| Total cases | 240 (NREL 5MW) + 240 (MM82) = 480 |
| Simulation time | 600 s in total (TMax = 600 s, DT = 0.00625 s); the first 60 s are discarded as transient, leaving a 540 s analysis window |
| Modules | ElastoDyn + AeroDyn15 + ServoDyn (ROSCO 2.10.1) + InflowWind |
| Wind field | TurbSim v3.5.1 (IEC IECKAI, PL profile) |

### 3.2 Geometric Scaling: NREL 5MW → Senvion MM82

NREL 5MW参照タービン（R=63 m, P=5 MW, Tower top/TurbSim RefHt=87.6 m, Hub Height=90 m）からSenvion MM82（R=41 m, P=2.05 MW, HH=59 m）への幾何スケーリングを実施した。Jonkman et al. (2009) [2] のTable 1-1ではNREL 5MWのHub Heightは90 mと定義されており、87.6 mはtower top（yaw bearing）高さである。本研究ではOpenFASTのTowerHt入力およびTurbSim RefHtに87.6 mを採用し、scaling係数 λ_H = 59/87.6 を用いた。Table 2にスケーリング係数を示す。

**Table 2: Geometric Scaling Parameters**

| Component | Scaling law | Coefficient |
|---|---|---|
| Blade / rotor radius | λ_R = 41/63 | 0.651 |
| Tower / hub height | λ_H = 59/87.6 | 0.674 |
| Blade mass density (kg/m) | λ_R^2.3 | ×0.372 |
| Blade stiffness (Nm²) | λ_R^4 | ×0.179 |
| Tower mass density (kg/m) | λ_H^2 | ×0.454 |
| Tower stiffness (Nm²) | λ_H^4 | ×0.206 |

**Table 3: Key ElastoDyn Parameters**

| Parameter | NREL 5MW | MM82 |
|---|---|---|
| TipRad | 63 m | 41 m |
| TowerHt | 87.6 m | 59 m |
| RotSpeed (rated) | 12.1 RPM | 17.1 RPM |
| GBRatio | 97 | 105 |
| NacMass | 240,000 kg | 65,000 kg |
| HubMass | 56,780 kg | 14,000 kg |

*MM82列の RotSpeed・GBRatio・NacMass・HubMass は、モデル生成スクリプト（`mm82_00_create_model.py`）に設定した値である。スクリプトの注記は HubMass を「実測値」、NacMass を「仕様」とするが、いずれの値も公開資料による出典は確認できていないため、本研究ではモデルの仮定値として扱う（§5.4 Limitation 11）。*

翼型ポーラー（Cylinder/DU/NACA系列）はNREL 5MWの翼型データをプロキシとして使用した（Senvion MM82の翼型データは非公開）。この近似のもとでは絶対精度は主張できず、本研究の主張範囲を相対比較に限定する（§5.1）。

### 3.3 DLC 1.2 Multi-Seed Design

DLC 1.2（IEC 61400-1:2019 [7]）の条件として、各風速・TI条件に対して6シードの独立なTurbSim風場を生成した。シード間のDEL変動をCV（変動係数）で評価し、統計的再現性を確認する。

TurbSim設定: IEC IECKAI乱流モデル、Power Law風速プロファイル（指数 α = 0.2, IEC標準値）。参照高さ（RefHt）はそれぞれのハブ高さ（NREL 5MW: 87.6 m, MM82: 59 m）に設定した。乱流長さスケール（IEC Kaimal）はIEC 61400-1:2019 [7] のデフォルト式に従う（Λ_1 = 42 m for HH ≥ 60 m; Λ_1 = 0.7 × HH for HH < 60 m）。NREL 5MWはGridSize=160 m×160 m、MM82はGridSize=100 m×100 m（各ローター直径をカバー）。

### 3.4 Rainflow Counting

DEL算出にはASTM E1049系4点法Rainflow（Python `rainflow` 3.2.0）を使用した。

```
DEL = (Σ(n_i × ΔS_i^m) / N_eq)^(1/m)
```

| Parameter | Value |
|---|---|
| Channel | RootMyb1 (blade root flapwise moment) |
| m (S-N exponent) | 10 (GFRP; assumption of this study, see below) |
| Analysis window T_analysis | 540 s (600 s simulation, first 60 s discarded) |
| N_eq | f_eq × T_analysis = 1 Hz × 540 s = 540 cycles (1 Hz equivalent DEL)* |

*The general DEL form DEL = (Σ n_i ΔS_i^m / N_eq)^(1/m) follows Hayman (2012) [10] (Eq. 26), in which N_eq corresponds to f^eq × T_j, i.e., the number of equivalent cycles at a reference frequency f^eq over the period T_j. The extraction scripts used in this study (`05ms_extract_del_multiseed.py`, `mm82_05_extract_del.py`, and the DLC 1.3 script `dlc13_05_compare_del.py`) set f^eq = 1 Hz and take T as the analysis window, so that every DEL value reported in this paper (Tables 7, 7b, 8, 9, 12–14, A1 and the DLC 1.2 column of Table B1, together with the absolute values quoted in the text) is a 1 Hz equivalent DEL: the damage sum of the 540 s window divided by 1 Hz × 540 s = 540 cycles (in the implementation, T = 86,401 samples × 0.00625 s = 540.00625 s). All 520 simulations used for the DEL matrices and the Rainflow comparison (40 single-seed, 240 NREL 5MW and 240 MM82 cases) have the same output length (96,001 samples, 0–600 s), and the DLC 1.3 cases use the same TMax = 600 s and the same 60 s transient removal, so N_eq is identical for every case (§5.4, Limitation 10).<!-- 作業メモ（v10.6・2026-11-17、N-4 の出し直し）: v10.5 以前の抽出スクリプトは N_eq = T_ref / T_analysis（T_ref = 600 s、T_analysis = 540.00625 s、N_eq ≈ 1.11）で正規化しており、v10.5 以前の版の DEL の絶対値は 1 Hz 等価DELの (T_analysis² / 600)^(1/10) = 486.01^(1/10) ≈ 1.856 倍だった（新 = 旧 × 0.5386856）。himinさん の判断（2026-11-17・B-005）で、抽出スクリプト5本（05_extract_del・05ms_extract_del_multiseed・mm82_05_extract_del・dlc13_05_compare_del・low_ti_extension_pipeline）の正規化を N_eq = 1 Hz × T_analysis に直し、DEL を含む結果ファイルを再生成して本文の絶対値を差し替えた。比・重み・R²・変化率は変わらない。照合は tools/reference_audit/scripts_2026-11-16/n4_rescale_check.py・n4_values.py・n4_tables.py・n4_perseed_v10ti14.py。 -->

**S-N exponent m = 10**: 本研究は GFRP（glass fiber reinforced polymer）ブレードの S-N 指数として m = 10 を仮定した。同じ値は、DTU 10MW参照タービンの設計報告でブレード荷重の疲労評価に用いられている（"For the blade loads a Wöhler exponent of m = 10 has been used", [3a] §6.4.4）。実験的支持として、Mandell & Samborsky (1997) [18] の DOE/MSU データベースは GFRP の "best-case fiberglass response" を semi-log 表現 S/S₀ = 1 − b·log N（同 [18] Eq. 6）における fatigue coefficient **b = 0.10** と報告している（同 [18] Fig. 13(b), Fig. 18, Fig. 24、および繊維含有率 30–42% 帯の D155B / D092D / A130C 等で b ≈ 0.090–0.108 を実測）。同データベースの log-log 表現 S/S₀ = B·N^(−1/n)（同 [18] Eq. 7）では、R = 0.1 の longitudinal データに対し n = 11.6（10³–10⁸ cycles, [18] Table 12）と報告される。両表現は数学的に厳密に等価ではないが、いずれも m = 10 と同程度のオーダーにあり、本研究の m = 10 の仮定と矛盾しない。

初期解析で使用した簡易Rainflow（ハーフサイクルカウント）との比較を§4.1で報告する。

### 3.5 DEL Matrix and Weight Calibration

DELマトリクスの各セルは6シード平均値とする。風速VとTI_directの2変数からDELを推定する線形モデル:

```
DEL̂_norm = b_V × V_norm + b_TI × TI_norm        （当てはめる回帰式）
w_V = b_V / (b_V + b_TI),  w_TI = b_TI / (b_V + b_TI)   （報告する支配因子比率）
```

V_norm および TI_norm は min-max 正規化により [0, 1] にスケーリングした（V_norm = (V − V_min) / (V_max − V_min), TI_norm = (TI − TI_min) / (TI_max − TI_min)）。同様に DEL_norm も min-max 正規化を適用した。LinearRegression（正値制約、切片なし）で係数 b_V・b_TI を当て、和が1になるよう正規化した値を w_V / w_TI（支配因子比率）とする。w_V・w_TI は寄与の比であり、それ自体を回帰係数として DEL_norm の予測に使う式ではない（例：MM82 では b_V = 0.667、b_TI = 0.253、w_V = 0.725、w_TI = 0.275）。報告する R² は係数 b による当てはめの値である。当てはめ方の影響を見るため、切片ありで当てた値も併記する（Table 10）。2機種の比較には、いずれも6シード平均・標準Rainflowのマトリクス（Table 7・Table 9）を用いる。

**長期DEL（Table 7b, NREL 5MW）**: 実装（`06_lifetime_del.py`）は、V = 4, 6, …, 18 m/s の各ビン（幅 2 m/s）について、Weibull 分布（k = 2, c = V_ave / Γ(1 + 1/k)）の確率密度 × 2 m/s を重み w(V) とし、各 V での代表TIを NTM の式 TI(V) = I_ref × (0.75 + 5.6/V) で与え、DELマトリクスをTI方向に線形補間（格子端では端の値）して DEL(V, TI(V)) を求める。長期DEL は m 乗平均 DEL_life = [Σ w(V) DEL(V, TI(V))^m / Σ w(V)]^(1/m)（m = 10）であり、重みは 4〜18 m/s のビンの範囲で正規化している。この集約は損傷等価の m 乗平均であり、サイトDEL（§3.7）の算術平均とは定義が異なる。

### 3.6 Penmanshiel SCADA Dataset

**Table 4: Penmanshiel Wind Farm Overview**

| Item | Description |
|---|---|
| Data source | Zenodo DOI: 10.5281/zenodo.5946808 (CC-BY 4.0) |
| Turbine model | Senvion MM82 (2.05 MW, D=82 m, HH=59 m) |
| Number of turbines | 14 (numbered T01–T15, no T03; this study: 5 turbines)* |
| Time resolution | 10-min averages |
| Period | 2016–2021 (main analysis: 2020 full year) |
| Location | Penmanshiel, Scotland (onshore) |
| Commissioning | September 2016 |

*The farm's turbines are numbered T01–T15 with no T03 (14 units; Zenodo static metadata). The fleet analysis (§4.6) uses the five turbines with complete 2020 monthly coverage after QC filtering (T01, T02, T04, T05, T06). T07 (6 months) and T11 (3 months) had only partial 2020 coverage in the processed dataset and were excluded from annual inter-turbine statistics; the remaining turbines had substantially higher missing-data rates and were excluded to ensure consistent monthly DEL estimation.

TIは10分値からの直接計算（IEC 61400-1:2019 [7] のTIの定義 σ/V に対応する式）:

```
TI = σ_V,10min / V_10min
```

SCADAに "Wind speed, Standard deviation (m/s)" 列が直接提供されており、bin近似を経由しない。風速の計測位置がTIの値に与える影響は本研究では評価していない。

### 3.7 Site DEL Estimation Pipeline

サイトDEL推定は以下の手順で実施する（実装: `phase3_scada/penmanshiel_del_perrecord.py`）:

1. SCADAの各10分レコードについてV_10minとTI_directを取得
2. **各10分レコードごとに**DELマトリクスからbilinear interpolationでDEL(V, TI)を推定
3. 月次・年次で集計し、時系列トレンドを評価

集計の定義は以下の通りとする。

- **月次DEL（タービン別）**: 当月のQC通過レコードのDEL値の単純平均
- **フリート月次DEL**: 対象タービンの月次DEL値の単純平均（タービン等価重み。欠測率の差による偏りを避けるため、レコード合算ではなくタービン別月次値を平均する）
- **年間DEL**: 利用可能な月次DEL値の単純平均（月等価重み）

**集約値の意味に関する注記**: 上記の月次・年間値は10分DELの**算術平均**であり、荷重環境の相対比較のための指標である。損傷等価の意味での期間DEL（べき平均 mean(DEL^m)^(1/m)、m = 10）とは異なる。後者は高荷重レコードに支配されるため大幅に高い値となり（T01 2020年の試算で算術平均比 約+85%）、寿命評価目的の集約にはべき平均が適切となる。本研究の主張範囲（月次・台間の相対比較）では算術平均を採用し、損傷等価集約への拡張は今後の課題とする（§5.4, Limitation 5）。

**グリッド範囲外レコードの取り扱い**: DELマトリクスの格子範囲は V = 4〜18 m/s、TI = 8〜20% である。範囲外のレコードは補間前に格子境界へクリップする（例: カットイン風速 3.5 m/s 以上・格子下限 4 m/s 未満のレコードは V = 4 m/s として評価される）。2020年の5台ではQC通過レコードの約19%（V軸 約8%、TI軸 約13%）が少なくとも一軸でクリップの対象となる。クリップは分布の裾の荷重寄与を平坦化する方向に働くが、月次・年次の相対比較を主張範囲とする本研究では許容可能と判断した（§5.4, Limitation 5）。なお、月次集計値（V_mean, TI_median）の点で一回だけ補間する簡便法との比較を §4.6.4 に示す。

品質管理（QC）: 以下の閾値でレコードを除外した。

- **V < 3.5 m/s**: Senvion MM82のカットイン風速（3.5 m/s）未満であり、発電運転外のデータを排除
- **P < 0**: 発電運転中に負の出力は物理的に発生しないため、停止中・消費電力モードのレコードを除外
- **TI > 0.5**: IEC 61400-1:2019 [7] のNTMモデルにおいて想定されるTI範囲を大幅に超過する値（TI=50%は極端な非定常状態を示す）。工学的判断に基づく外れ値除去閾値として設定（下限 TI < 0.005 も同時に除外）

2018年のQCによる除去率は35%と高く、主にV < 3.5 m/s（カットイン以下の低風速期間）が主要因であった。この高い除去率はデータ品質の限界を示しており、§5.3で議論する。

### 3.8 Power Performance Indicators (Cp_max, AEP_est)

Table 13 の V_mean・Cp_max・AEP_est と Table 14 の Cp_max は、DEL推定とは別のQC（パワーカーブ用）を通したレコードから算出した（実装: Table 13 は `phase3_scada/penmanshiel_power_curve.py`、Table 14 は `phase3_scada/penmanshiel_longitudinal.py`。両者の手順は同じ）。

- **QC**: 密度補正風速（SCADA の "Density adjusted wind speed"）1〜25 m/s、出力 −50 kW〜定格の1.1倍のレコードを残し、(a) 出力指令値が定格の95%未満かつ風速 > 8 m/s、(b) 3翼平均ピッチ角 > 15° かつ風速 4〜12 m/s、(c) ナセル周囲温度 < −3 °C のレコードを除外する
- **パワーカーブ**: 密度補正風速を幅 0.5 m/s の区間 (c − 0.25, c + 0.25]（c = 1.0, 1.5, …, 25.0）に分け、区間ごとの平均出力 P_mean（kW。3件以上の区間のみ）を求める。各区間の代表風速 V_bin は区間の中心 c とする（下の注）。QC は 25 m/s までを残すので、最上段の区間（中心 25.0）に入るのは 24.75〜25 m/s のレコードだけである。このレコードは 2020年・5台のQC通過 216,208 件中 6 件（タービンごとに 0〜2 件）で、T01 の各年（2016〜2021）でも3件に満たないため、最上段の区間は「3件以上」の条件で除かれ、Cp_max・AEP_est には入らない。仮にこの範囲を定格出力の1区間として足しても AEP_est の増分は 1.3 MWh（0.02%）以下である（`tools/reference_audit/scripts_2026-11-16/n7_topbin_check.py`・`n10_rerun_check.py`）<!-- 作業メモ（2026-11-17）: この日の改修まで、区間の境界は 24.75 m/s で終わり、24.75〜25 m/s のレコードはどの区間にも入らなかった（Codex codex-05 指摘5）。中心 25.0 の区間を足して再実行し、ビン別の結果・Cp_max・AEP_est が区間を足す前と同じであることを確かめた。 -->
- **Cp_max**: 各区間で Cp = P_mean × 1,000 / (0.5 ρ_ref A V_bin³)（P_mean を W に換算。ρ_ref = 1.225 kg/m³、A = π × 41² m²）を求め、0〜0.65 の範囲外を除いたうえで、V_bin が 5〜10 m/s の区間における最大値をとる
- **AEP_est**: AEP_est = Σ_bin P_mean(V_bin) × f(V_bin) × 0.5 m/s × 8,760 h ÷ 1,000（MWh/年）。P_mean が負または欠損の区間は除く。f は Weibull 分布（k = 2、c = V_mean / Γ(1 + 1/k)）の確率密度、V_mean は同じQC通過レコードの密度補正風速の平均

これらは公開SCADAからの概算値で、台間・年次の相対比較に用いる。AEP_est は各タービン・各年の V_mean から Weibull 分布を仮定しているため、風速分布の形の違いは反映しない。

**代表風速についての注**: 区間内の平均風速と区間の中心の差は、中心 5〜10 m/s の区間で中央値 0.00 m/s（−0.12〜+0.05 m/s。2020年・5台）である。代表風速に区間の中心ではなく区間内の平均風速を用いると、2020年の Cp_max は 0.479〜0.493 となり（中心では 0.484〜0.492）、タービンごとの差は最大 0.009、T01 と T06 の順位が入れ替わる。台間の Cp_max の差（最大 0.008）は、この代表風速の取り方による差と同程度である（`tools/reference_audit/scripts_2026-11-16/n7_rerun_check.py`。§5.4 Limitation 13）。<!-- 作業メモ（v10.6）: v10.5 までの実装は区間の上端 c + 0.25 を代表風速にしており（N-7）、Table 13・14 の Cp_max は 0.444〜0.451・0.412〜0.454、AEP_est は 6,010〜6,506 MWh だった。v10.6 でコードのラベルを区間の中心に直して再実行した。新しい値は旧値より Cp_max で 9.1〜9.7%、AEP_est で 5.3〜5.7% 高い。ビンごとの件数と平均出力は変わらない。 -->

---

## 4. Results

### 4.1 Rainflow Implementation Comparison

ASTM E1049系標準Rainflow（4点法）と、本研究の初期実装である簡易Rainflow（ハーフサイクルカウント）の比較をTable 5に示す。方法上の注意点として報告する（§1.4）。

**Table 5: Rainflow Implementation Comparison (NREL 5MW, 40 single-seed cases)**

| Metric | Value |
|---|---|
| Mean error (simple vs. standard) | **42%** (simple systematically underestimates) |
| Maximum error | **76%** (V=4 m/s, TI=12%) |
| Error trend | Larger at low wind speeds (V=4–8 m/s: 50–76%), smaller at high speeds (V≥12 m/s: 12–40%) |

*Error is defined as |DEL_standard − DEL_simple| / DEL_standard × 100% (40 single-seed cases). A mean error of 42% relative to the standard value corresponds to the standard implementation yielding on average ~1.7× the simple-count DEL.*

本研究の簡易実装（ハーフサイクルカウント）は、とくに低風速域（V=4〜8 m/s）でDELを大きく過小評価した。この簡易実装は標準Rainflowの代替として用いることはできない。

> Figure 1: Rainflow comparison — standard vs. simple DEL by wind speed and TI  
> → `fig_rainflow_comparison.png`

### 4.2 Multi-Seed Reproducibility

**Table 6: Multi-Seed DEL Statistics (NREL 5MW, 240 cases)**

| Metric | Value |
|---|---|
| CV overall mean | **8.9%** |
| CV median | **5.9%** |
| CV maximum | **35.1%** (V=4 m/s, TI=8%; low-TSR instability) |
| CV range for V ≥ 8 m/s | 1.8–14.4% |

V=4 m/sでは低TSR（翼端速度比が低く空力が不安定）により確率的変動が大きいが、実用的な疲労評価ではV ≥ 6 m/sの寄与が支配的であり、低風速ビンの高CVは長期DELへの影響が限定的である。

> Figure 2: Coefficient of variation (CV) of DEL across six seeds, grouped by wind speed (V = 4–18 m/s), for all five TI conditions (NREL 5MW, DLC 1.2). Each box shows the distribution of CV values across TI levels at a given wind speed.  
> → `fig_cv_boxplot.png`

### 4.3 NREL 5MW DEL Matrix

Table 7にNREL 5MW参照タービンのDELマトリクス（6シード平均、標準Rainflow）を示す。

**Table 7: NREL 5MW DEL Matrix (kN·m, DLC 1.2, standard Rainflow)**

| V \ TI | 8% | 12% | 14% | 16% | 20% |
|:---:|---:|---:|---:|---:|---:|
| 4 | 523 | 763 | 840 | 799 | 1,004 |
| 6 | 942 | 1,456 | 1,654 | 1,839 | 2,240 |
| 8 | 1,845 | 2,485 | 2,966 | 3,350 | 3,864 |
| 10 | 2,517 | 3,337 | 3,855 | 4,215 | 5,000 |
| 12 | 3,327 | 4,298 | 4,718 | 5,281 | 6,388 |
| 14 | 3,927 | 5,018 | 5,338 | 6,004 | 6,894 |
| 16 | 4,283 | 5,516 | 6,029 | 6,438 | 7,796 |
| 18 | 4,682 | 5,944 | 6,515 | 6,988 | 8,139 |

> Figure 3: NREL 5MW blade root flapwise DEL heatmap (kN·m). Horizontal axis: wind speed V (m/s); vertical axis: turbulence intensity TI (%); color scale: 6-seed mean DEL (kN·m). DLC 1.2, standard Rainflow, m = 10.  
> → `fig_del_heatmap.png`

重み較正結果（NREL 5MW, §3.5 の手順・切片なし）: w_V = 0.740, w_TI = 0.260（R² = 0.939）。このマトリクスの範囲では、風速の寄与がTIの寄与より大きい。

Weibull風速分布（k=2）とNTM式によるTI-V関係を用いた長期DEL（各 V に NTM の代表TIを与えた近似。算出法は §3.5）をTable 7bに示す。

**Table 7b: Lifetime DEL by IEC Class (NREL 5MW, kN·m)**

| IEC Class | Class I (Vave=10.0 m/s) | Class II (Vave=8.5 m/s) | Class III (Vave=7.5 m/s) |
|---|---|---|---|
| Class C (I_ref=0.12) | 5,045 | 4,829 | 4,614 |
| Class B (I_ref=0.14) | 5,574 | 5,354 | 5,133 |
| Class A (I_ref=0.16) | 6,102 | 5,867 | 5,630 |

> Figure 3b: Lifetime DEL sensitivity to IEC class  
> → `fig_lifetime_del_sensitivity.png`

### 4.4 MM82 Scaling Consistency Check

2つのモデルのDEL比を理論比 (R_MM82/R_NREL)³ と比べる。MM82相当モデルはNREL 5MWを幾何縮小して作成し、両者は同じ翼型データを用いるため、この比較は縮小の実装が一貫しているかの確認（内部一貫性の確認）であり、実機MM82に対する妥当性を示すものではない。

代表条件（V=10 m/s, TI=14%）の結果をTable 8に示す。

**Table 8: DEL Ratio at the Representative Condition (V=10 m/s, TI=14%)**

| Metric | 6-seed means | Seed 1 vs. seed 1 |
|---|---|---|
| MM82 DEL | 959 kN·m | 996 kN·m |
| NREL 5MW DEL | 3,855 kN·m | 3,507 kN·m |
| DEL ratio (MM82 / NREL 5MW) | **0.249** | 0.284 |
| Theoretical ratio (R_MM82/R_NREL)³ | 0.276 | 0.276 |
| Deviation from theory | **−9.8%** | +3.1% |

*Seed-wise ratios (MM82 seed k / NREL 5MW seed k, k = 1–6) range from 0.236 to 0.284. DEL values are 1 Hz equivalent DELs (§3.4).*

同じ代表条件でも、比べるシードの組によって理論比からの偏差は −9.8%（6シード平均どうし）から +3.1%（シード1どうし）まで変わる。単一条件の値はシード間変動の影響が大きいため補助的な確認と位置づけ、全40条件の統計量（Table 8b）を主に用いる。

**全条件の統計量**: 全40条件（8V × 5TI、各6シード平均）のDEL比率（MM82 / NREL 5MW）の統計量をTable 8bに示す。

**Table 8b: DEL Ratio Statistics Across All V×TI Conditions**

| Metric | Value |
|---|---|
| Mean ratio | **0.263** |
| Median ratio | 0.260 |
| Std | 0.020 |
| Min | 0.208 (V=4 m/s, TI=12%) |
| Max | 0.326 (V=6 m/s, TI=8%) |
| Mean deviation from theory (0.276) | **−4.6%** |

V=4 m/sでは低TSR不安定性（§4.2と整合）により散らばりが大きく（ratio: 0.208–0.263）、V≥8 m/sでは安定する（風速別平均 0.255–0.286、セル単位 0.249–0.297、風速別の std ≤ 0.007）。5TIレベル間の平均比率差は0.011以内である。TI別の比の標準偏差は TI=8% で 0.031（範囲 0.222–0.326）、TI=20% で 0.011（0.254–0.283）と低TIで大きく、V≥8 m/s に限ると 0.011–0.016 である。Figure 4(b)は比の風速依存性を可視化している。

全体の平均偏差−4.6%について、2つのモデルは同じ翼型データを用いるため、偏差を翼型プロキシによる空力特性差に帰属することはできない。仮説：偏差は、縮小時に幾何相似から外した設定（ブレード質量の指数 2.3、定格回転数・ギア比・ナセル質量などの仮定値、Table 2–3）や制御の応答の違いを含む可能性がある。

この内部一貫性（全40条件平均偏差−4.6%）は、MM82相当モデルを月次・台間・風況条件間の相対比較に用いる前提（縮小によってDEL(V, TI)の形が大きく崩れていないこと）と矛盾しない。ただし、相対比較の妥当性を実機データで確かめたものではない（§5.1, §5.4 Limitation 12）。

> Figure 4: Scaling consistency check — (a) NREL 5MW vs. MM82 DEL scatter, (b) DEL ratio by wind speed  
> → `fig_scaling_validation.png`

### 4.5 MM82 DEL Matrix and Weight Calibration

**Table 9: MM82 Proxy DEL Matrix (kN·m, DLC 1.2, 240 cases)**

| V \ TI | 8% | 12% | 14% | 16% | 20% |
|:---:|---:|---:|---:|---:|---:|
| 4 | 116 | 159 | 206 | 210 | 261 |
| 6 | 307 | 416 | 440 | 548 | 618 |
| 8 | 547 | 706 | 841 | 950 | 1,094 |
| 10 | 647 | 866 | 959 | 1,072 | 1,271 |
| 12 | 841 | 1,079 | 1,267 | 1,324 | 1,623 |
| 14 | 1,044 | 1,263 | 1,367 | 1,524 | 1,804 |
| 16 | 1,125 | 1,403 | 1,564 | 1,712 | 1,999 |
| 18 | 1,193 | 1,520 | 1,664 | 1,853 | 2,180 |

> Figure 5: MM82 proxy blade root flapwise DEL heatmap (kN·m). Horizontal axis: wind speed V (m/s); vertical axis: turbulence intensity TI (%); color scale: 6-seed mean DEL (kN·m). DLC 1.2, standard Rainflow, m = 10.  
> → `fig_del_heatmap_mm82.png`

**Table 10: Weight Calibration — NREL 5MW vs. MM82 (same conditions: 6-seed mean, standard Rainflow, min-max normalization)**

| | NREL 5MW | MM82 |
|---|:---:|:---:|
| w_V (no intercept) | 0.740 | **0.725** |
| w_TI (no intercept) | 0.260 | **0.275** |
| R² (no intercept) | 0.939 | **0.943** |
| w_V / w_TI (with intercept) | 0.709 / 0.291 | 0.702 / 0.298 |
| R² (with intercept) | 0.957 | 0.954 |

*w_V / w_TI are the fitted non-negative coefficients normalized to sum to one; R² refers to the fitted regression before this normalization (§3.5). An earlier NREL 5MW value (w_V = 0.810, w_TI = 0.190, R² = 0.926; `06_calibrate_weights.py`, `results/phase4_weights_calibrated.json`) was fitted with an intercept to the single-seed, simple-Rainflow matrix (`results/del_matrix.csv`) and is not comparable with the MM82 values.*

同じ条件で当てると、w_TI の機種差は 0.015（切片なし: 0.260 → 0.275）または 0.007（切片あり: 0.291 → 0.298）と小さい。較正されたw_V / w_TI は**このモデル・この条件下での支配因子比率**であり、普遍係数ではない。

**Note on R² interpretation**: R² = 0.939–0.957 captures the overall variance, but residual analysis has not been conducted. DEL-V非線形性（§5.4, Limitation 5）を考慮すると、V/TI端部で系統的偏差が存在する可能性がある。本線形モデルは支配因子比率の把握を目的としており、局所的な予測精度は限定的である。

### 4.6 Penmanshiel Site DEL

#### 4.6.1 TI Measurement Comparison

本研究の初期実装で用いたビン近似TIと直接計測TIを、同じPenmanshielのレコードに当てて比較した（Table 11）。方法上の注意点として報告する（§1.4）。

**Table 11: TI Methods Applied to the Same Records (Penmanshiel 2020, 5 turbines × 12 months = 60 turbine-months)**

| Method | Bin-averaged approximation | Direct 10-min |
|---|---|---|
| Formula | Per turbine-month: records with V > 4 m/s are grouped into 1 m/s bins; for each bin with ≥ 5 records, σ/μ of the 10-min mean wind speeds in the bin; averaged over bins | σ_V,10min / V_10min for each record; median per turbine-month |
| Records | QC-passed records (§3.7) used by the bin method (V > 4 m/s, bins with ≥ 5 records) | Same records |
| Median over 60 turbine-months | 0.0267 | 0.137 |
| Ratio (direct / bin) | Median 4.98 (range 4.31–6.30) | |

*Computed with `tools/reference_audit/scripts_2026-11-16/c6_codex_followup.py` (part D), which follows the bin procedure of the initial implementation (`phase3_scada/scada_analysis.py`). Using all QC-passed records for the direct method gives a median of 0.137 as well. All 60 turbine-months had at least one valid bin; 193 records were excluded by the ≥ 5 records rule.*

同じレコードで比べても、直接計測TIはビン近似の約5倍であった。ビン近似が計算しているのは、ビン内に集まった10分平均風速どうしのばらつき（σ/μ）であり、10分間の風速変動を表す10分値の標準偏差は使っていない（実装による事実）。この量が乱流強度の代理としてどの程度有用か、また今回の約5倍の差にビン幅・ビンの位置・ビン内の風速分布がそれぞれどれだけ寄与したかは検証していない。

#### 4.6.2 Monthly DEL Estimation (2020, MM82 Basis)

MM82 DELマトリクスを適用した月次DEL推定結果をTable 12に示す。

**Table 12: Penmanshiel Monthly DEL — Fleet Average (5 turbines, 2020, per-record interpolation)**

| Month | V_mean (m/s) | TI_median | DEL_est (kN·m) |
|---|---|---|---|
| Jan | 10.0 | 0.148 | 975 |
| Feb | 11.6 | 0.150 | 1,151 |
| Mar | 9.4 | 0.137 | 871 |
| Apr | 6.6 | 0.140 | 558 |
| May | 7.4 | 0.139 | 648 |
| Jun | 8.3 | 0.133 | 732 |
| Jul | 7.0 | 0.143 | 626 |
| Aug | 7.3 | 0.134 | 613 |
| Sep | 7.9 | 0.142 | 734 |
| Oct | 8.1 | 0.123 | 690 |
| Nov | 8.8 | 0.133 | 808 |
| Dec | 8.7 | 0.123 | 748 |

*各列は5台のタービン別月次値（§3.7 の定義）の単純平均。*

年間平均DEL: 750〜771 kN·m（2020年通年データを持つ5台のタービン間幅）。ピーク月: 2月（冬季北海低気圧による強風、タービン別月次の最大は1,161 kN·m = T01）。

> Figure 6: Penmanshiel monthly mean DEL (MM82 basis), 2020  
> → `fig_penmanshiel_monthly_del_mm82.png`

#### 4.6.3 Fleet Comparison (2020)

台間DEL比較（5台, 2020年）の結果をTable 13に示す。推定DELの台間変動幅は750〜771 kN·m（2.7%）と小さかった。ただし、この値は各タービンのSCADAの風速・TIを同じDELマトリクスに入れて推定したもので、TIの約13%のレコードは格子端（8%・20%）にクリップされている（§3.7）。マトリクスは一様な乱流場（TurbSim）で作成しているため、後流による非一様な流入の影響は推定DELに現れにくい可能性がある（仮説）。したがって、この結果はフリート内の荷重環境が均質であることを示すものではなく、本手法で推定した荷重指標の台間差が小さいことを示すにとどまる。

AEP_est の台間差はフリート平均比で最大 −3.3%（T05）であった。AEP_est は各タービンの V_mean から Weibull 分布を仮定して算出しているため（§3.8）風速差の影響を受けるが、V_mean がほぼ同じ T02（7.41 m/s）と T04（7.45 m/s）の間にも AEP_est に 4.3% の差があり、台間差を風速差だけで説明することはできない。

**Table 13: Penmanshiel Fleet Performance (2020)**

| Turbine | V_mean (m/s) | Cp_max | AEP_est (MWh) | Annual DEL (kN·m) |
|---|---|---|---|---|
| T01 | 7.62 | 0.492 | 6,849 | 766 |
| T02 | 7.41 | 0.486 | 6,453 | 771 |
| T04 | 7.45 | 0.492 | 6,728 | 761 |
| T05 | 7.32 | 0.484 | 6,351 | 767 |
| T06 | 7.30 | 0.488 | 6,475 | 750 |

*V_mean・Cp_max・AEP_est はパワーカーブ用QC（§3.8）を通過したレコードの密度補正風速に基づく性能統計であり、DEL集計（§3.7のQC）とは母集団が異なる。Cp_max・AEP_est は区間の中心を代表風速とした値である（§3.8）。*

#### 4.6.4 Sensitivity to the Aggregation Method

§3.7 のレコード別補間（本研究の主法）に対し、月次集計値（V_mean, TI_median）の点で一回だけ補間する簡便法を参照として比較した。簡便法は本研究の主法に対し、タービン別月次DELで +1.4〜+14.8%（平均 +6.9%、2020年・5台・60タービン月）、2020年の年間DELで +5.7〜+8.1% 系統的に高い値を与えた。この差は、(a) DEL-V 曲線の局所的な曲率（V ≥ 8 m/s 域では上に凸に近く、平均点での評価がレコード別評価の平均を上回る方向に働く）を主要因とし、(b) 格子境界へのクリップ（QC通過レコードの約19%が対象、§3.7）も寄与しうる複合効果と考えられる（仮説）。なお、QC通過レコードにおける V と TI の相関は弱い正（Pearson r ≈ +0.11、2020年5台）であり、V-TI 相関の寄与は小さいとみられる。

重要な点として、季節パターン（2月ピーク）と推定DELの台間差の小ささ（台間幅 約3%）は両方法で保存された。すなわち本研究の主張範囲である相対比較の結論は集計方法の選択に対して頑健であるが、**絶対値は集計方法の選択だけで約7%変動する**。これは翼型プロキシ（§5.1）と並ぶ絶対値の不確実性要因であり、絶対荷重を扱う後続研究では集計方法の明示が不可欠である。<!-- 作業メモ（v10.4 で本文から退避）: 比較の詳細は tools/reference_audit/paper123_consistency_audit_2026-07-02.md（A-9）。投稿時は補足資料として整える。 -->

### 4.7 Longitudinal Analysis (T01, 2016–2021)

**Table 14: T01 Longitudinal Trends (per-record interpolation)**

| Year | Period | V_mean (m/s) | TI_med | DEL_annual (kN·m) | Cp_max |
|---|---|---|---|---|---|
| 2016 | Jun–Dec | 7.67 | 0.114 | 602 | 0.452 |
| 2017 | Full year | 8.35 | 0.119 | 697 | 0.469 |
| 2018 | Full year | 8.16 | 0.127 | 694 | 0.483 |
| 2019 | Full year | 8.10 | 0.129 | 702 | 0.491 |
| 2020 | Full year | 8.66 | 0.133 | 766 | 0.492 |
| 2021 | Jan–Jun | 7.94 | 0.132 | 688 | 0.495 |

*Notes*: (a) 2016年のデータは6月から存在するが、営業運転開始日（Commercial Operations Date）は2016-09-01であり（Zenodo static metadata）、6〜8月は営業運転開始前の期間を含む。(b) V_mean・TI_medは当年のQC通過レコードに対する統計量、DEL_annualは月次DELの単純平均（§3.7）。Cp_maxはパワーカーブ用QCを通過したレコードから、区間の中心を代表風速として算出した値である（§3.8）。Table 12–14は単一のパイプライン（`penmanshiel_del_perrecord.py`）による統一集計であり、旧版に存在したフリート解析と縦断解析のスクリプト差（T01 2020: 810 vs 812）は解消されている。本文の2017→2020の変化（+68 kN·m, +9.8%）は丸める前の年次値（697.5→765.9 kN·m）から求めており、表の整数値からは +69 kN·m・+9.9% となる。(c) 2016年（6〜12月）と2021年（1〜6月）は部分年であり、含まれる季節が通年と異なる。部分年と通年の比較には季節の偏りが含まれる。

2017→2020のDEL増加（+68 kN·m, +9.8%）はV_mean増加（8.35→8.66 m/s）とTI_med増加（0.119→0.133）に連動している。これは今回のデータで得られた観察である。推定DELはレコードごとのVとTIからマトリクスで求めているため（§3.7）、入力した風況の分布から決まり、荷重の変化を風況と独立に確かめたものではない。なお、年平均風速やTI中央値が上がれば推定DELも必ず上がるわけではない（推定DELは風況の分布の形にも依存する）。2018〜2019年はV_meanが2017年を下回り、DELもほぼ横ばい（694〜702 kN·m）であった。2021年（1〜6月の部分年）はV_meanの低下とともにDELも688 kN·mと2017年水準（697 kN·m）に近い値であった。

一方、DELマトリクスを経由せずSCADAの出力と風速から求めた指標であるCp_maxは、通年の2017→2020で0.469→0.492と増加傾向を示した（2021年は部分年で0.495。原因未特定; 制御更新・補修・風速計ドリフト等の可能性; §5.3参照）。公開SCADA指標の範囲内ではCp_maxの低下傾向は観察されなかった。なお、このCp_max分析は荷重基盤構築（本論文の主目的）の範囲外の予備的探索である。

> Figure 7: T01 longitudinal trends, 2016–2021. (a) Annual mean blade root flapwise DEL (kN·m, MM82 proxy basis); (b) Cp_max (dimensionless). Error bars or shading, if shown, represent inter-month variability within each year.  
> → `fig_longitudinal_combined.png`

---

## 5. Discussion

### 5.1 Validity of the Scaling Approach

MM82相当モデルのDEL比率は理論予測（R³ = 0.276）と整合する：全40条件平均0.263で偏差−4.6%（Table 8b）、代表条件（V=10 m/s, TI=14%）の6シード平均どうしで0.249（−9.8%）、シード1どうしで0.284（+3.1%）（Table 8）。MM82相当モデルはNREL 5MWの幾何縮小で作成し、同じ翼型データを用いるため、この整合は縮小の実装が一貫していることを示す内部一貫性の確認であり、実機MM82に近いことや、相対比較の結果が実機で成り立つことを示すものではない。

Figure 4(b)・Table 8b に示すDEL比率の散らばりは、低風速（V=4–6 m/s）で大きく、TI別には低TIで大きい（比の標準偏差 TI=8%: 0.031、TI=20%: 0.011。V≥8 m/s に限ると 0.011–0.016）。高TIで相対比較の精度が低下する傾向はこの表からは見られない。また、同じ条件（6シード平均・標準Rainflow）で当てた重みの機種差は小さく（w_TI: 0.260 対 0.275、切片ありでは 0.291 対 0.298。Table 10）、機種間で支配因子比率が大きく異なるとは言えない。

本モデルは「MM82相当の近似モデル」であり、以下の不確実性を内包する:

- **翼型プロキシ**: Senvion MM82の翼型データは非公開であり、NREL 5MWの翼型（DU/NACA系列）で代替している。空力特性の差異がDELの絶対値と荷重の V・TI 依存性に影響する可能性がある。両モデルが同じ翼型を用いるため、この影響は本研究の内部一貫性の確認では検出できない
- **構造動特性**: スケーリング則は質量分布と剛性の主要な傾向を捉えるが、固有振動数・モード形状の精密な一致は保証されない。ブレード質量の指数（§2.2）と一部の諸元（Table 3）は本研究の仮定である
- **制御系**: ROSCO汎用コントローラはSenvion固有の制御ロジックとは異なる

したがって、本モデルの主張範囲は**絶対値の妥当性より相対比較**に置く。月次比較・台間比較・風況条件差の記述に用いるが、設計認証レベルの絶対荷重推定には使えない。相対比較の妥当性を実機で確かめるには、公開データの範囲でも、代理モデルのパワーカーブ・回転数・ピッチ角をPenmanshiel SCADAの実測と比べる外部照合が考えられる。本研究では実施しておらず、今後の課題とする（§5.4 Limitation 12）。

### 5.2 TI Measurement Methodology

同じPenmanshielのレコードに当てると、直接計測TI（60タービン月の中央値 0.137）はbin近似TI（同 0.0267）の約5倍（比の中央値 4.98）であった（Table 11）。bin近似は10分間の風速標準偏差を用いておらず、IEC 61400-1:2019 [7] のTIの定義（σ/V）とは別の量である。bin近似が計算するのはビン内の10分平均風速どうしのばらつきである（実装による事実）。仮説：この量は乱流強度の推定値としては使えない可能性がある（代理としての有用性は未検証）。DELマトリクスの入力にはTIの値が直接入るため、**SCADA由来のTIを用いる際は算出方法の確認が必要**である。この比較は本研究の初期実装との比較であり、方法上の注意点として報告する。

### 5.3 Wind Variability vs. Degradation

縦断分析（T01, 2016–2021）から得られる観察結果は以下の2点である:

1. **推定DELの増加（2017→2020で+9.8%）は、同期間のV_meanおよびTI_medの増加と連動していた**。推定DELは入力した風況の分布から決まるため、この対応は荷重の変化を独立に確かめたものではない
2. **公開SCADAで利用可能な指標の範囲内では、Cp_maxの低下傾向は確認されない**（通年の2017→2020: 0.469→0.492と増加傾向。2021年は部分年で0.495）

ただし、「劣化が存在しない」と結論づけることはできない:

- 微小なCp低下が風況年変動のノイズ（ΔV_mean ~0.6 m/s）に埋もれている可能性がある
- Cp_max増加およびTI_med経年増加（0.119→0.133）の原因が未特定（制御更新、補修、風速計ドリフト等）
- 2018年のQC除去率35%がデータ品質の限界を示す
- 部分年（2016・2021）と通年の比較には季節の偏りが含まれる

本分析が示しているのは、**風況から算出する推定DELはそれ自体では劣化の情報を含まないこと**、および**公開SCADAのみでは劣化検出には証拠が不足すること**である。劣化検出には、DELマトリクスを経由しない指標（性能指標、点検画像、補修履歴など）との統合が必要となる。

### 5.4 Limitations

1. **翼型プロキシによる空力近似**: MM82の翼型データは非公開であり、NREL 5MWの翼型をプロキシとして使用した。DEL絶対値の精度、荷重の V・TI 依存性、w_V/w_TI較正（§4.5）に影響しうる。両モデルが同じ翼型を用いるため、この影響はスケーリングの内部一貫性の確認（§4.4）では検出できない。このため主張範囲を相対比較に限定した
2. **ブレード質量の指数 λ_R^2.3 の仮定**: ブレードの単位長さ質量を λ_R^2.3 で縮小した（全質量では λ_R^3.3 ≈ 0.242 倍）。引用した経験則（Fingersh (2006) [15] の baseline 2.9158 / advanced 2.53、Bak et al. (2013b) [3b] の glass 2.17 / carbon 2.95）はいずれも全質量の指数で、同じ縮小比での全質量比は 0.282〜0.394、幾何相似では 0.276 である。採用値はこれらより軽い側にあり、経験則の傾向（小型ほど相対的に重い）と逆向きで、文献から導いた値ではない。この仮定はDELの絶対値と機種間のDEL比（§4.4）に影響しうるが、感度は評価していない
3. **DLC 1.2のみ**: 疲労設計には複数の設計荷重ケースを合成した評価が必要となるが、本研究はDLC 1.2単独である
4. **単一サイト**: Penmanshielの結果を他サイトに一般化するには追加検証が必要
5. **線形重みモデルとbilinear補間**: DEL-V関係は非線形であるが、支配因子比率の把握を目的に線形近似を使用した（R² = 0.939–0.957、Table 10）。DELマトリクスの8×5グリッドからのbilinear補間もグリッド端部で精度が低下する。また格子範囲外（V < 4 / V > 18 m/s、TI < 8% / TI > 20%）のレコードは境界にクリップして評価しており（QC通過レコードの約19%が対象）、分布の裾の荷重寄与は平坦化される（§3.7）。さらに集計方法の選択だけで年間DELの絶対値が約7%変動し（§4.6.4）、月次・年間値は10分DELの算術平均（荷重環境指標）であって損傷等価集約（m乗平均、算術平均比 約+85%）ではない（§3.7）。いずれも局所的な予測精度・絶対値精度に限界があることを示す
6. **スケーリング比率の風速依存性**: 全40条件のDEL比率は平均0.263（理論0.276に対し−4.6%）だが、V=4–6 m/sでは散らばりが大きい（0.208–0.326）。低風速域での相対比較精度は限定的である（§4.4 Table 8b）
7. **縦断分析の制約**: 補修履歴が未入手のため、Cp_maxに劣化が見られない原因として補修実施の可能性を排除できない。TI_medの経年増加（0.119→0.133）の原因も気象記録との照合が未実施（§5.3で議論）
8. **構造応答の線形性仮定**: スケーリング則は線形弾性範囲を仮定。非線形挙動は考慮していない
9. **MM82長期DEL未算出**: MM82プロキシでは翼型近似の不確実性が長期積算に蓄積するため、意図的に未算出とした。実測荷重との照合が得られた段階で実施すべき課題である
10. **DELの定義と解析時間**: 報告するDELは、600 s のシミュレーションから過渡60秒を除いた540 s の解析区間について求めた1 Hz等価DEL（N_eq = 1 Hz × 540 s）である（§3.4）。等価周波数・解析時間・S-N指数（m = 10）の取り方が異なる文献値とは、そのままでは比較できない
11. **MM82諸元の出典**: 定格回転数（17.1 RPM）・ギア比（105）・ナセル質量（65,000 kg）・ハブ質量（14,000 kg）は、公開資料による出典を確認できていないモデルの仮定値である（Table 3）。これらはDELの絶対値と機種間のDEL比に影響しうる
12. **外部照合の未実施**: スケーリングの確認は2つのモデル間の内部一貫性の確認であり（§4.4）、縮小モデルの応答を実機の計測と比べていない。公開データでも可能な照合（パワーカーブ・回転数・ピッチ角を Penmanshiel SCADA と比べる）は今後の課題である
13. **性能指標の代表風速**: Cp_max・AEP_est は、0.5 m/s の各区間の中心を代表風速とした概算である（§3.8）。区間内の平均風速を代表風速にすると 2020年の Cp_max はタービンごとに最大 0.009 変わり、これは台間の Cp_max の差（最大 0.008）と同程度である。AEP_est は Weibull 分布（k = 2）を仮定した相対比較用の概算である

---

## 6. Reproducibility

本研究で使用したすべてのデータソースは公開データである:

- **OpenFAST v3.5.1**: NREL公式リポジトリ（r-test v3.5.1含む）から無料入手可能 [1]
- **NREL 5MW参照タービン**: 定義文書 [2] およびOpenFAST付属入力ファイルとして公開
- **TurbSim v3.5.1**: OpenFASTスイートに同梱
- **ROSCO v2.10.1**: NREL公式GitHubリポジトリで公開 [9]
- **Penmanshiel SCADA**: Zenodo (DOI: 10.5281/zenodo.5946808, CC-BY 4.0) [5]
- **Rainflow**: Python `rainflow` 3.2.0 (PyPI, ASTM E1049系4点法)

MM82スケーリング入力ファイル（ElastoDyn, AeroDyn, ServoDyn）の生成手順はTable 2–3のスケーリング係数で再現可能であり、翼型データはNREL 5MWのプロキシをそのまま使用しているため、追加の非公開データは不要である。シミュレーション総ケース数480（NREL 240 + MM82 240）は、標準的な研究用計算機（8コア）で約48時間で完了する。

以下のスクリプト・設定ファイルがパイプラインの各段階に対応する（サイトDEL以外は `phase5_openfast_shm/openfast_cases/` からの相対パス）:

| Stage | Script / Config | Description |
|---|---|---|
| スケーリング | `scripts/mm82_00_create_model.py` | Table 2–3のスケーリング係数を適用し `template_mm82/` を生成 |
| 風場生成 | `scripts/01ms_generate_turbsim_inputs.py`, `scripts/02ms_run_turbsim.py`（NREL 5MW）／ `scripts/mm82_01_gen_turbsim.py`, `scripts/mm82_02_run_turbsim.py`（MM82） | TurbSim入力の生成と実行（V/TI/seed別、出力 `wind_ms/`・`wind_mm82/`） |
| シミュレーション | `scripts/03ms_generate_openfast_inputs.py`, `scripts/04ms_run_openfast.py`（NREL 5MW）／ `scripts/mm82_03_gen_openfast.py`, `scripts/mm82_04_run_openfast.py`（MM82） | OpenFAST入力の生成と実行（雛形 `template/`・`template_mm82/`、ケース `cases_ms/`・`cases_mm82/`） |
| DEL算出 | `scripts/05ms_extract_del_multiseed.py`（NREL 5MW）／ `scripts/mm82_05_extract_del.py`（MM82） | Rainflow計数 + DELマトリクス生成（NREL 5MW 側は Table 5 の簡易Rainflow比較も出力）。正規化は §3.4 のとおり N_eq = 1 Hz × T_analysis（1 Hz等価DEL） |
| 入力検査（共通） | `scripts/del_matrix_validation.py` | 下の2本が読むDELマトリクスの検査（8×5 格子・重複なし・有限の正値・6シード） |
| 重み較正（Table 10・切片なし） | `scripts/mm82_06_calibrate_weights.py` | LinearRegression（正値制約・切片なし）。MM82 の `results/phase4_weights_mm82.json` を再現・照合し、`--nrel` で同じ手順の NREL 5MW 値を表示 |
| 重み較正（Table 10・切片あり） | `tools/reference_audit/scripts_2026-11-16/c3_paper2_checks.py`（リポジトリ直下から） | 同じ2つのマトリクスに切片ありで当てた感度の値 |
| 旧重み（参考） | `scripts/06_calibrate_weights.py` | `results/del_matrix.csv`（単一シード・簡易Rainflow）に切片ありで当てた旧値 0.810/0.190（Table 10 注） |
| DEL比率統計（Table 8b） | `scripts/07_del_ratio_statistics.py` | 2つの6シード平均マトリクスから全40条件の比率と理論比からの偏差を算出し、`results/del_ratio_statistics.csv` を再現・照合。比の分布図（`fig_del_ratio_distribution.png`）は `scripts/08_fig_del_ratio_distribution.py` |
| 長期DEL（Table 7b） | `scripts/06_lifetime_del.py` | Weibull重み付き長期DEL（m 乗平均、§3.5） |
| サイトDEL（QC・補間・集計） | `phase3_scada/penmanshiel_del_perrecord.py`（リポジトリ直下から） | レコード別bilinear補間 + 月次・年次DEL集計（§3.7の定義を単一スクリプトで実装） |
| 性能指標（Table 13・14 の Cp_max・AEP_est） | `phase3_scada/penmanshiel_power_curve.py`, `phase3_scada/penmanshiel_longitudinal.py`（リポジトリ直下から） | パワーカーブ用QC・0.5 m/s ビン・Cp_max・Weibull AEP（§3.8） |
| TI方法比較（Table 11） | `tools/reference_audit/scripts_2026-11-16/c6_codex_followup.py`（引数 D、リポジトリ直下から） | 同じレコードにビン近似と直接計測を当てて比較 |
| 付録A・B | `scripts/dlc13_*.py`, `scripts/dlc21_*.py`, `scripts/dlc22_*.py` | DLC 1.3 / 2.1 / 2.2 のケース生成・実行・抽出 |
| 図表生成 | `scripts/paper2_figures.py` | 全Figure再生成 |

---

## 7. Conclusion

本研究は、NREL 5MW参照タービンからSenvion MM82相当への幾何スケーリング（λ_R = 0.651）とPenmanshiel公開SCADAの10分値TI直接計測を組み合わせることで、実サイトの疲労荷重環境を相対比較する基盤を再現可能な形で構築した。

主な成果:

1. **スケーリングの内部一貫性**: MM82相当モデルのDEL比率は理論予測（0.276）と整合した（全40条件平均−4.6%。代表条件 V=10 m/s・TI=14% では6シード平均どうしで−9.8%、シード1どうしで+3.1%）。これは縮小の実装の一貫性を示すもので、実機MM82に対する妥当性は示さない
2. **サイトDEL推定**: Penmanshielの年間平均DELは750〜771 kN·m（2020年通年5台, MM82相当モデル基準, レコード別補間, 1 Hz等価DEL。§3.4）。冬季（2月）にピークを示す季節性が見られた。集計方法の選択による絶対値の変動は約7%（§4.6.4）
3. **縦断分析**: 推定DELの年次変動（2017→2020で+9.8%）は同期間の風況（V_mean・TI_med）の増加と同じ向きであったが、推定DELは入力した風況の分布から決まるため、荷重を風況と独立に確かめたものではない。DELマトリクスを経由しない指標である Cp_max には、公開SCADA指標の範囲内で低下傾向は見られなかった。劣化検出には、風況から算出する荷重指標とは独立な情報が必要である

方法上の注意点として、本研究の初期実装との比較から次の2点を得た: (i) 簡易Rainflow（ハーフサイクルカウント）は標準Rainflow（ASTM E1049）に対しDELを平均42%過小評価した（標準値基準、単一シード40ケース）、(ii) 風速ビン内の統計量によるTI近似は、同じレコードの直接計測TIの約1/5の値を与えた（比の中央値 4.98、60タービン月）。

なお、MM82相当モデルの長期DELは翼型近似の不確実性蓄積を考慮し、意図的に未算出とした（§5.4, Limitation 9）。本基盤は荷重環境の定量化を目的としており、劣化の直接検出は対象外である。点検画像・補修履歴との統合による劣化進行リスク評価を次の研究段階として位置づける。

---

## Appendix A: DLC 1.3 (ETM) Supplementary Results

IEC 61400-1:2019 [7] DLC 1.3（Extreme Turbulence Model）の結果を参考として示す。8風速 × 6シード = 48ケース。

**Table A1: DLC 1.3 vs. DLC 1.2 Ratio**

| V (m/s) | DLC 1.3 DEL (kN·m) | DLC 1.3 / DLC 1.2 (TI=14%) |
|---|---|---|
| 4 | 3,496 | ×4.2 |
| 6 | 5,279 | ×3.2 |
| 8 | 6,698 | ×2.3 |
| 10 | 7,319 | ×1.9 |
| 12 | 8,643 | ×1.8 |
| 14 | 8,883 | ×1.7 |
| 16 | 8,781 | ×1.5 |
| 18 | 9,156 | ×1.4 |

DLC 1.3はDLC 1.2の1.4〜4.2倍のDELを生成する。低風速域で比率が最大（ETMの乱流強度がNTMを大幅に上回る）、高風速域ではピッチ制御により差が縮小する。

## Appendix B: DLC 2.1/2.2 Ultimate Load Assessment

DLC 2.1（グリッド喪失・全ブレード正常停止）およびDLC 2.2（Blade 1ピッチ固着）の終局荷重解析結果を参考として示す。各36ケース、TI=14%、MM82モデル。

**Table B1: DLC 2.1 Peak Loads**

| V (m/s) | Pre-fault peak (kN·m) | Post-fault peak (kN·m) | Ratio | DLC 1.2 DEL (kN·m) |
|---|---|---|---|---|
| 8 | 2,483 | 1,958 | 0.85 | 841 |
| 10 | 2,850 | 2,348 | 0.87 | 959 |
| 12 | 3,116 | 2,436 | 0.82 | 1,267 |
| 14 | 2,881 | 2,209 | 0.81 | 1,367 |
| 16 | 2,855 | 2,044 | 0.77 | 1,564 |
| 18 | 2,643 | 1,377 | 0.54 | 1,664 |

*Pre-fault peak・Post-fault peak は6シードそれぞれの区間内最大値 |RootMyb1| のうちの最大値。Ratio は「フォルト後ピークの6シード最大値 ÷ フォルト前ピークの6シード平均値」（`dlc21_03_extract_peaks.py`）であり、表の2列の単純な比ではない。*

DLC 2.1ではフォルト後ピークが常にフォルト前より低く、緊急ピッチによる荷重除荷が有効。

**Table B2: DLC 2.2 (Pitch Stuck) — Amplification vs. DLC 2.1**

| V (m/s) | DLC 2.1 post-peak (kN·m) | DLC 2.2 post-peak (kN·m) | Amplification |
|---|---|---|---|
| 8 | 1,958 | 1,955 | ×1.00 |
| 10 | 2,348 | 2,602 | ×1.11 |
| 12 | 2,436 | 2,502 | ×1.03 |
| 14 | 2,209 | 2,346 | ×1.06 |
| 16 | 2,044 | 2,885 | **×1.41** |
| 18 | 1,377 | 2,875 | **×2.09** |

DLC 2.2は高風速域（V ≥ 16 m/s）でDLC 2.1比 ×1.4〜2.1の非対称荷重増大を示す。ピッチ冗長性のない機種では終局設計の支配ケースとなりうる。

---

## 必須図表一覧

### 図（Figures）

| # | 内容 | ファイル | 本文/付録 |
|---|---|---|---|
| Fig. 1 | Rainflow comparison (standard vs. simple) | `fig_rainflow_comparison.png` | 本文 §4.1 |
| Fig. 2 | CV boxplot by wind speed | `fig_cv_boxplot.png` | 本文 §4.2 |
| Fig. 3 | NREL 5MW DEL heatmap | `fig_del_heatmap.png` | 本文 §4.3 |
| Fig. 3b | Lifetime DEL sensitivity to IEC class | `fig_lifetime_del_sensitivity.png` | 本文 §4.3 |
| Fig. 4 | Scaling consistency check (scatter + ratio) | `fig_scaling_validation.png` | 本文 §4.4 |
| Fig. 5 | MM82 DEL heatmap | `fig_del_heatmap_mm82.png` | 本文 §4.5 |
| Fig. 6 | Penmanshiel monthly DEL (MM82) | `fig_penmanshiel_monthly_del_mm82.png` | 本文 §4.6 |
| Fig. 7 | Longitudinal trends (DEL + Cp_max) | `fig_longitudinal_combined.png` | 本文 §4.7 |
| Fig. A1 | DLC 1.2 vs. 1.3 DEL comparison (NREL 5MW, blade root flapwise moment, kN·m) | `del_comparison_dlc12_vs_dlc13.png` | 付録A |

### 表（Tables）

| # | 内容 | 本文/付録 |
|---|---|---|
| Table 1 | OpenFAST simulation config | 本文 §3.1 |
| Table 2 | Geometric scaling parameters | 本文 §3.2 |
| Table 3 | Key ElastoDyn parameters | 本文 §3.2 |
| Table 4 | Penmanshiel dataset overview | 本文 §3.6 |
| Table 5 | Rainflow comparison | 本文 §4.1 |
| Table 6 | Multi-seed statistics | 本文 §4.2 |
| Table 7 | NREL 5MW DEL matrix | 本文 §4.3 |
| Table 7b | Lifetime DEL by IEC class | 本文 §4.3 |
| Table 8 | DEL ratio at the representative condition (6-seed means / seed 1) | 本文 §4.4 |
| Table 9 | MM82 DEL matrix | 本文 §4.5 |
| Table 10 | Weight calibration (same conditions, with/without intercept) | 本文 §4.5 |
| Table 11 | TI methods applied to the same records | 本文 §4.6 |
| Table 12 | Monthly DEL (2020) | 本文 §4.6 |
| Table 13 | Fleet comparison | 本文 §4.6 |
| Table 14 | Longitudinal trends | 本文 §4.7 |
| Table A1 | DLC 1.3 results | 付録A |
| Table B1 | DLC 2.1 peak loads | 付録B |
| Table B2 | DLC 2.2 amplification | 付録B |

---

## DLC 1.3 / 2.1 / 2.2 の位置づけ

本論文の主張は「DLC 1.2に基づく疲労荷重推定基盤の構築」であり、DLC 1.3（ETM）およびDLC 2.1/2.2（終局荷重）は**補助的な文脈情報**として付録に配置する。

| DLC | 付録配置の理由 | 付録に残す価値 |
|---|---|---|
| **DLC 1.3 (ETM)** | DLC 1.2が疲労設計の基本ケースであり、ETMは極端条件の参考。本文に入れると主張が散漫になる | DLC 1.2との比率（×1.4〜4.2）は、NTM前提の限界を読者が把握するための指標として有用 |
| **DLC 2.1 (Grid Loss)** | 終局荷重は疲労荷重とは異なる評価カテゴリ（IEC 61400-1:2019 [7]）。論文の焦点を薄める | 緊急ピッチの荷重除荷効果（ratio 0.54–0.87）は、モデルの動的応答の妥当性を補足的に示す |
| **DLC 2.2 (Pitch Stuck)** | DLC 2.1と同じ理由。さらに、フォールトシナリオの網羅的分析は本論文のスコープ外 | 高風速域での非対称荷重増大（×2.09）は、将来のリスク評価研究への入力として参考値を残す |

付録の結果を本文に昇格させないのは、**主張範囲の明確性を維持するため**である。DLC 1.2単独での限界は§5.4で明記しており、付録はその限界を補完する位置づけとする。

---

## 査読で突っ込まれそうな点

| # | 想定質問 | 深刻度 | 対応状況 |
|:---:|---|:---:|---|
| 1 | MM82翼型プロキシでは絶対精度に限界がある | 中 | §5.1で主張範囲を相対比較に限定済み。理論比整合（全40条件平均−4.6%、代表条件の6シード平均どうし−9.8%）は内部一貫性の確認と位置づけ（v10.5）。実機との外部照合は未実施（Limitation 12）。**v2.0で1文主張にも限定を埋め込み済み** |
| 2 | DLC 1.2のみでは疲労設計の全体像が見えない | 中 | 付録A/BでDLC 1.3/2.1/2.2を提示。**v2.0で付録の位置づけ理由を明文化済み** |
| 3 | MM82の長期DELを示していない理由は？ | 中 | **v2.0で「意図的に未算出」の理由を§7 Conclusionに明記**（翼型不確実性の蓄積リスク回避） |
| 4 | 1年データ（2020）で季節性を議論するのは弱い | 低 | 縦断分析（2016–2021）で複数年の傾向を補完済み。全タービン縦断は今後の課題 |
| 5 | TI_med経年増加の原因不明 | 低 | §5.3で仮説を提示済み。気象記録照合は今後の課題として明記 |
| 6 | w_V/w_TIの物理的解釈は？ | 中 | **v2.0で「このモデル下の支配因子比率であり普遍係数ではない」と§4.5に明記済み** |
| 7 | Cp_maxが増加している理由の説明が不足 | 中 | **v2.0で複数の仮説（制御更新・補修・風速計ドリフト）を§5.3に追記済み** |
| 8 | 480ケースの計算コストは？ | 低 | **v2.0で§6 Reproducibilityに「8コア約48時間」と明記済み** |
| 9 | 「荷重環境の定量化基盤」は新規性が弱いのでは？ | **高** | **v3.0で§1.4 Methodological Contributionを新設**。v10.5 で寄与を2要素（スケーリングの内部一貫性と主張範囲の限定、公開データのみの再現可能性）に絞り、簡易Rainflow・ビン近似TIとの比較は初期実装との比較として「方法上の注意点」に下げた（仮：himinさん 未確認の既定）。新規性の弱さへの指摘は残りうる |
| 10 | Penmanshiel SCADAの品質は十分か（2018 QC 35%除去） | 低 | §5.3で指摘済み。データ品質の限界として誠実に開示する方が査読に有利 |
| 11 | DELの絶対値が文献の値と合わないのでは？ | 中 | v10.6 で抽出スクリプトの正規化を1 Hz等価（N_eq = 1 Hz × 540 s）に直し、DELの値を出し直した（§3.4、Limitation 10）。翼型プロキシ・質量指数・MM82諸元の仮定による絶対値の不確実性は残る（Limitation 1・2・11） |
| 12 | 縦断分析の「整合」は自明では？ | 中 | v10.5 で、推定DELは入力した風況の分布から決まり、風況との対応は荷重の独立な検証ではないことを目的3・Abstract・§4.7・§5.3・Conclusion に明記 |

---

## まだ言えないこと

1. **MM82実機の絶対荷重を高精度に再現した** — 翼型プロキシの不確実性、制御系の差異がある
2. **DEL推定だけでブレード劣化を検出した** — 縦断分析で劣化は確認されていない。検出方法論自体が未確立
3. **この重みやDEL基盤が他機種・他サイトにそのまま一般化できる** — 単一機種・単一サイトの結果
4. **TI_medの経年増加の原因を特定した** — 仮説段階（気象変動・植生変化・追加タービン等）
5. **Cp_maxに劣化がないことを証明した** — 風況差のノイズに埋もれている可能性を排除できない
6. **DLC 2.2の結果を設計判断に使える** — 翼型プロキシモデルの終局荷重は参考値のみ
7. **MM82基準の長期DEL（20年寿命相当）を算出した** — Weibull重み付きはNREL 5MWのみ実施。MM82プロキシでは翼型近似の不確実性が長期積算に蓄積するため、意図的に未算出とした。精度保証なき絶対値の報告を避ける判断であり、実測照合が得られるまで保留する
8. **縮小モデルが実機MM82の荷重応答を再現している** — DEL比の理論比整合は2つのモデル間の内部一貫性の確認であり、実機との照合ではない
9. **報告したDELの絶対値を文献値と照合した** — 定義は1 Hz等価DEL（解析時間 540 s）にそろえたが（§3.4）、文献値や実測値との照合は行っていない。翼型プロキシ・質量指数・MM82諸元の仮定による絶対値の不確実性も残る（Limitation 1・2・11）
10. **TIの方法比較は既存手法の評価である** — 比べたビン近似は本研究の初期実装であり、文献上の手法の評価ではない

---

## References

[1] OpenFAST Documentation, NREL, https://openfast.readthedocs.io/

[2] Jonkman, J., Butterfield, S., Musial, W., and Scott, G. (2009). Definition of a 5-MW Reference Wind Turbine for Offshore System Development. NREL/TP-500-38060.

[3a] Bak, C., Zahle, F., Bitsche, R., Kim, T., Yde, A., Henriksen, L.C., Natarajan, A., and Hansen, M.H. (2013). Description of the DTU 10 MW Reference Wind Turbine. DTU Wind Energy Report-I-0092. Technical University of Denmark.

[3b] Bak, C., Zahle, F., Bitsche, R., Kim, T., Yde, A., Henriksen, L.C., Hansen, M.H., Blasques, J.P.A.A., Gaunaa, M., and Natarajan, A. (2013). The DTU 10-MW Reference Wind Turbine. Sound/Visual production (digital), Danish Wind Power Research 2013, 28 May 2013. DTU Orbit.

[4] Tautz-Weinert, J. and Watson, S.J. (2017). Using SCADA data for wind turbine condition monitoring — a review. IET Renewable Power Generation, 11(4), 382–394.

[5] Plumley, C. (2022). Penmanshiel Wind Farm Data. Zenodo. DOI: 10.5281/zenodo.5946808.

[6] ASTM E1049-85 (2017). Standard Practices for Cycle Counting in Fatigue Analysis.

[7] IEC 61400-1:2019. Wind energy generation systems — Part 1: Design requirements.

[8] Malik, T.H. and Bak, C. (2025). Challenges in detecting wind turbine power loss: the effects of blade erosion, turbulence, and time averaging. Wind Energy Science, 10, 227–243. DOI: 10.5194/wes-10-227-2025.

[9] Abbas, N.J., Zalkind, D.S., Pao, L., and Wright, A. (2022). A reference open-source controller for fixed and floating offshore wind turbines. Wind Energy Science, 7(1), 53–73.

[10] Hayman, G.J. (2012). MLife Theory Manual for Version 1.00. Technical Report, revised October 19, 2012. National Renewable Energy Laboratory.<!-- 表紙の報告書番号は「NREL/TP-XXXXX」のまま（番号未付与。実物 p.1 で確認 2026-11-16） -->

[11] Colone, L. (2018). Cost-Effective Strategies for Wind Farm O&M: Topics in Structural Reliability, Load Analysis, Predictive Maintenance and Decision Making. PhD thesis, DTU Wind Energy PhD-0088. Technical University of Denmark. DOI: 10.11581/DTU:00000033.

[12] Dimitrov, N., Natarajan, A., and Kelly, M. (2015). Model of wind shear conditional on turbulence and its impact on wind turbine loads. Wind Energy, 18(11), 1917–1931.

[13] Matsuishi, M. and Endo, T. (1968). Fatigue of metals subjected to varying stress. Japan Society of Mechanical Engineers, Fukuoka, Japan.

[14] Downing, S.D. and Socie, D.F. (1982). Simple rainflow counting algorithms. International Journal of Fatigue, 4(1), 31–40.

[15] Fingersh, L., Hand, M., and Laxson, A. (2006). Wind Turbine Design Cost and Scaling Model. NREL/TP-500-40566. National Renewable Energy Laboratory.

[16] Robertson, A.N., et al. (2017). OC5 Project Phase II: Validation of Global Loads of the DeepCwind Floating Semisubmersible Wind Turbine. Energy Procedia, 137, 38–57. DOI: 10.1016/j.egypro.2017.10.333

[17] DNV GL (2015). DNVGL-ST-0376: Rotor blades for wind turbines. DNV GL AS.<!-- v10.5: 本文での引用を外した（m = 10 の推奨の記述を規格の実物で照合できていないため）。実物で確認できれば §3.4 に戻す。番号の詰め直しは投稿時に行う -->

[18] Mandell, J.F. and Samborsky, D.D. (1997). DOE/MSU Composite Material Fatigue Database: Test Methods, Materials, and Analysis. SAND97-3002. Sandia National Laboratories. DOI: 10.2172/578635.

[19] Natarajan, A., Dimitrov, N.K., William Peter, D.R., Bergami, L., Madsen, J., Olesen, N., et al. (2020). Demonstration of Requirements for Life Extension of Wind Turbines Beyond Their Design Life. DTU Wind Energy Report No. E-0196.

[20] Vera-Tudela, L. and Kühn, M. (2017). Analysing wind turbine fatigue load prediction: The impact of wind farm flow conditions. Renewable Energy, 107, 352–360. DOI: 10.1016/j.renene.2017.01.065.

[21] Herp, J., Ramezani, M.H., Bach-Andersen, M., Pedersen, N.L., and Nadimi, E.S. (2018). Bayesian state prediction of wind turbine bearing failure. Renewable Energy, 116, 164–172.

[22] Python `rainflow` library, version 3.2.0. PyPI. https://pypi.org/project/rainflow/

[23] Takeshita, R., Kawashima, Y., and Iida, M. (2024). 風車メンテナンス計画に資するSCADAデータを用いた荷重評価法の一考察 [Study of load assessment methods using SCADA data for maintenance planning]. Proceedings of the 46th Wind Energy Utilization Symposium (風力エネルギー利用シンポジウム), 46, 54–57. Japan Wind Energy Association. DOI: 10.11333/jweasympo.46.0_54.

---

## 改訂履歴

| Version | Date | 内容 |
|---|---|---|
| v1.0 | 2026-04-04 | 初稿完了 |
| v2.0 | 2026-04-04 | 査読耐性改訂: 1文主張スコープ限定、§4.5重み解釈修正、§5.3風況vs劣化再構成、§6再現性追加、参考文献[10]–[12]追加 |
| v3.0 | 2026-04-04 | 投稿準備改訂: 1文主張短縮、タイトル案刷新、§1.4新規性セクション新設、§4.7 Cp_maxトーンダウン、§5.1 Fig.4接続補強、§6スクリプト表追加、冗長箇所短縮（§4.3/§4.5/§4.6.1/Abstract） |
| v4.0 | 2026-04-04 | 最終表現調整: Abstract末文論文調化＋新規性1文追加、§4.4「物理的に妥当」→相対比較限定、§4.7/Abstract/§5.3/Conclusion Cp_maxに「公開SCADA指標の範囲内」限定統一、Conclusion MM82長期DEL段落圧縮→§5.4 #8へ移動、§1.1/§2.1/§5.1/§5.2/§5.3圧縮 |
| v5.0 | 2026-04-08 | 査読耐性強化: (1)§4.4スケーリング検証の単一ケース限界を明記＋統計的検証を今後の課題化、(2)参考文献[13]–[23]追加（Rainflow原著・スケーリングモデル原典・S-N曲線根拠・IEA Task 42・OpenFAST検証等）＋§2に引用統合、(3)§1.4新規性論証を「統合により初めて可能になる成果」で具体化、(4)§1.3 Obj.3から劣化検出含意を除去、(5)§3.7 QCフィルタ閾値の根拠追加、(6)IEC 61400-1:2019表記統一＋6シードを「minimum requirement」に修正、(7)§4.7 Cp_maxスコープ外注記追加、(8)§5.4 Limitations再構成：翼型プロキシ一本化・線形重みモデル限界・bilinear補間粗さ・スケーリング検証統計不足を追加 |
| v6.0 | 2026-04-10 | 構成整理・圧縮: (1)タイトル確定（Site-Specific...Case Study）、(2)Abstract→4ブロック構成に再整理、(3)§1.4圧縮（後半の新規性説明を3文に）、(4)§2.3圧縮（冗長表現削除）、(5)§4.4単一ケース限界の記述圧縮、(6)§4.5 R²注記圧縮、(7)§4.6.3簡潔化（結論→表の順に）、(8)§4.7 Cp_max注記圧縮、(9)Limitations 10→8項目（#4に線形モデル+補間統合、#6に補修履歴+TI_med統合）、(10)Conclusion Limitation番号整合 |
| v7.0 | 2026-04-10 | スケーリング検証の統計的強化: §4.4にTable 8b追加（全40条件のDEL比率統計: mean=0.263, std=0.020, 理論比からの偏差−4.6%）。V=4-6 m/sの散らばりと V≥8 m/sの安定性を定量化。Limitation #5を「統計的不足」から「風速依存性」に更新（n=1→n=40） |
| v8.0 | 2026-04-14 | 引用整合性修正（PDF精読による発見）: (1)§1.1 Malik 2025引用文脈修正（疲労荷重×エロージョン複合→AEP検出の文脈に訂正）、(2)§2.2 Fingersh/Bakスケーリング指数訂正（Fingersh 2006: R^2.9158/2.53、Bak 2013: Length^2.17/2.95を明記）、(3)§3.4 Mandell 1997からのm=10導出を明示（b=0.10→n=10の変換経路）、(4)§3.2 HH曖昧性解消（Jonkman Table 1-1のHub Height=90m、TowerHt=87.6mを明確化）、(5)§5.4 Limitationに「スケーリング指数λ_R^2.3の経験的選択」を追加（#2として挿入、以降番号シフト） |
| v9.0 | 2026-04-26 | 引用ハルシネーション修正: (1)§2.2 Bir & Jonkman 2007 [11]の引用を削除（PDF全頁精読の結果、論文主題はNREL 5MW aeroelastic stability解析であり、引用文「スケーリング則の限界」「翼型空力データの機種固有性」「幾何スケーリング限界」は論文中に該当議論なしと確認）、(2)文章を一般論として再記述、(3)参考文献[12]–[23]を[11]–[22]に繰り上げ＋本文中の引用番号を全て更新（[12]→[11], [13]→[12], ... [23]→[22]）。さらに(4)§参考文献[16]Robertson 2017 DOI追加（10.1016/j.egypro.2017.10.333、Crossref API検証で旧DOI .10.371は別論文を指していたと判明） |
| v9.1 | 2026-04-26 | Robertson 2017 引用文の弱体化（全頁精読による発見）: §2の「OpenFASTの妥当性はOC5プロジェクト等の第三者検証で確認されている」を「OpenFASTを含む複数の風力工学ツールはOC5プロジェクト等の第三者比較検証に参加しており、コード間の差異と実験との整合性が継続的に評価されている」に修正。OC5 Phase IIはfloating semisubmersibleが対象でonshore風車とは適用条件が異なる旨を併記。論文の実態は10-21%の過小評価（妥当性確認ではなく課題発見）であるため誇張表現を回避 |
| v9.2 | 2026-04-26 | §3.4「m = 10 の根拠」表現精緻化（Mandell 1997 pp.1-100 主張駆動精読による発見）: 旧版「Mandell 1997 から導出した m=10（b=0.10 → n=10 の変換経路）」「n = 1/b = 10 に相当する（b = 0.10〜0.14、n = 7〜10）」という単純逆数変換は Mandell 1997 内に直接的な変換式が存在しないことを反映し削除。新版では (1) DNVGL-ST-0376 を直接の出典として明確化、(2) Mandell 1997 [18] の b = 0.10 を独立した実験的支持として位置づけ（Fig. 13(b), Fig. 18, Fig. 24 と繊維含有率 30-42% 帯の D155B/D092D/A130C 実測値 b ≈ 0.090-0.108 を引用根拠として明示）、(3) Mandell の log-log 表現（Eq. 7）における実測 n = 11.6（Table 12, R=0.1, 10³-10⁸ cycles）も併記、(4) 両表現が数学的に等価ではないが m = 10 と同等のオーダーにあると明記 |
| v9.3 | 2026-04-26 | Hayman 2012 全頁精読による §2/§3.4 表現精緻化: (1)§2の「Hayman (2012) はMLifeツールによるDEL算出手法（ASTM E1049準拠Rainflow、等価サイクル数正規化）を体系化した」を「Hayman (2012) はMLifeツールによるDEL算出手法（Downing & Socie (1982) のone-pass Rainflow計数、等価サイクル数正規化）を体系化した」に修正し、ASTM E1049-85 を別文で「Downing & Socie アルゴリズムを業界標準として整理した規格」として分離記述。理由：Hayman 2012 はASTM E1049ではなく明示的に Downing & Socie (1982) を引用しており、ASTM E1049 が Hayman 2012 から直接来ているかのような誤解を回避。(2)§3.4 の「This convention follows Hayman (2012)」を「The DEL normalization framework (...) follows Hayman (2012). The specific values f^eq = 1 Hz and T_eq = 600 s are conventional choices consistent with the 10-minute simulation duration standardized in IEC 61400-1:2019」に修正。理由：Hayman 2012 内では f^eq, T_j は抽象パラメータとして定義されているのみで、N_eq=600 という具体値は論文内に存在しない。フレームワーク準拠と具体値選択の出典を分離 |
| v9.4 | 2026-04-27 | Colone 2018 全179頁完全精読による Reference [11] 差し替え＋引用文修正: (1)Reference [11] を Article I（Ocean Engineering 155:295-309, monopile fatigue reliability + IEC turbulence percentile + wave kinematic models）から PhD thesis 全体（DTU Wind Energy PhD-0088, DOI: 10.11581/DTU:00000033）に変更。理由：Article I は MC + HAWC2 aeroelastic simulation のみで SCADA データを使用せず、bin-averaged vs 直接計測 TI 比較も行っていないため、Paper 2 line 99/126 の主張の出典として不適切（引用文脈ハルシネーション）。PhD thesis 全体は Chapter 3 で wind farm scale の SCADA（pitch alarm log）と aeroelastic simulation の組み合わせによる fatigue load mapping を扱っており、line 126 の趣旨と整合する。(2)§2.3 line 126：「Colone et al. (2018) [11] はSCADAと空力シミュレーションの統合パイプラインを提案し、TI算出方法論の差異がDEL推定に大きく影響することを報告した」を「Colone (2018) [11] は wind farm scale で運用 SCADA（pitch alarm log）と aeroelastic simulation を組み合わせた fatigue load mapping の枠組みを PCE surrogate model で構築し、turbulence と wake angle が blade root flapwise DEL の主要 driver であることを Sobol 感度解析で示した」に修正。これは PhD thesis Chapter 3（§3.6 Wind farm load mapping）の実態（PCE surrogate, m=12 GFRP, DWM, Sobol indexes for blade root flapwise）と完全整合。(3)§2.3 末尾の「本研究の知見（bin近似 vs. 直接計測で4倍の差）はColone et al.の指摘を実データで裏付ける」を削除。Article I/PhD thesis ともに bin-averaged vs 直接計測比較は扱っていない。(4)§1.4 line 99：「既存文献の指摘（Colone et al. 2018 [11]）を裏付け」を「既存文献での同種指摘の有無は第10バッチで Vera-Tudela & Kühn 2017 / Dimitrov et al. 2015 を全頁精読後に確定」に書き換え。代替引用先は両論文取得後に確定 |
| v9.5 | 2026-04-27 | Natarajan 2020 LifeWind 全110頁完全精読による §2.3 line 126 のプロジェクト名ハルシネーション修正: 旧版「IEA Wind Task 42（寿命延長）[19] では、SCADAベースの荷重評価が寿命延長判断の重要な入力とされており、本研究はこの文脈に位置づけられる」を「DTU 主導の EUDP LifeWind project (Natarajan et al. 2020) [19] は、SCADA + aeroelastic + ML を組み合わせた寿命延長評価の体系化を行い、策定中の IEC 61400-28 標準への入力資料となっている。本研究は同方法論的文脈に位置づけられる」に修正。理由：参考文献 [19] (DTU Wind Energy E-0196) は Project no 64017-05114「Energy Technology Development and Demonstration Programme (EUDP)」資金による LifeWind project の成果報告書であり、IEA Wind Task 42 の output ではない（全110頁で IEA Wind Task 42 への言及なし、§5.3 で著者自身「The major EUDP Lifewind contributions」と明示）。書誌情報（著者・タイトル・年・出版者）は正しいが、所属プロジェクト名の誤帰属は Bir & Jonkman 2007 / Pandit 2023 / Colone 2018 と同種の引用文脈ハルシネーションパターン。修正により方法論的特徴（SCADA + aeroelastic + ML）と IEC 61400-28（策定中の寿命延長標準）への接続を明示。参考文献 [19] 自体は変更なし。Paper 1/Paper 2 v9.5 修正案ドキュメント（tools/reference_audit/batch10_round1_revision_proposals.md）の修正案③-案B を採用 |
| v9.6 | 2026-07-02 | 内部整合性監査（Paper 1-3 全文精査）に基づく機械的修正: (1) ヘッダのバージョン表記を v9.6 に統一（旧: ステータス行 v7.0 / 最終更新行 v9.4 / 改訂履歴・フッタ v9.5 の三重表記が残存していた）。(2) §2.1 の編集プレースホルダ「ASTM E1049-85 [規格番号は§3.4で参照]」を正規の引用番号 [6] に置換。(3) §1.4 の Vera-Tudela / Dimitrov 注記を精読進捗（Vera-Tudela 2026-06-11 精読完了・TI 方法論比較は扱われていないという負の発見）を反映した記述に更新。(4) §7 Conclusion の MM82 長期DEL 参照を「Limitation 8」→「Limitation 9」に修正（v8.0 での項目 2 挿入による番号シフトが Conclusion に未反映だった）。**非機械的な数値矛盾（Abstract/Conclusion の年間 DEL 1,497–1,742 vs Table 13 の 1,497–1,539、Table 4 の T01–T07 宣言 vs Table 12/13 の 5 台、Table 5 誤差の分母未定義、Table 13 vs 14 の T01 2020 値 1,503/1,507、就役 9 月 vs 2016 Jun–Dec データ）は実験ログ・Zenodo メタデータ照合が必要なため未修正**。詳細は `tools/reference_audit/paper123_consistency_audit_2026-07-02.md` |
| v9.7 | 2026-07-02 | 実データ照合による数値矛盾の解決（監査記録 A-6〜A-8, B-1 の事実確定分を適用）: (1) **年間DELレンジ 1,497〜1,742 → 1,497〜1,539**（Abstract・§4.6.2・Conclusion の3箇所）：phase3_scada/penmanshiel_monthly_del.csv の照合により、1,742 の正体は **T11 の3ヶ月分断片データの平均（1,741.9）** と確定。T11 は宣言されたタービンセット外で年間統計として不成立のため除外。5台（T01/T02/T04/T05/T06、各12ヶ月）の実レンジ 1,497.3〜1,539.2 を採用（Table 13 と整合）。(2) **タービン記述の訂正**：Zenodo static metadata により Penmanshiel は **T01–T15 の番号付けで T03 欠番**（14台）と確認。Table 4 の「this study: T01–T07」を「5 turbines」に訂正し、脚注で T07（6ヶ月）・T11（3ヶ月）の部分データ除外を明記。Abstract の「7台」→「5台」。(3) **Rainflow 誤差の方向修正**：算出スクリプト（05ms_extract_del_multiseed.py line 109）で誤差 = \|std−simple\|/std（**分母=standard**）と確定（mean 42.0%・max 75.7% は CSV 再計算と一致）。旧 Conclusion「標準は簡易版に対し平均42%高い」は分母の取り違え（正: 簡易版が標準を42%過小評価 = 標準は簡易比約1.7倍）のため修正。Table 5 に誤差定義の注記を追加。(4) **Table 14 に脚注追加**：(a) 2016年6〜8月は営業運転開始日（2016-09-01、static metadata で確認）以前を含む、(b) T01 2020 の 1,507（縦断スクリプト）vs 1,503（フリートスクリプト）は別集計経路による0.3%差。**新発見（未修正・判断待ち）**：§3.7 は「各10分レコードに bilinear 補間→月次集計」と記述するが、実装は**月次集計点（V_mean, TI_med）での一回補間**（T01 1月 1,904.5・2月 2,355.5 が手計算補間と完全一致）。DEL は V に凸なので Jensen の不等式により月次点補間は mean(DEL) を過小評価しうる。記述修正か再計算かは himinさん 判断待ち |
| v10.0 | 2026-07-03 | **A-9 案b 採用：サイトDELのレコード別補間への全面移行**（himinさん 承認の D1〜D3 に基づく）。(1) **実装刷新**：`phase3_scada/penmanshiel_del_perrecord.py` を新設し、§3.7 の記述どおり「QC通過の各10分レコードに bilinear 補間 → 月次集計」を実装。旧実装（月次集計点で一回補間）の値は参照列として同 CSV に併記。出力は `penmanshiel_monthly_del_v2.csv` / `penmanshiel_fleet_monthly_v2.csv` / `longitudinal_del_T01_v2.csv` / `longitudinal_annual_del_v2.csv`（旧 CSV は保全、git スナップショット 720d146）。(2) **集計定義の明文化（D1）**：月次=当月レコードの単純平均、フリート=タービン別月次値の単純平均（タービン等価重み）、年間=月次値の単純平均（月等価重み）を §3.7 に明記。(3) **クリップ規則の明文化（D2）**：格子範囲外レコードは補間前に境界へクリップ（V→[4,18]、TI→[0.08,0.20]）と §3.7 に明記、Limitation 5 にも追記。QC 記述の誤り（旧「V < 3 m/s」→実装は V < 3.5 m/s 除外）も修正。(4) **§4.6.4「Sensitivity to the Aggregation Method」新設（D3）**：簡便法（集計点補間）は主法に対し月次 +1.4〜+14.8%・年間 +5.7〜+8.1% 高い旨と、季節性・フリート均質性は両方法で保存される旨を開示。(5) **数値更新**：年間DEL 1,497〜1,539 → **1,393〜1,431 kN·m**（Table 13: T01 1,422 / T02 1,431 / T04 1,413 / T05 1,424 / T06 1,393）、Table 12 全12ヶ月更新（2月ピーク 2,136、タービン別月次最大 2,156 = T01 2月）、Table 14 全年更新（2016: 1,117 / 2017: 1,295 / 2018: 1,289 / 2019: 1,303 / 2020: 1,422 / 2021: 1,276）、縦断トレンド **+13.7% → +9.8%**（2017→2020、+127 kN·m）。(6) **旧版の表間不整合の解消**：Table 12–14 が単一パイプライン・単一QCによる統一集計となり、v9.7 注記の「T01 2020: 1,503 vs 1,507」問題は消滅。(7) 図6・図7 を新数値で再生成。検証：レコード別 2020 年間値は監査スクリプト a9_jensen_bias_check.py の値と完全一致、旧法参照列は旧公表 CSV と完全一致（連続性確認） |
| v10.1 | 2026-07-03 | **Codex 独立レビュー（gpt-5.5、読み取り専用）の指摘反映**。レビュー結果：実装（QC・クリップ・groupby・平均）と D1〜D3 定義の一致、Table 12/13/14 と v2 CSV の転記整合、旧法参照列の旧CSV完全一致は**すべて問題なし**と確認。指摘5件（高2・中2・低1）の採否と対応：(1) **高**：月次・年間DELの算術平均は損傷等価集約（mean(DEL^m)^(1/m)）と異なる → 採用。§3.7 に「集約値の意味に関する注記」を追加（Claude Code の独自検証で m=10 べき平均は算術平均比 約+85%＝T01 2020 と定量化）。**べき平均への移行是非は himinさん 判断待ちの新規事項**として監査記録に登録。(2) **高**：paper2_figures.py が旧CSVを参照し図6/7を旧値で上書きするリスク → 採用。fig 6/7 の読込を v2 CSV に切替（タイトルにも per-record 明記）。(3) **中**：「風況変動が主因」は因果帰属として過大 → 採用（Proposal Policy 整合）。Abstract・Conclusion を「風況変動と整合的」に弱化。(4) **中**：クリップ率の定量開示不足 → 採用。Codex 算出値を Claude Code が独立再計算で検証（2020年5台：V軸 8.0%・TI軸 12.7%・少なくとも一軸 19.2%）し、§3.7・§4.6.4・Limitation 5 に約19%を明記。(5) **低**：§4.6.4 の原因説明に実測補助を → 採用＋**仮説(b)の訂正**：V-TI 相関を実測したところ弱い正（Pearson r ≈ +0.11）で、v10.0 で記載した「V と TI の負の相関」仮説は本データで不成立と判明。(a) 曲率主因＋(b) クリップ寄与の構成に書き換え、相関の実測値を明記。§4.6.4 に「タービン別月次DELで」の限定も追加（フリート月次のみでは +2.0〜+12.3% のため） |
| v10.2 | 2026-07-05 | **修正案②案A + B-3 統計版主体化**（himinさん 決定 2026-07-05）: (1) **修正案②案A**：§2 の「Downing & Socie (1982) [14] が計算アルゴリズムを体系化した」を「現場データ処理向けの one-pass 実用アルゴリズム（Algorithm II）を提示した」に修正（全10頁精読の実態に整合。論文の自己定義は simple algorithms であり「体系化」は過大表現だった）。接続文の「このアルゴリズム」を「これらのアルゴリズム」に修正（ASTM E1049-85 が整理する対象は Algorithm I/II を含む複数アルゴリズムのため）。(2) **B-3**：スケーリング誤差の提示を統計版主体に変更。「どう作ったか」・貢献・§5.1・Conclusion 1・査読論点 #1 の5箇所で「全40条件平均−4.6%（Table 8b）」を主、「代表条件（V=10 m/s, TI=14%）6.5%（Table 8）」を従とする表記に統一。§4.4 の Table 8/8b 本体は変更なし |
| v10.3 | 2026-07-05 | **Codex 独立レビュー（v10.2 適用直後）の指摘反映**（2件・いずれも採用）：(1) **中**：§4.4 で単一ケース 6.5% の直後に「この整合性から使用可能と判断」とあり統計版主体方針と衝突 → 6.5% を「代表条件での補助確認」と位置づけ直し、使用可能性の判断文を Table 8b の後へ移動して「統計的整合性（全40条件平均−4.6%）に基づき判断」に変更。(2) **低**：「これらのアルゴリズム」の指示対象が曖昧 → 「ASTM E1049-85 はRainflow計数を含むサイクル計数法を業界標準として整理した規格」に書き換え（指示語を排し、規格の実態（サイクル計数法全般の Standard Practices）に即した表現へ） |
| v10.4 | 2026-11-16 | **機械的修正（全文点検 `tools/reference_audit/paper123_review_2026-11-16.md` のうち結論の強さに関わらない項目。himinさん指示）**: (1) Table 5 の表題「240 cases」→「40 single-seed cases」（比較は単一シード40ケース。`del_single_rainflow_comparison.csv` は40行、表注とも一致）。(2) Table B1 に注を追加：Ratio は「フォルト後ピークの6シード最大 ÷ フォルト前ピークの6シード平均」（`dlc21_03_extract_peaks.py:90`）で、表の Pre/Post 列（いずれも6シード最大）の単純な比ではない。値は変更なし。(3) §4.4 の比率範囲を `del_ratio_statistics.csv` に合わせて訂正：V=4 m/s「0.208–0.260」→「0.208–0.263」、V≥8 m/s「0.255–0.290」→「風速別平均 0.255–0.286、セル単位 0.249–0.297」。(4) §4.6.3 の「最大 −3.5%」にフリート平均比（T05）であることを明記（Table 13 の5台平均 6,227.8 MWh に対し T05 6,010 = −3.50%）。(5) §6 のスクリプト表を実在するファイルに差し替え（旧表の `turbsim_templates/`・`openfast_configs/`・`generate_mm82_inputs.py`・`compute_del_matrix.py`・`calibrate_weights.py` は存在しなかった）。長期DEL・付録の行を追加。(6) 参考文献 [10] の「NREL/TP-xxxx」を、実物表紙どおりの書誌（Technical Report, revised October 19, 2012）に変更。表紙の番号自体が「NREL/TP-XXXXX」で未付与。(7) 本文に残っていた作業メモ（§1.4 の精読予定、§4.6.4 の監査記録パス）を HTML コメントに退避。(8) フッタの版表記「v10.1 / 2026-07-03」を更新。**未適用**（himinさん の採否待ち）：縦断分析の「検証」の位置づけ、スケーリング検証の解釈と §5.1 の TI 依存記述、Table 10 の重みの比較条件（NREL 側は切片ありで当てた旧行列の値）、Table 8 の比（MM82 単一シード ÷ NREL 6シード平均、偏差は丸め前で 6.2%）、質量密度指数 2.3 の根拠づけ、TI 方法比較、方法未記載の項目、[3] Bak 2013 の分割（修正案 α/β） |
| v10.5 | 2026-11-17 | **全文点検の残り指摘の書き直し（`tools/reference_audit/paper123_review_2026-11-16.md` の P2-1〜P2-11・N-2〜N-4 と「一覧1」#3〜#6。himinさん指示「002 は原稿の書き直しを」2026-11-17）**。直し方に選択肢がある項目は Claude Code が保守側（本文を実装と実データに合わせ、数値は出し直さない）の既定を置いた＝**仮（himinさん 未確認の既定）**と付記。(1) **N-4 DEL の正規化**〔仮：値は出し直さず記述を実装に合わせた〕：§3.4 の表と注を実装どおり（解析区間 540 s、N_eq = 600/540）に書き換え、報告値は通常の1 Hz等価DEL（540 s の損傷 ÷ 540 サイクル）の 486^(1/10) ≈ 1.856 倍と明記。Table 1 の「600 s（+60 s 除去）」を「計 600 s、最初の 60 s を除き 540 s を解析」に訂正。Limitation 10 追加、Abstract・Conclusion に注記。根拠：`05ms_extract_del_multiseed.py:58-63,81-84`・`mm82_05_extract_del.py:44-48`・`dlc13_05_compare_del.py:41-45`、全 520 ケース（cases/ 40・cases_ms/ 240・cases_mm82/ 240）の .fst（TMax 600・DT 0.00625）と .outb（96,001 行・0〜600 s）を読んで解析時間が同一と確認、DLC 1.3 は入力の TMax 600 のみ確認（2026-11-17）。簡易 Rainflow も同じ正規化（`05ms_extract_del_multiseed.py:81-84`）。(2) **Table 8（N-2・#4）**：「MM82 シード1 ÷ NREL 6シード平均」の 0.258・6.5% を、同じ条件の比（6シード平均どうし 1,780/7,156 = 0.249・−9.8%、シード1どうし 1,850/6,511 = 0.284・+3.1%、シード別 0.236〜0.284）に差し替え。Abstract・§1.4・§5.1・Conclusion・査読論点 #1 の「6.5%」を整合。根拠：各ケースの .outb から再計算（NREL [6,510.9, 7,455.9, 7,224.5, 7,397.5, 7,299.7, 7,044.5]、MM82 [1,849.6, 1,764.2, 1,797.7, 1,805.5, 1,801.2, 1,661.4]）、`del_ratio_statistics.csv` の V10・TI14 行（−9.75%）。(3) **Table 10（P2-4・#5）**：同じ条件（6シード平均・標準Rainflow）で並べ直し：切片なし NREL 0.740/0.260（R² 0.939）・MM82 0.725/0.275（R² 0.943）、切片あり 0.709/0.291（0.957）・0.702/0.298（0.954）。旧 0.810/0.190 は `del_matrix.csv`（`del_single_rainflow_comparison.csv` の DEL_simple と完全一致＝簡易Rainflow・単一シード）に切片ありで当てた値と表注に明記。「0.190 → 0.275 に増大」とその解釈（§4.5・§5.1）を削除。Pearson r の行は機種間で別の指標のため削除。§4.3 の NREL 重みも同条件値に。w は係数を和1に正規化した値、R² は正規化前の当てはめの値と §3.5 に明記。根拠：`mm82_06_calibrate_weights.py --nrel` の実行（json と一致）、切片ありは sklearn で再計算（2026-11-17）。(4) **スケーリング確認（P2-2）**〔仮〕：§4.4 を「Scaling Consistency Check（内部一貫性の確認）」とし、偏差を翼型プロキシに帰属する記述（§4.4・§5.1）を削除（両モデルは同じ翼型データ）。偏差の要因は仮説として幾何相似から外した設定を挙げた。外部照合（パワーカーブ等と SCADA の比較）は未実施として §5.1・Limitation 12 に記載。1文主張・Abstract・目的1・§1.4・Conclusion 1 を整合。(5) **§5.1 の TI 依存（P2-3）**：表と逆だった記述を `del_ratio_statistics.csv` の値（比の SD：TI=8% 0.031［0.222–0.326］、TI=20% 0.011［0.254–0.283］、V≥8 では 0.011–0.016）に合わせて書き直し、w_TI 機種差の解釈へのつなぎを削除。(6) **縦断分析（P2-1）**：「検証」と呼ばず、推定DELと風況の連動は構成上の帰結であることを目的3・Abstract・§4.7・§5.3・Conclusion に明記。DELマトリクスを経由しない指標は Cp_max のみと記載。Cp_max の増加は通年どうし（2017→2020: 0.428→0.451）で示し、2021 は部分年と注記。(7) **質量指数（P2-6）**：単位長さ質量に λ^2.3（全質量 λ^3.3 ≈ 0.242）で、引用した全質量の指数 2.17〜2.95（同じ縮小比で 0.282〜0.394）・幾何相似 0.276 より軽く、経験則の傾向と逆向きであることを §2.2・Limitation 2 に開示し、「範囲内」の記述を削除。コードの注記は「経験的ブレード質量スケーリング」のみ（`mm82_00_create_model.py:10,51`）。(8) **TI 方法比較（P2-7・#3）**：Table 11 を同じ Penmanshiel レコード（2020・5台×12か月）での比較に差し替え（直接 0.137、ビン近似 0.0267、比の中央値 4.98・範囲 4.31〜6.30、`c6_codex_followup.py D` を再実行して確認）。ビン近似が乱流を表さない可能性は仮説として記載。旧表の Kaggle（別サイト）の「~0.035」（同じビン法で 0.0317）・「IEC compliance: Full」・「Consistent with onshore Scotland」は根拠が無いため削除。§1.2・§5.2 を整合。(9) **方法の追記（P2-8）**：§3.8 新設（Cp_max・AEP_est の QC と算出式。`penmanshiel_power_curve.py:114-253`・`penmanshiel_longitudinal.py:126-188`）、§3.5 に長期DEL（Table 7b）の m 乗平均の式（`06_lifetime_del.py:139-182`）。Table 13 の注「QC前の全レコード」をパワーカーブ用QC通過レコードに訂正。Table 3 の MM82 諸元は公開出典をリポジトリ内（docs・tools/reference_audit・phase5）で確認できず、モデルの仮定値と注記し Limitation 11 に追加。(10) **[3] Bak 2013 の分割（P2-9）**：`bak2013_report_i0092_full_reading_2026-04-27.md` の修正案 α（推奨）を適用し [3a] Report-I-0092・[3b] 発表資料（Danish Wind Power Research 2013）に分割。[3b] の著者・形式は DTU Orbit の表紙（PDF p.1）、回帰式は p.4（スライド3）、[3a] の題・著者は表紙、質量の3乗の記述は §1 で照合（2026-11-17）。(11) **AEP の台間差（P2-9）**：「主に風速差に帰属」を、T02 と T04（V_mean 差 0.04 m/s・AEP_est 差 4.4%）の反例を示して「風速差だけでは説明できない」に弱めた。(12) **規格（P2-10）**：IEC 61400-1 の条項番号（§8.3.2・§6.3・§7.4・§7.6）と「6シードは minimum requirement」の帰属を削除（規格本体未照合、`B2_core_numerical_claims_2026-04-29.md`）。DNVGL-ST-0376 の「m=10 推奨」の帰属を外し、m=10 を本研究の仮定とし、[3a] §6.4.4 の "For the blade loads a Wöhler exponent of m = 10 has been used"（PDF から抽出して照合）を同値の使用例として追加。[17] は本文で未引用（HTML コメントで理由を記載、番号の詰め直しは投稿時）。Limitation 3 の DLC 番号を外した。(13) **P2-11**〔仮：寄与の位置づけ〕：「フリート内の荷重環境は均質」を「本手法で推定した荷重指標の台間差が小さい」に弱め、TI の約13%が格子端でクリップされること・後流の影響が現れにくい可能性（仮説）を記載。Table 14 に部分年の季節偏りの注記。簡易Rainflow とビン近似TI の比較は初期の自前実装との比較として §1.4 の寄与から外し「方法上の注意点」に下げ、Conclusion も同様に再構成（成果は3項目に）。(14) **N-3**：§6 の表に `mm82_06_calibrate_weights.py`・`07_del_ratio_statistics.py`・`del_matrix_validation.py`・旧重みの `06_calibrate_weights.py`・切片ありの再計算（c3）・Table 11（c6 D）・性能指標のスクリプトを追加し、欠落を書いた HTML コメントを削除。(15) その他：§4.5 R² 注の参照先「Limitation 4」→「Limitation 5」（線形モデルの項）、§2.4・§3.6 の「IEC準拠」を式の対応の記述に、§4.1 の「標準Rainflow実装が必須」を本研究の簡易実装に限った表現に、査読論点 #11・#12 と「まだ言えないこと」8〜10 を追加。(16) **Codex レビュー（`docs/codex/codex-04-review_2026-11-17.md`）の反映**：(a) 縦断分析の「構成上の帰結」は、年平均風速・TI中央値との同方向の変化まで含意して言い過ぎ（風況の分布の形しだいで逆向きもありうる）→「推定DELは入力した風況の分布から決まり、独立な検証ではない」に改め、2017→2020 の同方向の変化は観察として残した（Abstract・目的3・§4.7・§5.3・Conclusion・査読論点 #12）。(b) §3.5 の式を回帰係数 b と報告する比率 w に分けた（MM82 の b = 0.667/0.253）。(c) ビン近似が計算する量（ビン内の10分平均風速どうしのばらつき）はコードから確定する事実として書き、乱流強度の代理としての有用性だけを仮説・未検証とした（§4.6.1・§5.2）。(d) **新規発見 N-7**：Cp_max・AEP_est の実装は 0.5 m/s 区間の代表風速に上端（中心 + 0.25 m/s）を使っている（`penmanshiel_power_curve.py:183-186`・`penmanshiel_longitudinal.py:153-155`）。区間の中心で計算し直すと Cp_max は Table 13 で +9.1〜9.3%、Table 14 で +9.1〜9.7%、AEP_est は +5.3〜5.7%、台間差・順位・年次傾向はほぼ不変（`tools/reference_audit/scripts_2026-11-16/p2_cp_bin_check.py`。既存の値は同スクリプトで小数4桁まで再現）。**仮（himinさん 未確認の既定）**：N-4 と同じく値は出し直さず、§3.8 注・Table 13/14 の注・Limitation 13 で開示した。§3.8 に出力の単位（kW→W、kWh→MWh）と負の出力の除外を追記。(e) Table 7 の V=6・TI=20% を 4,159 → 4,158、Table 9 の V=10・TI=12% を 1,609 → 1,608（CSV の 4,158.46・1,608.46 の丸め）。(f) §4.3 の「V-TI同時分布、独立近似」を「各 V に NTM の代表TIを与えた近似」に（`06_lifetime_del.py` の実装どおり）。**未対応**：DEL 値の出し直し（N-4 の別案）、Cp_max・AEP_est の出し直し（N-7 の別案）、外部照合、質量指数の感度解析、規格本体の照合 |
| v10.6 | 2026-11-17 | **値の出し直し（himinさん指示「005 に関しては推薦のやつ」2026-11-17。手番台帳 B-005。推奨＝N-4 と N-7 の値を出し直す。v10.5 のほかの既定は採用）**。(1) **N-4 DEL の正規化**：抽出スクリプト5本（`05_extract_del.py`・`05ms_extract_del_multiseed.py`（標準・簡易 Rainflow の両方）・`mm82_05_extract_del.py`・`dlc13_05_compare_del.py`・`low_ti_extension_pipeline.py`）の正規化を N_eq = 600 s / 解析時間（= 600/540）から 1 Hz 等価（N_eq = 1 Hz × 540.00625 s）に直し、OpenFAST の出力から DEL を抽出し直して下流（重みの較正・長期DEL・比の統計・Penmanshiel の月次と年次・図）を再実行した。DEL の絶対値はすべて旧値 × 0.53869（= 1/1.8564）になり、比・重み・R²・変動係数・変化率は変わらない（照合 `tools/reference_audit/scripts_2026-11-16/n4_rescale_check.py`：OpenFAST 由来の DEL の列は比 0.5386856、Penmanshiel の月次・年次は保存時の丸めの幅の範囲で一致）。本文の差し替え：Abstract（1,393〜1,431 → 750〜771 kN·m）、§3.4 の表と注（1 Hz 等価の定義の説明に書き換え）、Table 7・7b・8・9・12・13・14・A1・B1 の DEL、§4.6.2・§4.6.3・§4.7（+127 → +68 kN·m。+9.8% は月次値から求めた尺度に依らない値で不変。表の整数値からは +9.9% になる旨を Table 14 注 (b) に追記）、§4.6.4（絶対値の不確実性要因から正規化を除いた）、Limitation 10（開示 → 定義と解析時間の説明）、§6 のスクリプト表、Conclusion 2、査読論点 #11、まだ言えないこと 9。v10.5 で入れた「通常の1 Hz等価DELの約1.856倍」の開示と、Abstract の「文献値と直接比較できない」の1文は外した（文献値・実測値との照合は未実施のままで、Limitation 12 と まだ言えないこと 9 に残る）。値は丸めた旧値に倍率を掛けず、再生成した CSV から読んだ（`n4_tables.py`・`n4_perseed_v10ti14.py`。本文に旧い値が残っていないことは `n4_scan_manuscript.py` で確認）。(2) **N-7 Cp_max・AEP_est のビン中心**：`penmanshiel_power_curve.py`・`penmanshiel_longitudinal.py` のビンのラベルを区間の上端（中心 + 0.25 m/s）から中心に直して再実行した。Table 13 の Cp_max 0.444〜0.451 → 0.484〜0.492、AEP_est 6,010〜6,506 → 6,351〜6,849 MWh、Table 14 の Cp_max 0.412〜0.454 → 0.452〜0.495、§4.6.3（T05 のフリート平均比 −3.5% → −3.3%、T02 対 T04 4.4% → 4.3%）、§4.7・§5.3（2017→2020 0.428→0.451 → 0.469→0.492、2021年 0.454 → 0.495）。ビンごとの件数と平均出力（フリート 240 区間・縦断 283 区間）、台間の順位、通年4年の年次の傾き（+0.0079／年 → +0.0078／年）は変わらない（照合 `n7_rerun_check.py`）。§3.8 の注と Limitation 13 は、ずれの開示から、代表風速に区間内の平均風速を使った場合の差（2020年の Cp_max でタービンごとに最大 0.009。台間の差 最大 0.008 と同程度）の記述に置き換えた（今回新しく書いた観察）。(3) 図：`paper2_figures.py`・`week3_figures.py` を再実行した（`fig_del_ratio_distribution.png` は作るスクリプトがリポジトリに無く、作り直していない）。Figure 7（`fig_longitudinal_combined.png`）は Cp_max のパネルの縦軸が 0.40〜0.46 に固定されていて新しい値が枠の外に出たため、`paper2_figures.py` の縦軸を値から決める形に直して作り直した（Figure 7・Figure 6 の月次・Figure 4 のスケーリングの3枚は画像を開いて確認）。(4) **Codex 2回目（`docs/codex/codex-05-synthesis_2026-11-17.md`）の指摘の反映**：§3.8 に、区間の上端が 24.75 m/s で、24.75〜25 m/s のレコード（2020年・5台のQC通過 216,208 件中 6 件）が区間に入らないことと、AEP_est への影響の上限（1.3 MWh・0.02% 以下。`n7_topbin_check.py`）を明記した（コードは変えていない）。**未着手**：`docs/research_roadmap.md`・`phase3_scada/longitudinal_del_summary.md` の作業記録と過去のレビュー記録には旧い尺度の値が残る（当時の記録として残した） |
| v10.7 | 2026-11-17 | **コードの整理に合わせた記述の更新（himinさん指示「1から6までやってください」2026-11-17。手番台帳 B-007。表の数値の変更なし）**。(1) §3.8：パワーカーブの区間に中心 25.0 m/s の区間（24.75, 25.25] を足した（`penmanshiel_power_curve.py`・`penmanshiel_longitudinal.py`）。24.75〜25 m/s のレコード（2020年・5台で 6 件）は最上段の区間に入るが、どのタービン・年でも3件未満なので既存の規則で除かれ、ビン別の結果・Cp_max・AEP_est は v10.6 と同じ（照合 `tools/reference_audit/scripts_2026-11-16/n10_rerun_check.py`：240 行・283 行とも行の増減 0・数値の差 0）。(2) §6 のスクリプト表：比の分布図（Figure の `fig_del_ratio_distribution.png`）を作るスクリプトがリポジトリに残っていなかったので、既存の図に合わせて `scripts/08_fig_del_ratio_distribution.py` を書き直した（ヒストグラムと箱ひげは既存の図と一致。V = 4 m/s の注記「Low-TSR instability」に「(hypothesis)」を付けた）。(3) 本文の外の変更：Penmanshiel の月次 CSV（`penmanshiel_monthly_del.csv`・`_v2.csv`）の旧 `fatigue_risk_score` 列（風速と TI の重み付け）を `wind_proxy_score` に改名し、DEL の min-max 正規化を `fatigue_risk_score` として足した（Paper 3 の仕様。DEL ほか既存の列の値は不変）。`phase_L_longitudinal_del.py` が要約文書に直書きしていた Cp_max の旧値と「劣化なし」の語を、結果ファイルから読む形と本文の表現に改めた |
| v10.8 | 2026-11-27 | **IEC 61400-28 の記述の鮮度直し（himinさん指示 2026-11-27。数値の変更なし）**。§2.3 の「策定中の IEC 61400-28 標準への入力資料」を「当時策定中であった IEC 61400-28（2025年に技術仕様書 IEC TS 61400-28:2025 として発行）への入力資料」に改めた。発行の事実は公開プレビューの表紙（Edition 1.0 2025-03）で確認（取得日 2026-11-27）。引用 [19] の内容は変えていない。IEC TS 61400-28:2025 は本文未読のため参考文献リストには加えていない |
| v10.9 | 2026-11-27 | **国内の先行研究の追加（himinさん指示「東京大学の2本については引用に加えた方がいい」2026-11-27。数値の変更なし）**。§2.3 の末尾に、竹下・川島・飯田 (2024) [23]（SCADA 風況 → TurbSim → OpenFAST → タワー基部の等価疲労荷重で風車間の保全優先順位づけ、停止時間の順位と比較）を紹介し、本研究と同じ流れに属すること、違い（評価部位・幾何縮小・公開データのみ）、本研究には外部の量との照合が無いこと（Limitation 12）を書いた。参考文献 [23] を追加。全頁精読（図表を含む）は `docs/references/Takeshita_Kawashima_Iida_2024_SCADA_load_maintenance_reading_note.md`、DOI は doi.org の登録情報で題名・著者・巻・頁の一致を確認（2026-11-27）。§1.4 の寄与の書き方は変えていない |

*Paper 2 Draft v10.7 | 2026-11-17 | Author: himin | Research Assistant: Claude Code*
