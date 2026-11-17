"""N-4：原稿の中で DEL の絶対値・正規化の記述がありそうな行を洗い出す（読み取りのみ）。
使い方: python n4_scan_manuscript.py <原稿.md> [--old]   --old を付けると、旧い絶対値（一覧 OLD）の残りだけを探す
改訂履歴（「改訂履歴」見出し以降の表の行）と HTML コメント（<!-- ... -->）の中は、既定では対象外として件数だけ出す。
"""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
old_mode = "--old" in sys.argv
lines = path.read_text(encoding="utf-8").splitlines()

NUM = re.compile(r"(?<![\d.,])(?:\d{1,2},\d{3}|\d{3,5})(?:\.\d+)?(?![\d])")
KEY = re.compile(r"kN|N_eq|1\.856|1\.86|600 ?/ ?540|540|正規化|等価|DEL定義|DEL の定義|共通倍率|出し直")
# 旧い絶対値（表示桁の違いを吸収するため整数部で探す。カンマ有り無しの両方）
OLD_VALUES = [7155, 7156, 1779, 1780, 6897, 6898, 4928, 4929, 6510, 6511, 1849, 1850, 347, 64.1,
              970, 15108, 15109, 214, 215, 4046, 567, 9135, 331,
              9366, 8964, 8965, 8564, 10347, 10348, 9938, 9528, 9529, 11327, 11328, 10891, 10452,
              6942, 6604, 6605, 6262, 6263, 8871, 8447, 8017, 8018, 9674, 9203, 9204, 8729, 10474, 9994, 9995, 9512, 9513,
              12365, 11809, 11247, 11248,
              6490, 9800, 9801, 12434, 12435, 13586, 13587, 16045, 16046, 16489, 16490, 16300, 16996,
              1558, 1559, 3069, 3070, 5506, 8758, 8759, 9909, 9910, 11191, 11192, 12094, 12095,
              3424, 3425, 4672, 4673, 6175, 6176, 7289, 7290, 7951, 8692,
              1421, 1422, 1430, 1431, 1412, 1413, 1424, 1392, 1393, 1416, 1017, 2156, 1037, 2136,
              1503, 1525, 1526, 1497, 1539, 1512, 1513, 1058, 2293, 2356,
              1811, 1616, 1203, 1360, 1163, 1138, 1363, 1282, 1501, 1388,
              1875, 1688, 1331, 1508, 1223, 1255, 1531, 1366, 1576, 1447,
              1117, 1295, 1289, 1303, 1276, 1134, 1329, 1333, 1350, 1337,
              1154, 1325, 1346, 1351, 1507, 1340, 796, 2748, 1566, 2582, 925, 924,
              1562, 2351, 2352, 2538, 2903, 2904, 3089, 3090]


def old_hit(text):
    hits = []
    for m in NUM.finditer(text):
        s = m.group(0).replace(",", "")
        try:
            v = float(s)
        except ValueError:
            continue
        for o in OLD_VALUES:
            if abs(v - o) < 1e-9 or int(v) == o:
                hits.append(m.group(0))
                break
    return hits


in_comment = False
in_history = False
skipped_c = skipped_h = 0
for i, ln in enumerate(lines, 1):
    if re.match(r"^#+ .*改訂履歴", ln):
        in_history = True
    elif in_history and re.match(r"^#+ ", ln):
        in_history = False
    starts = "<!--" in ln
    was_in_comment = in_comment
    if starts and "-->" not in ln.split("<!--", 1)[1]:
        in_comment = True
    elif in_comment and "-->" in ln:
        in_comment = False
    inside = was_in_comment or starts
    if old_mode:
        hits = old_hit(ln)
        if not hits:
            continue
        if inside:
            skipped_c += 1
            continue
        if in_history and ln.startswith("|"):
            skipped_h += 1
            continue
        print(f"{i}: {hits} :: {ln[:260]}")
        continue
    if inside:
        if KEY.search(ln) or NUM.search(ln):
            skipped_c += 1
        continue
    if in_history and ln.startswith("|"):
        skipped_h += 1
        continue
    if KEY.search(ln) or (ln.startswith("|") and NUM.search(ln)):
        print(f"{i}: {ln[:700]}{' …(%d字)' % len(ln) if len(ln) > 700 else ''}")
print(f"-- 対象外：HTML コメント内 {skipped_c} 行、改訂履歴の表 {skipped_h} 行")
