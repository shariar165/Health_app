/* Shared: Bangla/English language toggle (persisted in localStorage). */
(function () {
  var KEY = "sda_lang";

  function currentLang() {
    try { return localStorage.getItem(KEY) || "bn"; } catch (e) { return "bn"; }
  }

  function applyLang(lang) {
    document.querySelectorAll("[data-bn]").forEach(function (el) {
      var value = lang === "en" ? el.getAttribute("data-en") : el.getAttribute("data-bn");
      if (value !== null) el.innerHTML = value;
    });
    var btn = document.getElementById("langToggle");
    if (btn) btn.textContent = lang === "en" ? "বাংলা" : "EN";
    document.documentElement.lang = lang;
  }

  window.sdaLang = currentLang;   // used by checker.js when rendering results
  window.sdaApplyLang = applyLang;

  document.addEventListener("DOMContentLoaded", function () {
    applyLang(currentLang());
    var btn = document.getElementById("langToggle");
    if (btn) {
      btn.addEventListener("click", function () {
        var next = currentLang() === "en" ? "bn" : "en";
        try { localStorage.setItem(KEY, next); } catch (e) { /* private mode */ }
        applyLang(next);
        document.dispatchEvent(new CustomEvent("sda:langchange", { detail: next }));
      });
    }
  });
})();
