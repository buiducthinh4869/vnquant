/* Language switch shared by every page.
   The <head> of each page sets html[data-lang] before paint, so this file only
   wires the EN/VI buttons and keeps the page title in step. */
(function () {
  "use strict";

  var root = document.documentElement;

  function current() {
    return root.getAttribute("data-lang") === "vi" ? "vi" : "en";
  }

  function apply(lang) {
    root.setAttribute("data-lang", lang);
    root.lang = lang;

    var title = root.getAttribute("data-title-" + lang);
    if (title) document.title = title;

    document.querySelectorAll(".lang-switch button").forEach(function (btn) {
      btn.setAttribute("aria-pressed", String(btn.dataset.lang === lang));
    });

    document.dispatchEvent(new CustomEvent("langchange", { detail: { lang: lang } }));
  }

  document.querySelectorAll(".lang-switch button").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var lang = btn.dataset.lang;
      if (lang === current()) return;
      try { localStorage.setItem("lang", lang); } catch (e) { /* storage blocked: switch still works */ }
      apply(lang);
    });
  });


  /* Atlases menu in the nav bar: click or tap toggles it, Escape and a click
     outside close it; hover opening is done in CSS for mouse users. */
  document.querySelectorAll(".nav-group").forEach(function (g) {
    var btn = g.querySelector(".nav-trigger");
    if (!btn) return;
    function set(open) {
      g.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", String(open));
    }
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      set(!g.classList.contains("open"));
    });
    g.addEventListener("mouseleave", function () { set(false); });
    g.addEventListener("focusout", function (e) {
      if (e.relatedTarget && !g.contains(e.relatedTarget)) set(false);
    });
    g.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && g.classList.contains("open")) { set(false); btn.focus(); }
    });
    document.addEventListener("click", function (e) {
      if (!g.contains(e.target)) set(false);
    });
  });

  apply(current());
})();
