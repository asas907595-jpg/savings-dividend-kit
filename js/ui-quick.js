/* 메인 — 파킹통장 빠른 계산 위젯 */
(function () {
  "use strict";

  function calc() {
    var r = MPL.parking({
      principal: UI.val("quick-principal", 10000000),
      annualRate: UI.val("quick-rate", 3.5),
      days: UI.val("quick-days", 30),
      compound: "daily",
      taxType: (document.getElementById("quick-tax") || {}).value || "general"
    });
    UI.setText("quick-net", MPL.fmt(r.netInterest));
    UI.setText("quick-gross", MPL.fmt(r.grossInterest) + "원");
    UI.setText("quick-taxout", "-" + MPL.fmt(r.taxAmount) + "원");
    UI.setText("quick-monthly", MPL.fmt(r.monthlyNet) + "원");
    UI.setText("quick-total", MPL.fmt(r.netTotal) + "원");
    UI.setText("quick-eff", r.effectiveAnnualPct.toFixed(2) + "%");
    UI.setText("quick-daytag", r.days + "일 기준");
  }

  function calcDeposit() {
    var r = MPL.deposit({
      mode: "deposit",
      principal: UI.val("qd-principal", 10000000),
      annualRate: UI.val("qd-rate", 4),
      months: UI.val("qd-months", 12),
      compound: "simple",
      compare: true
    });
    var gen = r.results[0];
    UI.setText("qd-net", MPL.fmt(gen.netInterest) + "원");
    UI.setText("qd-tax", MPL.fmt(r.results[0].tax) + "원");
    UI.setText("qd-total", MPL.fmt(gen.maturity) + "원");
  }

  UI.live(["quick-principal", "quick-rate", "quick-days", "quick-tax"], calc);
  UI.live(["qd-principal", "qd-rate", "qd-months"], calcDeposit);
})();
