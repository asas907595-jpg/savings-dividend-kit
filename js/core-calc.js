/* ==========================================================================
   머니플랜랩 · 계산 코어 (core-calc.js)
   - DOM에 의존하지 않는 순수 계산 함수 모음 (브라우저·테스트 공용)
   - 2026년 12월 기준 세율: 이자·배당소득 15.4%(소득세 14% + 지방소득세 1.4%),
     세금우대 9.5%, 비과세 0%, 금융소득종합과세 기준 2,000만원
   ========================================================================== */
var MPL = (function () {
  "use strict";

  var RATE = {
    general: 0.154,   /* 일반과세: 소득세 14% + 지방소득세 1.4% */
    reduced: 0.095,   /* 세금우대: 9.5% */
    none: 0.0,        /* 비과세 */
    usWithholding: 0.15 /* 미국 배당 원천징수(한미 조세조약) */
  };

  var COMPREHENSIVE_THRESHOLD = 20000000; /* 금융소득종합과세 기준 2,000만원 */
  var DEPOSIT_PROTECTION_LIMIT = 100000000; /* 2025.9.1부터 1인당 1억원 */

  /* 2026년 소득세 기본세율(국세분). [상한, 세율, 누진공제] */
  var BRACKETS = [
    [14000000, 0.06, 0],
    [50000000, 0.15, 1260000],
    [88000000, 0.24, 5760000],
    [150000000, 0.35, 15440000],
    [300000000, 0.38, 19940000],
    [500000000, 0.40, 25940000],
    [1000000000, 0.42, 35940000],
    [Infinity, 0.45, 65940000]
  ];

  function num(v, fallback) {
    var n = typeof v === "number" ? v : parseFloat(String(v).replace(/[^0-9.\-]/g, ""));
    if (!isFinite(n)) return fallback || 0;
    return n;
  }

  function clampInt(v, min, max, fallback) {
    var n = Math.round(num(v, fallback));
    if (isNaN(n)) n = fallback || 0;
    if (typeof min === "number" && n < min) n = min;
    if (typeof max === "number" && n > max) n = max;
    return n;
  }

  function won(n) {
    if (!isFinite(n)) return 0;
    return Math.round(n);
  }

  function taxRateOf(type) {
    if (type === "none" || type === "exempt") return RATE.none;
    if (type === "reduced" || type === "preferential") return RATE.reduced;
    return RATE.general;
  }

  /* ---------- 1. 파킹통장·CMA 일복리 이자 ---------- */
  function parking(opt) {
    opt = opt || {};
    var principal = Math.max(0, num(opt.principal, 0));
    var annualRate = Math.max(0, num(opt.annualRate, 0)) / 100;
    var days = clampInt(opt.days, 1, 3650, 30);
    var compound = opt.compound === "simple" ? "simple" : "daily";
    var rateType = opt.taxType || opt.tax || "general";
    var taxRate = taxRateOf(rateType);

    var gross;
    if (compound === "daily") {
      gross = principal * (Math.pow(1 + annualRate / 365, days) - 1);
    } else {
      gross = principal * annualRate * days / 365;
    }

    var taxAmount = gross * taxRate;
    var net = gross - taxAmount;
    var monthlyNet = net / days * 30;
    var effectiveAnnual = principal > 0 ? (net / principal) * (365 / days) : 0;

    return {
      principal: principal,
      annualRate: annualRate * 100,
      days: days,
      compound: compound,
      taxType: rateType,
      taxRate: taxRate,
      grossInterest: won(gross),
      grossInterestRaw: gross,
      taxAmount: won(taxAmount),
      netInterest: won(gross) - won(taxAmount),
      netInterestRaw: net,
      netTotal: won(principal + net),
      monthlyNet: won(monthlyNet),
      monthlyGross: won(gross / days * 30),
      dailyNet: won(net / days),
      effectiveAnnual: effectiveAnnual,
      effectiveAnnualPct: effectiveAnnual * 100,
      taxSaved: won(gross * (RATE.general - taxRate))
    };
  }

  /* ---------- 2. 정기예금·정기적금 만기 이자 ---------- */
  function depositGross(opt) {
    opt = opt || {};
    var mode = opt.mode === "installment" ? "installment" : "deposit";
    var rate = Math.max(0, num(opt.annualRate, 0)) / 100;
    var months = clampInt(opt.months, 1, 600, 12);
    var compound = opt.compound === "monthly" ? "monthly" : "simple";
    var monthly = Math.max(0, num(opt.monthly, 0));
    var principal = Math.max(0, num(opt.principal, 0));
    var gross, totalPaid;

    if (mode === "installment") {
      totalPaid = monthly * months;
      if (compound === "monthly") {
        var mr = rate / 12;
        gross = 0;
        for (var i = 1; i <= months; i++) {
          gross += monthly * (Math.pow(1 + mr, months - i + 1) - 1);
        }
      } else {
        gross = monthly * rate / 12 * (months * (months + 1) / 2);
      }
    } else {
      totalPaid = principal;
      if (compound === "monthly") {
        gross = principal * (Math.pow(1 + rate / 12, months) - 1);
      } else {
        gross = principal * rate * months / 12;
      }
    }

    return {
      mode: mode,
      compound: compound,
      months: months,
      annualRate: rate * 100,
      monthly: monthly,
      principal: principal,
      totalPaid: totalPaid,
      gross: gross
    };
  }

  function deposit(opt) {
    opt = opt || {};
    var base = depositGross(opt);
    var types = opt.compare === false ? [opt.taxType || "general"] : ["general", "reduced", "none"];
    var results = [];

    for (var i = 0; i < types.length; i++) {
      var t = types[i];
      var tr = taxRateOf(t);
      var tax = base.gross * tr;
      var net = base.gross - tax;
      results.push({
        taxType: t,
        label: t === "none" ? "비과세" : (t === "reduced" ? "세금우대 9.5%" : "일반과세 15.4%"),
        taxRate: tr,
        tax: won(tax),
        netInterest: won(base.gross) - won(tax),
        maturity: won(base.totalPaid + base.gross) - won(tax),
        effectiveAnnualPct: base.totalPaid > 0 ? (net / base.totalPaid) * (12 / base.months) * 100 : 0
      });
    }

    var best = results[0];
    for (var j = 1; j < results.length; j++) {
      if (results[j].netInterest > best.netInterest) best = results[j];
    }

    return {
      mode: base.mode,
      compound: base.compound,
      months: base.months,
      annualRate: base.annualRate,
      monthly: base.monthly,
      principal: base.principal,
      totalPaid: won(base.totalPaid),
      grossInterest: won(base.gross),
      grossInterestRaw: base.gross,
      results: results,
      best: best,
      generalNet: results[0] ? results[0].netInterest : 0,
      exemptSaving: won(base.gross * (RATE.general - RATE.none)),
      reducedSaving: won(base.gross * (RATE.general - RATE.reduced))
    };
  }

  /* ---------- 3. 배당소득세 & 금융소득종합과세 ---------- */
  function progressiveTax(base) {
    var b = Math.max(0, num(base, 0));
    for (var i = 0; i < BRACKETS.length; i++) {
      if (b <= BRACKETS[i][0]) {
        return Math.max(0, b * BRACKETS[i][1] - BRACKETS[i][2]);
      }
    }
    return 0;
  }

  function marginalRate(base) {
    var b = Math.max(0, num(base, 0));
    for (var i = 0; i < BRACKETS.length; i++) {
      if (b <= BRACKETS[i][0]) return BRACKETS[i][1];
    }
    return 0.45;
  }

  function dividend(opt) {
    opt = opt || {};
    var domestic = Math.max(0, num(opt.domestic, 0));
    var us = Math.max(0, num(opt.us, 0));
    var interest = Math.max(0, num(opt.interest, 0));
    var otherTaxBase = Math.max(0, num(opt.otherTaxBase, 0));
    var usRate = num(opt.usRate, RATE.usWithholding * 100) / 100;

    var financial = domestic + us + interest;
    var domesticWithheld = domestic * RATE.general;
    var interestWithheld = interest * RATE.general;
    var usWithheld = us * usRate;
    var usKoreanTax = us * RATE.general;
    var usKoreanExtra = Math.max(0, usKoreanTax - usWithheld);

    var separateTotalTax = domesticWithheld + interestWithheld + usWithheld + usKoreanExtra;
    var separateNet = financial - separateTotalTax;

    var comprehensive = financial > COMPREHENSIVE_THRESHOLD;
    var nationalTax = 0;
    var localTax = 0;
    var totalTax = 0;
    var prepaid = 0;
    var settlement = 0;
    var effectiveRate = 0;
    var scenario = "separate";
    var capped = false;

    if (comprehensive) {
      nationalTax = Math.max(0, progressiveTax(otherTaxBase + financial) - progressiveTax(otherTaxBase));
      localTax = nationalTax * 0.1;
      prepaid = domesticWithheld + interestWithheld + usWithheld;
      /* 비교과세: 종합과세 세액이 원천징수세액보다 적으면 원천징수로 종결한다. */
      if (nationalTax + localTax < prepaid) {
        totalTax = prepaid;
        settlement = 0;
        scenario = "capped";
        capped = true;
      } else {
        totalTax = nationalTax + localTax;
        settlement = totalTax - prepaid;
        scenario = "comprehensive";
      }
      effectiveRate = financial > 0 ? totalTax / financial : 0;
    } else {
      totalTax = separateTotalTax;
      prepaid = separateTotalTax;
      settlement = 0;
      effectiveRate = financial > 0 ? totalTax / financial : 0;
    }

    return {
      domestic: domestic,
      us: us,
      interest: interest,
      otherTaxBase: otherTaxBase,
      financialIncome: financial,
      threshold: COMPREHENSIVE_THRESHOLD,
      comprehensive: comprehensive,
      applied: comprehensive && !capped,
      capped: capped,
      scenario: scenario,
      domesticWithheld: won(domesticWithheld),
      interestWithheld: won(interestWithheld),
      usWithheld: won(usWithheld),
      usKoreanExtra: won(usKoreanExtra),
      separateTotalTax: won(separateTotalTax),
      separateNet: won(separateNet),
      nationalTax: won(nationalTax),
      localTax: won(localTax),
      totalTax: won(totalTax),
      prepaid: won(prepaid),
      settlement: won(settlement),
      refund: settlement < 0,
      effectiveRate: effectiveRate,
      effectiveRatePct: effectiveRate * 100,
      marginalRatePct: marginalRate(otherTaxBase) * 100,
      netAfterTax: won(financial - totalTax),
      thresholdRoom: Math.max(0, COMPREHENSIVE_THRESHOLD - financial),
      overBy: Math.max(0, financial - COMPREHENSIVE_THRESHOLD)
    };
  }

  /* ---------- 4. 예적금 풍차돌리기 ---------- */
  function ladder(opt) {
    opt = opt || {};
    var monthly = Math.max(0, num(opt.monthly, 0));
    var rate = Math.max(0, num(opt.annualRate, 0)) / 100;
    var months = clampInt(opt.months, 1, 60, 12);
    var rounds = clampInt(opt.rounds, 1, 120, 24);
    var rateType = opt.taxType || "general";
    var tr = taxRateOf(rateType);

    var grossEach = monthly * rate / 12 * (months * (months + 1) / 2);
    var taxEach = grossEach * tr;
    var netEach = grossEach - taxEach;

    var schedule = [];
    for (var i = 1; i <= rounds; i++) {
      schedule.push({
        round: i,
        payMonth: i,
        maturityMonth: i + months,
        principal: monthly * months,
        grossInterest: won(grossEach),
        tax: won(taxEach),
        netInterest: won(grossEach) - won(taxEach),
        balance: won(monthly * months + netEach)
      });
    }

    return {
      monthly: monthly,
      annualRate: rate * 100,
      months: months,
      rounds: rounds,
      taxType: rateType,
      taxRate: tr,
      eachPrincipal: won(monthly * months),
      eachGross: won(grossEach),
      eachTax: won(taxEach),
      eachNet: won(grossEach) - won(taxEach),
      monthlyIncome: won(netEach),
      monthlyIncomeAfterTax: won(netEach),
      firstReceiptMonth: months + 1,
      totalPrincipal: won(monthly * months * rounds),
      totalGross: won(grossEach * rounds),
      totalTax: won(taxEach * rounds),
      totalNet: won(netEach * rounds),
      schedule: schedule
    };
  }

  /* ---------- 5. 예금자보호 한도 분산 ---------- */
  function protection(opt) {
    opt = opt || {};
    var total = Math.max(0, num(opt.total, 0));
    var count = clampInt(opt.count, 1, 20, 2);
    var limit = Math.max(0, num(opt.limit, DEPOSIT_PROTECTION_LIMIT));
    var per = total / count;
    var protectedPer = Math.min(per, limit);
    return {
      total: total,
      count: count,
      limit: limit,
      perInstitution: won(per),
      protectedTotal: won(protectedPer * count),
      uncovered: won(total - protectedPer * count),
      needInstitutions: limit > 0 ? Math.ceil(total / limit) : count,
      perInstitutionRaw: per,
      protectedPer: won(protectedPer)
    };
  }

  /* ---------- 숫자 포맷 ---------- */
  function fmt(n) {
    var v = Math.round(num(n, 0));
    var sign = v < 0 ? "-" : "";
    var s = String(Math.abs(v));
    var out = "";
    while (s.length > 3) {
      out = "," + s.slice(-3) + out;
      s = s.slice(0, -3);
    }
    return sign + s + out;
  }

  function pct(v, digits) {
    var d = typeof digits === "number" ? digits : 2;
    return (Math.round(v * Math.pow(10, d)) / Math.pow(10, d)).toFixed(d) + "%";
  }

  function eok(n) { /* 억·만 단위 표기 */
    var v = num(n, 0);
    if (Math.abs(v) >= 100000000) return (v / 100000000).toFixed(2) + "억원";
    if (Math.abs(v) >= 10000) return fmt(v / 10000) + "만원";
    return fmt(v) + "원";
  }

  return {
    RATE: RATE,
    COMPREHENSIVE_THRESHOLD: COMPREHENSIVE_THRESHOLD,
    DEPOSIT_PROTECTION_LIMIT: DEPOSIT_PROTECTION_LIMIT,
    BRACKETS: BRACKETS,
    num: num,
    won: won,
    fmt: fmt,
    pct: pct,
    eok: eok,
    progressiveTax: progressiveTax,
    marginalRate: marginalRate,
    parking: parking,
    depositGross: depositGross,
    deposit: deposit,
    dividend: dividend,
    ladder: ladder,
    protection: protection
  };
})();

if (typeof module !== "undefined" && module.exports) {
  module.exports = MPL;
}
