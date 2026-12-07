# 서울 재개발·재건축 지도

**지도 보기 → https://u627nix-del.github.io/seoul-redev-risk-map/**

주소·아파트·빌라 이름 입력 → 10년 안 정비구역 지정 확률 · 진행 단계 · 남은 기간

- 주거 건물 약 37만 곳·아파트 단지 3,276곳: 10년 안 정비구역 지정 확률
- 진행 중인 정비구역 496곳: 현재 단계(구역지정 → 착공 7단계)·단계별 남은 기간 범위
- 재개발·재건축 기사: 1시간마다 수집, 제목 기준으로 '단계 소식'(심의 통과·인가·착공·시공사 선정·제동) 분류 → 지도 핀·소식 탭
- 회원가입·서버 없음: 정적 파일만으로 동작(GitHub Pages)

확률·기간은 공개 자료로 계산한 통계적 추정치입니다. 사업성·주민 동의·정책 변화는 반영하지 않으며, 투자 판단 근거가 아닙니다.

## 이 저장소에 있는 것

| 경로 | 내용 |
|---|---|
| `site/` | 지도 화면(`index.html`)·소개·개인정보 처리방침, 계산이 끝난 자료(`site/data/*.js`) |
| `site/scripts/fetch_news.py` | 기사 수집(네이버 검색 API 키가 있으면 사용, 없으면 구글 뉴스 RSS) |
| `site/scripts/newsev.py` | 기사 제목 → 구역·단지·동 연결, 단계 소식 분류 |
| `scripts/make_pages.py` | 검색·공유용 구역별·단지별 페이지, `sitemap.xml` 생성(배포 때 실행) |
| `.github/workflows/update-news.yml` | 매시 17분 기사 수집 → `news-data` 가지에 저장 → 새 기사 있을 때만 재배포 |
| `.github/workflows/pages.yml` | `site/` 배포(GitHub Pages) |

확률 모델 학습·자료 가공 코드는 이 저장소에 없습니다. 계산 방법·검증 결과(AUC 등)는 사이트의 '방법' 화면에 있습니다.

## 자료 출처

- 서울시 정비사업 추진현황 — 서울 열린데이터광장 OA-22856 (2026년 6월 말 기준)
- 서울시 의제처리구역 위치정보 — 서울 열린데이터광장 OA-20957 (2026년 9월)
- 서울시 용도지역(도시지역) 공간정보 — 서울 열린데이터광장 OA-21136 (2026년 9월)
- 국토교통부 건축물대장 총괄표제부·표제부 — 건축HUB 대용량 제공 (2026년 9월분)
- 주소→좌표, 지하철역 위치 — 카카오 로컬 API
- 시군구 경계 — 통계청 SGIS (2023년 2분기)
- 기사 — 네이버 검색 API 또는 구글 뉴스 RSS (제목·링크만 저장, 본문 저장 안 함)
- 배경 지도 — 네이버 지도 API v3 / © OpenStreetMap 기여자

## 설정 (저장소 Settings → Secrets and variables → Actions)

키는 파일에 적지 않습니다. 모두 선택 사항입니다.

| 종류 | 이름 | 용도 |
|---|---|---|
| Variables | `NAVER_MAP_KEY_ID` | 네이버 클라우드 Maps Client ID(이 사이트 주소로 제한) — 배포본 `site/data/config.js`에만 들어감 |
| Variables | `CF_BEACON` | Cloudflare Web Analytics 토큰(쿠키 없는 방문 통계) |
| Secrets | `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET` | 네이버 검색 API(기사 수집) |

## 내 컴퓨터에서 보기

```
cd site
python -m http.server 8765
```

→ http://127.0.0.1:8765/ (네이버 지도 키 없으면 OpenStreetMap 바탕)

## 문의·오류 신고

Issues에 남겨 주세요. 구역 경계·단계가 실제와 다르면 구역 이름과 근거(고시문 링크 등)를 함께 적어 주시면 반영합니다.

## 라이선스

코드: MIT(`LICENSE`). 자료: 각 출처의 이용 조건을 따릅니다.
