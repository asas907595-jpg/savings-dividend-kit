#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
머니플랜랩 계산기 코어 단위 테스트.

브라우저가 사용하는 js/core-calc.js 를 그대로(dukpy: Duktape JS 엔진) 실행해
수식 결과를 검증합니다. 기대값은 파이썬으로 독립 계산한 값과, 손으로 검증한
고정값(금융상품 공시 예시와 일치) 두 가지를 함께 사용합니다.

실행: python3 scripts/test_calculators.py
"""
import json
import math
import sys
from pathlib import Path

try:
    import dukpy
except ImportError:  # pragma: no cover
    print("[FAIL] dukpy가 필요합니다: pip install dukpy")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "js" / "core-calc.js"

PASS = 0
FAIL = 0
FAILURES = []


def js_eval(expr):
    code = CORE.read_text(encoding="utf-8") + "\n" + expr
    return dukpy.evaljs(code)


def call(fn, args):
    return json.loads(js_eval("JSON.stringify(MPL.%s(%s));" % (fn, json.dumps(args))))


def check(name, actual, expected, tol=1, unit="원"):
    """숫자 비교(정수/실수, 허용오차)."""
    global PASS, FAIL
    ok = isinstance(actual, (int, float)) and abs(actual - expected) <= tol
    if ok:
        PASS += 1
        print("  ok   %-52s %14s" % (name, f"{actual:,.2f}" if isinstance(actual, float) else f"{actual:,}"))
    else:
        FAIL += 1
        FAILURES.append(name)
        print(f"  FAIL {name:<52} actual={actual!r} expected={expected:,}")


def check_eq(name, actual, expected):
    global PASS, FAIL
    if actual == expected:
        PASS += 1
        print("  ok   %-52s %s" % (name, actual))
    else:
        FAIL += 1
        FAILURES.append(name)
        print(f"  FAIL {name:<52} actual={actual!r} expected={expected!r}")


def check_true(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  ok   %-52s %s" % (name, detail))
    else:
        FAIL += 1
        FAILURES.append(name)
        print(f"  FAIL {name:<52} {detail}")


# ---------------------------------------------------------------- 1. 파킹통장
print("\n[1] 파킹통장·CMA 일복리 계산기")
r = call("parking", {"principal": 10000000, "annualRate": 3.5, "days": 30,
                     "compound": "daily", "taxType": "general"})
gross = 10000000 * ((1 + 0.035 / 365) ** 30 - 1)
check("일복리 30일 세전이자 (1,000만·3.5%)", r["grossInterest"], round(gross))
check("일복리 30일 일반과세 15.4% 세금", r["taxAmount"], round(gross * 0.154))
check("일복리 30일 세후이자", r["netInterest"], round(gross) - round(gross * 0.154))
check("월 환산 세후이자(30일 기준)", r["monthlyNet"], round(gross) - round(gross * 0.154))
check_true("일복리 > 단리(양수 금리)", r["grossInterest"] > call(
    "parking", {"principal": 10000000, "annualRate": 3.5, "days": 30,
                "compound": "simple", "taxType": "general"})["grossInterest"])

r2 = call("parking", {"principal": 10000000, "annualRate": 3.5, "days": 30,
                      "compound": "simple", "taxType": "general"})
check("단리 30일 세전이자", r2["grossInterest"], 10000000 * 0.035 * 30 / 365)

r3 = call("parking", {"principal": 5000000, "annualRate": 3.1, "days": 365,
                      "compound": "daily", "taxType": "none"})
check("비과세 365일 세후 = 세전", r3["netInterest"], r3["grossInterest"])
check("비과세 세금 0원", r3["taxAmount"], 0)
check("비과세 연 실효수익률 ≈ 3.148%(일복리)", r3["effectiveAnnualPct"], ((1 + 0.031 / 365) ** 365 - 1) * 100, tol=0.001, unit="%")

r4 = call("parking", {"principal": 10000000, "annualRate": 2.5, "days": 7,
                      "compound": "daily", "taxType": "reduced"})
check("세금우대 9.5% 적용 세금", r4["taxAmount"], round(r4["grossInterestRaw"] * 0.095))

# ---------------------------------------------------------------- 2. 예적금
print("\n[2] 정기예금·정기적금 만기 이자 계산기")
d = call("deposit", {"mode": "deposit", "principal": 10000000, "annualRate": 4.35,
                     "months": 12, "compound": "simple"})
check("예금 1,000만·4.35%·12개월 세전", d["grossInterest"], 435000)
check("예금 세후(일반 15.4%) = 368,010", d["results"][0]["netInterest"], 368010, tol=0)
check("예금 만기 수령액", d["results"][0]["maturity"], 10368010, tol=0)
check("비과세 시 세후이자", d["results"][2]["netInterest"], 435000, tol=0)
check("세금우대 시 세후이자", d["results"][1]["netInterest"], 393675, tol=0)

d2 = call("deposit", {"mode": "installment", "monthly": 100000, "annualRate": 6.0,
                      "months": 12, "compound": "simple"})
check("적금 10만×12·6%·단리 세전", d2["grossInterest"], 39000)
check("적금 세후(일반)", d2["results"][0]["netInterest"], 32994, tol=0)

d3 = call("deposit", {"mode": "deposit", "principal": 10000000, "annualRate": 4.0,
                      "months": 12, "compound": "monthly"})
check("예금 월복리 12개월 세전", d3["grossInterest"],
      round(10000000 * ((1 + 0.04 / 12) ** 12 - 1)))

d4 = call("deposit", {"mode": "installment", "monthly": 300000, "annualRate": 5.0,
                      "months": 24, "compound": "simple"})
expect = 300000 * 0.05 / 12 * (24 * 25 / 2)
check("적금 24개월 단리 세전(30만)", d4["grossInterest"], expect)

# ---------------------------------------------------------------- 3. 배당세
print("\n[3] 배당소득세·금융소득종합과세 계산기")
check("누진세 과표 1,400만", call("progressiveTax", 14000000), 840000, tol=0)
check("누진세 과표 5,000만", call("progressiveTax", 50000000), 6240000, tol=0)
check("누진세 과표 8,800만", call("progressiveTax", 88000000), 15360000, tol=0)
check("누진세 과표 1억5,000만", call("progressiveTax", 150000000), 37060000, tol=0)
check("누진세 과표 3억", call("progressiveTax", 300000000), 94060000, tol=0)

v = call("dividend", {"domestic": 10000000, "us": 5000000, "interest": 0, "otherTaxBase": 0})
check_eq("금융소득 1,500만 → 분리과세", v["comprehensive"], False)
check("국내 배당 원천징수 15.4%", v["domesticWithheld"], 1540000, tol=0)
check("미국 원천징수 15%", v["usWithheld"], 750000, tol=0)
check("미국 배당 한국 추가 0.4%", v["usKoreanExtra"], 20000, tol=0)
check("분리과세 총세금", v["separateTotalTax"], 2310000, tol=0)
check("세후 배당금", v["separateNet"], 12690000, tol=0)

v2 = call("dividend", {"domestic": 25000000, "us": 0, "interest": 0, "otherTaxBase": 0})
check_eq("금융소득 2,500만 → 기준 초과", v2["comprehensive"], True)
check("종합과세 국세(비교용)", v2["nationalTax"], 2490000, tol=0)
check("종합과세 지방세(비교용)", v2["localTax"], 249000, tol=0)
check("비교과세: 총세금 = 원천징수액", v2["totalTax"], 3850000, tol=0)
check_eq("비교과세 적용(원천징수 종결)", v2["capped"], True)
check_eq("실제 종합과세 아님", v2["applied"], False)
check("추가 납부 0원", v2["settlement"], 0, tol=0)

v3 = call("dividend", {"domestic": 30000000, "us": 0, "interest": 0,
                       "otherTaxBase": 70000000})
check("근로 과표 7천만 + 금융 3천만 국세", v3["nationalTax"], 8520000, tol=0)
check("지방세 10%", v3["localTax"], 852000, tol=0)
check("총세금", v3["totalTax"], 9372000, tol=0)
check("추가 납부액", v3["settlement"], 4752000, tol=0)
check("금융소득 실효세율 31.24%", v3["effectiveRatePct"], 31.24, tol=0.01, unit="%")
check("한계세율 24%", v3["marginalRatePct"], 24, tol=0, unit="%")

v4 = call("dividend", {"domestic": 0, "us": 20000000, "interest": 0, "otherTaxBase": 0})
check_eq("금융소득 정확히 2,000만 → 분리과세(경계)", v4["comprehensive"], False)
check("미국 배당만 2,000만 총세금(15%+0.4%)", v4["totalTax"], 3080000, tol=0)
v5 = call("dividend", {"domestic": 20000001, "us": 0, "interest": 0, "otherTaxBase": 0})
check_eq("금융소득 2,000만 초과 → 기준 초과(경계)", v5["comprehensive"], True)
check_eq("다른 소득 없으면 비교과세로 종결", v5["capped"], True)
v6 = call("dividend", {"domestic": 30000000, "us": 0, "interest": 0, "otherTaxBase": 90000000})
check_eq("고소득+금융 3천만 → 종합과세 적용", v6["applied"], True)
check("고소득 케이스 추가 납부", v6["settlement"], 6930000, tol=0)

# ---------------------------------------------------------------- 4. 풍차
print("\n[4] 예적금 풍차돌리기 시뮬레이터")
L = call("ladder", {"monthly": 500000, "annualRate": 4.0, "months": 12,
                    "rounds": 24, "taxType": "general"})
check("회차당 원금", L["eachPrincipal"], 6000000, tol=0)
check("회차당 세전이자", L["eachGross"], 130000)
check("회차당 세후이자", L["eachNet"], 109980, tol=0)
check_eq("첫 수령 회차", L["firstReceiptMonth"], 13)
check_eq("스케줄 길이", len(L["schedule"]), 24)
check_eq("1회차 만기월", L["schedule"][0]["maturityMonth"], 13)
check_eq("24회차 만기월", L["schedule"][23]["maturityMonth"], 36)
check("총 납입원금 24회", L["totalPrincipal"], 144000000, tol=0)
check("총 세후이자 24회", L["totalNet"], 2639520, tol=0)
check("월 수령액 = 회차 세후이자", L["monthlyIncome"], 109980, tol=0)

# ---------------------------------------------------------------- 5. 예금자보호
print("\n[5] 예금자보호 한도 분산 계산기")
p = call("protection", {"total": 300000000, "count": 2})
check("2곳 균등 분산 시 기관당", p["perInstitution"], 150000000, tol=0)
check("보호 금액", p["protectedTotal"], 200000000, tol=0)
check("보호 초과 금액", p["uncovered"], 100000000, tol=0)
check_eq("필요 기관 수", p["needInstitutions"], 3)

p2 = call("protection", {"total": 80000000, "count": 1})
check("1억 이하 1곳 → 전액 보호", p2["uncovered"], 0)
check("보호 한도 기본값 1억", p2["limit"], 100000000)

# ---------------------------------------------------------------- 6. 포맷
print("\n[6] 숫자 포맷 유틸")
check_eq("fmt(1234567)", call("fmt", 1234567), "1,234,567")
check_eq("fmt(-1234)", call("fmt", -1234), "-1,234")
check_eq("fmt(0)", call("fmt", 0), "0")
check_eq("pct(15.4)", call("pct", 15.4), "15.40%")

# ---------------------------------------------------------------- 결과
print("\n" + "=" * 64)
print(f"통과 {PASS} · 실패 {FAIL}")
if FAIL:
    print("실패 항목:")
    for f in FAILURES:
        print(" -", f)
    sys.exit(1)
print("계산기 코어 로직 테스트 100% 통과")
