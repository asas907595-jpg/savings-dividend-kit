#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
머니플랜랩 사이트 구조 검증 스크립트.

검사 항목
  1) 필수 파일(.nojekyll, ads.txt, robots.txt, sitemap.xml)과 애드센스 설정
  2) 15페이지 이상, 페이지별 <head> 메타(애드센스 스크립트, canonical, description 등)
  3) 모든 내부 링크·CSS/JS 경로가 상대경로이며 실제 파일로 연결되는지
  4) 각 페이지가 불러오는 JS가 참조하는 id / name / MPL 함수가 페이지에 존재하는지
  5) 가이드 본문 3,500자 이상, 중복 id·제목, 한자 혼입, TODO 잔여물

실행: python3 scripts/verify_site.py
"""
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://asas907595-jpg.github.io/savings-dividend-kit"
ADS = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
       '?client=ca-pub-2724184968728867" crossorigin="anonymous"></script>')

errors = []
warnings = []
checks = 0


def ok(msg=""):
    global checks
    checks += 1


def fail(msg):
    errors.append(msg)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.ids = []
        self.names = []
        self.links = []      # (tag, attr, value)
        self.text = []
        self.title_parts = []
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        self.tags.append((tag, d))
        if "id" in d:
            self.ids.append(d["id"])
        if "name" in d:
            self.names.append(d["name"])
        for attr in ("href", "src"):
            if attr in d and d[attr] is not None:
                self.links.append((tag, attr, d[attr]))
        if tag == "title":
            self._in_title = True
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if not self._skip:
            self.text.append(data)


def parse(path):
    p = Page()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def rel_url(path):
    return path.relative_to(ROOT).as_posix()


# ---------------------------------------------------------------- 1. 필수 파일
print("[1] 필수 파일 및 애드센스 설정")
for f in [".nojekyll", "ads.txt", "robots.txt", "sitemap.xml", "index.html", "404.html",
          "about.html", "privacy.html", "terms.html", "contact.html"]:
    if (ROOT / f).exists():
        ok()
    else:
        fail(f"필수 파일 없음: {f}")

ads_txt = (ROOT / "ads.txt").read_text(encoding="utf-8").strip()
if ads_txt == "google.com, pub-2724184968728867, DIRECT, f08c47fec0942fa0":
    ok()
else:
    fail(f"ads.txt 내용이 다릅니다: {ads_txt!r}")

robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
if f"Sitemap: {BASE_URL}/sitemap.xml" in robots:
    ok()
else:
    fail("robots.txt 에 sitemap URL 이 없습니다")

html_files = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
print(f"    HTML 페이지 {len(html_files)}개")
if len(html_files) >= 15:
    ok()
else:
    fail(f"HTML 페이지가 15개 미만입니다: {len(html_files)}")

# ---------------------------------------------------------------- 2. 페이지 메타
print("[2] <head> 메타·구조")
titles = {}
descriptions = {}
pages = {}
for path in html_files:
    rp = rel_url(path)
    raw = path.read_text(encoding="utf-8")
    p = parse(path)
    pages[rp] = p

    if rp != "404.html":
        if ADS in raw:
            ok()
        else:
            fail(f"{rp}: 애드센스 스크립트 누락")
        if 'name="google-adsense-account" content="ca-pub-2724184968728867"' in raw:
            ok()
        else:
            fail(f"{rp}: google-adsense-account 메타 누락")

    if '<html lang="ko">' not in raw:
        fail(f"{rp}: lang=ko 아님")
    if '<meta charset="utf-8">' not in raw:
        fail(f"{rp}: charset 누락")
    if 'name="viewport"' not in raw:
        fail(f"{rp}: viewport 누락")

    title = "".join(p.title_parts).strip()
    if not title or len(title) < 8:
        fail(f"{rp}: title 부족 ({title!r})")
    else:
        if title in titles:
            fail(f"{rp}: title 중복 (with {titles[title]})")
        titles[title] = rp

    m = re.search(r'<meta name="description" content="([^"]+)"', raw)
    if not m or len(m.group(1)) < 50:
        fail(f"{rp}: description 부족/누락")
    else:
        if m.group(1) in descriptions:
            fail(f"{rp}: description 중복 (with {descriptions[m.group(1)]})")
        descriptions[m.group(1)] = rp

    if rp != "404.html":
        if re.search(r'<link rel="canonical" href="https://asas907595-jpg\.github\.io/savings-dividend-kit/[^"]*"', raw):
            ok()
        else:
            fail(f"{rp}: canonical 누락/형식 오류")
        if 'property="og:title"' in raw and 'property="og:description"' in raw:
            ok()
        else:
            fail(f"{rp}: og 태그 누락")

    h1s = [t for t in p.tags if t[0] == "h1"]
    if len(h1s) == 1:
        ok()
    else:
        fail(f"{rp}: h1이 {len(h1s)}개")
    if 'id="main"' in raw:
        ok()
    else:
        fail(f"{rp}: main#main 없음")

    dup = {i for i in p.ids if p.ids.count(i) > 1}
    if dup:
        fail(f"{rp}: 중복 id {sorted(dup)}")

    # 한자 혼입 검사 (한글·영문·기호 외 CJK)
    for ch in raw:
        if "\u4e00" <= ch <= "\u9fff":
            fail(f"{rp}: 한자 혼입 발견 '{ch}'")
            break

    if re.search(r"TODO|lorem ipsum|FIXME", raw, re.I):
        fail(f"{rp}: 미완성 표시(TODO/lorem) 남음")

    if 'href="./privacy.html"' in raw or 'href="../privacy.html"' in raw:
        ok()
    else:
        fail(f"{rp}: 개인정보처리방침 링크 없음")

# ---------------------------------------------------------------- 3. 링크 검사
print("[3] 상대경로·내부 링크")
for path in html_files:
    rp = rel_url(path)
    p = pages[rp]
    for tag, attr, val in p.links:
        v = val.strip()
        if not v:
            continue
        if v.startswith(("mailto:", "tel:", "javascript:", "data:")):
            continue
        if v.startswith("//"):
            continue
        if v.startswith("http://"):
            fail(f"{rp}: http(비보안) 링크 {v}")
            continue
        if v.startswith("https://"):
            continue
        if v.startswith("/"):
            fail(f"{rp}: 루트 절대경로 링크 {v} (상대경로여야 함)")
            continue
        if v.startswith("#"):
            frag = unquote(v[1:])
            if frag and frag not in p.ids:
                fail(f"{rp}: 페이지 내 앵커 없음 #{frag}")
            continue
        parts = urlsplit(v)
        target = unquote(parts.path)
        resolved = (path.parent / target).resolve()
        if target.endswith("/"):
            resolved = resolved / "index.html"
        elif resolved.suffix == "":
            if (resolved / "index.html").exists():
                resolved = resolved / "index.html"
        try:
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            fail(f"{rp}: 사이트 밖 경로 {v}")
            continue
        if not resolved.exists():
            fail(f"{rp}: 링크 대상 없음 {v} → {resolved.relative_to(ROOT.resolve())}")
        else:
            ok()

# ---------------------------------------------------------------- 4. JS 바인딩
print("[4] JS id / name / MPL 함수 바인딩")
core = (ROOT / "js" / "core-calc.js").read_text(encoding="utf-8")
exported = set(re.findall(r"^\s{4}(\w+):", core, re.M))
core_funcs = set(re.findall(r"function (\w+)\(", core))
known = exported | core_funcs | {"RATE", "BRACKETS"}

bind_checked = 0
for path in html_files:
    rp = rel_url(path)
    p = pages[rp]
    ids = set(p.ids)
    names = set(re.findall(r'name="([^"]+)"', path.read_text(encoding="utf-8")))
    id_attrs = set(p.ids)

    for tag, attr, val in p.links:
        if tag != "script" or attr != "src":
            continue
        v = val.strip()
        if v.startswith(("http", "//")):
            continue
        jspath = (path.parent / v).resolve()
        if not jspath.exists():
            fail(f"{rp}: 스크립트 없음 {v}")
            continue
        js = jspath.read_text(encoding="utf-8")

        for pat in [r'byId\("([^"]+)"\)', r'getElementById\("([^"]+)"\)',
                    r'UI\.setText\("([^"]+)"', r'UI\.setWidth\("([^"]+)"',
                    r'UI\.val\("([^"]+)"']:
            for m in re.finditer(pat, js):
                bind_checked += 1
                if m.group(1) not in ids:
                    fail(f"{rp}: {jspath.name} 이 참조하는 id 없음 '{m.group(1)}'")

        for m in re.finditer(r'getElementsByName\("([^"]+)"\)', js):
            bind_checked += 1
            if m.group(1) not in names:
                fail(f"{rp}: {jspath.name} 이 참조하는 name 없음 '{m.group(1)}'")

        for m in re.finditer(r'MPL\.(\w+)', js):
            bind_checked += 1
            if m.group(1) not in known:
                fail(f"{rp}: {jspath.name} 이 호출하는 MPL.{m.group(1)} 미정의")
        ok()
print(f"    바인딩 검사 {bind_checked}건")

# ---------------------------------------------------------------- 5. 본문·sitemap
print("[5] 가이드 본문 길이 · sitemap")
GUIDES = ["parking-cma-mmf", "tax-free-isa", "financial-income-2000",
          "us-dividend-tax", "deposit-protection", "dividend-pipeline"]
for g in GUIDES:
    path = ROOT / "guides" / f"{g}.html"
    if not path.exists():
        fail(f"가이드 없음: {g}.html")
        continue
    raw = path.read_text(encoding="utf-8")
    m = re.search(r'<div class="article-body">(.*?)</div>\s*</article>', raw, re.S)
    if not m:
        fail(f"{g}: article-body 영역을 찾지 못함")
        continue
    body = re.sub(r"<[^>]+>", " ", m.group(1))
    body = body.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    n = len(re.sub(r"\s", "", body))
    if n >= 3500:
        ok()
        print(f"    {g}: 본문 {n:,}자 (공백 제외)")
    else:
        fail(f"{g}: 본문 {n:,}자 (3,500자 미만)")

ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
try:
    tree = ET.parse(ROOT / "sitemap.xml")
    locs = [e.text.strip() for e in tree.getroot().findall("s:url/s:loc", ns)]
    ok()
except Exception as e:  # noqa: BLE001
    fail(f"sitemap.xml 파싱 실패: {e}")
    locs = []

if len(locs) != len(set(locs)):
    fail("sitemap URL 중복")
for loc in locs:
    if not loc.startswith(BASE_URL + "/"):
        fail(f"sitemap URL 형식 오류 {loc}")
        continue
    rel = loc[len(BASE_URL) + 1:]
    target = ROOT / rel
    if rel == "" or rel.endswith("/"):
        target = target / "index.html"
    if not target.exists():
        fail(f"sitemap 대상 파일 없음 {loc}")
    else:
        ok()

# index 에서 모든 페이지로 이동 가능한지(도달성)
seen = set()
stack = [ROOT / "index.html"]
while stack:
    cur = stack.pop()
    key = cur.resolve()
    if key in seen or not cur.exists():
        continue
    seen.add(key)
    p = parse(cur)
    for tag, attr, val in p.links:
        v = val.strip()
        if not v or v.startswith(("http", "mailto:", "tel:", "#", "data:", "javascript:", "//")):
            continue
        parts = urlsplit(v)
        t = unquote(parts.path)
        if not t:
            continue
        nxt = (cur.parent / t).resolve()
        if t.endswith("/") or nxt.suffix == "":
            nxt = nxt / "index.html"
        if nxt.exists() and nxt.suffix == ".html":
            stack.append(nxt)

reachable_targets = [p for p in html_files if p.name != "404.html"]
for path in reachable_targets:
    if path.resolve() not in seen:
        fail(f"index에서 도달 불가: {rel_url(path)}")
if all(path.resolve() in seen for path in reachable_targets):
    ok()

# ---------------------------------------------------------------- 결과
print("\n" + "=" * 64)
print(f"검사 {checks}건 · 오류 {len(errors)}건")
if errors:
    for e in errors:
        print("  ✗", e)
    sys.exit(1)
print("사이트 구조 검증 100% 통과")
