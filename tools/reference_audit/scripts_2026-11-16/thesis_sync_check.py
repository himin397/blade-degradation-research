"""卒論版（paper1_thesis_ja.md・_en.md）と Paper 1 v9.12 の同期の照合（2026-11-17・読み取りのみ）。
(a) 旧い値・旧い言い回しが卒論版に残っていないか
(b) 卒論版に出てくる数値（小数・百分率・件数）が Paper 1 の現行の本文にも出てくるか
(c) 日本語版と英語版で数値が一致するか
Paper 1 の本文は、ステータス行・最終更新行・改訂履歴の表（「| v数字」で始まる行）を除いた部分。
卒論版は冒頭の文書情報（3〜6 行目）を除く。
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
P1 = REPO / "docs" / "paper1_blade_damage_detection.md"
JA = REPO / "docs" / "paper1_thesis_ja.md"
EN = REPO / "docs" / "paper1_thesis_en.md"

NUM = re.compile(r"(?<![\w.])[+−-]?\d[\d,]*(?:\.\d+)?%?")


def body_lines(path, thesis):
    out = []
    for i, ln in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if thesis and 3 <= i <= 6:
            continue
        if not thesis and (ln.startswith("**ステータス**") or ln.startswith("**最終更新**") or re.match(r"\| v\d", ln)):
            continue
        out.append((i, ln))
    return out


def norm(tok):
    t = tok.replace(",", "").replace("−", "-").lstrip("+")
    return t


def tokens(lines):
    d = {}
    for i, ln in lines:
        for m in NUM.finditer(ln):
            t = norm(m.group())
            d.setdefault(t, []).append((i, ln[max(0, m.start() - 25): m.end() + 25].replace("\n", " ")))
    return d


OLD = [
    # 分割・件数
    r"seed\s*=?\s*42", r"シード\s*42", r"random seed", r"無作為", r"randomly partition", r"shuffle", r"シャッフル",
    r"41\.6%", r"34\.3%", r"2\.3%", r"1,914 個（訓練用", r"1,914 bounding-box annotations in total",
    # 旧い検証値
    r"0\.581", r"0\.348", r"\+67%", r"約 67%", r"about 67%", r"0\.162", r"\+95%", r"0\.753", r"\+9%", r"0\.284", r"\+73%",
    r"0\.575", r"YOLOv8m[^。.\n]{0,60}0\.425", r"0\.425 \(YOLOv8m\)",
    # LE;CR の旧い断定
    r"never detected", r"never learned", r"一件も予測", r"全く検出", r"完全に検出不能", r"完全な検出失敗", r"entirely undetectable",
    r"zero predictions", r"全しきい値", r"every threshold", r"全信頼度", r"IoU never", r"ruled out", r"消去済み",
    r"most supported", r"最も有力", r"\*\*Supported\*\*", r"\*\*支持\*\*", r"weakly", r"弱く学習", r"failed to learn",
    r"学習されなかった", r"学習失敗", r"learning failure", r"complete failure",
    # 削除した出典・根拠
    r"Burton", r"Wind Energy Handbook", r"翼素運動量", r"blade-element momentum",
    # 学習設定
    r"ultralytics\s*8\.3", r"エポック 20 で", r"at epoch 20", r"収束して", r"plateaued", r"confidence_i ×",
    # クラス名
    r"表面汚損", r"Surface pollution", r"missing tape", r"欠損・テープ",
    # 強すぎる表現
    r"現場経験と整合", r"field experience", r"ボトルネックがデータ側", r"bottleneck is the data", r"bottleneck lies in the data",
    r"Recall（0\.49）", r"currently 0\.49", r"主流", r"largely replaced", r"提案・適用", r"we propose",
    r"robust except", r"頑健であることを示した", r"箱の小ささ", r"small box size does not explain",
]

p1 = body_lines(P1, False)
ja = body_lines(JA, True)
en = body_lines(EN, True)

print("== (a) old values / phrases remaining in the thesis files")
n_hit = 0
for name, lines in (("ja", ja), ("en", en)):
    for pat in OLD:
        rx = re.compile(pat, re.IGNORECASE)
        for i, ln in lines:
            m = rx.search(ln)
            if m:
                n_hit += 1
                print(f"  [{name}:{i}] /{pat}/ ... {ln[max(0, m.start() - 30): m.end() + 30]}")
print(f"  patterns checked: {len(OLD)} x 2 files, hits: {n_hit}")

tp, tj, te = tokens(p1), tokens(ja), tokens(en)

print("== (b) numbers in the thesis that do not occur in the Paper 1 body")
for name, t in (("ja", tj), ("en", te)):
    miss = sorted(k for k in t if k not in tp)
    print(f"  [{name}] distinct numbers {len(t)}, not in Paper 1: {len(miss)}")
    for k in miss:
        i, ctx = t[k][0]
        print(f"     {k:>10}  (line {i}, {len(t[k])}x) ... {ctx}")

print("== (c) numbers that occur in only one language version")
only_ja = sorted(k for k in tj if k not in te)
only_en = sorted(k for k in te if k not in tj)
print(f"  only in ja: {len(only_ja)}")
for k in only_ja:
    i, ctx = tj[k][0]
    print(f"     {k:>10}  (line {i}) ... {ctx}")
print(f"  only in en: {len(only_en)}")
for k in only_en:
    i, ctx = te[k][0]
    print(f"     {k:>10}  (line {i}) ... {ctx}")
