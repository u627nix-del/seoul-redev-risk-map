"""재개발·재건축 뉴스 모으기 → data/news.js

- 네이버 검색 API(뉴스): 환경변수 NAVER_CLIENT_ID, NAVER_CLIENT_SECRET 이 있으면 사용
- 없으면 구글 뉴스 RSS(키 필요 없음)로 대신 받음
- 이전에 받은 기사와 합쳐 최근 45일치만 남긴다. 기사 제목에 나온 구·동·정비구역·단지 이름을 찾아 지도와 연결
- 제목에서 '심의 통과·인가·착공' 같은 단계 소식을 골라 ev 로 표시(newsev.py). 기사 기준이며 공식 고시가 아니다
- 새 기사가 없으면 파일을 건드리지 않는다(1시간마다 돌아도 바뀐 때만 커밋·배포되게)
- GitHub Actions가 1시간마다 실행(.github/workflows/update-news.yml). 키는 GitHub 비밀값(Secrets)에만 둔다

로컬 실행:  python scripts/fetch_news.py   (site 폴더에서)
"""
import datetime as dt
import email.utils
import html
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import newsev  # noqa: E402

try:
    import truststore

    truststore.inject_into_ssl()
except Exception:
    pass

sys.stdout.reconfigure(encoding="utf-8")
SITE = pathlib.Path(__file__).resolve().parents[1]
OUT_JS = SITE / "data" / "news.js"
QUERIES = ["재개발", "재건축", "정비사업 서울", "신속통합기획", "모아타운", "정비구역 지정"]
# 단계 소식을 놓치지 않게 따로 찾는 검색어(최근 3일)
EV_QUERIES = ["재건축 심의 통과", "재개발 심의 통과", "통합심의 통과", "사업시행인가", "관리처분인가", "조합설립인가",
              "재개발 시공사 선정", "재건축 시공사 선정", "재개발 착공", "재건축 착공", "정비계획 결정", "신속통합기획 확정",
              "재건축 해임", "재개발 소송"]
KEEP_DAYS = 45
MAX_ITEMS = 900
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return html.unescape(s).strip()


def naver(q, cid, sec):
    r = requests.get("https://openapi.naver.com/v1/search/news.json",
                     params={"query": q, "display": 100, "sort": "date"},
                     headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec}, timeout=20)
    r.raise_for_status()
    out = []
    for it in r.json().get("items", []):
        t = email.utils.parsedate_to_datetime(it["pubDate"]).astimezone(KST)
        link = it.get("originallink") or it.get("link")
        host = urllib.parse.urlparse(link).netloc.replace("www.", "")
        out.append({"title": clean(it["title"]), "desc": clean(it["description"])[:160], "link": link,
                    "naver": it.get("link") if "naver.com" in it.get("link", "") else None,
                    "src": host, "date": t.strftime("%Y-%m-%d %H:%M"), "q": q})
    return out


def google(q, days=7):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": f"{q} when:{days}d", "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
    r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    root = ET.fromstring(r.content)
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        src = clean(it.findtext("source")) or ""
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        t = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST)
        out.append({"title": title, "desc": "", "link": it.findtext("link"), "naver": None, "src": src,
                    "date": t.strftime("%Y-%m-%d %H:%M"), "q": q})
    return out


def load_prev():
    if not OUT_JS.exists():
        return {}
    txt = OUT_JS.read_text(encoding="utf-8")
    try:
        return json.loads(txt[txt.index("=") + 1:].strip().rstrip(";"))
    except Exception:
        return {}


def main():
    cid, sec = os.environ.get("NAVER_CLIENT_ID", "").strip(), os.environ.get("NAVER_CLIENT_SECRET", "").strip()
    src = "네이버 검색 API" if cid and sec else "구글 뉴스 RSS"
    items, fails = [], 0
    for q in QUERIES + EV_QUERIES:
        try:
            items += naver(q, cid, sec) if cid and sec else google(q, 3 if q in EV_QUERIES else 7)
        except Exception as e:  # 한 검색어가 실패해도 나머지는 진행
            fails += 1
            print("실패:", q, e)
        time.sleep(0.6)
    print(src, "새로 받은 기사", len(items), "| 실패한 검색어", fails)
    if fails == len(QUERIES + EV_QUERIES):
        sys.exit("모든 검색이 실패해 파일을 그대로 둠")

    prev = load_prev()
    seen, merged = set(), []
    cutoff = (NOW - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    for it in sorted(items + prev.get("items", []), key=lambda x: x["date"], reverse=True):
        k = re.sub(r"\W", "", it["title"])[:40]
        if k in seen or it["date"] < cutoff:
            continue
        seen.add(k)
        merged.append(it)

    lk = newsev.Linker(SITE)
    for it in merged:
        for f in ("cx", "dong", "ev"):
            it.pop(f, None)
        zones, cx, dong, gu, seoul = lk.place(it["title"])
        it["gu"], it["zones"] = gu, zones
        if cx:
            it["cx"] = cx
        if dong:
            it["dong"] = dong
        ev = newsev.classify(it["title"]) if seoul and newsev.is_event_place(it["title"], zones, cx, dong, gu) else None
        if ev:
            it["ev"] = list(ev)
    # 단계 소식은 다 남기고, 나머지는 최신순으로 채운다
    evs = [i for i in merged if i.get("ev")]
    rest = [i for i in merged if not i.get("ev")][: max(0, MAX_ITEMS - len(evs))]
    keep = sorted(evs + rest, key=lambda x: x["date"], reverse=True)

    if prev.get("items") == keep and prev.get("source") == src:
        print("바뀐 것 없음 · 파일 그대로")
        return
    data = {"updated": NOW.strftime("%Y-%m-%d %H:%M"), "source": src, "queries": QUERIES, "ev_queries": EV_QUERIES,
            "items": keep}
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    OUT_JS.write_text("window.REDEV_NEWS = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                      encoding="utf-8")
    print(OUT_JS, "기사", len(keep), "| 단계 소식", len(evs), "| 구역 연결", sum(1 for i in keep if i["zones"]),
          "| 새 기사", len({re.sub(r"\W", "", i["title"])[:40] for i in keep} - {re.sub(r"\W", "", i["title"])[:40] for i in prev.get("items", [])}))


if __name__ == "__main__":
    main()
