# Phase 4 サマリーレポート

**作成日**: 2026-04-02
**対象**: Phase 4 — 画像リスクスコア × SCADA疲労指標 統合パイプライン（型実装）

> **注記（2026-11-17）**: この文書は 2026-04-02 時点の記録で、書き換えていない。その後 `fusion_pipeline.py` は Paper 3 §4.2・§4.3 の仕様に合わせて改修した（結合キーは `[turbine_id, year_month]`、画像側は `image_risk_total`＝部位スコアの合計と、その min-max 正規化の `image_risk_norm`。`image_risk_composite` は廃止）。下の列名・相関値（r = 0.256 など）・差し替え手順は改修前のもので、現行のコードとは合わない。現行の仕様は `docs/paper3_integration_pipeline.md` §4.2、コードの冒頭の説明、`tools/reference_audit/scripts_2026-11-16/n10_fusion_break_tests.py` を参照。

---

## 1. 設計方針

### なぜ「型」として実装するか

| 問題 | 内容 |
|---|---|
| データの異質性 | 画像データ（DTU・デンマーク・Nordtank）とSCADAデータ（Kaggle・トルコ・別メーカー）は別タービン |
| 直接統合の限界 | 同一タービンでないため、統合結果に統計的な意味が生じない |
| 対処方針 | パイプライン構造のみ実装し、合成データで動作確認。自社データ投入時に即使用可能にする |

---

## 2. パイプライン構造

```
入力A: 画像リスクスコア（スパン別・タービンID・月）
       ← Phase 1/2 の出力 または 自社データ
入力B: SCADA疲労代理指標（タービンID・月）
       ← Phase 3 の出力 または 自社SCADAデータ
         ↓ merge on [turbine_id, month]
統合テーブル
         ↓
相関分析（Pearson / Spearman）
統合リスクスコア算出 = α × 画像リスク + β × 疲労リスク
可視化（散布図・月次棒グラフ・タービン別ランキング）
```

---

## 3. 実行結果（合成データ）

### 相関分析

| 指標 | 値 | 解釈 |
|---|---|---|
| Pearson r | 0.256 | 弱い正の相関（p=0.048、有意） |
| Spearman r | 0.212 | 弱い正の相関（p=0.104、非有意） |

合成データでは設計通りに弱い相関が現れている。実データでは相関の強さが変わる。

### タービン別年間統合リスクランキング（合成データ）

| 順位 | タービンID | 統合リスクスコア |
|---|---|---|
| 1 | T05 | 0.5594 ← 要注意 |
| 2 | T03 | 0.5351 |
| 3 | T02 | 0.5085 |
| 4 | T04 | 0.4909 |
| 5 | T01 | 0.4896 |

可視化: `phase4_fusion/fusion_results.png`

---

## 4. 自社データへの差し替え手順

`fusion_pipeline.py` 内の2つの関数を変更するだけでよい：

```python
# 手順1: 画像リスクスコアを実データに差し替え
def load_image_risk_scores(use_real=True):
    # Phase 1/2 の出力CSVパスを指定
    df = pd.read_csv("path/to/image_risk_scores.csv")
    # 必要カラム: [turbine_id, month, tip_score, mid_score, root_score, image_risk_composite]
    return df

# 手順2: SCADA疲労指標を実データに差し替え
def load_fatigue_proxy(use_real=True):
    # Phase 3 の出力CSVパスを指定（または自社SCADAから算出）
    df = pd.read_csv("path/to/fatigue_proxy.csv")
    # 必要カラム: [turbine_id, month, hrs_above_rated, mean_ti, fatigue_risk_score]
    return df
```

---

## 5. 重みの設定について

現状は等重み（α=β=0.5）。将来的な改善方向：

| アプローチ | 内容 | 必要条件 |
|---|---|---|
| 専門家意見 | 現場知識をもとに重みを設定 | himinさんの経験を活用可能 |
| データ駆動 | 実際の補修記録と照合してフィッティング | 過去の補修・劣化データが必要 |
| 文献ベース | Malik & Bak 2025等のAEP損失推定を参照 | Phase 5の物理モデルと接続 |

---

## 6. Phase 5への引き継ぎ

Phase 4の統合スコアに物理的な裏付けを追加するには、OpenFASTによる荷重シミュレーションが必要。具体的には「風速×TI環境に対するブレード疲労荷重」を計算し、fatigue_risk_scoreの重みを物理的根拠で決める。

---

## 7. 制約・限界の自己評価

1. **合成データでの動作確認のみ**：統計的な結論は出せない
2. **等重みの暫定性**：実運用では根拠ある重み設定が必要
3. **月次粒度の粗さ**：短期イベント（暴風・急激な劣化）は捉えられない
4. **単一タービン前提**：複数タービン間の比較は相対評価に過ぎない

これらは論文化・実運用時に「研究の限界」として明示する。
