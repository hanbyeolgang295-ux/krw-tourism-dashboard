"""
H1·H2 검증 (preprocess.py 실행 후)

H1 (상대 가격 효과): 입국_YoY = β·환율_YoY(lag2) + 국가효과 + 월효과
    β = 환율 1% 변화당 관광입국 변화(%) = 환율 탄력성
    월효과가 같은 달 모든 나라 공통 충격(원화 전반 약세, 코로나 회복, 계엄 등)을 제거하므로
    β는 "같은 달, 원화가 다른 나라보다 '더' 싸진 나라에서 '더' 왔나?"에 대한 답이다.
    (원화가 전 통화에 같이 움직인 '전반적' 효과는 월효과와 구분되지 않아 이 설계로 식별 불가)
    표준오차: 국가 군집(cluster), 군집 수가 적어 t(G-1) 임계값 사용

H2 (국가별 차이): 같은 패널에 '환율 x 국가' 상호작용 → 국가별 β_i (월효과 유지)
    판정: ① 평상시·정상화기 β_i 순위 일관성(Spearman) ② 같은 통화 쌍 β 차이(잡음 기준선)
          ③ 보조: 라벨 교환 위약검정(β_i 흩어짐 비교). 국가별 유의성 표시는 하지 않음

출력: processed/h1_panel.csv, h2_country_slopes.csv, h2_tests.csv, h2_period_consistency.csv,
      h2_same_currency_gap.csv, robustness.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

BASE = Path(__file__).parent
OUT = BASE.parent / "data"
df = pd.read_csv(OUT / "tour_fx_monthly.csv", parse_dates=["날짜"])
MAIN_LAG = 2
XMAIN = f"환율_YoY_lag{MAIN_LAG}"


def cluster_ols(X, y, groups):
    """OLS + 군집강건 공분산(CR1)."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    meat = np.zeros((X.shape[1], X.shape[1]))
    for g in np.unique(groups):
        idx = groups == g
        s = X[idx].T @ e[idx]
        meat += np.outer(s, s)
    G, n, k = len(np.unique(groups)), len(y), X.shape[1]
    V = XtX_inv @ meat @ XtX_inv * (G / (G - 1)) * ((n - 1) / (n - k))
    return b, V, G


def design(d, xcol, month_fe=True, interact=False):
    d = d.dropna(subset=["입국_YoY", xcol]).reset_index(drop=True)
    nat = pd.get_dummies(d["국적"], dtype=float)
    cols, names = [], []
    if interact:                                   # 국가별 기울기
        for c in nat.columns:
            cols.append(nat[c].to_numpy() * d[xcol].to_numpy()); names.append(f"β_{c}")
    else:
        cols.append(d[xcol].to_numpy()); names.append("β")
    cols.append(np.ones(len(d))); names.append("const")
    for c in nat.columns[1:]:
        cols.append(nat[c].to_numpy()); names.append(f"FE_{c}")
    if month_fe:
        mon = pd.get_dummies(d["날짜"].dt.strftime("%Y%m"), dtype=float)
        for c in mon.columns[1:]:
            cols.append(mon[c].to_numpy()); names.append(f"M_{c}")
    return d, np.column_stack(cols), d["입국_YoY"].to_numpy(), names


def panel(d, xcol, month_fe=True):
    d, X, y, _ = design(d, xcol, month_fe)
    b, V, G = cluster_ols(X, y, d["국적"].to_numpy())
    se, tc = np.sqrt(V[0, 0]), stats.t.ppf(0.975, G - 1)
    return dict(β=b[0], SE=se, lo=b[0] - tc * se, hi=b[0] + tc * se,
                p=2 * stats.t.sf(abs(b[0] / se), G - 1), n=len(y), 국가수=G)


sample = df[df["분석표본"]].copy()

# ---------------- H1 ----------------
rows = []
for per, d in sample.groupby("기간"):
    for mfe in (False, True):
        r = panel(d, XMAIN, mfe)
        rows.append({"기간": per, "월효과": "포함" if mfe else "없음(비교용)", "시차": MAIN_LAG,
                     "β(탄력성)": round(r["β"], 3), "SE": round(r["SE"], 3),
                     "95%CI_low": round(r["lo"], 3), "95%CI_high": round(r["hi"], 3),
                     "p": round(r["p"], 3), "n": r["n"], "국가수": r["국가수"]})
h1 = pd.DataFrame(rows)
h1.to_csv(OUT / "h1_panel.csv", index=False, encoding="utf-8-sig")

# ---------------- H2 ----------------
# 국가별 β_i: '환율 x 국가' 상호작용 + 월효과 패널의 점추정만 제시(국가별 유의성 판정은 하지 않음)
#   - 국가별 β_i는 그 나라 데이터만으로 추정 → 군집 SE·Wald 불가, Newey-West는 유의성 과대평가
# H2 판정 근거 (모두 '국가 차이가 고유한 특성인가'를 묻는다)
#   ① 기간 간 일관성: 평상시 β_i와 정상화기 β_i의 순위 상관(Spearman). 고유 특성이면 순위가 유지돼야 함
#   ② 잡음 기준선: 같은 통화(미국·홍콩 / 독일·프랑스)끼리의 β 차이 = 환율 차이 없이도 생기는 차이
#   ③ 보조: 라벨 교환 위약검정 — 다른 나라의 실제 환율 경로를 붙여(시간 정렬·공통 성분 유지) 재추정한
#      β_i 흩어짐(SD)과 실제 흩어짐 비교. 귀무 β_i가 0 중심이 아니므로 국가별 판정에는 쓰지 않고 SD 비교만
rng = np.random.default_rng(42)
N_PERM = 300


def interaction_betas(d, xcol):
    d2, X, y, names = design(d, xcol, True, interact=True)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    k = sum(n.startswith("β_") for n in names)
    return pd.Series(b[:k], index=[n[2:] for n in names[:k]])


def label_swap(d, xcol):
    """각 나라에 다른 나라의 실제 환율 경로(같은 달 값)를 무작위로 붙인다."""
    wide = d.pivot_table(index="날짜", columns="국적", values=xcol)
    nats = list(wide.columns)
    perm = dict(zip(nats, rng.permutation(nats)))
    d = d.copy()
    d[xcol] = [wide.at[t, perm[n]] for t, n in zip(d["날짜"], d["국적"])]
    return d.dropna(subset=[xcol])


slope_rows, h2_rows, betas = [], [], {}
for per, d in sample.groupby("기간"):
    d = d.sort_values(["국적", "날짜"]).reset_index(drop=True)
    real = interaction_betas(d, XMAIN)
    betas[per] = real
    null_sd = np.array([interaction_betas(label_swap(d, XMAIN), XMAIN).std() for _ in range(N_PERM)])
    for nat, bi in real.items():
        sub = d[d["국적"] == nat]
        slope_rows.append({"국적": nat, "권역": sub["권역"].iloc[0], "통화": sub["통화"].iloc[0],
                           "기간": per, "β_i": round(bi, 3), "n": len(sub)})
    h2_rows.append({"기간": per, "국가수": len(real), "실제 β_i 흩어짐(SD)": round(real.std(), 3),
                    "라벨교환 위약 SD 중앙값": round(np.median(null_sd), 3),
                    "p(위약 SD ≥ 실제)": round((null_sd >= real.std()).mean(), 3)})
h2 = pd.DataFrame(slope_rows)
h2.to_csv(OUT / "h2_country_slopes.csv", index=False, encoding="utf-8-sig")

# ① 기간 간 일관성
pa, pb = sorted(betas)
both = pd.concat([betas[pa].rename("평상시"), betas[pb].rename("정상화")], axis=1).dropna()
rho, p_rho = stats.spearmanr(both["평상시"], both["정상화"])
noc = both.drop(index="중국", errors="ignore")
rho2, p_rho2 = stats.spearmanr(noc["평상시"], noc["정상화"])
both.round(3).to_csv(OUT / "h2_period_consistency.csv", encoding="utf-8-sig")
# ② 잡음 기준선
pairs = []
for per, s_ in betas.items():
    for a_, b_ in [("미국", "홍콩"), ("독일", "프랑스")]:
        if a_ in s_ and b_ in s_:
            pairs.append({"기간": per, "쌍": f"{a_}·{b_}", "β 차이": round(abs(s_[a_] - s_[b_]), 3)})
pairs = pd.DataFrame(pairs)
pairs.to_csv(OUT / "h2_same_currency_gap.csv", index=False, encoding="utf-8-sig")
h2_rows.append({"기간": "기간 간 일관성", "국가수": len(both),
                "실제 β_i 흩어짐(SD)": None, "라벨교환 위약 SD 중앙값": None,
                "p(위약 SD ≥ 실제)": None,
                "Spearman ρ": round(rho, 2), "p(ρ)": round(p_rho, 2),
                "ρ(중국 제외)": round(rho2, 2), "p(ρ, 중국 제외)": round(p_rho2, 2)})
wald = pd.DataFrame(h2_rows)
wald.to_csv(OUT / "h2_tests.csv", index=False, encoding="utf-8-sig")

# ---------------- 강건성 ----------------
rows = []
base_pool = df[df["분석대상"] & df["YoY_유효"] & (df["기간"] != "코로나(분석 제외)")]
for lag in range(4):
    for per, d in base_pool.groupby("기간"):
        r = panel(d, f"환율_YoY_lag{lag}")
        rows.append({"검증": f"시차 {lag}개월", "기간": per, "β": round(r["β"], 3),
                     "95%CI": f"[{r['lo']:.2f}, {r['hi']:.2f}]", "n": r["n"], "국가수": r["국가수"]})
for per, d in sample.groupby("기간"):              # 한 나라씩 빼기
    for nat in sorted(d["국적"].unique()):
        r = panel(d[d["국적"] != nat], XMAIN)
        rows.append({"검증": f"{nat} 제외", "기간": per, "β": round(r["β"], 3),
                     "95%CI": f"[{r['lo']:.2f}, {r['hi']:.2f}]", "n": r["n"], "국가수": r["국가수"]})
rob = pd.DataFrame(rows)
rob.to_csv(OUT / "robustness.csv", index=False, encoding="utf-8-sig")

fxw = sample.pivot_table(index="날짜", columns="국적", values=XMAIN)
c = fxw.corr().to_numpy()
common = np.nanmean(c[np.triu_indices_from(c, 1)])

print("== H1 ==\n", h1.to_string(index=False))
print("\n== H2 검정 ==\n", wald.to_string(index=False))
print("\n== 같은 통화 쌍 β 차이(잡음 기준선) ==\n", pairs.to_string(index=False))
print("\n== H2 국가별 β_i ==\n", h2.sort_values(["기간", "β_i"]).to_string(index=False))
loo = rob[rob["검증"].str.endswith("제외")]
print("\n== 강건성: 시차 ==\n", rob[rob["검증"].str.startswith("시차")].to_string(index=False))
print("\n== 강건성: 한 나라씩 제외 β 범위 ==\n", loo.groupby("기간")["β"].agg(["min", "max"]))
print(f"\n국가 간 환율 YoY 평균 상관: {common:.2f}")

# ---------------- H1-보조: 한국 vs 일본 (경쟁국 비교) ----------------
# 질문: 엔 대비 원화가 싸지면(원/100엔↑) 여행객이 일본 대신 한국을 더 고르나?
# 모형: 한일비_YoY = β·원엔_YoY(lag2) + 국가효과
#   - 원/엔은 모든 나라에 같은 값 → 월효과를 넣을 수 없음. 대신 종속변수가 '한국 대 일본 비율'이라
#     출발국 수요 충격(경기·항공 증편)은 상쇄됨
#   - 추론: 원엔 변화는 사실상 하나의 시계열이므로 '달력 월' 단위 이동블록 부트스트랩(블록 12개월, 1,000회)
kj = pd.read_csv(OUT / "kr_vs_jp_monthly.csv", parse_dates=["날짜"])
ks = kj[kj["한일_분석표본"]].copy()


def fe_slope(d):
    y = d["한일비_YoY"] - d.groupby("국적")["한일비_YoY"].transform("mean")
    x = d["원엔_YoY_lag2"] - d.groupby("국적")["원엔_YoY_lag2"].transform("mean")
    return float((x * y).sum() / (x * x).sum())


rng_b = np.random.default_rng(7)
kj_rows = []
for per, d in ks.groupby("기간"):
    b = fe_slope(d)
    months = np.sort(d["날짜"].unique())
    T, L = len(months), 12
    boots = []
    for _ in range(1000):
        starts = rng_b.integers(0, T - L + 1, size=int(np.ceil(T / L)))
        pick = np.concatenate([months[s:s + L] for s in starts])[:T]
        bd = pd.concat([d[d["날짜"] == m] for m in pick])
        if bd["국적"].nunique() > 1:
            boots.append(fe_slope(bd))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    kj_rows.append({"기간": per, "β(원엔 탄력성)": round(b, 3), "95%CI_low": round(lo, 3),
                    "95%CI_high": round(hi, 3), "n": len(d), "국가수": d["국적"].nunique(), "개월수": T})
kjres = pd.DataFrame(kj_rows)
kjres.to_csv(OUT / "h1_kr_vs_jp.csv", index=False, encoding="utf-8-sig")
kjc = pd.DataFrame([{"국적": n, "기간": p, "β_i": round(fe_slope(g.assign(국적="x")), 3), "n": len(g)}
                    for (n, p), g in ks.groupby(["국적", "기간"]) if len(g) >= 18])
kjc.to_csv(OUT / "h1_kr_vs_jp_country.csv", index=False, encoding="utf-8-sig")
print("\n== 한국 vs 일본 (원/엔) ==\n", kjres.to_string(index=False))
print(kjc.pivot(index="국적", columns="기간", values="β_i").round(2).to_string())
# 방향 일치도(참고): 원/엔은 모든 나라에 같은 시계열이라 국가별 β_i는 서로 독립이 아님 → 부호 개수는 '참고'로만
sign = kjc.groupby("기간")["β_i"].agg(양수국가=lambda v: int((v > 0).sum()), 전체=lambda v: len(v))
noc = {per: round(fe_slope(d[d["국적"] != "중국"]), 3) for per, d in ks.groupby("기간")}
sign["β(중국 제외)"] = pd.Series(noc)
sign.to_csv(OUT / "h1_kr_vs_jp_sign.csv", encoding="utf-8-sig")
print(sign)
