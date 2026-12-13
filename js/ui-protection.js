/* 예금자보호 한도 분산 계산기 UI */
(function () {
  "use strict";

  function calc() {
    var r = MPL.protection({
      total: UI.val("s-total", 300000000),
      count: UI.val("s-count", 2),
      limit: UI.val("s-limit", MPL.DEPOSIT_PROTECTION_LIMIT)
    });

    UI.setText("s-uncovered", MPL.fmt(r.uncovered));
    UI.setText("s-per", MPL.fmt(r.perInstitution) + "원");
    UI.setText("s-protected-per", MPL.fmt(r.protectedPer) + "원");
    UI.setText("s-protected", MPL.fmt(r.protectedTotal) + "원");
    UI.setText("s-over", MPL.fmt(r.uncovered) + "원");
    UI.setText("s-need", r.needInstitutions + "곳");
    UI.setText("s-tag", r.uncovered > 0 ? r.needInstitutions + "곳 필요" : "전액 보호");

    var ratio = r.limit > 0 ? (r.perInstitutionRaw / r.limit) * 100 : 100;
    UI.setWidth("s-bar", Math.min(100, ratio));
    UI.setText("s-bar-text", "기관당 " + MPL.fmt(r.perInstitution) + "원 · 한도 대비 " +
      Math.round(ratio) + "%");

    var note;
    if (r.uncovered > 0) {
      note = r.count + "곳에 균등 분산하면 기관당 " + MPL.fmt(r.perInstitution) +
        "원이라 " + MPL.fmt(r.perInstitution - r.limit) + "원씩 한도를 넘습니다. " +
        r.needInstitutions + "곳으로 나누면 전액 보호됩니다.";
    } else {
      note = r.count + "곳에 균등 분산하면 기관당 " + MPL.fmt(r.perInstitution) +
        "원으로 보호 한도 안에 들어옵니다.";
    }
    if (r.total === 0) note = "예치금을 입력하면 보호 금액과 필요한 기관 수를 계산합니다.";
    UI.setText("s-note", note);
  }

  UI.live(["s-total", "s-count"], calc);
})();
