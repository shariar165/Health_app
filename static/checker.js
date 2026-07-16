/* Symptom checker page: API call, result rendering, Bangla voice in/out. */
(function () {
  var input = document.getElementById("symptomInput");
  var checkBtn = document.getElementById("checkBtn");
  var clearBtn = document.getElementById("clearBtn");
  var micBtn = document.getElementById("micBtn");
  var micStatus = document.getElementById("micStatus");
  var loading = document.getElementById("loading");
  var resultArea = document.getElementById("resultArea");
  var lastResult = null;

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  var SEV_LABEL = {
    low:    { bn: "সাধারণ", en: "Mild" },
    medium: { bn: "মাঝারি", en: "Moderate" },
    high:   { bn: "গুরুতর", en: "Serious" }
  };

  /* ---------------------------------------------- rendering */
  function render(data) {
    lastResult = data;
    var lang = window.sdaLang ? window.sdaLang() : "bn";
    var html = "";

    if (!data.ok) {
      html = '<div class="card empty"><p>😕 ' +
        esc(lang === "en" ? data.message_en : data.message_bn) + "</p></div>";
      resultArea.innerHTML = html;
      resultArea.hidden = false;
      return;
    }

    if (data.red_flag) {
      var flagNames = data.red_flag_symptoms.map(function (s) {
        return esc(lang === "en" ? s.en : s.bn);
      }).join(", ");
      html += '<div class="alert-danger">🚨 ' +
        (lang === "en"
          ? "WARNING: You reported <u>" + flagNames + "</u> — this can be an emergency. See a doctor or call <b>999</b> IMMEDIATELY. Do not rely on this app."
          : "সতর্কতা: আপনার <u>" + flagNames + "</u> উপসর্গটি জরুরি অবস্থার লক্ষণ হতে পারে। এখনই ডাক্তার দেখান বা <b>৯৯৯</b>-এ কল করুন। শুধু এই অ্যাপের উপর নির্ভর করবেন না।") +
        "</div>";
    }

    var symTags = data.extracted_symptoms.map(function (s) {
      return '<span class="badge">' + esc(lang === "en" ? s.en : s.bn) + "</span>";
    }).join(" ");
    html += '<div class="card"><strong>' +
      (lang === "en" ? "Recognized symptoms:" : "শনাক্তকৃত উপসর্গ:") +
      '</strong><div class="sym-tags">' + symTags + "</div></div>";

    if (!data.results.length) {
      html += '<div class="card empty"><p>' +
        (lang === "en"
          ? "No matching condition found. Please consult a doctor."
          : "মিল রয়েছে এমন কোনো অবস্থা পাওয়া যায়নি। অনুগ্রহ করে ডাক্তার দেখান।") + "</p></div>";
    }

    data.results.forEach(function (r, i) {
      var sev = SEV_LABEL[r.severity] || SEV_LABEL.low;
      var advice = lang === "en" ? r.advice_en : r.advice_bn;
      html += '<div class="card result-card">' +
        '<div class="result-head"><h3>' + (i + 1) + ". " +
          esc(lang === "en" ? r.name_en : r.name_bn) + "</h3>" +
          '<span class="badge badge-sev-' + esc(r.severity) + '">' +
          esc(lang === "en" ? sev.en : sev.bn) + "</span></div>" +
        '<div class="muted small">' +
          (lang === "en" ? "Match confidence" : "মিলের মাত্রা") + ": " + r.confidence + "%</div>" +
        '<div class="confidence-bar"><div class="confidence-fill" style="width:' +
          r.confidence + '%"></div></div>' +
        '<div class="advice-box">💡 ' + esc(advice) + "</div>" +
        '<button class="speak-btn" data-say="' + esc(advice) + '">🔊 ' +
          (lang === "en" ? "Listen" : "শুনুন") + "</button>";

      if (r.medicine_details && r.medicine_details.length) {
        html += '<div class="med-suggest"><p><strong>💊 ' +
          (lang === "en" ? "Common medicines (consult a pharmacist/doctor first):"
                         : "প্রচলিত ওষুধ (আগে ফার্মাসিস্ট/ডাক্তারের পরামর্শ নিন):") +
          '</strong></p><div class="table-wrap"><table><tr><th>' +
          (lang === "en" ? "Brand" : "নাম") + "</th><th>" +
          (lang === "en" ? "Price" : "দাম") + "</th><th>" +
          (lang === "en" ? "Dosage" : "সেবনবিধি") + "</th></tr>";
        r.medicine_details.forEach(function (m) {
          html += "<tr><td><strong>" + esc(m.brand) + "</strong><br><span class='muted small'>" +
            esc(m.generic) + "</span></td><td>৳ " + esc(m.price_bdt) + "</td><td>" +
            esc(m.dosage) + "<br><span class='warning-text small'>⚠️ " +
            esc(lang === "en" ? m.warning_en : m.warning_bn) + "</span></td></tr>";
        });
        html += "</table></div></div>";
      }
      html += "</div>";
    });

    html += '<p class="disclaimer">' +
      (lang === "en"
        ? "⚠️ This is preliminary guidance only, not a diagnosis. Consult a registered doctor before taking any medicine."
        : "⚠️ এটি শুধুমাত্র প্রাথমিক নির্দেশনা, কোনো রোগ নির্ণয় নয়। যেকোনো ওষুধ খাওয়ার আগে রেজিস্টার্ড ডাক্তারের পরামর্শ নিন।") + "</p>";

    resultArea.innerHTML = html;
    resultArea.hidden = false;

    resultArea.querySelectorAll(".speak-btn").forEach(function (b) {
      b.addEventListener("click", function () { speak(b.getAttribute("data-say")); });
    });
  }

  /* ---------------------------------------------- API */
  function check() {
    var text = input.value.trim();
    resultArea.hidden = true;
    loading.hidden = false;
    checkBtn.disabled = true;

    fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symptoms: text })
    })
      .then(function (res) { return res.json(); })
      .then(render)
      .catch(function () {
        render({ ok: false,
          message_bn: "সার্ভারের সাথে সংযোগ করা যায়নি। অ্যাপটি চালু আছে কিনা দেখুন।",
          message_en: "Could not reach the server. Check that the app is running." });
      })
      .finally(function () {
        loading.hidden = true;
        checkBtn.disabled = false;
      });
  }

  checkBtn.addEventListener("click", check);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) check();
  });
  clearBtn.addEventListener("click", function () {
    input.value = "";
    resultArea.hidden = true;
    input.focus();
  });
  document.querySelectorAll(".chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var t = chip.getAttribute("data-text");
      input.value = input.value.trim()
        ? input.value.trim().replace(/,\s*$/, "") + ", " + t
        : t;
      input.focus();
    });
  });

  // re-render results in the newly selected language
  document.addEventListener("sda:langchange", function () {
    if (lastResult && !resultArea.hidden) render(lastResult);
  });

  // deep link: /checker?q=জ্বর pre-fills the box and runs the analysis
  var q = new URLSearchParams(location.search).get("q");
  if (q) {
    input.value = q;
    check();
  }

  /* ---------------------------------------------- voice: speech-to-text */
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    micBtn.style.display = "none"; // graceful degradation
  } else {
    var recognizing = false;
    var rec = new SR();
    rec.lang = "bn-BD";
    rec.interimResults = false;
    rec.maxAlternatives = 1;

    rec.onresult = function (e) {
      var text = e.results[0][0].transcript;
      input.value = input.value.trim()
        ? input.value.trim() + ", " + text
        : text;
      micStatus.hidden = true;
    };
    rec.onerror = function (e) {
      micStatus.hidden = false;
      micStatus.textContent = (window.sdaLang && window.sdaLang() === "en")
        ? "Voice input failed (" + e.error + "). You can type instead."
        : "ভয়েস ইনপুট কাজ করেনি (" + e.error + ")। লিখে চেষ্টা করুন।";
    };
    rec.onend = function () {
      recognizing = false;
      micBtn.classList.remove("listening");
    };

    micBtn.addEventListener("click", function () {
      if (recognizing) { rec.stop(); return; }
      try {
        rec.start();
        recognizing = true;
        micBtn.classList.add("listening");
        micStatus.hidden = false;
        micStatus.textContent = (window.sdaLang && window.sdaLang() === "en")
          ? "🎤 Listening... speak your symptoms in Bangla."
          : "🎤 শুনছি... বাংলায় আপনার উপসর্গ বলুন।";
      } catch (err) { /* start() called twice — ignore */ }
    });
  }

  /* ---------------------------------------------- voice: text-to-speech */
  function speak(text) {
    if (!window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    var u = new SpeechSynthesisUtterance(text);
    var lang = window.sdaLang ? window.sdaLang() : "bn";
    u.lang = lang === "en" ? "en-US" : "bn-BD";
    u.rate = 0.95;
    // prefer an installed Bangla voice when speaking Bangla
    var voices = window.speechSynthesis.getVoices();
    for (var i = 0; i < voices.length; i++) {
      if (voices[i].lang && voices[i].lang.toLowerCase().indexOf(u.lang === "en-US" ? "en" : "bn") === 0) {
        u.voice = voices[i];
        break;
      }
    }
    window.speechSynthesis.speak(u);
  }
})();
