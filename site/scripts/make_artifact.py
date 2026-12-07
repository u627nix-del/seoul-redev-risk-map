"""index.html(완전한 HTML 문서) → Claude 아티팩트용 본문만 남긴 사본.

사용: python scripts/make_artifact.py <출력 폴더>
출력 폴더에 index.html과 data/*.js 를 만든다.
"""
import pathlib
import shutil
import sys

SITE = pathlib.Path(__file__).resolve().parents[1]
out = pathlib.Path(sys.argv[1])
(out / "data").mkdir(parents=True, exist_ok=True)
src = (SITE / "index.html").read_text(encoding="utf-8")
body = src[src.index("<!--ARTIFACT-START-->") + len("<!--ARTIFACT-START-->"): src.index("<!--ARTIFACT-END-->")]
head_end = "<!--ARTIFACT-HEAD-END-->"
i = body.index(head_end)
rest = body[i + len(head_end):]
rest = rest.replace("</head>", "", 1).replace("<body>", "", 1)
(out / "index.html").write_text(body[:i] + rest, encoding="utf-8")
for f in ("config.js", "data.js", "news.js", "cases.js", "builders.js", "signals.js", "model.js", "small.js", "block.js", "block_model.js", "plans.js", "zone_titles.js", "dongs.js", "attention.js", "rt.js"):
    shutil.copy2(SITE / "data" / f, out / "data" / f)
shutil.copy2(SITE / "about.html", out / "about.html")   # 소개 페이지와 그 화면 사진
(out / "img" / "about").mkdir(parents=True, exist_ok=True)
for f in (SITE / "img" / "about").glob("*.jpg"):
    shutil.copy2(f, out / "img" / "about" / f.name)
if (SITE / "data" / "bldg").exists():   # 주거 건물 지번 색인(구별 파일)
    shutil.copytree(SITE / "data" / "bldg", out / "data" / "bldg", dirs_exist_ok=True)
if (SITE / "data" / "nb").exists():     # 빌라 동네 지표(구별 파일: 요건 근사·비슷했던 동네·닮은 구역·요인 기여)
    shutil.copytree(SITE / "data" / "nb", out / "data" / "nb", dirs_exist_ok=True)
print(out / "index.html")
