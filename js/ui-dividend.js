/* 배당소득세·금융소득종합과세 계산기 UI */
(function () {
  "use strict";

  function calc() {
    var usRateEl = UI.byId("v-usrate");
    var usRate = usRateEl ? parseFloat(usRateEl.value) : 15;

    var r = MPL.dividend({
      domestic: UI.val("v-domestic", 0),
      us: UI.val("v-us", 0),
      interest: UI.val("v-interest", 0),
      otherTaxBase: UI.val("v-otherbase", 0),
      usRate: usRate
    });

    UI.setText("v-badge", !r.comprehensive ? "분리과세" : (r.capped ? "원천징수 종결" : "종합과세"));
    UI.setText("v-tax-total", MPL.fmt(r.totalTax));
    UI.setText("v-financial", MPL.fmt(r.financialIncome) + "원");
    UI.setText("v-dom-tax", MPL.fmt(r.domesticWithheld) + "원");
    UI.setText("v-us-tax", MPL.fmt(r.usWithheld) + "원");
    UI.setText("v-us-extra", MPL.fmt(r.usKoreanExtra) + "원");
    UI.setText("v-local", MPL.fmt(r.localTax) + "원");
    UI.setText("v-prepaid", MPL.fmt(r.prepaid) + "원");
    UI.setText("v-net", MPL.fmt(r.netAfterTax) + "원");
    UI.setText("v-eff", r.effectiveRatePct.toFixed(2) + "%");

    var settleEl = UI.byId("v-settle");
    if (settleEl) {
      if (r.settlement > 0) {
        settleEl.textContent = "+" + MPL.fmt(r.settlement) + "원 (추가 납부)";
        settleEl.className = "r neg";
      } else if (r.settlement < 0) {
        settleEl.textContent = MPL.fmt(-r.settlement) + "원 (환급 예상)";
        settleEl.className = "r pos";
      } else {
        settleEl.textContent = "0원";
        settleEl.className = "r";
      }
    }

    UI.setWidth("v-gauge", r.financialIncome / r.threshold * 100);
    if (r.comprehensive) {
      UI.setText("v-gauge-text", "금융소득 " + MPL.fmt(r.financialIncome) + "원 · 기준을 " +
        MPL.fmt(r.overBy) + "원 초과했습니다.");
    } else {
      UI.setText("v-gauge-text", "금융소득 " + MPL.fmt(r.financialIncome) + "원 · 기준까지 " +
        MPL.fmt(r.thresholdRoom) + "원 남았습니다.");
    }

    var alert = UI.byId("v-alert");
    if (alert) {
      if (r.comprehensive && r.capped) {
        alert.innerHTML = '<span class="tt">비교과세로 종결</span>' +
          "금융소득이 2,000만 원을 넘었지만, 종합과세로 계산한 세액(" + MPL.fmt(r.nationalTax + r.localTax) +
          "원)이 이미 원천징수된 세액(" + MPL.fmt(r.prepaid) + "원)보다 적어 종합과세하지 않습니다. " +
          "추가로 낼 세금은 없지만, 금융소득이 더 늘거나 다른 소득이 커지면 달라질 수 있습니다.";
      } else if (r.comprehensive) {
        alert.innerHTML = '<span class="tt">종합과세 대상</span>' +
          "금융소득이 2,000만 원을 넘어 다른 소득과 합산됩니다. 다른 소득 과세표준 " +
          MPL.fmt(r.otherTaxBase) + "원 기준으로 한계세율은 " + r.marginalRatePct.toFixed(0) +
          "%이며, 기납부 세액을 빼면 " + MPL.fmt(r.settlement) + "원을 더 내야 할 수 있습니다.";
      } else {
        alert.innerHTML = '<span class="tt">분리과세 구간</span>' +
          "2,000만 원 이하이므로 원천징수로 종결됩니다. 다만 건강보험 피부양자 소득 기준(연 2,000만 원)과 " +
          "이자·배당 1,000만 원 합산 규칙은 별도로 적용됩니다.";
      }
    }
  }

  UI.live(["v-domestic", "v-us", "v-interest", "v-otherbase", "v-usrate"], calc);
})();
