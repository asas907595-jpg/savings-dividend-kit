/* 공통 UI 유틸 — 머니플랜랩 */
(function () {
  "use strict";

  function byId(id) {
    return document.getElementById(id);
  }

  function setText(id, text) {
    var el = byId(id);
    if (el) el.textContent = text;
    return el;
  }

  function setWidth(id, pct) {
    var el = byId(id);
    if (el) el.style.width = Math.max(0, Math.min(100, pct)) + "%";
  }

  function inputValue(id, fallback) {
    var el = byId(id);
    if (!el) return fallback || 0;
    var v = parseFloat(String(el.value).replace(/,/g, ""));
    if (!isFinite(v)) return fallback || 0;
    return v;
  }

  function money(n) {
    return (typeof MPL !== "undefined" ? MPL.fmt(n) : String(n)) + "원";
  }

  function num(n) {
    return typeof MPL !== "undefined" ? MPL.fmt(n) : String(n);
  }

  /* 입력 변경 시 실시간 계산 */
  function live(ids, fn) {
    var run = function () {
      try {
        fn();
      } catch (e) {
        /* 계산 불가 상태는 조용히 무시하고 이전 값을 유지 */
      }
    };
    for (var i = 0; i < ids.length; i++) {
      var el = byId(ids[i]);
      if (!el) continue;
      el.addEventListener("input", run);
      el.addEventListener("change", run);
    }
    if (document.readyState !== "loading") run();
    else document.addEventListener("DOMContentLoaded", run);
    return run;
  }

  /* 상단 메뉴 현재 페이지 표시 */
  function markNav() {
    var path = location.pathname.replace(/\/index\.html$/, "/");
    var links = document.querySelectorAll("[data-nav]");
    for (var i = 0; i < links.length; i++) {
      var key = links[i].getAttribute("data-nav");
      var here = path;
      if (key && here.indexOf(key) !== -1) {
        links[i].setAttribute("aria-current", "page");
      }
    }
  }

  /* 푸터 연도 */
  function year() {
    var els = document.querySelectorAll("[data-year]");
    var y = String(new Date().getFullYear());
    for (var i = 0; i < els.length; i++) els[i].textContent = y;
  }

  /* 숫자 입력: 쉼표 표시 없이 숫자만 유지, 포커스 아웃 시 3자리 콤마 */
  function moneyInputs() {
    var els = document.querySelectorAll("input[data-money]");
    for (var i = 0; i < els.length; i++) {
      (function (el) {
        if (el.type === "number") return;
        el.addEventListener("focus", function () {
          el.value = el.value.replace(/,/g, "");
        });
        el.addEventListener("blur", function () {
          var v = parseFloat(el.value.replace(/,/g, ""));
          if (isFinite(v)) el.value = MPL.fmt(v);
        });
        if (el.value && !/,/.test(el.value)) {
          var v0 = parseFloat(el.value);
          if (isFinite(v0) && v0 >= 10000) el.value = MPL.fmt(v0);
        }
      })(els[i]);
    }
  }

  function init() {
    markNav();
    year();
    moneyInputs();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.UI = {
    byId: byId,
    setText: setText,
    setWidth: setWidth,
    val: inputValue,
    money: money,
    num: num,
    live: live
  };
})();
