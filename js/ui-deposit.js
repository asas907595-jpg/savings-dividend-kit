/* 정기예금·정기적금 만기 이자 계산기 UI */
(function () {
  "use strict";

  function radioValue(name, fallback) {
    var els = document.getElementsByName(name);
    for (var i = 0; i < els.length; i++) {
      if (els[i].checked) return els[i].value;
    }
    return fallback;
  }

  function toggleMode(mode) {
    var pf = UI.byId("d-principal-field");
    var mf = UI.byId("d-monthly-field");
    if (!pf || !mf) return;
    if (mode === "installment") {
      pf.hidden = true;
      mf.hidden = false;
    } else {
      pf.hidden = false;
      mf.hidden = true;
    }
  }

  function markBest(index) {
    var ids = ["cmp-gen", "cmp-red", "cmp-exe"];
    var badges = ["badge-gen", "badge-red", "badge-exe"];
    for (var i = 0; i < ids.length; i++) {
      var card = UI.byId(ids[i]);
      var badge = UI.byId(badges[i]);
      if (card) {
        if (i === index) card.classList.add("best");
        else card.classList.remove("best");
      }
      if (badge) badge.hidden = i !== index;
    }
  }

  function calc() {
    var mode = radioValue("d-mode", "deposit");
    toggleMode(mode);

    var r = MPL.deposit({
      mode: mode,
      principal: UI.val("d-principal", 10000000),
      monthly: UI.val("d-monthly", 500000),
      annualRate: UI.val("d-rate", 4.0),
      months: UI.val("d-months", 12),
      compound: radioValue("d-compound", "simple"),
      compare: true
    });

    var gen = r.results[0];
    var red = r.results[1];
    var exe = r.results[2];

    UI.setText("cmp-gen-net", MPL.fmt(gen.netInterest) + "원");
    UI.setText("cmp-red-net", MPL.fmt(red.netInterest) + "원");
    UI.setText("cmp-exe-net", MPL.fmt(exe.netInterest) + "원");
    UI.setText("cmp-gen-maturity", MPL.fmt(gen.maturity) + "원");
    UI.setText("cmp-red-maturity", MPL.fmt(red.maturity) + "원");
    UI.setText("cmp-exe-maturity", MPL.fmt(exe.maturity) + "원");

    var bestIndex = 0;
    for (var i = 1; i < r.results.length; i++) {
      if (r.results[i].netInterest > r.results[bestIndex].netInterest) bestIndex = i;
    }
    markBest(bestIndex);

    UI.setText("d-best", "가장 유리한 유형: " + r.results[bestIndex].label +
      " · 일반과세보다 " + MPL.fmt(r.results[bestIndex].netInterest - gen.netInterest) + "원 더 받습니다.");

    var max = r.results[bestIndex].netInterest || 1;
    UI.setWidth("bar-gen", gen.netInterest / max * 100);
    UI.setWidth("bar-red", red.netInterest / max * 100);
    UI.setWidth("bar-exe", exe.netInterest / max * 100);
    UI.setText("bar-gen-v", MPL.fmt(gen.netInterest));
    UI.setText("bar-red-v", MPL.fmt(red.netInterest));
    UI.setText("bar-exe-v", MPL.fmt(exe.netInterest));

    UI.setText("d-gross", MPL.fmt(r.grossInterest) + "원");
    UI.setText("d-paid", MPL.fmt(r.totalPaid) + "원");
    UI.setText("d-eff", gen.effectiveAnnualPct.toFixed(2) + "%");

    var note = mode === "installment"
      ? "정기적금 기준입니다. 월 " + MPL.fmt(r.monthly) + "원 × " + r.months + "개월 = 총 " +
        MPL.fmt(r.totalPaid) + "원을 납입하고, 만기에 원금과 세후 이자를 함께 받습니다."
      : "정기예금 기준입니다. 원금 " + MPL.fmt(r.principal) + "원을 " + r.months +
        "개월 맡기고, 만기에 원금과 세후 이자를 함께 받습니다.";
    UI.setText("d-mode-note", note);
  }

  var presets = document.querySelectorAll("[data-months]");
  for (var i = 0; i < presets.length; i++) {
    presets[i].addEventListener("click", function () {
      var m = UI.byId("d-months");
      if (m) {
        m.value = this.getAttribute("data-months");
        m.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
  }

  UI.live(["d-principal", "d-monthly", "d-rate", "d-months", "d-mode-deposit",
    "d-mode-installment", "d-comp-simple", "d-comp-monthly"], calc);
})();
