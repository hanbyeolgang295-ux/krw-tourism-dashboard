# 원화가 싸지면, 외국인이 더 올까? — 환율 × 방한 관광객 대시보드

산업데이터시각화 개인 프로젝트 · 강한별

"원화 약세 = 외국인 관광객 증가"라는 통념을 25개국·142개월(2015.01–2026.10) 공식 통계로 검증하는 Streamlit 대시보드.

## 데이터
| 데이터 | 출처 |
|---|---|
| 목적별 국적별 입국 | 관광지식정보시스템(한국문화관광연구원) 입국관광통계 |
| 원화 대비 통화별 환율(월평균) | 한국은행 ECOS 731Y004 |
| 국적별 방일외객수 | 일본정부관광국(JNTO) |

## 구조
```
app.py                  # Streamlit 앱 (Plotly)
data/                   # 가공 데이터 (pipeline 실행 결과)
pipeline/preprocess.py  # 원자료 → 국가×월 테이블
pipeline/analysis.py    # 검증 분석(패널 회귀·강건성)
pipeline/raw/           # 원자료(엑셀·CSV)
.streamlit/config.toml  # 테마
requirements.txt
```

## 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 데이터 다시 만들기
```bash
cd pipeline
pip install openpyxl xlrd scipy
python preprocess.py && python analysis.py && python precompute_app.py
```
