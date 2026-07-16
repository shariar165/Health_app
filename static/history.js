/* History page: delete single entry / clear all. */
(function () {
  document.querySelectorAll(".history-card .del-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var card = btn.closest(".history-card");
      var id = card.getAttribute("data-id");
      fetch("/api/history/" + id, { method: "DELETE" })
        .then(function (res) { return res.json(); })
        .then(function (data) {
          if (data.ok) card.remove();
        })
        .catch(function () { /* server unreachable — keep the card */ });
    });
  });

  var clearAll = document.getElementById("clearAllBtn");
  if (clearAll) {
    clearAll.addEventListener("click", function () {
      var lang = window.sdaLang ? window.sdaLang() : "bn";
      var msg = lang === "en"
        ? "Delete ALL history? This cannot be undone."
        : "সব ইতিহাস মুছে ফেলবেন? এটি আর ফেরত আসবে না।";
      if (!confirm(msg)) return;
      fetch("/api/history/clear", { method: "POST" })
        .then(function (res) { return res.json(); })
        .then(function (data) { if (data.ok) location.reload(); })
        .catch(function () {});
    });
  }
})();
