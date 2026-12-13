#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
계산기 페이지 UI 스모크 테스트.

각 계산기 페이지의 실제 <script> 구성(core-calc.js → common.js → ui-*.js)을
작은 DOM 스텁 위에서 그대로 실행해,
  · 스크립트가 예외 없이 로드·실행되는지
  · 입력값을 바꿨을 때(output 이벤트) 화면 값이 다시 계산되는지
  · 화면에 찍힌 값이 코어 계산 결과와 일치하는지
를 확인합니다.

실행: python3 scripts/test_ui.py
"""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

import dukpy

ROOT = Path(__file__).resolve().parent.parent
CORE = (ROOT / "js" / "core-calc.js").read_text(encoding="utf-8")
COMMON = (ROOT / "js" / "common.js").read_text(encoding="utf-8")

PASS = 0
FAIL = 0
FAILED = []


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ok   {name}")
    else:
        FAIL += 1
        FAILED.append(name)
        print(f"  FAIL {name} {detail}")


class Spec(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.scripts = []
        self._in_script = False
        self._buf = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.elements.append({
                "id": d["id"],
                "tag": tag,
                "type": d.get("type", ""),
                "name": d.get("name", ""),
                "value": d.get("value", ""),
                "checked": "checked" in attrs,
            })
        if tag == "script" and d.get("src"):
            self.scripts.append(d["src"])
        if tag == "script" and not d.get("src"):
            self._in_script = True

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self._buf.append(data)


STUB = r"""
var window = {};
var location = { pathname: __PATH__ };
function Event(type, opts) { this.type = type; this.bubbles = !!(opts && opts.bubbles); }
function El(spec) {
  this.id = spec.id || "";
  this.tagName = (spec.tag || "div").toUpperCase();
  this.type = spec.type || "";
  this.name = spec.name || "";
  this.value = spec.value || "";
  this.checked = !!spec.checked;
  this.textContent = "";
  this.innerHTML = "";
  this.className = "";
  this.hidden = false;
  this.style = {};
  this.children = [];
  this.handlers = {};
  this.attrs = {};
  this.classList = {
    add: function (c) { if (this.owner.className.indexOf(c) < 0) this.owner.className += " " + c; },
    remove: function (c) { this.owner.className = this.owner.className.replace(c, ""); },
    owner: this
  };
}
El.prototype.addEventListener = function (type, fn) {
  if (!this.handlers[type]) this.handlers[type] = [];
  this.handlers[type].push(fn);
};
El.prototype.dispatchEvent = function (ev) {
  var hs = this.handlers[ev.type] || [];
  for (var i = 0; i < hs.length; i++) hs[i].call(this, ev);
  return true;
};
El.prototype.appendChild = function (child) {
  if (child && child.isFragment) {
    for (var i = 0; i < child.children.length; i++) this.children.push(child.children[i]);
    return child;
  }
  this.children.push(child);
  return child;
};
El.prototype.getAttribute = function (k) { return this.attrs[k] === undefined ? null : this.attrs[k]; };
El.prototype.setAttribute = function (k, v) { this.attrs[k] = v; };

var __specs = __SPECS__;
var byIdMap = {};
for (var i = 0; i < __specs.length; i++) byIdMap[__specs[i].id] = new El(__specs[i]);

var document = {
  readyState: "complete",
  getElementById: function (id) { return byIdMap[id] || null; },
  getElementsByName: function (name) {
    var out = [];
    for (var k in byIdMap) if (byIdMap[k].name === name) out.push(byIdMap[k]);
    return out;
  },
  querySelectorAll: function () { return []; },
  createElement: function (tag) { return new El({ tag: tag }); },
  createDocumentFragment: function () { var f = new El({ tag: "fragment" }); f.isFragment = true; return f; },
  addEventListener: function () {}
};
"""


def run_page(rel):
    path = ROOT / rel
    spec = Spec()
    spec.feed(path.read_text(encoding="utf-8"))
    scripts = [s for s in spec.scripts]

    rt = dukpy.JSInterpreter()
    rt.evaljs(STUB.replace("__PATH__", json.dumps("/" + rel)).replace("__SPECS__", json.dumps(spec.elements)) + "\n;undefined;")
    rt.evaljs(CORE)
    rt.evaljs(COMMON)
    rt.evaljs("var UI = window.UI; undefined;")
    for src in scripts:
        if src.startswith(("http", "//")):
            continue
        target = (path.parent / src).resolve()
        if not target.exists():
            raise RuntimeError(f"script not found: {src}")
        if target.name in ("core-calc.js", "common.js") or target.suffix != ".js":
            continue
        rt.evaljs(target.read_text(encoding="utf-8"))
    return rt


def text(rt, id_):
    return rt.evaljs(f"(document.getElementById({json.dumps(id_)}) || {{}}).textContent || ''")


def set_value(rt, id_, value):
    code = (
        f"(function(){{var el=document.getElementById({json.dumps(id_)});"
        f"el.value={json.dumps(str(value))};"
        f"el.dispatchEvent(new Event('input',{{bubbles:true}}));"
        f"return el.value;}})()"
    )
    return rt.evaljs(code)


def fmt(rt, expr):
    return rt.evaljs(f"MPL.fmt({expr})")


print("[1] index.html — 빠른 계산 위젯")
rt = run_page("index.html")
expect = fmt(rt, "MPL.parking({principal:10000000,annualRate:3.5,days:30,compound:'daily',taxType:'general'}).netInterest")
check("세후 이자 표시", text(rt, "quick-net") == expect, f"{text(rt,'quick-net')} vs {expect}")
check("월 환산 표시", text(rt, "quick-monthly").endswith("원"))
expect_d = fmt(rt, "MPL.deposit({mode:'deposit',principal:10000000,annualRate:4,months:12,compound:'simple'}).results[0].netInterest") + "원"
check("예적금 빠른 계산 세후이자", text(rt, "qd-net") == expect_d, f"{text(rt,'qd-net')} vs {expect_d}")
check("예적금 빠른 계산 만기액", text(rt, "qd-total") == fmt(rt, "MPL.deposit({mode:'deposit',principal:10000000,annualRate:4,months:12,compound:'simple'}).results[0].maturity") + "원")
set_value(rt, "qd-rate", 3)
check("예적금 금리 변경 재계산", text(rt, "qd-net") != expect_d)
set_value(rt, "quick-principal", 20000000)
expect2 = fmt(rt, "MPL.parking({principal:20000000,annualRate:3.5,days:30,compound:'daily',taxType:'general'}).netInterest")
check("원금 변경 시 재계산", text(rt, "quick-net") == expect2, f"{text(rt,'quick-net')} vs {expect2}")

print("[2] parking-cma.html — 파킹통장·CMA 계산기")
rt = run_page("calculators/parking-cma.html")
expect = fmt(rt, "MPL.parking({principal:10000000,annualRate:3.5,days:30,compound:'daily',taxType:'general'}).netInterest")
check("세후 이자 표시", text(rt, "p-big") == expect, f"{text(rt,'p-big')} vs {expect}")
check("세전 이자 표시", text(rt, "p-gross").endswith("원"))
check("금리별 비교표 생성", rt.evaljs("document.getElementById('p-compare-body').children.length") == 5)
set_value(rt, "p-rate", 5)
expect3 = fmt(rt, "MPL.parking({principal:10000000,annualRate:5,days:30,compound:'daily',taxType:'general'}).netInterest")
check("금리 변경 시 재계산", text(rt, "p-big") == expect3, f"{text(rt,'p-big')} vs {expect3}")
set_value(rt, "p-days", 365)
check("기간 태그 갱신", text(rt, "p-days-label") == "365일 기준", text(rt, "p-days-label"))

print("[3] deposit-savings.html — 예적금 만기 계산기")
rt = run_page("calculators/deposit-savings.html")
expect = fmt(rt, "MPL.deposit({mode:'deposit',principal:10000000,annualRate:4,months:12,compound:'simple'}).results[0].netInterest")
check("일반과세 세후이자", text(rt, "cmp-gen-net") == expect + "원", f"{text(rt,'cmp-gen-net')} vs {expect}원")
check("비과세 카드", text(rt, "cmp-exe-net") == fmt(rt, "MPL.deposit({mode:'deposit',principal:10000000,annualRate:4,months:12,compound:'simple'}).results[2].netInterest") + "원")
check("최고 유리 표시", "비과세" in text(rt, "d-best"), text(rt, "d-best"))
rt.evaljs("document.getElementById('d-mode-installment').checked=true; document.getElementById('d-mode-installment').dispatchEvent(new Event('change'));")
check("적금 모드 전환 시 월납입 필드 표시", rt.evaljs("document.getElementById('d-monthly-field').hidden") is False)
check("적금 모드 총납입 표시", text(rt, "d-paid") == "6,000,000원", text(rt, "d-paid"))

print("[4] dividend-tax.html — 배당소득세 계산기")
rt = run_page("calculators/dividend-tax.html")
expect = fmt(rt, "MPL.dividend({domestic:10000000,us:5000000,interest:0,otherTaxBase:0}).totalTax")
check("총 세금 표시", text(rt, "v-tax-total") == expect, f"{text(rt,'v-tax-total')} vs {expect}")
check("분리과세 배지", text(rt, "v-badge") == "분리과세", text(rt, "v-badge"))
set_value(rt, "v-domestic", 30000000)
set_value(rt, "v-otherbase", 70000000)
check("종합과세 배지", text(rt, "v-badge") == "종합과세", text(rt, "v-badge"))
check("추가 납부 표시", "추가 납부" in text(rt, "v-settle"), text(rt, "v-settle"))
check("기준 초과 문구", "초과" in text(rt, "v-gauge-text"), text(rt, "v-gauge-text"))

print("[5] savings-ladder.html — 풍차돌리기")
rt = run_page("calculators/savings-ladder.html")
r_expect = rt.evaljs("(function(){var r=MPL.ladder({monthly:500000,annualRate:4,months:12,rounds:24,taxType:'general'});return r.eachPrincipal+r.eachNet;})()")
check("월 수령액 표시", text(rt, "l-monthly-income") == rt.evaljs(f"MPL.fmt({r_expect})"), text(rt, "l-monthly-income"))
check("스케줄 24행", rt.evaljs("document.getElementById('l-body').children.length") == 24)
check("첫 수령 13개월", text(rt, "l-start") == "13개월차", text(rt, "l-start"))
set_value(rt, "l-monthly", 1000000)
check("납입액 변경 시 총원금 갱신", text(rt, "l-total-principal") == "288,000,000원", text(rt, "l-total-principal"))

print("[6] protection-split.html — 예금자보호 분산")
rt = run_page("calculators/protection-split.html")
check("보호 초과 금액", text(rt, "s-uncovered") == "100,000,000", text(rt, "s-uncovered"))
check("필요 기관 수", text(rt, "s-need") == "3곳", text(rt, "s-need"))
set_value(rt, "s-count", 3)
check("3곳이면 전액 보호", text(rt, "s-uncovered") == "0", text(rt, "s-uncovered"))
check("배지 전액 보호", text(rt, "s-tag") == "전액 보호", text(rt, "s-tag"))

print("\n" + "=" * 64)
print(f"통과 {PASS} · 실패 {FAIL}")
if FAIL:
    for f in FAILED:
        print(" -", f)
    sys.exit(1)
print("계산기 UI 스모크 테스트 100% 통과")
