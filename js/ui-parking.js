/* 파킹통장·CMA 일복리 계산기 UI */
(function () {
  "use strict";

  var COMPARE = [
    { rate: 5.0, name: "파킹통장 고금리 구간(100만 원 이하)" },
    { rate: 3.5, name: "파킹통장 우대(5,000만 원 이하)" },
    { rate: 3.1, name: "CMA 발행어음·RP 상위" },
    { rate: 2.5, name: "CMA RP 하위 구간" },
    { rate: 1.8, name: "인터넷은행 파킹통장" }
  ];

  function radioValue(name, fallback) {
    var els = document.getElementsByName(name);
    for (var i = 0; i < els.length; i++) {
      if (els[i].checked) return els[i].value;
    }
    return fallback;
  }

  function calc() {
    var principal = UI.val("p-principal", 10000000);
    var rate = UI.val("p-rate", 3.5);
    var days = UI.val("p-days", 30);
    var compound = radioValue("p-compound", "daily");
    var taxType = radioValue("p-tax", "general");

    var r = MPL.parking({
      principal: principal,
      annualRate: rate,
      days: days,
      compound: compound,
      taxType: taxType
    });

    UI.setText("p-big", MPL.fmt(r.netInterest));
    UI.setText("p-days-label", r.days + "일 기준");
    UI.setText("p-gross", MPL.fmt(r.grossInterest) + "원");
    UI.setText("p-tax", "-" + MPL.fmt(r.taxAmount) + "원");
    UI.setText("p-taxrate", "(" + (r.taxRate * 100).toFixed(1) + "%)");
    UI.setText("p-monthly", MPL.fmt(r.monthlyNet) + "원");
    UI.setText("p-daily", MPL.fmt(r.dailyNet) + "원");
    UI.setText("p-eff", r.effectiveAnnualPct.toFixed(2) + "%");
    UI.setText("p-total", MPL.fmt(r.netTotal) + "원");

    var note = "일복리는 이자에 다시 이자가 붙어 같은 금리의 단리보다 조금 더 받습니다.";
    if (compound === "simple") {
      note = "단리는 만기까지 원금에만 이자가 붙는 방식입니다. 같은 조건의 일복리보다 적습니다.";
    }
    if (taxType === "none") {
      note = "비과세 적용 시 세금 0원입니다. 가입 대상·한도(5,000만 원)를 충족해야 합니다.";
    } else if (taxType === "reduced") {
      note = "세금우대 9.5% 적용 기준입니다. 일반과세 대비 " + MPL.fmt(r.taxSaved) + "원을 아낍니다.";
    }
    UI.setText("p-note", note);

    renderCompare(principal, days, compound, taxType);
  }

  function renderCompare(principal, days, compound, taxType) {
    var body = UI.byId("p-compare-body");
    if (!body) return;
    body.innerHTML = "";
    for (var i = 0; i < COMPARE.length; i++) {
      var r = MPL.parking({
        principal: principal,
        annualRate: COMPARE[i].rate,
        days: days,
        compound: compound,
        taxType: taxType
      });
      var tr = document.createElement("tr");
      var td1 = document.createElement("td");
      td1.textContent = COMPARE[i].name;
      var td2 = document.createElement("td");
      td2.className = "n";
      td2.textContent = COMPARE[i].rate.toFixed(2) + "%";
      var td3 = document.createElement("td");
      td3.className = "n em";
      td3.textContent = MPL.fmt(r.netInterest) + "원";
      tr.appendChild(td1);
      tr.appendChild(td2);
      tr.appendChild(td3);
      body.appendChild(tr);
    }
  }

  var presets = document.querySelectorAll("[data-preset]");
  for (var i = 0; i < presets.length; i++) {
    presets[i].addEventListener("click", function () {
      var d = UI.byId("p-days");
      if (d) {
        d.value = this.getAttribute("data-preset");
        d.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
  }

  UI.live(["p-principal", "p-rate", "p-days", "p-tax-general", "p-tax-reduced",
    "p-tax-none", "p-comp-daily", "p-comp-simple"], calc);
})();
