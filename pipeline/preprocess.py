"""
산업데이터시각화 개인 프로젝트 - 전처리 파이프라인
질문: 원화가 싸지면 외국인 관광객이 더 많이 올까? 국가별로 반응이 다른가?

입력(raw/)
  - raw_목적별_국적별_입국_201501_202610.xls  (관광지식정보시스템, 법무부 출입국 기반)
  - raw_ECOS_환율_월평균_201501_202610.csv     (한국은행 ECOS 731Y004, 월평균 매매기준율)
출력(processed/)
  - tour_fx_monthly.csv   : 국가 x 월 분석용 마스터 테이블 (분석은 analysis.py)
  - country_inclusion.csv : 분석대상 국가 선정 근거(코로나 전 월평균·관광비중)
"""
from pathlib import Path
import pandas as pd

BASE = Path(__file__).parent
RAW = BASE / "raw"
OUT = BASE.parent / "data"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------
# 1. 입국 데이터: 관광 목적만, 국가명 정리, 소계/기타 행 제거, long 변환
# ---------------------------------------------------------------
ent = pd.read_excel(RAW / "raw_목적별_국적별_입국_201501_202610.xls", header=None)
ent.columns = ["국적", "목적"] + list(ent.iloc[0, 2:])   # 0행: 헤더(2015년01월 ...)
ent = ent.iloc[2:].copy()                                 # 1행: '인원(명)' 단위행 제거
ent = ent.loc[:, [c for c in ent.columns if c in ("국적", "목적") or str(c).endswith("월")]]  # 맨 끝 '계'(기간합계) 열 제거

ent["국적"] = ent["국적"].astype(str).str.replace(" ", "", regex=False)  # '일  본' -> '일본'
ent["목적"] = ent["목적"].astype(str).str.strip()

# 관광 목적 비중 계산용으로 소계도 보관
tour = ent[ent["목적"] == "관광"]
total = ent[ent["목적"] == "소계"]
if total.empty:
    total = ent[ent["목적"].str.replace(" ", "") == "소계"]

def to_long(df, value_name):
    df = df.drop(columns="목적").melt(id_vars="국적", var_name="월", value_name=value_name)
    df["날짜"] = pd.to_datetime(df["월"].str.replace("년", "-").str.replace("월", ""), format="%Y-%m")
    df[value_name] = pd.to_numeric(df[value_name], errors="coerce")
    return df.drop(columns="월")

tour = to_long(tour, "관광입국")
total = to_long(total, "전체입국")

# ---------------------------------------------------------------
# 2. 국가 <-> 통화 매핑 (환율 데이터가 있는 국가만 분석 대상)
#    유로권 국가는 원/유로 환율을 공통 적용
# ---------------------------------------------------------------
CURRENCY = {
    "일본": "일본(원/100엔)", "중국": "중국(원/위안)", "대만": "대만(원/대만달러)",
    "미국": "미국(원/달러)", "홍콩": "홍콩(원/홍콩달러)", "싱가포르": "싱가포르(원/싱가포르달러)",
    "태국": "태국(원/바트)", "베트남": "베트남(원/100동)", "필리핀": "필리핀(원/페소)",
    "말레이시아": "말레이시아(원/링깃)", "인도네시아": "인도네시아(원/100루피아)",
    "몽골": "몽골(원/투그릭)", "인도": "인도(원/루피)", "러시아(연방)": "러시아(원/루블)",
    "영국": "영국(원/파운드)", "캐나다": "캐나다(원/캐나다달러)", "오스트레일리아": "호주(원/호주달러)",
    "카자흐스탄": "카자흐스탄(원/텡게)",
    "독일": "유로권(원/유로)", "프랑스": "유로권(원/유로)", "이탈리아": "유로권(원/유로)",
    "스페인": "유로권(원/유로)", "네덜란드": "유로권(원/유로)", "벨기에": "유로권(원/유로)",
    "그리스": "유로권(원/유로)",
}
REGION = {
    "일본": "동북아", "중국": "동북아", "대만": "동북아", "홍콩": "동북아", "몽골": "동북아",
    "싱가포르": "동남아", "태국": "동남아", "베트남": "동남아", "필리핀": "동남아",
    "말레이시아": "동남아", "인도네시아": "동남아",
    "인도": "기타아시아", "카자흐스탄": "기타아시아",
    "미국": "미주", "캐나다": "미주", "오스트레일리아": "대양주",
    "러시아(연방)": "유럽", "영국": "유럽", "독일": "유럽", "프랑스": "유럽", "이탈리아": "유럽",
    "스페인": "유럽", "네덜란드": "유럽", "벨기에": "유럽", "그리스": "유럽",
}

df = tour.merge(total, on=["국적", "날짜"])
df = df[df["국적"].isin(CURRENCY)].copy()          # 대륙 소계, '~기타', '미상' 행 자동 제외
df["통화"] = df["국적"].map(CURRENCY)
df["권역"] = df["국적"].map(REGION)

# ---------------------------------------------------------------
# 3. 환율 데이터 long 변환 후 병합 (전처리 단계 3)
#    값 = 외화 1단위(엔·동·루피아는 100단위)당 원화
#    → 값이 오를수록 '원화 약세' = 외국인에게 한국 여행이 싸짐
# ---------------------------------------------------------------
fx = pd.read_csv(RAW / "raw_ECOS_환율_월평균_201501_202610.csv")
fx["날짜"] = pd.to_datetime(fx["기준년월"].astype(str), format="%Y%m")
fx = fx.drop(columns="기준년월").melt(id_vars="날짜", var_name="통화", value_name="환율")
df = df.merge(fx, on=["날짜", "통화"], how="left")

# ---------------------------------------------------------------
# 4. 파생변수
#    - 관광비중: 관광입국 / 전체입국
#    - 전년동월대비 증감률(YoY): 계절성(춘절·골든위크 등) 제거
#    - 환율 시차 0~3개월: 항공권 예약 리드타임 반영
#    - 기간 구분: 코로나 전 / 코로나 / 회복·이후
# ---------------------------------------------------------------
df = df.sort_values(["국적", "날짜"]).reset_index(drop=True)
df["관광비중"] = df["관광입국"] / df["전체입국"] * 100
g = df.groupby("국적")
# 로그 차분 YoY: ln(x_t) - ln(x_t-12). %YoY보다 극단값(수천 %)에 덜 휘둘리고, 회귀 기울기가 '탄력성'으로 해석됨
import numpy as np
df["입국_YoY"] = np.log(df["관광입국"]) - np.log(g["관광입국"].shift(12))
df["환율_YoY"] = np.log(df["환율"]) - np.log(g["환율"].shift(12))
# 환율 시차: lag k = k개월 '전'의 환율 YoY (예약 리드타임). 본분석은 사전 지정 lag=2, 나머지는 민감도 분석
for lag in range(4):
    df[f"환율_YoY_lag{lag}"] = df.groupby("국적")["환율_YoY"].shift(lag)

# 기저효과 방지: 비교 기준월(12개월 전)의 관광입국이 2019년 같은 달의 50% 이상일 때만 YoY 유효
m2019 = df[df["날짜"].dt.year == 2019].assign(월=lambda d: d["날짜"].dt.month).set_index(["국적", "월"])["관광입국"]
df["기준월입국"] = g["관광입국"].shift(12)
df["2019동월"] = [m2019.get((n, d.month), np.nan) for n, d in zip(df["국적"], df["날짜"])]
df["YoY_유효"] = df["기준월입국"] >= 1000
# 50% 규칙은 코로나 이후 기준월(2020.02~)에만 적용: 평상시 고성장국 표본이 잘리지 않도록
post_base = df["날짜"] >= "2021-02-01"
df.loc[post_base, "YoY_유효"] &= df.loc[post_base, "기준월입국"] >= 0.5 * df.loc[post_base, "2019동월"]

def period(d):
    if d <= pd.Timestamp("2020-01-01"):
        return "A 평상시(2016.01-2020.01)"      # 2015년은 YoY 기준연도로만 사용
    if d < pd.Timestamp("2023-01-01"):
        return "코로나(분석 제외)"
    return "B 정상화(2023-)"                      # 실제 사용 구간은 YoY_유효 조건으로 결정
df["기간"] = df["날짜"].apply(period)

# 분석 대상 국가 기준(코로나 전 2015.01~2020.01 기준, 사후 선택 편향 방지)
#   ① 월평균 관광입국 5,000명 이상 → 소표본 증감률 폭주 방지
#   ② 관광 비중 60% 이상 → 입국자가 '관광 수요'를 대표
base = df[df["날짜"] < "2020-02-01"].groupby("국적").agg(월평균관광=("관광입국", "mean"),
                                                         관광=("관광입국", "sum"), 전체=("전체입국", "sum"))
base["관광비중_기준기간"] = base["관광"] / base["전체"] * 100
keep = base[(base["월평균관광"] >= 5000) & (base["관광비중_기준기간"] >= 60)].index
df["분석대상"] = df["국적"].isin(keep)
# 러시아는 2022.03 이후 제재·직항 중단으로 환율·입국 모두 비정상 → 정상화 구간 분석에서 제외
df.loc[(df["국적"] == "러시아(연방)") & (df["날짜"] >= "2022-03-01"), "분석대상"] = False
# 최종 분석 표본: 분석대상 & YoY 유효 & 코로나 구간 제외
df["분석표본"] = df["분석대상"] & df["YoY_유효"] & (df["기간"] != "코로나(분석 제외)") & df["환율_YoY_lag2"].notna()

# 주요 외생 이벤트 플래그(해석·차트 주석용)
EVENTS = [("2017-03-01", "2023-07-31", "중국", "사드 이후 중국 단체관광 제한"),
          ("2020-02-01", "2022-12-31", None, "코로나 입국 제한"),
          ("2022-03-01", "2026-10-31", "러시아(연방)", "러-우 전쟁·제재·직항 중단"),
          ("2023-08-01", "2025-09-28", "중국", "중국 단체관광 재개"),
          ("2025-09-29", "2026-10-31", "중국", "중국 단체관광객 무비자"),
          ("2024-12-01", "2025-01-31", None, "비상계엄·탄핵 정국"),
          ("2023-04-01", "2026-10-31", ["일본", "대만", "홍콩", "싱가포르", "미국", "캐나다", "영국", "독일", "프랑스", "오스트레일리아"],
           "K-ETA 한시 면제(22개국, 2026.12까지 연장)")]
df["이벤트"] = ""
for s, e, nat, name in EVENTS:
    who = True if nat is None else (df["국적"].isin(nat) if isinstance(nat, list) else df["국적"] == nat)
    m = df["날짜"].between(s, e) & who
    df.loc[m, "이벤트"] = df.loc[m, "이벤트"].where(df.loc[m, "이벤트"] == "", df.loc[m, "이벤트"] + ";") + name

df.to_csv(OUT / "tour_fx_monthly.csv", index=False, encoding="utf-8-sig")
base.round(1).to_csv(OUT / "country_inclusion.csv", encoding="utf-8-sig")

print("마스터 테이블:", df.shape, "| 분석대상국:", df.loc[df["분석대상"], "국적"].nunique(),
      "| 분석표본 행:", int(df["분석표본"].sum()))
print(df[df["분석표본"]].groupby("기간")["날짜"].agg(["min", "max", "count"]))

# ---------------------------------------------------------------
# 6. (경쟁국 비교) JNTO 국적별 월별 방일외객수 → '한국 선택 비율'
#    같은 나라 여행객이 한국과 일본 중 어디로 갔나: 한국/(한국+일본)
#    - 출발국 자체의 여행 수요 충격(경기, 항공 증편 등)은 분자·분모에 같이 작용 → 비율에서 상쇄
#    - 가격 변수: 원/100엔 (값↑ = 원화가 엔보다 약해짐 = 일본 대비 한국이 싸짐) → 기대 부호 +
#    - 한국 쪽은 '전체입국'(목적 소계) 사용: JNTO 총수도 관광·상용·기타를 모두 포함하므로 정의를 맞춤
#    - JNTO 최근 2개월은 추계치(100명 단위 반올림), 2026.11~12는 미발표
# ---------------------------------------------------------------
JP_NAME = {"中国": "중국", "台湾": "대만", "香港": "홍콩", "タイ": "태국", "シンガポール": "싱가포르",
           "マレーシア": "말레이시아", "インドネシア": "인도네시아", "フィリピン": "필리핀", "ベトナム": "베트남",
           "インド": "인도", "モンゴル": "몽골", "英国": "영국", "フランス": "프랑스", "ドイツ": "독일",
           "イタリア": "이탈리아", "スペイン": "스페인", "ロシア": "러시아(연방)", "米国": "미국",
           "カナダ": "캐나다", "豪州": "오스트레일리아"}
xl = pd.ExcelFile(RAW / "raw_JNTO_국적별_월별_방일외객수_2003_2026.xlsx")
jrows = []
for year in range(2015, 2027):
    sh = pd.read_excel(xl, str(year), header=None)
    # 연도마다 열 배치가 다름(2020년~ 빈 열 추가) → 헤더행(3행)에서 'N月' 위치를 찾아 사용
    mcol = {int(str(v).replace("月", "")): c for c, v in sh.iloc[3].items()
            if str(v).endswith("月") and str(v).replace("月", "").isdigit()}
    for _, r in sh.iloc[4:].iterrows():
        name = str(r[0]).strip()
        if name not in JP_NAME:
            continue
        for m, c in mcol.items():
            v = pd.to_numeric(r[c], errors="coerce")
            if pd.notna(v):
                jrows.append({"국적": JP_NAME[name], "날짜": pd.Timestamp(year, m, 1), "방일외객": v})
jnto = pd.DataFrame(jrows)
jnto.to_csv(OUT / "jnto_monthly.csv", index=False, encoding="utf-8-sig")

jpy = fx[fx["통화"] == "일본(원/100엔)"][["날짜", "환율"]].rename(columns={"환율": "원per100엔"})
kj = (df[["국적", "날짜", "전체입국", "관광입국", "분석대상", "기간", "권역"]]
      .merge(jnto, on=["국적", "날짜"], how="inner").merge(jpy, on="날짜"))
kj = kj.sort_values(["국적", "날짜"]).reset_index(drop=True)
kj["한국선택비율"] = kj["전체입국"] / (kj["전체입국"] + kj["방일외객"]) * 100
kj["log한일비"] = np.log(kj["전체입국"]) - np.log(kj["방일외객"])          # 로그 오즈(비율의 단조 변환)
gk = kj.groupby("국적")
kj["한일비_YoY"] = kj["log한일비"] - gk["log한일비"].shift(12)
kj["원엔_YoY"] = np.log(kj["원per100엔"]) - np.log(gk["원per100엔"].shift(12))
kj["원엔_YoY_lag2"] = kj.groupby("국적")["원엔_YoY"].shift(2)
# 기저효과: 한국·일본 둘 다 기준월이 2019년 동월 50% 이상일 때만 (코로나 이후 기준월)
for col, nm in [("전체입국", "kr"), ("방일외객", "jp")]:
    base = gk[col].shift(12)
    m19 = kj[kj["날짜"].dt.year == 2019].assign(월=lambda d: d["날짜"].dt.month).set_index(["국적", "월"])[col]
    ref = pd.Series([m19.get((n, d.month), np.nan) for n, d in zip(kj["국적"], kj["날짜"])], index=kj.index)
    ok = base >= 1000
    post = kj["날짜"] >= "2021-02-01"
    ok[post] &= base[post] >= 0.5 * ref[post]
    kj[f"유효_{nm}"] = ok
kj["한일_분석표본"] = (kj["분석대상"] & kj["유효_kr"] & kj["유효_jp"]
                    & (kj["기간"] != "코로나(분석 제외)") & kj["원엔_YoY_lag2"].notna() & kj["한일비_YoY"].notna())
kj.to_csv(OUT / "kr_vs_jp_monthly.csv", index=False, encoding="utf-8-sig")
print("한일 비교:", kj["국적"].nunique(), "개국 | 분석표본", int(kj["한일_분석표본"].sum()), "행 |",
      sorted(kj.loc[kj["한일_분석표본"], "국적"].unique()))
