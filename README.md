# 지역화폐 주유소 찾기

온통대전이나 옥천 향수OK카드로 결제할 수 있는 주유소와 기름값을 보여 주는 비공식 웹앱입니다.

- `stations.json` 가맹 주유소 목록 (대전시 온통대전 가맹점 정보 2026-11-06, 코나아이 결제 매장 검색 2026-12-19)
- `prices.json` 출처: 한국석유공사 오피넷 오픈API. 매일 아침 GitHub Actions(`update_prices.py`)가 갱신
- `check/nocash.txt` 대전사랑카드 고객센터의 연매출 30억 초과(캐시백 제외) 명단 중 주유소. `update_cashback.py`가 `stations.json`의 `cb`에 반영
- `prev.json` 전날 가격(가격 변동 ▲▼ 표시용). 매일 갱신 때 자동으로 바뀜
- `vendor/` 지도(Leaflet). 지도 그림은 OpenStreetMap
- `rates.json` 카드별 캐시백 비율(매달 1일 예약 작업이 확인해 고침)
- `status.json` 캐시백이 안 된다고 확인된 주유소. `{"no":{"주유소ID":"확인한 날짜"}}`
- `check/` 매달 1일 가맹점 목록 비교 결과. `apply_merchants.py`가 `stations.json`에 반영
- `places.json` 거리 계산용 동네 좌표

실제 가격과 결제 가능 여부는 주유 전에 확인하세요.
