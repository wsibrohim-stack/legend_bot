(function () {
  "use strict";

  // ---- Qo'llab-quvvatlash bloki -------------------------------------------
  // Telegram tugmasi bosilganda avval rasmiy bot ochiladi (havola o'zi yangi
  // oynada ochadi), shundan so'ng saytda ishlab chiqaruvchi bilan bog'lanish
  // havolasi (@cs_legenda) ko'rinadi. Tanlov brauzerda eslab qolinadi.
  function initSupport() {
    var btn = document.getElementById("tg-support");
    var dev = document.getElementById("dev-contact");
    if (!btn || !dev) return;

    var STORAGE_KEY = "mb_support_clicked";

    function reveal() {
      if (!dev.hidden) return;
      dev.hidden = false;
      dev.classList.add("is-visible");
    }

    try {
      if (window.localStorage.getItem(STORAGE_KEY) === "1") reveal();
    } catch (e) {
      // localStorage o'chirilgan bo'lsa ham tugma ishlashda davom etadi.
    }

    btn.addEventListener("click", function () {
      try {
        window.localStorage.setItem(STORAGE_KEY, "1");
      } catch (e) {
        // E'tiborsiz qoldiramiz.
      }
      reveal();
    });
  }

  // ---- Sertifikat kodi maydoni --------------------------------------------
  var PREFIX = "MB";
  var BODY_LEN = 10;
  var MESSAGES = {
    uz: function (n) { return n + " ta harf kerak"; },
    ru: function (n) { return "Не хватает символов: " + n; },
    en: function (n) { return n + (n === 1 ? " character needed" : " characters needed"); }
  };

  function initCodeForm() {
    var input = document.getElementById("code");
    if (!input) return;

    var form = input.form;
    var errorEl = document.getElementById("code-error");
    var hintEl = document.getElementById("code-hint");
    if (!form || !errorEl) return;

    var LANG = (document.documentElement.lang || "uz").toLowerCase();
    var missingMessage = MESSAGES[LANG] || MESSAGES.uz;

    // Faqat harf va raqamlarni qoldiradi, hammasini katta harfga o'giradi.
    function onlyCode(value) {
      return String(value || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
    }

    // MB-XXXXX-XXXXX ko'rinishiga keltiradi.
    function groupBody(body) {
      body = body.slice(0, BODY_LEN);
      if (!body) return "MB-";
      var out = "MB-" + body.slice(0, 5);
      if (body.length > BODY_LEN - 5) {
        out += "-" + body.slice(5);
      }
      return out;
    }

    function formatValue(value, deleting) {
      var raw = onlyCode(value);
      if (!raw) return "";
      if (raw === "M") return "M";

      var body;
      if (raw.slice(0, 2) === PREFIX) {
        body = raw.slice(2);
      } else {
        body = raw;
      }

      if (!body) {
        // "MB" deb yozilganda yoki "MB-" dan backspace bosilganda.
        if (deleting && String(value).indexOf("-") === -1) return "";
        return "MB-";
      }
      return groupBody(body);
    }

    function bodyLength() {
      var raw = onlyCode(input.value);
      if (!raw || raw === "M") return 0;
      if (raw.slice(0, 2) === PREFIX) return raw.length - 2;
      return raw.length;
    }

    function missingCount() {
      var len = bodyLength();
      if (len > BODY_LEN) len = BODY_LEN;
      return BODY_LEN - len;
    }

    function setCaretToEnd() {
      try {
        var end = input.value.length;
        input.setSelectionRange(end, end);
      } catch (e) {
        // Ba'zi eski brauzerlarda selection API bo'lmasligi mumkin.
      }
    }

    function showError(missing) {
      errorEl.textContent = missingMessage(missing);
      errorEl.hidden = false;
      input.classList.add("input-error");
      input.setAttribute("aria-invalid", "true");
      form.classList.add("has-error");
      if (hintEl) hintEl.hidden = true;
    }

    function hideError() {
      errorEl.hidden = true;
      errorEl.textContent = "";
      input.classList.remove("input-error");
      input.removeAttribute("aria-invalid");
      form.classList.remove("has-error");
      if (hintEl) hintEl.hidden = false;
    }

    function refreshError() {
      if (!form.classList.contains("has-error")) return;
      var missing = missingCount();
      if (missing > 0) {
        showError(missing);
      } else {
        hideError();
      }
    }

    input.addEventListener("input", function (event) {
      var deleting = !!(event && event.inputType && event.inputType.indexOf("delete") === 0);
      var next = formatValue(input.value, deleting);
      if (input.value !== next) {
        input.value = next;
      }
      setCaretToEnd();
      refreshError();
    });

    form.addEventListener("submit", function (event) {
      if (onlyCode(input.value) === "M") {
        input.value = "MB-";
      } else {
        input.value = formatValue(input.value, false);
      }

      var missing = missingCount();
      if (missing > 0) {
        event.preventDefault();
        showError(missing);
        input.focus();
        setCaretToEnd();
        return;
      }

      hideError();
    });

    // Serverdan qizil (xato) holatda kelgan bo'lsa, xabarni darhol ko'rsatamiz.
    if (form.classList.contains("has-error")) {
      refreshError();
    }
  }

  // ---- Kunduzgi / tungi rejim ---------------------------------------------
  // Sahifa <head> dagi kichik skript mavzuni oldindan o'rnatadi (FOUC yo'q).
  // Bu yerda tugmalar bosilganda mavzu almashtiriladi va localStorage'da
  // saqlanadi; data-label-* atributlari orqali tugma nomi ham yangilanadi.
  function initTheme() {
    var root = document.documentElement;
    var toggles = document.querySelectorAll("[data-theme-toggle]");
    if (!toggles.length) return;

    var STORAGE_KEY = "mb_theme";

    function currentTheme() {
      return root.getAttribute("data-theme") === "light" ? "light" : "dark";
    }

    function syncButtons(theme) {
      var attr = theme === "dark" ? "data-label-light" : "data-label-dark";
      for (var i = 0; i < toggles.length; i++) {
        var label = toggles[i].getAttribute(attr) || "";
        if (label) {
          toggles[i].setAttribute("aria-label", label);
          toggles[i].setAttribute("title", label);
        }
      }
    }

    function apply(theme) {
      root.setAttribute("data-theme", theme);
      var meta = document.querySelector('meta[name="theme-color"]');
      if (meta) {
        meta.setAttribute("content", theme === "light" ? "#e9f1ff" : "#05132d");
      }
      syncButtons(theme);
    }

    syncButtons(currentTheme());

    for (var i = 0; i < toggles.length; i++) {
      toggles[i].addEventListener("click", function () {
        var next = currentTheme() === "light" ? "dark" : "light";
        apply(next);
        try {
          window.localStorage.setItem(STORAGE_KEY, next);
        } catch (e) {
          // localStorage o'chirilgan bo'lsa ham rejim shu sahifada ishlaydi.
        }
      });
    }
  }

  initSupport();
  initTheme();
  if (document.getElementById("code")) {
    initCodeForm();
  }
})();
