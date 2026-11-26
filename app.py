"""
원화가 싸지면 외국인이 더 올까? — 환율 × 방한 관광객 대시보드
산업데이터시각화 개인 프로젝트 · 강한별

데이터: 관광지식정보시스템(입국관광통계), 한국은행 ECOS(환율), 일본정부관광국 JNTO(방일외객)
가공: pipeline/preprocess.py → data/*.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from hero import hero_html

st.set_page_config(page_title="원화가 싸지면 외국인이 더 올까?", page_icon="✈️", layout="wide")
DATA = Path(__file__).parent / "data"

# ─────────────────────────────────────────────────────────────
# 디자인 토큰 (dataviz 기준 팔레트: 범주색은 고정 순서, 국가에 고정 배정)
# ─────────────────────────────────────────────────────────────
INK, INK2, GRID, SURFACE, BG = "#191919", "#666666", "#ECEEF1", "#FFFFFF", "#F6F7F9"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
MUTED = "#B8BEC7"
COUNTRY_COLOR = {  # 색은 순위가 아니라 국가를 따라간다
    "중국": "#ec4647", "일본": "#257de0", "대만": "#00b894", "미국": "#6a4ce2",
    "홍콩": "#f47230", "태국": "#f2a600", "싱가포르": "#ee7fac", "베트남": "#008a17",
}
OTHER_COLOR = "#8A94A3"
ISO3 = {"일본": "JPN", "중국": "CHN", "대만": "TWN", "미국": "USA", "홍콩": "HKG", "싱가포르": "SGP",
        "태국": "THA", "베트남": "VNM", "필리핀": "PHL", "말레이시아": "MYS", "인도네시아": "IDN",
        "몽골": "MNG", "인도": "IND", "러시아(연방)": "RUS", "영국": "GBR", "캐나다": "CAN",
        "오스트레일리아": "AUS", "카자흐스탄": "KAZ", "독일": "DEU", "프랑스": "FRA", "이탈리아": "ITA",
        "스페인": "ESP", "네덜란드": "NLD", "벨기에": "BEL", "그리스": "GRC"}
EVENTS = [("2017-03-01", "사드", "중국 단체관광 제한"), ("2020-02-01", "코로나", "입국 제한"),
          ("2023-08-01", "中 단체 재개", ""), ("2024-12-01", "계엄", ""),
          ("2025-09-29", "中 무비자", "")]
PERIODS = {"평상시 (2016–2020.01)": "A 평상시(2016.01-2020.01)", "정상화 (2023–)": "B 정상화(2023-)"}
T_CRIT = {14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110}


def ccolor(n):
    return COUNTRY_COLOR.get(n, OTHER_COLOR)


# ─────────────────────────────────────────────────────────────
# 스타일
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select {
  font-family: 'Pretendard', -apple-system, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif !important;
}
.block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px;}
h1, h2, h3 {letter-spacing: -0.02em;}
.hero {background: linear-gradient(120deg, #0f2b52 0%, #1b4f8f 55%, #257de0 100%);
  color: #fff; border-radius: 20px; padding: 28px 32px; margin-bottom: 18px; position: relative; overflow: hidden;}
.hero:after {content: "✈"; position: absolute; right: 28px; top: 6px; font-size: 110px; opacity: .08;}
.hero .eyebrow {font-size: 13px; letter-spacing: .08em; opacity: .75; font-weight: 600;}
.hero h1 {color: #fff; font-size: 34px; margin: 6px 0 6px; font-weight: 800;}
.hero p {margin: 0; opacity: .88; font-size: 15.5px; line-height: 1.6;}
.hero .tag {display:inline-block; background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.22);
  padding: 3px 10px; border-radius: 999px; font-size: 12.5px; margin: 12px 6px 0 0;}
.kpi {min-height: 92px; background: #fff; border: 1px solid #E7EAEE; border-radius: 16px; padding: 16px 18px;
  box-shadow: 0 1px 2px rgba(16,24,40,.04); height: 100%;}
.kpi .lab {font-size: 12.5px; color: #6B7280; font-weight: 600;}
.kpi .val {font-size: 26px; font-weight: 800; color: #111827; margin-top: 4px; letter-spacing: -0.02em;}
.kpi .sub {font-size: 12.5px; color: #6B7280; margin-top: 2px;}
.up {color: #0f7a3d !important;} .down {color: #c2342b !important;}
.insight {background: #fff; border: 1px solid #E7EAEE; border-left: 5px solid #257de0; border-radius: 14px;
  padding: 14px 18px; margin: 4px 0 14px;}
.insight .q {font-size: 13px; color: #6B7280; font-weight: 700; letter-spacing: .02em;}
.insight .a {font-size: 19px; font-weight: 800; color: #111827; margin-top: 2px; letter-spacing: -0.01em;}
.insight .d {font-size: 14px; color: #4B5563; margin-top: 4px; line-height: 1.55;}
.note {font-size: 12.5px; color: #6B7280; line-height: 1.55;}
.pill {display:inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700;
  background: #EEF4FD; color: #1b64be; margin-right: 6px;}
.stTabs [data-baseweb="tab-list"] {gap: 6px; border-bottom: 1px solid #E7EAEE;}
.stTabs [data-baseweb="tab"] {height: 46px; padding: 0 16px; border-radius: 10px 10px 0 0; font-weight: 700;}
.stTabs [aria-selected="true"] {background: #fff; color: #1b64be;}
section[data-testid="stSidebar"] {background: #fff; border-right: 1px solid #E7EAEE;}
div[data-testid="stPlotlyChart"] {background: #fff; border: 1px solid #E7EAEE; border-radius: 16px; padding: 8px 8px 0;
  animation: rise .7s cubic-bezier(.2,.7,.2,1) both;}
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"] {visibility: hidden; height: 0;}
header[data-testid="stHeader"] {background: transparent; height: 0;}
section[data-testid="stSidebar"], [data-testid="collapsedControl"] {display: none;}
.block-container {padding-top: 1.2rem;}
@keyframes rise {from {opacity: 0; transform: translateY(14px);} to {opacity: 1; transform: none;}}
.insight {animation: rise .6s cubic-bezier(.2,.7,.2,1) both;}
.kpi {animation: rise .6s cubic-bezier(.2,.7,.2,1) both;}
.ctl {background: #fff; border: 1px solid #E7EAEE; border-radius: 18px; padding: 6px 18px 2px; margin: 4px 0 14px;
  box-shadow: 0 1px 2px rgba(16,24,40,.04); position: relative;}
.ctl-h {font-size: 12px; font-weight: 800; letter-spacing: .12em; color: #1b64be; margin: 8px 0 -4px;}
.sec {display:flex; align-items:baseline; gap:12px; margin: 6px 0 2px;}
.sec .no {font-size: 40px; font-weight: 900; color: #B9C8DC; letter-spacing: -.04em; line-height: 1;}
.sec .tt {font-size: 13px; font-weight: 800; color: #1b64be; letter-spacing: .08em;}
.stTabs [data-baseweb="tab"] p {font-size: 14.5px;}
.stTabs [data-baseweb="tab-highlight"] {background: #257de0; height: 3px; border-radius: 3px;}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# 데이터
# ─────────────────────────────────────────────────────────────
@st.cache_data
def load():
    t = pd.read_csv(DATA / "tour_fx_monthly.csv", parse_dates=["날짜"])
    k = pd.read_csv(DATA / "kr_vs_jp_monthly.csv", parse_dates=["날짜"])
    inc = pd.read_csv(DATA / "country_inclusion.csv", index_col=0)
    return t, k, inc


tour, kj, inclusion = load()
ANALYSIS = sorted(tour.loc[tour["분석대상"], "국적"].unique(),
                  key=lambda n: (n not in COUNTRY_COLOR, list(COUNTRY_COLOR).index(n) if n in COUNTRY_COLOR else 0, n))
LAST = tour["날짜"].max()


def two_way_demean(d, cols, it=50):
    """국가·월 평균을 번갈아 빼는 방식(불균형 패널의 이원 고정효과 변환)."""
    d = d.copy()
    for c in cols:
        v = d[c].astype(float)
        for _ in range(it):
            v = v - v.groupby(d["국적"]).transform("mean")
            v = v - v.groupby(d["날짜"]).transform("mean")
        d[c + "_r"] = v
    return d


def slope_cluster(x, y, g):
    """기울기 + 국가 군집 95% 범위."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    xc, yc = x - x.mean(), y - y.mean()
    b = (xc * yc).sum() / (xc * xc).sum()
    e = yc - b * xc
    G = len(np.unique(g))
    s = sum((xc[g == k] * e[g == k]).sum() ** 2 for k in np.unique(g))
    se = np.sqrt(s / (xc * xc).sum() ** 2 * G / (G - 1))
    tc = T_CRIT.get(G - 1, 2.1)
    return b, b - tc * se, b + tc * se


def kpi(col, label, value, sub="", tone=""):
    col.markdown(f'<div class="kpi"><div class="lab">{label}</div><div class="val {tone}">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def insight(q, a, d):
    st.markdown(f'<div class="insight"><div class="q">{q}</div><div class="a">{a}</div><div class="d">{d}</div></div>',
                unsafe_allow_html=True)


def style(fig, h=420, legend=True):
    fig.update_layout(template="plotly_white", height=h,
                      margin=dict(l=14, r=24, t=70, b=14 if not legend else 96),
                      font=dict(family="Pretendard, Malgun Gothic, sans-serif", size=14, color=INK),
                      title=dict(font=dict(size=18, color=INK), x=0.01, xanchor="left", y=0.97),
                      plot_bgcolor=SURFACE, paper_bgcolor=SURFACE,
                      hoverlabel=dict(bgcolor="#fff", bordercolor="#D0D5DD", font_size=14),
                      showlegend=legend, legend=dict(orientation="h", y=-0.16, yanchor="top", x=0, title=None,
                                                     font=dict(size=14)))
    fig.update_xaxes(gridcolor="#F1F3F6", zeroline=False, linecolor="#9CA3AF", linewidth=1.2, ticks="outside",
                     tickcolor="#9CA3AF", tickfont=dict(size=13, color="#374151"), title_font=dict(size=14, color="#374151"))
    fig.update_yaxes(gridcolor="#EEF0F3", zerolinecolor="#9CA3AF", linecolor="#9CA3AF",
                     tickfont=dict(size=13, color="#374151"), title_font=dict(size=14, color="#374151"))
    return fig


def add_events(fig, show, row=None):
    kw = dict(row=row, col=1) if row else {}
    fig.add_vrect(x0="2020-02-01", x1="2022-12-31", fillcolor="#9CA3AF", opacity=0.10, line_width=0, **kw)
    if not show:
        return
    k = 0
    for d, name, _ in EVENTS:
        if name == "코로나":
            continue
        fig.add_vline(x=pd.Timestamp(d).timestamp() * 1000, line_width=1, line_dash="dot", line_color="#9CA3AF", **kw)
        if row in (None, 1):
            fig.add_annotation(x=d, y=1 - (k % 2) * 0.08, yref="y domain", text=name, showarrow=False,
                               font=dict(size=11, color=INK2), xanchor="left", yanchor="top",
                               bgcolor="rgba(255,255,255,.85)", **kw)
            k += 1


def pct(v, digits=1, sign=True):
    return "–" if pd.isna(v) else (f"{v:+.{digits}f}%" if sign else f"{v:.{digits}f}%")


# ─────────────────────────────────────────────────────────────
# 사이드바 (모든 탭 공통 위젯)
# ─────────────────────────────────────────────────────────────
# (컨트롤 바는 히어로 아래에 렌더링 — 히어로 KPI가 선택값을 쓰므로 값은 session_state 기본값으로 먼저 읽음)
countries = st.session_state.get("countries", ["대만", "일본", "중국", "미국", "홍콩"]) or ["대만"]
focus = st.session_state.get("focus", countries[0])
if focus not in countries:
    focus = countries[0]
yr = st.session_state.get("yr", (2015, 2026))
lag = st.session_state.get("lag", 2)
show_ev = st.session_state.get("show_ev", True)
xcol = f"환율_YoY_lag{lag}"
t_range = (pd.Timestamp(yr[0], 1, 1), pd.Timestamp(yr[1], 12, 31))

# ─────────────────────────────────────────────────────────────
# 히어로 (모션) + KPI
# ─────────────────────────────────────────────────────────────
f = tour[tour["국적"] == focus].set_index("날짜").sort_index()
last = f.iloc[-1]
same19 = f.loc[f.index.year == 2019, "관광입국"]
rec12 = f["관광입국"].iloc[-12:].sum() / same19.sum() * 100 if len(same19) == 12 else np.nan
kjf = kj[kj["국적"] == focus].set_index("날짜").sort_index()
share_now = kjf["한국선택비율"].iloc[-1] if len(kjf) else np.nan
yoy = (np.exp(last["입국_YoY"]) - 1) * 100 if pd.notna(last["입국_YoY"]) else np.nan
fxy = (np.exp(last["환율_YoY"]) - 1) * 100
cur_name = last["통화"].split("(")[1].rstrip(")")

recent = tour[tour["날짜"] > LAST - pd.DateOffset(months=12)].groupby("국적")["관광입국"].sum()
flows = list(recent.sort_values(ascending=False).head(18).items())
fx_last = tour[tour["날짜"] == LAST].drop_duplicates("통화")
ticker = [(r["통화"].split("(")[1].rstrip(")"), r["환율"], (np.exp(r["환율_YoY"]) - 1) * 100)
          for _, r in fx_last[fx_last["분석대상"] | (fx_last["국적"] == "독일")].iterrows() if pd.notna(r["환율_YoY"])]
sg = lambda v: "+" if v > 0 else "−"
kpis = [
    (f"{focus} · {LAST:%Y.%m} 관광객", round(last["관광입국"]), "", "명", 0, "관광 목적 입국만", ""),
    ("작년 같은 달 대비", round(abs(yoy), 1), sg(yoy), "%", 1, "관광객 증감", "up" if yoy > 0 else "dn"),
    ("2019년 대비 회복률", round(rec12), "", "%", 0, "최근 12개월 ÷ 2019년", "up" if rec12 >= 100 else "dn"),
    (f"환율 변화 · {cur_name}", round(abs(fxy), 1), sg(fxy), "%", 1, "＋ = 원화 약세 (한국이 싸짐)", "up" if fxy > 0 else "dn"),
    ("일본 대신 한국을 고른 비율", round(share_now, 1) if focus != "일본" else "NaN", "", "%" if focus != "일본" else "",
     1, "한국 ÷ (한국+일본)" if focus != "일본" else "일본은 해당 없음", ""),
]
_hero = hero_html(flows, ticker, kpis, COUNTRY_COLOR, "최근 12개월")
if hasattr(st, "iframe"):
    st.iframe(_hero, height=470)
else:  # 구버전 Streamlit 호환
    import streamlit.components.v1 as components
    components.html(_hero, height=470)

# ── 컨트롤 바 (모든 탭 공통) ──
st.markdown('<div class="ctl-h">✈ 보기 설정 — 국가·시차는 모든 탭의 숫자와 차트에, 표시 기간은 시계열 그래프에 적용됩니다</div>', unsafe_allow_html=True)
with st.container(border=True):
    c1, c2, c3, c4, c5 = st.columns([2.4, 1.1, 1.4, 1.3, 0.9])
    c1.multiselect("비교할 국가 (최대 6개)", ANALYSIS, default=["대만", "일본", "중국", "미국", "홍콩"],
                   max_selections=6, key="countries")
    _c = st.session_state["countries"] or ["대만"]
    c2.selectbox("자세히 볼 국가", _c, key="focus")
    c3.slider("표시 기간 (그래프)", 2015, 2026, (2015, 2026), key="yr")
    c4.select_slider("환율 반영 시차", options=[0, 1, 2, 3], value=2, key="lag",
                     format_func=lambda v: f"{v}개월 전", help="항공권 예약 리드타임. 본분석은 2개월로 미리 고정")
    c5.toggle("사건 표시", value=True, key="show_ev")
countries = st.session_state["countries"] or ["대만"]
focus = st.session_state["focus"] if st.session_state["focus"] in countries else countries[0]
yr, lag, show_ev = st.session_state["yr"], st.session_state["lag"], st.session_state["show_ev"]
xcol = f"환율_YoY_lag{lag}"
t_range = (pd.Timestamp(yr[0], 1, 1), pd.Timestamp(yr[1], 12, 31))


def section(no, title):
    st.markdown(f'<div class="sec"><span class="no">{no}</span><span class="tt">{title}</span></div>', unsafe_allow_html=True)


tab0, tab1, tab2, tab3, tab4 = st.tabs(["00 지금 누가 오나", "01 원화가 싸면 더 올까?", "02 한국 vs 일본",
                                         "03 환율에 민감한 나라?", "04 데이터와 방법"])

# ─────────────────────────────────────────────────────────────
# 탭 0. 한눈에 보기
# ─────────────────────────────────────────────────────────────
with tab0:
    section("00", "CONTEXT · 누가, 왜, 지금 현황")
    u1, u2 = st.columns([1, 1])
    u1.markdown('<div class="insight"><div class="q">누가 쓰나</div><div class="a">외국인 관광객 마케팅 담당자</div>'
                '<div class="d">면세점·화장품 매장·여행사·관광공사에서 "어느 나라 손님에게 언제 홍보를 늘릴까?"를 정하는 사람</div></div>',
                unsafe_allow_html=True)
    u2.markdown('<div class="insight" style="border-left-color:#00b894"><div class="q">왜 만들었나</div>'
                '<div class="a">"원화가 싸면 외국인이 온다"는 통념, 맞을까?</div>'
                '<div class="d">이 통념으로 홍보 예산을 짜기 전에, 공식 통계로 가설을 세워 검증합니다 (01~03탭)</div></div>',
                unsafe_allow_html=True)
    rec = (tour[tour["날짜"] > LAST - pd.DateOffset(months=12)].groupby("국적")["관광입국"].sum()
           / tour[tour["날짜"].dt.year == 2019].groupby("국적")["관광입국"].sum() * 100).rename("회복률").reset_index()
    m1, m2 = st.columns([1, 1.35])
    with m1:
        r2 = rec[rec["국적"].isin(ANALYSIS)].sort_values("회복률")
        fig = go.Figure(go.Bar(y=r2["국적"], x=r2["회복률"], orientation="h",
                               marker=dict(color=["#257de0" if v >= 100 else "#9CA3AF" for v in r2["회복률"]],
                                           cornerradius=4),
                               text=[f"{v:.0f}%" for v in r2["회복률"]], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
        fig.add_vline(x=100, line_dash="dash", line_color="#6B7280")
        fig.add_annotation(x=100, y=-0.02, yref="paper", yanchor="top", text="2019년 수준", showarrow=False,
                           font=dict(size=12, color=INK2), yshift=-22)
        style(fig, 520, legend=False).update_layout(
            title=f"2019년 대비 회복률 · 분석 대상 {len(r2)}개국", xaxis_ticksuffix="%",
            xaxis_range=[0, r2["회복률"].max() * 1.18])
        st.plotly_chart(fig, width="stretch")
    with m2:
        view = st.radio("보기", ["2019년 = 100 (지수)", "실제 인원(만 명)"], horizontal=True, key="v0",
                        label_visibility="collapsed")
        d = tour[tour["국적"].isin(countries) & tour["날짜"].between(*t_range)].copy()
        base19 = tour[tour["날짜"].dt.year == 2019].groupby("국적")["관광입국"].mean()
        idx = view.startswith("2019")
        d["y"] = d["관광입국"] / d["국적"].map(base19) * 100 if idx else d["관광입국"] / 1e4
        fig = go.Figure()
        ends = []
        for n in countries:
            g = d[d["국적"] == n]
            if g.empty:
                continue
            fig.add_trace(go.Scatter(x=g["날짜"], y=g["y"], name=n, mode="lines",
                                     line=dict(color=ccolor(n), width=3.6 if n == focus else 2),
                                     opacity=1 if n == focus else 0.75,
                                     hovertemplate=f"<b>{n}</b> %{{x|%Y.%m}}<br>%{{y:,.1f}}" + ("" if idx else "만 명") + "<extra></extra>"))
            ends.append((n, g["날짜"].iloc[-1], g["y"].iloc[-1]))
        ends.sort(key=lambda e: e[2])
        last_y = None
        rng_y = d["y"].max() - d["y"].min() if len(d) else 1
        for n, x, y in ends:   # 끝 라벨 겹침 방지
            if last_y is not None and y - last_y < rng_y * 0.045:
                y = last_y + rng_y * 0.045
            last_y = y
            fig.add_annotation(x=x, y=y, text=f"<b>{n}</b>", showarrow=False, xanchor="left", xshift=6,
                               font=dict(size=13, color=ccolor(n)))
        if idx:
            fig.add_hline(y=100, line_dash="dash", line_color="#6B7280")
        add_events(fig, show_ev)
        style(fig, 520, legend=False).update_layout(
            title="월별 관광객 " + ("(2019년 월평균 = 100)" if idx else "(만 명)") + " — 회색 = 코로나 입국 제한",
            margin=dict(r=70), hovermode="x unified")
        st.plotly_chart(fig, width="stretch")

# ─────────────────────────────────────────────────────────────
# 탭 1. 원화가 싸면 더 올까?
# ─────────────────────────────────────────────────────────────
@st.cache_data
def h1_estimates(lag_):
    """기간 x (단순 비교 / 공통 흐름 제거) 기울기와 95% 범위."""
    xc = f"환율_YoY_lag{lag_}"
    rows = []
    for lab, per in PERIODS.items():
        s0 = tour[tour["분석대상"] & tour["YoY_유효"] & (tour["기간"] == per)].dropna(subset=["입국_YoY", xc]).copy()
        s0 = two_way_demean(s0, ["입국_YoY", xc])
        for adj in (False, True):
            if adj:
                xv_, yv_ = s0[xc + "_r"], s0["입국_YoY_r"]
            else:
                xv_ = s0[xc] - s0.groupby("국적")[xc].transform("mean")
                yv_ = s0["입국_YoY"] - s0.groupby("국적")["입국_YoY"].transform("mean")
            b_, l_, h_ = slope_cluster(xv_, yv_, s0["국적"].to_numpy())
            rows.append({"구간": lab, "방법": "공통 흐름 제거" if adj else "단순 비교", "β": b_, "lo": l_, "hi": h_,
                         "국가수": s0["국적"].nunique(), "n": len(s0)})
    return pd.DataFrame(rows)


with tab1:
    section("01", "HYPOTHESIS 1 · 통념 검증")
    H = h1_estimates(lag)
    hn = H[(H["구간"] == "정상화 (2023–)") & (H["방법"] == "단순 비교")].iloc[0]
    ha = H[(H["구간"] == "정상화 (2023–)") & (H["방법"] == "공통 흐름 제거")].iloc[0]
    sig = lambda r: r["lo"] > 0 or r["hi"] < 0
    insight("가설 1 · 원화가 싸지면 관광객이 더 오나?",
            "착시 주의: 단순 비교 결과는 공통 흐름을 빼면 사라진다" if sig(hn) and not sig(ha)
            else "공통 흐름을 빼면 환율 효과는 데이터로 구분되지 않는다",
            f"정상화(2023–) 기준, 단순 비교에선 환율 10% 원화 약세에 관광객 <b>{hn['β'] * 10:+.1f}%</b>"
            f"({'뚜렷함' if sig(hn) else '불분명'})였지만, 그 달 모든 나라에 공통으로 일어난 일(회복세·계엄 등)을 빼면 "
            f"<b>{ha['β'] * 10:+.1f}%</b>({'뚜렷함' if sig(ha) else '0과 구분 안 됨'})입니다. 시차 {lag}개월 기준.")

    # 착시 요약 차트: 4개 추정치 + 95% 범위
    fig = go.Figure()
    labs = list(PERIODS)
    for meth, col_, off in [("단순 비교", "#9CA3AF", -0.17), ("공통 흐름 제거", "#257de0", 0.17)]:
        h_ = H[H["방법"] == meth].set_index("구간").reindex(labs)
        yy = [i + off for i in range(len(labs))]
        fig.add_trace(go.Scatter(
            x=h_["β"] * 10, y=yy, mode="markers+text", name=meth,
            marker=dict(size=15, color=col_, line=dict(color="#fff", width=2)),
            text=[f"<b>{v * 10:+.1f}%</b>" for v in h_["β"]], textposition="top center",
            textfont=dict(size=13, color=col_ if meth != "단순 비교" else "#4B5563"),
            error_x=dict(type="data", symmetric=False, array=(h_["hi"] - h_["β"]) * 10,
                         arrayminus=(h_["β"] - h_["lo"]) * 10, color=col_, thickness=3, width=7),
            hovertemplate=meth + " %{x:+.1f}%<extra></extra>"))
    fig.add_vline(x=0, line_color="#111827", line_width=1.5)
    fig.add_annotation(x=0, y=1.0, yref="paper", yanchor="bottom", text="0 = 효과 없음", showarrow=False,
                       font=dict(size=12, color=INK2))
    style(fig, 360).update_layout(
        title="요약 · 가로 막대(오차 범위 95%)가 0을 지나면 '효과를 구분할 수 없음'",
        xaxis_title="환율 10% 원화 약세 시 관광객 변화(%)",
        yaxis=dict(tickmode="array", tickvals=list(range(len(labs))), ticktext=labs,
                   range=[len(labs) - 0.35, -0.75], autorange=False, zeroline=False, showgrid=False),
        legend=dict(y=-0.32), margin=dict(t=70, b=110))
    st.plotly_chart(fig, width="stretch")

    a, b = st.columns([1, 1])
    per_lab = a.radio("분석 구간", list(PERIODS), index=1, horizontal=True, key="p1")
    adjust = b.toggle("같은 달 공통 흐름 빼고 보기", value=False,
                      help="그 달 모든 나라에 똑같이 일어난 일(회복세·계엄 등)을 빼고, 원화가 '더' 싸진 나라에서 '더' 왔는지만 봅니다.")
    per = PERIODS[per_lab]
    s = tour[tour["분석대상"] & tour["YoY_유효"] & (tour["기간"] == per)].dropna(subset=["입국_YoY", xcol]).copy()
    s = two_way_demean(s, ["입국_YoY", xcol])
    for c_ in ["입국_YoY", xcol]:   # 단순 비교: 나라별 평균만 맞춘 값(각 나라 안에서 시간에 따른 비교)
        s[c_ + "_c"] = s[c_] - s.groupby("국적")[c_].transform("mean")
    sfx = "_r" if adjust else "_c"
    xv, yv = s[xcol + sfx], s["입국_YoY" + sfx]
    bt, lo, hi = slope_cluster(xv, yv, s["국적"].to_numpy())
    signif = lo > 0 or hi < 0
    nat_note = f"{s['국적'].nunique()}개국" + (" (러시아 2022.03~ 제외)" if per.startswith("B") else "")

    k1, k2, k3 = st.columns(3)
    kpi(k1, "환율 10% 원화 약세 시 관광객", pct(bt * 10, 1),
        "단순 비교" if not adjust else "공통 흐름 제거 후", ("down" if bt < 0 else "up") if signif else "")
    kpi(k2, "오차 범위 (95%)", f"{lo * 10:+.1f}% ~ {hi * 10:+.1f}%",
        "0을 포함 → 효과 구분 불가" if not signif else "0을 포함하지 않음 → 뚜렷한 관계")
    verdict = (("반대 방향? (착시 의심)" if bt < 0 else "같이 움직임") if signif and not adjust
               else ("관계 있음" if signif else "구분 안 됨"))
    kpi(k3, "판정", verdict, f"{nat_note} · {len(s):,}개 국가-월 · 시차 {lag}개월")
    st.write("")

    fig = go.Figure()
    others = s[~s["국적"].isin(countries)]
    fig.add_trace(go.Scattergl(x=(xv[others.index] * 100), y=(yv[others.index] * 100), mode="markers", name="기타 국가",
                               marker=dict(color="#C7CDD6", size=6, opacity=0.35, line=dict(width=0)),
                               customdata=np.stack([others["국적"], others["날짜"].dt.strftime("%Y.%m")], -1),
                               hovertemplate="%{customdata[0]} %{customdata[1]}<br>환율 %{x:+.1f}% · 관광객 %{y:+.1f}%<extra></extra>"))
    for n in countries:
        g = s[s["국적"] == n]
        if g.empty:
            continue
        fig.add_trace(go.Scattergl(x=xv[g.index] * 100, y=yv[g.index] * 100, mode="markers", name=n,
                                   marker=dict(color=ccolor(n), size=10, opacity=0.85, line=dict(color="#fff", width=1.2)),
                                   customdata=g["날짜"].dt.strftime("%Y.%m"),
                                   hovertemplate=f"<b>{n}</b> %{{customdata}}<br>환율 %{{x:+.1f}}% · 관광객 %{{y:+.1f}}%<extra></extra>"))
    xs = np.linspace(xv.min(), xv.max(), 50)
    ys = yv.mean() + bt * (xs - xv.mean())
    tcol = ("#c2342b" if bt < 0 else "#0f7a3d") if signif else "#6B7280"
    fig.add_trace(go.Scatter(x=xs * 100, y=ys * 100, mode="lines", name="추세선(전체)",
                             line=dict(color="#fff", width=9), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=xs * 100, y=ys * 100, mode="lines", name="추세선(전체)",
                             line=dict(color=tcol, width=4.5, dash="solid" if signif else "dash"), hoverinfo="skip"))
    fig.add_hline(y=0, line_color="#9CA3AF", line_width=1)
    fig.add_vline(x=0, line_color="#9CA3AF", line_width=1)
    fig.add_annotation(xref="paper", yref="paper", x=0.99, y=0.97, xanchor="right", yanchor="top", showarrow=False,
                       align="right", bgcolor="rgba(255,255,255,.92)", bordercolor=tcol, borderwidth=2, borderpad=10,
                       font=dict(size=15, color=INK),
                       text=(f"환율 10% 원화 약세 → 관광객 <b><span style='color:{tcol}'>{bt * 10:+.1f}%</span></b><br>"
                             f"<span style='color:#6B7280'>오차 범위 {lo * 10:+.1f} ~ {hi * 10:+.1f}%</span>"))
    # 토글 전후 같은 축 → 기울기를 공정하게 비교
    bx = np.nanpercentile(s[xcol + "_c"] * 100, [1, 99]) * 1.15
    by = np.nanpercentile(s["입국_YoY_c"] * 100, [1, 99]) * 1.15
    fig.update_xaxes(range=list(bx))
    fig.update_yaxes(range=list(by))
    if adjust:
        ttl = (f"공통 흐름 제거 후: 기울기 {bt * 10:+.1f}% — " + ("0과 구분 안 됨" if not signif else "뚜렷한 관계"))
    else:
        ttl = (f"단순 비교: 기울기 {bt * 10:+.1f}% — " +
               (("원화가 쌀수록 관광객이 줄어든 것처럼 보인다?" if bt < 0 else "원화가 쌀수록 관광객이 늘어난 것처럼 보인다")
                if signif else "0과 구분 안 됨"))
    style(fig, 560).update_layout(
        title=f"{ttl}  ·  {per_lab}, {nat_note}",
        xaxis_title=f"환율 증감률 ({lag}개월 전, %, 나라 평균 대비) → 원화 약세",
        yaxis_title="관광객 증감률 (%, 나라 평균 대비)")
    st.plotly_chart(fig, width="stretch")
    st.markdown('<div class="note">점 하나 = 한 나라의 한 달(작년 같은 달 대비 증감). 나라마다 평균 성장 속도가 달라 나라 평균 대비로 맞췄고, '
                '토글을 켜고 꺼도 축은 같게 고정했습니다. 코로나로 눌린 달과 비교되는 경우는 제외했습니다.</div>',
                unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# 탭 2. 한국 vs 일본
# ─────────────────────────────────────────────────────────────
@st.cache_data
def kj_betas(lag_):
    k = kj.copy()
    k["x"] = k.groupby("국적")["원엔_YoY"].shift(lag_)
    k = k[k["한일_분석표본"]].dropna(subset=["x", "한일비_YoY"])
    rows = []
    for (n, p), g in k.groupby(["국적", "기간"]):
        if len(g) >= 18:
            xc, yc = g["x"] - g["x"].mean(), g["한일비_YoY"] - g["한일비_YoY"].mean()
            rows.append({"국적": n, "기간": p, "β": (xc * yc).sum() / (xc * xc).sum(), "n": len(g)})
    return pd.DataFrame(rows)


@st.cache_data
def kj_pooled(lag_):
    """전체 국가 합친 기울기 + 95% 범위 (pipeline/precompute_app.py에서 달 단위 이동블록 부트스트랩 1,000회로 미리 계산)."""
    p = pd.read_csv(DATA / "kj_pooled.csv")
    p = p[p["시차"] == lag_]
    return {r["기간"]: (r["β"], r["lo"], r["hi"], r["국가수"]) for _, r in p.iterrows()}


with tab2:
    section("02", "HYPOTHESIS 1-B · 경쟁국(일본) 비교")
    P = kj_pooled(lag)
    pa_, pb_ = P["A 평상시(2016.01-2020.01)"], P["B 정상화(2023-)"]
    insight("가설 1-B · 엔 대비 원화가 싸지면 일본 대신 한국을 더 고르나?",
            "코로나 전엔 그런 '경향'이 있었지만, 지금은 사라졌다",
            f"같은 나라 여행객이 한국과 일본 중 어디로 갔는지(한국 ÷ (한국+일본))를 원/엔 환율과 비교합니다. "
            f"코로나 전: 원/엔 10% 상승 → 한국 선택 <b>{pa_[0] * 10:+.0f}%</b>(범위 {pa_[1] * 10:+.0f}~{pa_[2] * 10:+.0f}%), "
            f"정상화 이후: <b>{pb_[0] * 10:+.0f}%</b>(범위 {pb_[1] * 10:+.0f}~{pb_[2] * 10:+.0f}%). 시차 {lag}개월 기준.")
    kopts = [n for n in countries if n != "일본" and n in kj["국적"].unique()] or ["대만"]
    sel = st.radio("국가", kopts, horizontal=True, key="k2", index=kopts.index("대만") if "대만" in kopts else 0)
    g = kj[(kj["국적"] == sel) & kj["날짜"].between(*t_range)].sort_values("날짜")
    jpy = g.drop_duplicates("날짜")
    from plotly.subplots import make_subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1, row_heights=[0.55, 0.45],
                        subplot_titles=(f"{sel} 여행객의 한국 선택 비율 (한국 ÷ (한국+일본))",
                                        "원/100엔 환율 — 위로 갈수록 일본 대비 한국이 싸짐"))
    fig.add_trace(go.Scatter(x=g["날짜"], y=g["한국선택비율"], mode="lines", name="한국 선택 비율",
                             line=dict(color=ccolor(sel) if sel in COUNTRY_COLOR else BLUE, width=3),
                             fill="tozeroy", fillcolor="rgba(37,125,224,0.06)",
                             hovertemplate="%{x|%Y.%m} · 한국 선택 %{y:.1f}%<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=jpy["날짜"], y=jpy["원per100엔"], mode="lines", name="원/100엔",
                             line=dict(color="#374151", width=2.6),
                             hovertemplate="%{x|%Y.%m} · %{y:,.0f}원/100엔<extra></extra>"), row=2, col=1)
    for r in (1, 2):
        add_events(fig, show_ev and r == 1, row=r)
    style(fig, 560, legend=False).update_layout(hovermode="x unified")
    nc = g[~g["날짜"].between("2020-02-01", "2022-12-31")]["한국선택비율"]
    if len(nc):
        fig.update_yaxes(range=[0, nc.max() * 1.45], row=1, col=1)
        fig.add_annotation(x="2021-07-01", y=nc.max() * 0.25, text="코로나 기간:<br>양국 입국이 막혀<br>비율이 요동(축 밖)",
                           showarrow=False, font=dict(size=11, color=INK2), row=1, col=1)
    fig.update_yaxes(ticksuffix="%", row=1, col=1)
    fig.update_annotations(font_size=14, selector=dict(text=f"{sel} 여행객의 한국 선택 비율 (한국 ÷ (한국+일본))"))
    st.plotly_chart(fig, width="stretch")

    bet = kj_betas(lag)
    pA = bet[bet["기간"] == "A 평상시(2016.01-2020.01)"].sort_values("β")
    pB = bet[bet["기간"] == "B 정상화(2023-)"].set_index("국적")["β"]
    npos = int((pA["β"] > 0).sum())
    cA, cB = st.columns([1.3, 1])
    with cA:
        XR = [-35, 62]
        fig = go.Figure()
        fig.add_trace(go.Bar(y=pA["국적"], x=(pA["β"] * 10).clip(*XR), orientation="h", showlegend=False,
                             marker=dict(color=[("#93C5FD" if n == "중국" else BLUE) if v > 0 else "#9CA3AF"
                                                for n, v in zip(pA["국적"], pA["β"])], cornerradius=4),
                             text=[f"{v * 10:+.0f}%" + (" 사드" if n == "중국" else "")
                                   for n, v in zip(pA["국적"], pA["β"])],
                             textposition="outside", cliponaxis=False, textfont=dict(size=12, color="#374151"),
                             hovertemplate="%{y}: 원/엔 10%↑ → 한국 선택 %{x:+.1f}%<extra>코로나 전</extra>"))
        fig.add_trace(go.Bar(x=[None], y=[None], name="코로나 전 (막대)", marker_color=BLUE))
        xb = pA["국적"].map(pB) * 10
        fig.add_trace(go.Scatter(y=pA["국적"], x=xb.clip(*XR), mode="markers", name="정상화 이후 (◇)",
                                 marker=dict(symbol="diamond", size=11, color="#fff", line=dict(color=INK, width=2)),
                                 customdata=xb, hovertemplate="%{y}: %{customdata:+.1f}%<extra>정상화 이후</extra>"))
        for n, v in zip(pA["국적"], xb):
            if pd.notna(v) and not (XR[0] <= v <= XR[1]):
                fig.add_annotation(y=n, x=XR[0] if v < XR[0] else XR[1], text=f"◇ {v:+.0f}%" ,
                                   showarrow=False, xanchor="left" if v < XR[0] else "right", yshift=-13,
                                   font=dict(size=11, color=INK))
        fig.add_vline(x=0, line_color="#6B7280")
        style(fig, 560).update_layout(
            title=f"코로나 전 {len(pA)}개국 중 {npos}개국이 같은 방향(원/엔↑ → 한국 선택↑)",
            xaxis_title=f"원/100엔 10% 상승 시 한국 선택 비율 변화 (%, 시차 {lag}개월)", xaxis_range=XR, barmode="overlay")
        st.plotly_chart(fig, width="stretch")
    with cB:
        st.write("")
        z = lambda v: f"{0 if abs(v) < 0.5 else v:+.0f}%".replace("+0%", "0%")
        kpi(st, "코로나 전 · 전체 국가 합친 추정", z(pa_[0] * 10),
            f"원/엔 10%↑ → 한국 선택 · 범위 {z(pa_[1] * 10)} ~ {z(pa_[2] * 10)} (0 포함 → '경향') · {npos}/{len(pA)}개국 같은 방향",
            "up" if pa_[1] > 0 else "")
        st.write("")
        kpi(st, "정상화 이후 · 전체 국가 합친 추정", z(pb_[0] * 10),
            f"범위 {z(pb_[1] * 10)} ~ {z(pb_[2] * 10)} → 지금은 원/엔과의 관계가 보이지 않음", "")
        st.write("")
        st.markdown('<div class="note">⚠️ 원/엔은 모든 나라에 같은 하나의 환율이라 국가별 막대는 서로 독립된 증거가 아닙니다. '
                    '그래서 전체 추정과 "경향"으로만 해석합니다. 범위는 달(月) 단위로 데이터를 다시 뽑아 계산해 '
                    '(부트스트랩) 좌우가 대칭이 아닐 수 있습니다. 중국 코로나 전 값은 사드 단체관광 제한 기간과 겹칩니다.</div>',
                    unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# 탭 3. 환율에 민감한 나라?
# ─────────────────────────────────────────────────────────────
@st.cache_data
def country_betas(lag_):
    """국가별 기울기: '환율 x 국가' 상호작용 + 국가·월 고정효과(analysis.py와 동일).
    가는 선: 해당 국가 잔차로 계산한 Newey-West(12개월) 대략적 95% 범위(실제보다 좁을 수 있음)."""
    xc = f"환율_YoY_lag{lag_}"
    out = []
    base = tour[tour["분석대상"] & tour["YoY_유효"] & (tour["기간"] != "코로나(분석 제외)")].dropna(subset=["입국_YoY", xc])
    for per, d in base.groupby("기간"):
        d = d.sort_values(["국적", "날짜"]).reset_index(drop=True)
        nat = pd.get_dummies(d["국적"], dtype=float)
        mon = pd.get_dummies(d["날짜"].dt.strftime("%Y%m"), dtype=float)
        X = np.column_stack([nat.to_numpy() * d[[xc]].to_numpy(), np.ones(len(d)), nat.to_numpy()[:, 1:],
                             mon.to_numpy()[:, 1:]])
        y = d["입국_YoY"].to_numpy()
        bvec = np.linalg.lstsq(X, y, rcond=None)[0]
        e = y - X @ bvec
        for i, n in enumerate(nat.columns):
            idx = (d["국적"] == n).to_numpy()
            x = d.loc[idx, xc].to_numpy(); xc_ = x - x.mean(); ei = e[idx]
            S = (xc_ * ei) @ (xc_ * ei)
            for l in range(1, 13):
                if l < len(x):
                    S += 2 * (1 - l / 13) * (xc_[l:] * ei[l:]) @ (xc_[:-l] * ei[:-l])
            se = np.sqrt(max(S, 0)) / (xc_ ** 2).sum()
            out.append({"국적": n, "기간": per, "β": bvec[i], "lo": bvec[i] - 1.96 * se, "hi": bvec[i] + 1.96 * se})
    return pd.DataFrame(out)


with tab3:
    section("03", "HYPOTHESIS 2 · 국가별 차이")
    T2 = pd.read_csv(DATA / "h2_tests.csv")
    cons = T2[T2["기간"] == "기간 간 일관성"].iloc[0]
    plc = T2[T2["기간"] != "기간 간 일관성"].set_index("기간")["p(위약 SD ≥ 실제)"]
    insight("가설 2 · 환율에 특히 민감한 나라가 따로 있나?",
            "따로 있다는 근거가 없다 — 코로나 전과 후로 민감도 순위가 뒤죽박죽",
            "국가별 민감도(환율 10% 변화당 관광객 변화, 공통 흐름 제거)를 코로나 전(○)과 정상화 이후(●)로 나눠 비교합니다. "
            "민감도가 그 나라의 고유한 성격이라면 두 점이 비슷한 자리에 있어야 합니다.")
    cbl = country_betas(lag)
    A_, B_ = "A 평상시(2016.01-2020.01)", "B 정상화(2023-)"
    w = cbl.pivot(index="국적", columns="기간", values="β").dropna()
    w = w.sort_values(A_)
    rho = w[A_].rank().corr(w[B_].rank())
    XR = [-40, 40]
    C_A, C_B = "#64748B", "#0f2b52"
    fig = go.Figure()
    for n, r in w.iterrows():
        fig.add_trace(go.Scatter(x=[np.clip(r[A_] * 10, *XR), np.clip(r[B_] * 10, *XR)], y=[n, n], mode="lines",
                                 line=dict(color="#D5DAE1", width=5), showlegend=False, hoverinfo="skip"))
    for per, col_, sym, nm, off in [(A_, C_A, "circle-open", "코로나 전 (○)", -0.18), (B_, C_B, "circle", "정상화 이후 (●)", 0.18)]:
        q = cbl[cbl["기간"] == per].set_index("국적").reindex(w.index)
        xv_ = q["β"] * 10
        fig.add_trace(go.Scatter(
            x=xv_.clip(*XR), y=w.index, mode="markers", name=nm,
            marker=dict(size=15, color=col_, symbol=sym, line=dict(color=col_, width=3)),
            error_x=dict(type="data", symmetric=False, array=((q["hi"] - q["β"]) * 10).clip(upper=60),
                         arrayminus=((q["β"] - q["lo"]) * 10).clip(upper=60), color=col_, thickness=1.5, width=0),
            customdata=xv_, hovertemplate="%{y} · " + nm + " %{customdata:+.1f}%<extra></extra>"))
        for n, v in xv_.items():
            if pd.notna(v) and not (XR[0] <= v <= XR[1]):
                fig.add_annotation(y=n, x=XR[1] if v > 0 else XR[0], text=(f"{v:+.0f}% ▶" if v > 0 else f"◀ {v:+.0f}%")
                                   + (" (사드)" if n == "중국" and per == A_ else ""), showarrow=False,
                                   xanchor="right" if v > 0 else "left", yshift=12, font=dict(size=11, color=col_))
    fig.add_vline(x=0, line_color="#6B7280")
    style(fig, 640).update_layout(
        title=f"같은 나라인데 코로나 전·후 민감도가 제각각 · {len(w)}개국 (러시아 2022.03~ 제외)",
        xaxis_title=f"환율 10% 원화 약세 시 관광객 변화 (%, 공통 흐름 제거, 시차 {lag}개월) · 가는 선 = 대략적 95% 범위",
        xaxis_range=XR)
    l, r_ = st.columns([2.2, 1])
    with l:
        st.plotly_chart(fig, width="stretch")
    with r_:
        st.write("")
        kpi(st, "코로나 전·후 순위 일치도", f"{rho:.2f}",
            f"0이면 무관, 1이면 순위 그대로 · 시차 2개월 기준 검정: 우연과 구분 안 됨(p={cons['p(ρ)']:.2f})")
        st.write("")
        kpi(st, "나라 이름표를 섞어도 이 정도 차이가 나옴", f"p = {plc.get(A_, np.nan):.2f} / {plc.get(B_, np.nan):.2f}",
            "다른 나라 환율을 붙여도(가짜 환율) 비슷하게 흩어짐 → 국가 차이는 우연 수준 (코로나 전 / 정상화)")
        st.write("")
        st.markdown('<div class="note">참고: 미국·홍콩(홍콩달러는 달러에 고정), 독일·프랑스(같은 유로)는 환율이 같은데도 민감도가 다릅니다. '
                    '국가별 점은 22~47개월로 추정해 범위가 넓고, 가는 선(대략적 95% 범위)은 실제보다 좁게 나올 수 있습니다.</div>',
                    unsafe_allow_html=True)
    insight("마케팅 담당자에게 주는 결론",
            "환율만 보고 나라별 홍보 예산을 옮길 근거는 약하다",
            "① 원화가 싸져도 관광객이 더 온다는 근거는 데이터로 구분되지 않고 ② '일본 대신 한국' 효과도 코로나 전의 경향일 뿐 지금은 사라졌으며 "
            "③ 특별히 환율에 민감한 나라도 없습니다. 최근 관광객 증가는 <b>환율 밖의 요인</b>(K-콘텐츠, 비자·단체관광 정책, 항공편 등)을 봐야 합니다.")

# ─────────────────────────────────────────────────────────────
# 탭 4. 데이터와 방법
# ─────────────────────────────────────────────────────────────
with tab4:
    section("04", "DATA & METHOD · 데이터와 방법")
    st.markdown("#### 데이터 출처")
    st.dataframe(pd.DataFrame([
        ["목적별 국적별 입국", "관광지식정보시스템 know.tour.go.kr (승인통계 314004)", "2015.01–2026.10",
         "국적×목적×월, 명", "법무부 출입국 원자료 기반 전수 집계, 관광 목적 분리 가능"],
        ["원화 대비 통화별 환율", "한국은행 ECOS ecos.bok.or.kr (731Y004 월평균)", "2015.01–2026.10",
         "19개 통화×월, 원", "국가별 자국 통화와 정확히 매칭"],
        ["국적별 방일외객수", "일본정부관광국 JNTO jnto.go.jp", "2015.01–2026.10 (최근 2개월 추계치)",
         "국적×월, 명", "경쟁 여행지(일본) 선택과 비교"],
    ], columns=["데이터", "출처", "기간", "단위", "선정 이유"]), hide_index=True, width="stretch")
    st.markdown(f'<div class="note">가공 결과: 25개국 × 142개월 = {len(tour):,}행 · 분석 대상 17개국(정상화 구간은 러시아 제외 16개국) · '
                f'한국 vs 일본 비교: 자료 {kj["국적"].nunique()}개국 중 분석 {kj.loc[kj["한일_분석표본"], "국적"].nunique()}개국. 탭마다 국가 수가 다른 이유는 각 차트 제목에 표시했습니다.</div>',
                unsafe_allow_html=True)
    st.markdown("#### 검토 후 제외한 데이터")
    st.dataframe(pd.DataFrame([
        ["외국인 카드 관광소비 (관광데이터랩)", "카드 '발급국' 기준이라 국적과 불일치 → 싱가포르 1인당 352만 원처럼 비현실적 값, 중국 간편결제 누락"],
        ["연령별 국적별 입국", "목적(관광·유학·취업) 구분 불가 → 오차 상한이 낮은 나라가 대만·홍콩뿐이라 확장 과제로"],
    ], columns=["데이터", "제외 이유"]), hide_index=True, width="stretch")

    st.markdown("#### 전처리 과정")
    steps = ["엑셀 헤더·단위 행·합계 열 정리", "국가명 공백 제거 / 일본어→한국어 매핑", "대륙 소계·기타·미상 행 제거",
             "관광 목적만 추출(사증면제·관광통과·단기종합·관광취업)", "국가×월 세로 구조로 변환",
             "25개국 ↔ 19개 통화 매칭(유로권 공통)", "원/위안 2016년 항목 변경 연결", "JNTO 연도별 열 위치 차이 보정"]
    cols = st.columns(4)
    for i, s_ in enumerate(steps):
        cols[i % 4].markdown(f'<div class="kpi" style="margin-bottom:10px"><span class="pill">STEP {i + 1}</span>'
                             f'<div class="sub" style="color:#111827;font-size:14px;margin-top:6px">{s_}</div></div>',
                             unsafe_allow_html=True)

    st.markdown("#### 집계 기준")
    st.dataframe(pd.DataFrame([
        ["변화율", "작년 같은 달 대비(로그 차이)", "춘절·골든위크 같은 계절성 제거, 극단값 완화"],
        ["환율 방향", "원/외화 상승 = 원화 약세 = 외국인에게 한국이 싸짐", "가설상 + 관계 기대"],
        ["시차", "2개월로 미리 고정(0~3개월은 점검용)", "항공권 예약 리드타임, 결과 보고 고르기 방지"],
        ["기저효과 차단", "비교 기준 달이 2019년 같은 달의 50% 미만이면 제외", "코로나로 눌린 달과 비교 시 +5,000% 같은 값 발생"],
        ["기간", "평상시 2016.01–2020.01 / 코로나(제외) / 정상화 2023–", "구조가 다른 시기를 섞지 않음"],
        ["분석 국가", "코로나 전 월평균 관광객 5,000명↑ + 관광 비중 60%↑ → 17개국", "작은 숫자 튐 방지 + 입국자 = 관광객 대표, 기준은 코로나 전 값으로 고정"],
        ["러시아", "2022.03 이후 제외", "전쟁·제재·직항 중단"],
        ["비교 방법", "같은 달 모든 나라 공통 흐름 제거(국가·월 고정효과)", "원화가 전 통화에 같이 움직여 생기는 착시 제거"],
    ], columns=["기준", "내용", "이유"]), hide_index=True, width="stretch")

    st.markdown("#### 분석 대상 국가 선정 근거 (코로나 전 기준)")
    inc = inclusion.copy()
    inc["선정"] = np.where((inc["월평균관광"] >= 5000) & (inc["관광비중_기준기간"] >= 60), "✅", "—")
    inc["월평균관광"] = inc["월평균관광"].round(0).astype(int)
    inc = inc.sort_values("월평균관광", ascending=False)
    inc["월평균관광"] = inc["월평균관광"].map(lambda v: f"{v:,}")
    st.dataframe(inc[["월평균관광", "관광비중_기준기간", "선정"]].rename(
        columns={"월평균관광": "월평균 관광객(명)", "관광비중_기준기간": "관광 비중(%)"}), width="stretch")

    st.markdown("#### 한계")
    st.markdown("""
- **인과가 아님** — 함께 움직이는지만 봅니다.
- **'원화가 전체적으로 싸진 효과'는 측정 불가** — 같은 달의 다른 공통 사건(회복세 등)과 구분되지 않아, 상대 비교와 일본 비교로 접근했습니다.
- **명목 환율** — 나라별 물가 차이 미반영(몽골·베트남 등 고물가국 주의).
- **미통제 요인** — 항공 공급, 비자 정책, K-콘텐츠 인기.
- **입국 ≠ 소비** — 몇 명 왔는지만 봅니다. JNTO 최근 2개월은 추계치입니다.
""")
    st.markdown("#### 가공 데이터 내려받기")
    d1, d2 = st.columns(2)
    d1.download_button("국가×월 마스터 테이블 (CSV)", tour.to_csv(index=False).encode("utf-8-sig"),
                       "tour_fx_monthly.csv", "text/csv", width="stretch")
    d2.download_button("한국 vs 일본 테이블 (CSV)", kj.to_csv(index=False).encode("utf-8-sig"),
                       "kr_vs_jp_monthly.csv", "text/csv", width="stretch")

st.markdown('<div class="note" style="text-align:center;margin-top:28px">산업데이터시각화 개인 프로젝트 · 강한별 · '
            '데이터: 관광지식정보시스템, 한국은행 ECOS, 일본정부관광국(JNTO)</div>', unsafe_allow_html=True)
