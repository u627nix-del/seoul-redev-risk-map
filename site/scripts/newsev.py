"""기사 제목에서 '단계 소식'(심의 통과·인가·착공 등)을 골라내고 서울 정비구역·단지·동에 연결 (fetch_news.py 전용)

키·외장 SSD 없이 site/data 의 data.js·dongs.js 만 읽는다. GitHub Actions에서도 그대로 돈다.
- 기사 제목만 본다(구글 뉴스 RSS에는 본문이 없음). 그래서 '예정·앞둔·추진' 같은 말이 붙으면 소식으로 치지 않는다.
- 구역·단지·동 이름이 제목에 있어야 지도에 붙인다. 다른 도시 이름이 있고 서울·구 이름이 없으면 붙이지 않는다.
- 기사로 본 소식일 뿐 공식 고시가 아니다. 화면에도 그렇게 적는다.
"""
import json
import pathlib
import re

GU = ["종로구", "중구", "용산구", "성동구", "광진구", "동대문구", "중랑구", "성북구", "강북구", "도봉구", "노원구", "은평구",
      "서대문구", "마포구", "양천구", "강서구", "구로구", "금천구", "영등포구", "동작구", "관악구", "서초구", "강남구", "송파구", "강동구"]
OTHER_CITY = (r"청주|부산|대구|인천|광주|대전|울산|세종|수원|성남|안양|부천|고양|용인|창원|전주|천안|영천|포항|김해|평택|의정부|남양주|"
              r"화성|구미|진주|여수|순천|목포|춘천|원주|강릉|제주|경기|충북|충남|경북|경남|전북|전남|강원|분당|일산|평촌|산본|1기 ?신도시|"
              r"노후계획도시|과천|광명|하남|구리|김포|시흥|안산|군포|의왕|오산|이천|파주|양주|동두천|포천|여주|양평|안성|송도|검단|동탄|판교")
WORK = r"재개발|재건축|정비|구역|조합|시공|분양|모아|신속통합|신통|착공|심의|인가"

# 순서가 중요: 먼저 맞는 것 하나만. (종류, 이름, 정규식, 이 소식이 뜻하는 단계)
# 종류 up = 사업이 한 단계 나아감, bld = 시공사, stop = 제동·분쟁
EVENTS = [
    ("stop", "제동·분쟁", r"(심의|인가|총회|입찰|선정|지정).{0,8}(보류|부결|반려|무산|불발|재심의|취소)|해임|직무 ?정지|계약 ?해지|"
                        r"무효 ?(판결|확인|소송)|공사 ?(중단|멈춰|스톱)|유찰|무응찰|가처분|소송|지연|난항|표류|좌초|제동|발목", None),
    ("up", "착공", r"착공", "착공"),
    ("up", "관리처분인가", r"관리처분(계획)? ?(변경)? ?(인가|승인)", "관리처분"),
    ("up", "사업시행인가", r"사업시행(계획)? ?(변경)? ?(인가|승인)", "사업시행"),
    ("up", "건축심의 통과", r"(건축|통합|경관|교통|교육환경)[·ㆍ\s]?(경관)?[·ㆍ\s]?(심의|위원회).{0,10}(통과|가결|의결)|"
                         r"(건축|통합)심의.{0,6}조건부", "건축심의"),
    ("up", "조합설립인가", r"조합 ?설립 ?(변경)? ?(인가|승인)", "조합설립"),
    ("up", "주민 공람", r"주민 ?공람|열람 ?공고|공람 ?공고", None),
    ("up", "구역 지정", r"정비구역 ?(지정|결정)|정비계획.{0,10}(결정|확정|고시|통과|가결)|구역 ?지정 ?(고시|완료|확정)|"
                      r"(도시계획|도계위|도시·건축공동|도시건축공동).{0,14}(통과|가결)|신속통합기획.{0,8}확정|신통.{0,4}확정", "구역지정"),
    ("up", "추진위 승인", r"추진위(원회)? ?(구성)? ?(승인|설립)", "추진위"),
    ("bld", "시공사 선정", r"시공(사|자).{0,6}(선정|확정|낙점)|시공권.{0,6}(확보|따|획득)|수주(?!전| ?경쟁| ?각축| ?도전| ?나서| ?노린| ?격돌| ?맞대결| ?출사표)", None),
    ("up", "후보지·모아타운 선정", r"(후보지|대상지).{0,6}(선정|확정|발표)|모아타운.{0,12}(선정|지정|승인|고시)", None),
    ("up", "이주·철거", r"이주 ?(시작|개시|착수|돌입)|철거 ?(시작|착수|개시|돌입)", None),
    ("up", "분양", r"입주자 ?모집|청약 ?(접수|시작|돌입)|분양 ?(시작|개시|돌입)|견본주택", None),
]
EVENTS = [(k, lab, re.compile(p), st) for k, lab, p, st in EVENTS]
# 아직 일어나지 않은 일(예정·목표)·물음표 제목은 소식으로 치지 않는다. 제동(stop)은 '우려'도 거른다
NOT_YET = re.compile(r"예정|앞두|앞둔|목표|추진(?!위)|기대|전망|계획이다|나선다|나서|도전|가능성|노린|준비|임박|코앞|눈앞|초읽기|기로|\?|"
                     r"신청|요청|입안|제안|촉구|건의|추진한다|할 ?듯|되나|될까|까$|위해|예고|\d{4}년까지|(지정|인가|심의|선정) ?착수|입찰|재공고|현장 ?설명|현설|선정 ?돌입")
STOP_SOFT = re.compile(r"우려|막으려|막는다|막기 ?위|대비|피하|예방|방지|없이|해소|극복|정상화|재개(?!발)|승부수|돌파|타개|해법")


BRAND = re.compile(r"(현대|삼성|한신|대우|우성|극동|쌍용|동아|신동아|한양|럭키|삼익|미성|벽산|금호|롯데|대림|두산|코오롱|동부|경남|한진|진로|"
                   r"삼환|우방|성원|동신|건영|청구|라이프|한보|선경|태영|풍림|대우|효성|동양|한일|삼부|우남|건영|주공|시영|LG|SK|GS)"
                   r"\d*(차|단지)?\d*(차|단지)?")


def _js(p):
    t = p.read_text(encoding="utf-8")
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


def norm(s):
    s = re.sub(r"[\s·ㆍ,.\-()\[\]'\"‘’“”]", "", s)
    return re.sub(r"제(?=\d)", "", s)


def core_zone(n):
    n = re.sub(r"\(.*?\)", "", n).strip()
    n = re.sub(r"(아파트|구역|지구|재개발|재건축|일대|번지일원|일원)$", "", n)
    return norm(n)


def core_cx(n):
    n = re.sub(r"\(.*?\)|\d+동$|외\d+$|상가$", "", str(n or "")).strip()
    n = re.sub(r"아파트$|빌라$|맨션$|주택$", "", n)
    return norm(n)


class Linker:
    def __init__(self, site):
        d = _js(site / "data" / "data.js")
        self.zones = []
        cnt = {}
        alias = []
        for z in d["zones"]:
            m = re.match(r"(.+?)(아파트지구)?특별계획구역(\d+)$", re.sub(r"\s", "", z["name"]))
            if m:
                alias.append(dict(z, name=m.group(1) + m.group(3)))
        for z in d["zones"] + alias:
            c = core_zone(z["name"])
            if len(c) < 2 or re.fullmatch(r"[\d]+", c):
                continue
            # 숫자로 끝나는 이름(신당10·창신3)은 뒤에 숫자·동·가가 오면 다른 곳(신당100·창신3동)
            tail = r"(?![0-9]|동|가|길|로|단지|차)" if c[-1].isdigit() else ""
            if len(c) <= 2:      # '재개발은 마라톤'의 '은마'처럼 낱말 사이에 끼지 않게: 원래 제목에서 앞뒤 경계 확인
                rx = re.compile(r"(?<![가-힣])" + re.escape(c) + r"(?=\s|아파트|재건축|재개발|구역|[^가-힣]|$)")
                self.zones.append((rx, c, z["id"], z["gu"], True))
            else:
                self.zones.append((re.compile(re.escape(c) + tail), c, z["id"], z["gu"], False))
            cnt[c] = cnt.get(c, 0) + 1
        self.cx = []
        seen = {}
        for c in d["complexes"]:
            for n in {c.get("name"), c.get("alias")}:
                k = core_cx(n)
                if len(k) >= 5 and not re.search(r"\d+번지|^(서울|.{1,3}구)", k) and not BRAND.fullmatch(k):
                    seen.setdefault(k, []).append(c)
        for k, cs in seen.items():
            if len({c["id"] for c in cs}) == 1:     # 서울 안에서 이름이 하나뿐인 단지만
                self.cx.append((k, cs[0]["id"], cs[0].get("zid"), cs[0].get("gu")))
        self.dongs = []
        self.dong_by_name = dn = {}
        p = site / "data" / "dongs.js"
        if p.exists():
            for r in _js(p)["rows"]:
                dn.setdefault(r["n"], []).append(r)
            self.dong_by_name = dn
            for n, rs in dn.items():
                if len(n) >= 3:
                    self.dongs.append((re.compile(r"(?<![가-힣])" + re.escape(n) + r"(?![가-힣])"), n, rs))

    def place(self, title):
        """→ (zones, cx, dong, gu, seoul)"""
        t = norm(title)
        gu = [g for g in GU if g in title or (len(g) > 2 and re.search(r"(?<![가-힣])" + g[:-1] + r"(?![가-힣])", title))][:3]
        seoul_word = "서울" in title or bool(gu)
        other = bool(re.search(OTHER_CITY, title))
        if other and not seoul_word:
            return [], [], None, gu, False
        work = bool(re.search(WORK, title))
        hit = []
        for rx, c, zid, g, raw in self.zones:
            if rx.search(title if raw else t) and (len(c) >= 4 or work):
                hit.append((c, zid, g))
        # 짧은 이름이 긴 이름 안에 든 경우(신반포4 ⊂ 신반포4차) 긴 것만
        hit = [h for h in hit if not any(h[0] != o[0] and h[0] in o[0] for o in hit)]
        if len({h[1] for h in hit}) > 1:
            byname = {}
            for h in hit:
                byname.setdefault(h[0], []).append(h)
            keep = []
            for c, hs in byname.items():
                if len(hs) == 1:
                    keep += hs
                else:                                  # 같은 이름이 여러 구에 → 제목의 구 이름으로 가른다
                    keep += [h for h in hs if h[2] in gu]
            hit = keep
        zones = list(dict.fromkeys(h[1] for h in hit))[:3]
        cx = []
        if work:
            for k, cid, zid, g in self.cx:
                if k in t:
                    if zid and zid not in zones:
                        zones.append(zid)
                    elif not zid:
                        cx.append(cid)
        cx = cx[:2]
        dong = None
        roundup = bool(re.search(r"\d+ ?곳|\d+개 ?(구역|곳|단지|사업장)|등 ?\d", title))   # 여러 곳을 한꺼번에 다룬 기사
        if work and not roundup:
            found = set()
            for rx, n, rs in self.dongs:
                if rx.search(title):
                    rr = [r for r in rs if r["g"] in gu] if len(rs) > 1 else rs
                    if len(rr) == 1:
                        found.add(rr[0]["k"])
            if len(found) == 1:          # 여러 동을 한꺼번에 다룬 기사(후보지 6곳 등)는 한 곳에 꽂지 않는다
                dong = found.pop()
            elif found:
                dong = False
        if work and dong is None and not zones and not roundup:
            cands = [m.group(1) for pat in (r"(?<![가-힣])([가-힣]{1,3})\d+(?:-\d+)?(?:구역|지구|동)",
                                            r"(?<![가-힣])([가-힣]{1,3})제\d+(?:구역|지구)") for m in re.finditer(pat, title)]
            for nm in cands:
                rs = self.dong_by_name.get(nm + "동", [])
                rr = [r for r in rs if r["g"] in gu] if len(rs) > 1 else rs
                if len(rr) == 1:
                    dong = rr[0]["k"]
                    break
        dong = dong or None
        seoul = seoul_word or bool(zones or cx or dong)
        return zones, cx, dong, gu, seoul


PLACE_WORD = re.compile(r"\d+ ?(구역|지구)|모아타운|모아주택|번지|일대")


def is_event_place(title, zones, cx, dong, gu):
    """지도·소식란에 '단계 소식'으로 올릴 만큼 어디인지 분명한가: 구역·단지·동, 또는 구 이름 + 'N구역·번지' 같은 말"""
    return bool(zones or cx or dong or (gu and PLACE_WORD.search(title)))


def classify(title):
    """→ (종류, 이름, 단계) 또는 None"""
    for k, lab, rx, st in EVENTS:
        if not rx.search(title):
            continue
        if k == "stop":
            if STOP_SOFT.search(title):          # '소송 리스크 해소' 같은 제목은 다음 규칙으로
                continue
            return k, lab, st
        return None if NOT_YET.search(title) else (k, lab, st)
    return None
