"""앱 속도용 사전 계산: 한국 vs 일본 전체 추정(시차 0~3, 달 단위 이동블록 부트스트랩 1,000회) → data/kj_pooled.csv"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).parent.parent / "data"
kj = pd.read_csv(DATA / "kr_vs_jp_monthly.csv", parse_dates=["날짜"])


def fe(d):
    y = d["한일비_YoY"] - d.groupby("국적")["한일비_YoY"].transform("mean")
    x = d["x"] - d.groupby("국적")["x"].transform("mean")
    return float((x * y).sum() / (x * x).sum())


rows = []
for lag in range(4):
    k = kj.copy()
    k["x"] = k.groupby("국적")["원엔_YoY"].shift(lag)
    k = k[k["한일_분석표본"]].dropna(subset=["x", "한일비_YoY"])
    rng = np.random.default_rng(7)
    for per, d in k.groupby("기간"):
        months = np.sort(d["날짜"].unique()); T, L = len(months), 12
        by_m = {m: g for m, g in d.groupby("날짜")}
        bs = []
        for _ in range(1000):
            st = rng.integers(0, T - L + 1, size=int(np.ceil(T / L)))
            pick = np.concatenate([months[i:i + L] for i in st])[:T]
            bs.append(fe(pd.concat([by_m[m] for m in pick])))
        lo, hi = np.percentile(bs, [2.5, 97.5])
        rows.append({"시차": lag, "기간": per, "β": fe(d), "lo": lo, "hi": hi, "국가수": d["국적"].nunique()})
pd.DataFrame(rows).to_csv(DATA / "kj_pooled.csv", index=False, encoding="utf-8-sig")
print(pd.DataFrame(rows).round(3))
