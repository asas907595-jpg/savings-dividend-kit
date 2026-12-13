/* 예적금 풍차돌리기 시뮬레이터 UI */
(function () {
  "use strict";

  function calc() {
    var taxEl = UI.byId("l-tax");
    var monthsEl = UI.byId("l-months");
    var roundsEl = UI.byId("l-rounds");

    var r = MPL.ladder({
      monthly: UI.val("l-monthly", 500000),
      annualRate: UI.val("l-rate", 4.0),
      months: monthsEl ? parseInt(monthsEl.value, 10) : 12,
      rounds: roundsEl ? parseInt(roundsEl.value, 10) : 24,
      taxType: taxEl ? taxEl.value : "general"
    });

    UI.setText("l-monthly-income", MPL.fmt(r.eachPrincipal + r.eachNet));
    UI.setText("l-each-principal", MPL.fmt(r.eachPrincipal) + "원");
    UI.setText("l-each-gross", MPL.fmt(r.eachGross) + "원");
    UI.setText("l-each-tax", "-" + MPL.fmt(r.eachTax) + "원");
    UI.setText("l-each-net", MPL.fmt(r.eachNet) + "원");
    UI.setText("l-total-principal", MPL.fmt(r.totalPrincipal) + "원");
    UI.setText("l-total-net", MPL.fmt(r.totalNet) + "원");
    UI.setText("l-total-tax", MPL.fmt(r.totalTax) + "원");
    UI.setText("l-first", r.firstReceiptMonth + "개월차부터");
    UI.setText("l-start", r.firstReceiptMonth + "개월차");
    UI.setText("l-monthly-2", MPL.fmt(r.eachPrincipal + r.eachNet) + "원");
    UI.setText("l-yearly", MPL.fmt((r.eachPrincipal + r.eachNet) * 12) + "원");

    var body = UI.byId("l-body");
    if (!body) return;
    body.innerHTML = "";
    var frag = document.createDocumentFragment();
    for (var i = 0; i < r.schedule.length; i++) {
      var s = r.schedule[i];
      var tr = document.createElement("tr");
      addCell(tr, s.round + "회차");
      addCell(tr, s.payMonth + "개월");
      addCell(tr, s.maturityMonth + "개월");
      addCell(tr, MPL.fmt(s.principal), "n");
      addCell(tr, MPL.fmt(s.grossInterest), "n");
      addCell(tr, MPL.fmt(s.tax), "n");
      addCell(tr, MPL.fmt(s.netInterest), "n");
      addCell(tr, MPL.fmt(s.balance), "n em");
      frag.appendChild(tr);
    }
    body.appendChild(frag);
  }

  function addCell(tr, text, className) {
    var td = document.createElement("td");
    if (className) td.className = className;
    td.textContent = text;
    tr.appendChild(td);
  }

  UI.live(["l-monthly", "l-rate", "l-tax", "l-months", "l-rounds"], calc);
})();
