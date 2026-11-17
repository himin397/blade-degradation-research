"""Module B の試作の元データ（Kaggle の T1.csv）の収録年を確かめる（読み取りのみ）。"""
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
p = REPO / "data" / "raw" / "scada" / "T1.csv"
df = pd.read_csv(p, usecols=[0])
ts = pd.to_datetime(df.iloc[:, 0], format="%d %m %Y %H:%M")
print("column:", df.columns[0])
print("rows:", len(ts), "first:", ts.min(), "last:", ts.max())
print("records by year:", ts.dt.year.value_counts().sort_index().to_dict())
print("months by year:", ts.groupby(ts.dt.year).apply(lambda s: sorted(s.dt.month.unique().tolist())).to_dict())
