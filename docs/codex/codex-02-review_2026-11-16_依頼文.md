# 依頼：論文 1〜3 の検算スクリプトの独立レビュー（読み取り専用・ファイル変更なし）

## 目的
風車ブレードの研究論文 3本（Paper 1 画像検出、Paper 2 疲労荷重、Paper 3 統合設計）の数値の出どころを確かめるため、Claude Code が以下を作った。
(1) リポジトリに追加した再現スクリプト2本（論文の表の値を出した元のスクリプトが欠けていたため作り直したもの）
(2) 判断の根拠にした検算スクリプト6本（`tools/reference_audit/scripts_2026-11-16/`）
結果は論文の主張の強さを判断する材料になる（判断は著者）。計算の誤りや、結果の読み方の誤りがないかを見てほしい。

- 変更主体：Claude Code
- 公開範囲：非公開（研究用リポジトリ内）。データはすべて公開データ（DTU 画像・Penmanshiel SCADA・Kaggle T1・自前の OpenFAST 出力）から作ったもの

## 見てほしいファイル
1. `phase5_openfast_shm/openfast_cases/scripts/mm82_06_calibrate_weights.py`（新規）— Paper 2 Table 10 の MM82 列（w_V, w_TI, R2, Pearson r）を `del_matrix_mm82.csv` から再現。既定は照合のみ、`--write` で上書き
2. `phase5_openfast_shm/openfast_cases/scripts/07_del_ratio_statistics.py`（新規）— Paper 2 Table 8b（MM82/NREL の DEL 比 40条件）を再現
3. `tools/reference_audit/scripts_2026-11-16/c1_checkpoint.py` — best.pt の train_metrics と results.csv の2系列の対応
4. `.../c2_predict_scores.py`・`c2b_search_config.py` — test 810 パッチの再推論と部位別リスクスコアの予測・正解の対比
5. `.../c3_paper2_checks.py` — #3 TI の2方式比較、#4 Table 8 のシード条件、#5 Table 10 の重みの出どころ
6. `.../c4_fusion_rerun.py` — Paper 3 の統合パイプラインの相関値の再現
7. `.../c5_break_tests.py` — 1・2 の壊す入力試験

文脈として既存ファイル（`06_calibrate_weights.py`・`05ms_extract_del_multiseed.py`・`fusion_pipeline.py`・`penmanshiel_del_perrecord.py`・結果 CSV/JSON）も入れた。

## 実行済みの確認と結果（Claude Code の実行出力の要約）
- 1：既存 json と差 0（w_V 0.72528, w_TI 0.27472, R2 0.9427, Pearson 0.9761）。同じ手順を NREL 6シード平均に当てると 0.7403/0.2597、R2 0.9388
- 2：既存 csv と 40/40 行、最大絶対差 4.6e-13
- c5：16/16 PASS（空ファイル、NaN 1行、一定値列、列欠落、40,000行、重複行、TI の 1e-9 誤差、--write を写しで実行し原本と同値・.tmp 残りなし）
- c1：EXP-002 best.pt の train_metrics = mAP50 0.5583, mAP50-95 0.31427, P 0.82299, R 0.49157 → results.csv で time が振り直された系列（B）の epoch 30 と一致。論文 Table 1b の 0.581 は別系列（A）の epoch 25。EXP-001 best.pt = epoch 27（mAP50 0.344, mAP50-95 0.179）。両 checkpoint で fitness = mAP50-95
- c2：best.pt・imgsz 640・conf 0.25・NMS iou 0.7 で Tip 1.151 / Mid 1.038 / Root 0.047（論文 Table 7 は 2.512 / 2.232 / 0.064）。12通りの条件（best/last × imgsz 640/1024 × conf 0.001/0.1/0.25）で論文値は再現しない。照合（同クラス IoU≥0.5、conf 降順の貪欲 1対1）で TP 69 / FP 28。Tip 予測 1.151 のうち FP 0.615。正解ラベル（conf=1）では Tip 1.400 < Mid 2.820
- c3 #3：Penmanshiel 2020・5台×12か月の同じレコードで、直接 TI（σ/V）の月中央値 0.137、ビン法 0.0267（比の中央値 4.97）。ビン法の値とビン内一様分布の近似 (1/√12)/(k+0.5) の相関 0.979。Kaggle T1 にビン法を当てると平均 0.0317
- c3 #4：V=10, TI=0.14 の6シード DEL。NREL [6510.9, 7455.9, 7224.5, 7397.5, 7299.7, 7044.5]、MM82 [1849.6, 1764.2, 1797.7, 1805.5, 1801.2, 1661.4]。論文 Table 8 の 0.258 は MM82 シード1 ÷ NREL 6シード平均。シード1同士 0.2841（理論比 0.2756 に対し +3.1%）、6シード平均同士 0.2488（−9.75%）
- c3 #5：NREL の 0.8104/0.1896・R2 0.926・r 0.9783 は `del_matrix.csv`（簡易 Rainflow・単一シード）に切片ありで当てた値と一致。`del_matrix.csv` の値は `del_single_rainflow_comparison.csv` の DEL_simple と40行一致
- c4：論文 Paper 3 の r = 0.256 (p=0.048)・Spearman 0.212 (p=0.104) は「Phase 3 予備経路・等重み 0.5/0.5」の版（c4 の (d)）で再現。現行コードの既定経路（Phase 3b）は r = −0.412。論文の範囲 min 0.12/max 0.89 は再現しない

## 不安な点・見てほしい観点
1. 新規スクリプト2本：論文の値を再現する手順として正しいか。min-max 正規化・切片なし・係数の正規化・R2 の定義・Pearson の対象が、既存 json の値の意味と合っているか。原子的書き込みと照合の判定（1e-6）に穴がないか
2. c1：系列の分け方（epoch 11 以降の同じ epoch の2行を time の大小で分ける）と、「best.pt = 系列 B の epoch 30」という読み方は妥当か。2つの学習プロセスが同じフォルダに並行して書いた可能性以外の説明はあるか
3. c2：照合手順（貪欲・同クラス・IoU 0.5）、年の判定、部位の判定（パッチ名の行番号）に誤りがないか。「Tip > Mid は FP に依存している」という読み方に飛躍がないか
4. c3 #3：ビン法の再現（`scada_analysis.py:121-127` と同じ手順のつもり）が忠実か。「ビン法の値は乱流ではなくビン幅で決まる」という読み方は、相関 0.979 から言える範囲を超えていないか
5. c3 #4/#5・c4：数値の対応づけに誤りがないか
6. 見落としている計算上の落とし穴（浮動小数の結合キー、欠損の扱い、乱数の状態の共有など）

## 出力の形式
- 指摘ごとに「重要度（高/中/低）・対象ファイル:行・内容・根拠・修正案」
- 最後に「確認できなかったこと・見ていない範囲」の節を必ず置く
- 日本語で
