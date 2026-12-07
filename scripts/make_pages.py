"""검색·공유용 정적 페이지: 구역별 site/z/{id}.html, 아파트 단지별 site/c/{id}.html, 목록, sitemap.xml, robots.txt

지도(index.html)는 자바스크립트로 그려 '#zone-1460' 같은 주소라 검색 로봇이 페이지로 보지 못한다.
구역·단지마다 제목·설명·미리보기(og)가 있는 작은 페이지를 만들어 검색과 카톡 공유에 걸리게 하고, '지도에서 보기'로 연결한다.
GitHub Actions(배포)에서 실행한다 — 드라이브에 수천 개 파일을 두지 않기 위해. 의존 패키지 없음.
사용: python code/15_pages.py [출력 폴더(기본 site)]
"""
import datetime as dt
import html
import json
import pathlib
import sys
from collections import defaultdict
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SITE
SITE_URL = "https://u627nix-del.github.io/seoul-redev-risk-map/"
TODAY = dt.date.today().isoformat()
e = html.escape


def load(name, default=None):
    p = SITE / "data" / name
    if not p.exists():
        return default
    t = p.read_text(encoding="utf-8")
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


D = load("data.js")
SG = load("signals.js", {"zones": {}})
MD = load("model.js", {"cx": {}, "summary": None})
NEWS = load("news.js", {"items": []})
BD = load("builders.js", {"zone_builders": {}})
SIGN = {"ok": "양호", "mid": "주의", "bad": "위험", "na": "자료 없음"}

CSS = """:root{--bg:#f3f5f7;--s:#fff;--fg:#12171d;--f2:#47505b;--mu:#7a838e;--ln:#d9dee5;--ac:#1c5cab;--as:#dbe8f8}
@media (prefers-color-scheme:dark){:root{--bg:#0e1115;--s:#161a1f;--fg:#e9edf1;--f2:#b4bdc7;--mu:#848e99;--ln:#2a3139;--ac:#6da7ec;--as:#1b2b40}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{max-width:760px;margin:0 auto;padding:20px 16px 48px}a{color:var(--ac)}h1{font-size:24px;line-height:1.3;margin:6px 0 4px}
.eb{color:var(--mu);font-size:13px}.card{background:var(--s);border:1px solid var(--ln);border-radius:12px;padding:14px 16px;margin:14px 0}
dl{display:grid;grid-template-columns:max-content 1fr;gap:6px 14px;margin:0}dt{color:var(--mu)}dd{margin:0}
.btn{display:inline-block;background:var(--ac);color:#fff;text-decoration:none;border-radius:10px;padding:10px 16px;font-weight:600;margin:6px 6px 0 0}
.btn.s{background:var(--as);color:var(--ac)}h2{font-size:17px;margin:22px 0 6px}ul{padding-left:18px}li{margin:3px 0}
.fine{color:var(--mu);font-size:13px}.big{font-size:22px;font-weight:700}"""


def page(path, title, desc, body, canon):
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}"><link rel="icon" type="image/png" href="{path}img/favicon-32.png">
<meta property="og:type" content="article"><meta property="og:site_name" content="서울 재개발·재건축 지도">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE_URL}img/og.jpg"><meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1c5cab"><style>{CSS}</style></head><body><main>
<div class="eb"><a href="{path}">서울 재개발·재건축 지도</a> · 공개 자료 기반 무료 지도</div>
{body}
<p class="fine" style="margin-top:28px">자료: 서울시 정비사업 추진현황, 서울시 정비구역 경계, 국토교통부 건축물대장 등 공개 자료로 만든 통계 추정입니다. 투자 판단의 근거로 쓰지 마세요. 갱신 {TODAY}.</p>
</main></body></html>"""


zone_news = defaultdict(list)
for n in NEWS.get("items", []):
    for zid in n.get("zones") or []:
        zone_news[zid].append(n)

(OUT / "z").mkdir(parents=True, exist_ok=True)
(OUT / "c").mkdir(parents=True, exist_ok=True)
urls = [SITE_URL]
zones_by_gu = defaultdict(list)
for z in D["zones"]:
    p, sg = z.get("pred") or {}, (SG.get("zones") or {}).get(str(z["id"])) or (SG.get("zones") or {}).get(z["id"])
    canon = f"{SITE_URL}z/{z['id']}.html"
    comp = p.get("complete") if p else None
    title = f"{z['name']} {z['kind']} 진행 단계·예상 준공 | 서울 재개발·재건축 지도"
    desc = (f"{z['gu']} {z['name']}({z['type']}) 현재 단계 {z['stage']}." + (f" 준공(입주) 예상 {comp[1]} (범위 {comp[0]}~{comp[2]})." if comp else "") +
            (f" 건립 {z['new']:,}세대." if z.get("new") else "") + (f" 위험 신호 {SIGN.get(sg['w'], '')}." if sg else ""))
    dates = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in (z.get("dates") or {}).items() if v)
    sigs = "".join(f"<li>{e(SIGN.get(s['lv'], ''))} · {e(s['name'])} — {e(s['why'])}</li>" for s in (sg or {}).get("s", []))
    blds = ", ".join(e(r["b"]) + (" (계약 해지)" if r.get("end") else "") for r in (BD.get("zone_builders") or {}).get(str(z["id"]), []))
    news = "".join(f'<li><a href="{e(n["link"])}" rel="noopener nofollow">{e(n["title"])}</a> <span class="fine">{e(n["date"][:10])}</span></li>' for n in zone_news[z["id"]][:6])
    body = (f'<h1>{e(z["name"])}</h1><div class="eb">{e(z["gu"])} · {e(z["type"])} · {e(z["public"])}</div>'
            f'<div class="card"><div class="fine">현재 단계</div><div class="big">{e(z["stage"])}</div>'
            + (f'<div style="margin-top:8px">준공(입주) 예상 <b>{e(comp[1])}</b> <span class="fine">({e(comp[0])} ~ {e(comp[2])}, 서울 구역들의 단계별 기간으로 계산)</span></div>' if comp else "")
            + f'</div><a class="btn" href="../#zone-{z["id"]}">지도에서 보기</a><a class="btn s" href="./">다른 구역 보기</a>'
            f'<h2>개요</h2><dl><dt>위치</dt><dd>{e(z["addr"])}</dd>' + (f'<dt>기존 가구</dt><dd>{z["old"]:,}</dd>' if z.get("old") else "")
            + (f'<dt>건립 계획</dt><dd>{z["new"]:,}세대 (분양 {z["sale"]:,} · 임대 {z["rent"]:,})</dd>' if z.get("new") else "")
            + (f"<dt>시공사</dt><dd>{blds}</dd>" if blds else "") + "</dl>"
            + (f"<h2>단계 날짜</h2><dl>{dates}</dl>" if dates else "")
            + (f"<h2>위험 신호등</h2><ul>{sigs}</ul><p class='fine'>'자료 없음'은 문제가 없다는 뜻이 아니라 공개 자료로 확인하지 못했다는 뜻입니다.</p>" if sigs else "")
            + (f"<h2>관련 기사</h2><ul>{news}</ul>" if news else ""))
    (OUT / "z" / f"{z['id']}.html").write_text(page("../", title, desc, body, canon), encoding="utf-8")
    urls.append(canon)
    zones_by_gu[z["gu"]].append(z)

cx_by_gu = defaultdict(list)
zone_by_id = {z["id"]: z for z in D["zones"]}
for c in D["complexes"]:
    nm = c["alias"] if (c.get("alias") and ("번지" in c["name"] or c["name"].split(" ")[0].endswith("구"))) else c["name"]
    m = (MD.get("cx") or {}).get(c["id"])
    canon = f"{SITE_URL}c/{quote(c['id'])}.html"
    title = f"{nm} ({c.get('gu') or ''}) 재건축 가능성·용적률 | 서울 재개발·재건축 지도"
    zz = zone_by_id.get(c.get("zid"))
    desc = (f"{c.get('gu') or ''} {nm}: {c.get('yr') or '?'}년 준공 {c['hh']:,}세대, 용적률 {c.get('far') or '–'}%, 건폐율 {c.get('bcr') or '–'}%."
            + (f" 정비구역 {zz['name']} 안({zz['stage']})." if zz else (f" 앞으로 10년 재건축 정비구역 지정 확률(모델) {round(m['p10'] * 100)}%." if m and not m.get("y") and m.get("p10") is not None else "")))
    rows = [("주소", c.get("addr")), ("준공", f"{c['yr']}년" if c.get("yr") else None), ("세대수", f"{c['hh']:,}"), ("최고 층수", f"{c['fl']}층" if c.get("fl") else None),
            ("용적률", f"{c['far']}%" if c.get("far") else None), ("건폐율", f"{c['bcr']}%" if c.get("bcr") else None),
            ("대지면적", f"{c['site']:,}㎡" if c.get("site") else None), ("용도지역", c.get("lu")),
            ("가까운 역", f"{c['st']} {c['st_m']:,}m" if c.get("st") else None), ("종상향 여지(규칙 판정)", f"{c.get('up')} — {c.get('up_why')}" if c.get("up") else None)]
    kv = "".join(f"<dt>{e(k)}</dt><dd>{e(str(v))}</dd>" for k, v in rows if v)
    model = ""
    if zz:
        model = f'<div class="card">이 단지는 정비구역 <a href="../z/{zz["id"]}.html">{e(zz["name"])}</a> 안에 있습니다 · 현재 {e(zz["stage"])}</div>'
    elif m and not m.get("y") and m.get("p10") is not None:
        up = ", ".join(m.get("up") or []) or "–"
        model = (f'<div class="card"><div class="fine">재건축 정비구역 지정 확률 (모델)</div><div class="big">5년 {round(m["p5"] * 100)}% · 10년 {round(m["p10"] * 100)}%</div>'
                 f'<div class="fine" style="margin-top:6px">높이는 요인: {e(up)}. 서울 25년 넘은 아파트의 실제 지정 기록으로 학습한 통계 추정이며, 관계일 뿐 원인이 아닙니다.</div></div>')
    body = (f'<h1>{e(nm)}</h1><div class="eb">{e(c.get("gu") or "")} · 아파트 단지{(" · 건축물대장 표기 " + e(c["name"])) if nm != c["name"] else ""}</div>{model}'
            f'<a class="btn" href="../#cx-{quote(c["id"])}">지도에서 보기</a><a class="btn s" href="./">다른 단지 보기</a><h2>단지 정보</h2><dl>{kv}</dl>')
    (OUT / "c" / f"{c['id']}.html").write_text(page("../", title, desc, body, canon), encoding="utf-8")
    urls.append(canon)
    cx_by_gu[c.get("gu") or "기타"].append((nm, c))

# 목록 페이지(로봇이 모든 페이지를 따라가게)
zl = "".join(f"<h2>{e(g)} ({len(zs)})</h2><ul>" + "".join(f'<li><a href="{z["id"]}.html">{e(z["name"])}</a> <span class="fine">{e(z["kind"])} · {e(z["stage"])}</span></li>'
                                                    for z in sorted(zs, key=lambda z: z["name"])) + "</ul>" for g, zs in sorted(zones_by_gu.items()))
(OUT / "z" / "index.html").write_text(page("../", "서울 재개발·재건축 정비구역 목록 | 서울 재개발·재건축 지도", f"서울 정비구역 {len(D['zones'])}곳의 구별 목록과 현재 단계", f"<h1>서울 정비구역 {len(D['zones'])}곳</h1>{zl}", f"{SITE_URL}z/"), encoding="utf-8")
cl = "".join(f"<h2>{e(g)} ({len(cs)})</h2><ul>" + "".join(f'<li><a href="{quote(c["id"])}.html">{e(nm)}</a> <span class="fine">{c.get("yr") or "?"}년 · {c["hh"]:,}세대</span></li>'
                                                    for nm, c in sorted(cs, key=lambda x: x[0])) + "</ul>" for g, cs in sorted(cx_by_gu.items()))
(OUT / "c" / "index.html").write_text(page("../", "서울 아파트 단지 재건축 정보 목록 | 서울 재개발·재건축 지도", f"서울 100세대 이상 아파트 {len(D['complexes']):,}곳의 준공연도·세대수", f"<h1>서울 아파트 단지 {len(D['complexes']):,}곳</h1>{cl}", f"{SITE_URL}c/"), encoding="utf-8")
urls += [f"{SITE_URL}z/", f"{SITE_URL}c/"]

(OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                 + "".join(f"<url><loc>{e(u)}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
(OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
print(f"구역 페이지 {len(D['zones'])} | 단지 페이지 {len(D['complexes'])} | 사이트맵 {len(urls)}개 주소 → {OUT}")
