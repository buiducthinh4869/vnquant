/* vnquant: shared pieces for every page (window.VQ).
   Data loading, language, number format (EN 1,234.5 / VI 1.234,5), colours, tooltip on .at-tip (textContent only). */
(function () {
  "use strict";

  var cache = {};
  var VQ = {};

  VQ.C = { up: "#9a5b2c", down: "#4e6876", none: "#b9b5ac", ink: "#23272b", muted: "#6b6f72", rule: "#e4e1d8",
           groups: { trend: "#2a6fc0", liquidity: "#d9632e", flows: "#179a6c", fundamentals: "#5a4ac4" } };
  VQ.GROUPS = ["trend", "liquidity", "flows", "fundamentals"];
  VQ.HZ = ["month", "quarter", "year"];
  VQ.HZ4 = ["month", "quarter", "year"];   // v5: bỏ tầm tuần khỏi mọi mục
  VQ.MODELS = ["fm-0.9", "struct-1.0"];
  VQ.MC = { "fm-0.9": "#23272b", "struct-1.0": "#d9632e" };   /* model lines: ink and the second group colour */

  var TX = {
    en: { week: "Week", month: "Month", quarter: "Quarter", year: "Year", nextweek: "next week", nextmonth: "next month", nextquarter: "next 3 months", nextyear: "next 12 months",
          trend: "Trend and reversal", liquidity: "Liquidity, size, risk", flows: "Investor flows", fundamentals: "Fundamentals",
          failed: "The data did not load. Try again later.", noclear: "no clear difference yet",
          dev: "Test version. The model settings are not final yet; the numbers are here only to check the page." },
    vi: { week: "Tuần", month: "Tháng", quarter: "Quý", year: "Năm", nextweek: "tuần tới", nextmonth: "tháng tới", nextquarter: "3 tháng tới", nextyear: "12 tháng tới",
          trend: "Xu hướng và đảo chiều", liquidity: "Thanh khoản, quy mô, rủi ro", flows: "Dòng tiền nhà đầu tư", fundamentals: "Cơ bản doanh nghiệp",
          failed: "Chưa tải được dữ liệu. Vui lòng thử lại sau.", noclear: "chưa thấy khác biệt rõ",
          dev: "Bản thử. Cấu hình mô hình chưa chốt; các con số chỉ dùng để kiểm tra trang." }
  };

  /* d3 time axes in the page language (month names) */
  var LOC = {
    en: null,
    vi: { dateTime: "%d/%m/%Y %H:%M", date: "%d/%m/%Y", time: "%H:%M", periods: ["SA", "CH"],
          days: ["Chủ nhật", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy"], shortDays: ["CN", "T2", "T3", "T4", "T5", "T6", "T7"],
          months: ["tháng 1", "tháng 2", "tháng 3", "tháng 4", "tháng 5", "tháng 6", "tháng 7", "tháng 8", "tháng 9", "tháng 10", "tháng 11", "tháng 12"],
          shortMonths: ["Th1", "Th2", "Th3", "Th4", "Th5", "Th6", "Th7", "Th8", "Th9", "Th10", "Th11", "Th12"] }
  };
  var EN_LOC = { dateTime: "%x, %X", date: "%-m/%-d/%Y", time: "%-I:%M:%S %p", periods: ["AM", "PM"],
    days: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], shortDays: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    months: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    shortMonths: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] };
  VQ.applyLocale = function () { if (window.d3 && d3.timeFormatDefaultLocale) d3.timeFormatDefaultLocale(VQ.lang() === "vi" ? LOC.vi : EN_LOC); };
  document.addEventListener("langchange", function () { VQ.applyLocale(); });
  VQ.lang = function () { return document.documentElement.getAttribute("data-lang") === "vi" ? "vi" : "en"; };
  VQ.tx = function (table, key) { var l = VQ.lang(); return (table[l] && table[l][key]) || (table.en && table.en[key]) || key; };
  VQ.t = function (key) { return VQ.tx(TX, key); };
  VQ.onLang = function (fn) { document.addEventListener("langchange", fn); };

  VQ.load = function (path) {
    if (!cache[path]) {
      cache[path] = fetch(path, { cache: "no-cache" }).then(function (r) {
        if (!r.ok) throw new Error(path + " " + r.status);
        return r.json();
      });
    }
    return cache[path];
  };

  /* numbers: EN 1,234.5, VI 1.234,5; minus sign U+2212 */
  VQ.num = function (x, d) {
    if (x === null || x === undefined || !isFinite(x)) return "–";
    var s = Math.abs(x).toFixed(d === undefined ? 0 : d), parts = s.split(".");
    var vi = VQ.lang() === "vi";
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, vi ? "." : ",");
    s = parts.join(vi ? "," : ".");
    return (x < 0 && Number(s.replace(/[.,]/g, "")) !== 0 ? "−" : "") + s;
  };
  /* a share as a signed percent: +1.2% / −0.4% */
  VQ.pct = function (x, d, sign) {
    if (x === null || x === undefined || !isFinite(x)) return "–";
    var v = x * 100, s = VQ.num(v, d === undefined ? 1 : d);
    if (sign !== false && v > 0 && s.replace(/[0.,]/g, "") !== "") s = "+" + s;
    return s + "%";
  };
  /* percent ticks formatted by the tick step, so rounding never repeats a label */
  VQ.pctTicks = function (scale, n) {
    var t = scale.ticks(n || 5), step = t.length > 1 ? Math.abs(t[1] - t[0]) : 0.01;
    var d = Math.max(0, Math.ceil(-Math.log10(step * 100) + 1e-9));
    return { ticks: t, fmt: function (v) { return VQ.pct(v, d, true); } };
  };
  VQ.date = function (iso) {
    if (!iso) return "–";
    var p = iso.split("-");
    if (VQ.lang() === "vi") return p[2] + "/" + p[1] + "/" + p[0];
    var m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+p[1] - 1];
    return +p[2] + " " + m + " " + p[0];
  };
  VQ.name = function (r) {
    if (VQ.lang() === "vi") return r.name_vi || r.name_en || r.symbol;
    return r.name_en || r.name_vi || r.symbol;
  };
  VQ.sector = function (r) { return VQ.lang() === "vi" ? (r.sector_vi || "") : (r.sector_en || ""); };

  /* a value gets its colour only if the result passed its gate; otherwise grey */
  VQ.col = function (v, pass) { return !pass ? VQ.C.none : (v >= 0 ? VQ.C.up : VQ.C.down); };

  /* tooltip: one shared .at-tip, filled with textContent */
  var tip;
  VQ.tip = function (evt, head, rows) {
    if (!tip) {
      tip = document.createElement("div");
      tip.className = "at-tip";
      tip.setAttribute("role", "status");
      tip.hidden = true;
      document.body.appendChild(tip);
    }
    tip.textContent = "";
    var h = document.createElement("div");
    h.className = "at-tip-h";
    h.textContent = head;
    tip.appendChild(h);
    (rows || []).forEach(function (r) {
      var d = document.createElement("div");
      if (r.muted) d.className = "at-tip-m";
      d.textContent = r.text;
      tip.appendChild(d);
    });
    tip.hidden = false;
    var x = evt.clientX, y = evt.clientY;
    if (x === undefined || (x === 0 && y === 0)) {
      var b = evt.target.getBoundingClientRect();
      x = b.left + b.width / 2; y = b.top;
    }
    var w = tip.offsetWidth, ht = tip.offsetHeight;
    var left = Math.min(Math.max(8, x + 14), window.innerWidth - w - 8);
    var top = y + 16 + ht > window.innerHeight ? y - ht - 12 : y + 16;
    tip.style.left = left + "px";
    tip.style.top = Math.max(8, top) + "px";
  };
  VQ.untip = function () { if (tip) tip.hidden = true; };
  window.addEventListener("scroll", function () {
    var a = document.activeElement;
    if (!(a && a.closest && a.closest("svg"))) VQ.untip();   /* keep the tip of a focused mark while Tab scrolls */
  }, { passive: true });

  VQ.fail = function (fig, err) {
    fig.classList.add("hs-failed");
    var p = fig.querySelector(".hs-fail");
    if (p) p.textContent = VQ.t("failed");
    if (window.console && err) console.warn(err);
  };

  VQ.reduced = function () { return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches; };

  /* hash state: #h=month&s=HPG (replaceState, never a new history entry) */
  VQ.hash = function () {
    var o = {};
    location.hash.replace(/^#/, "").split("&").forEach(function (kv) {
      var p = kv.split("=");
      if (p[0]) o[p[0]] = decodeURIComponent(p[1] || "");
    });
    return o;
  };
  /* setHash(patch): merges into the current hash; an empty value removes the key. Keys of every section live together. */
  VQ.setHash = function (o) {
    var cur = VQ.hash();
    Object.keys(o).forEach(function (k) { cur[k] = o[k]; });
    var s = Object.keys(cur).filter(function (k) { return cur[k]; }).map(function (k) { return k + "=" + encodeURIComponent(cur[k]); }).join("&");
    history.replaceState(null, "", s ? "#" + s : location.pathname + location.search);
  };

  /* events between sections, as in the housing atlas (state, hover-stock): VQ.on(name, fn(detail)), VQ.emit(name, detail) */
  VQ.on = function (name, fn) { document.addEventListener("vq-" + name, function (e) { fn(e.detail || {}); }); };
  VQ.emit = function (name, d) { document.dispatchEvent(new CustomEvent("vq-" + name, { detail: d || {} })); };

  /* ICB level-2 sectors (code from the source's symbol list); the hash carries the English name as a slug: sec=Real-Estate */
  VQ.SECTORS = { "0500": ["Oil & Gas", "Dầu khí"], "1300": ["Chemicals", "Hóa chất"], "1700": ["Basic Resources", "Tài nguyên cơ bản"],
    "2300": ["Construction & Materials", "Xây dựng và vật liệu"], "2700": ["Industrial Goods & Services", "Hàng và dịch vụ công nghiệp"],
    "3300": ["Automobiles & Parts", "Ô tô và phụ tùng"], "3500": ["Food & Beverage", "Thực phẩm và đồ uống"],
    "3700": ["Personal & Household Goods", "Hàng cá nhân và gia dụng"], "4500": ["Health Care", "Y tế"], "5300": ["Retail", "Bán lẻ"],
    "5500": ["Media", "Truyền thông"], "5700": ["Travel & Leisure", "Du lịch và giải trí"], "6500": ["Telecommunications", "Viễn thông"],
    "7500": ["Utilities", "Điện, nước, khí đốt"], "8300": ["Banks", "Ngân hàng"], "8500": ["Insurance", "Bảo hiểm"],
    "8600": ["Real Estate", "Bất động sản"], "8700": ["Financial Services", "Dịch vụ tài chính"], "9500": ["Technology", "Công nghệ thông tin"] };
  VQ.secName = function (code) { var s = VQ.SECTORS[code]; return s ? s[VQ.lang() === "vi" ? 1 : 0] : ""; };
  function slug(code) { return VQ.SECTORS[code] ? VQ.SECTORS[code][0].replace(/ & /g, "-").replace(/[ ,]+/g, "-") : ""; }
  function unslug(v) { return Object.keys(VQ.SECTORS).filter(function (c) { return slug(c).toLowerCase() === String(v || "").toLowerCase(); })[0] || ""; }

  /* page state: horizon h, stock s, sector sec (ICB code). VQ.set(patch) writes the hash (replaceState) and emits "state"
     with the changed keys; every section listens and redraws. */
  var ST = VQ.st = { h: "month", s: "", sec: "", m: "" };
  (function () {
    var o = VQ.hash(), q = new URLSearchParams(location.search);
    if (VQ.HZ.indexOf(o.h) >= 0) ST.h = o.h;
    if (!o.s && q.get("s")) o.s = q.get("s");
    if (VQ.MODELS.indexOf(o.m) >= 0) ST.m = o.m;
    if (o.s) ST.s = o.s.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 10);
    ST.sec = unslug(o.sec);
  })();
  VQ.set = function (patch) {
    var ch = [];
    Object.keys(patch).forEach(function (k) { if (k in ST && ST[k] !== (patch[k] || (k === "h" ? "month" : ""))) { ST[k] = patch[k] || (k === "h" ? "month" : ""); ch.push(k); } });
    if (!ch.length) return;
    VQ.setHash({ h: ST.h === "month" ? "" : ST.h, s: document.getElementById("stock") && !document.body.classList.contains("vq-stockpage") ? ST.s : "",
                 sec: slug(ST.sec), m: ST.m });
    if (document.body.classList.contains("vq-stockpage") && ch.indexOf("s") >= 0)
      history.replaceState(null, "", "?s=" + encodeURIComponent(ST.s) + location.hash);
    VQ.emit("state", { changed: ch });
  };
  VQ.hoverStock = function (s) { VQ.emit("hover-stock", { s: s || "" }); };
  /* open a stock in section 4 and bring it into view */
  VQ.goStock = function (s) {
    var sec = document.getElementById("stock");
    if (!sec) { location.href = "stock.html?s=" + encodeURIComponent(s); return; }
    VQ.set({ s: s });
    if (sec) sec.scrollIntoView({ behavior: VQ.reduced() ? "auto" : "smooth", block: "start" });
  };

  /* lazy mount: run fn once the element comes within margin of the screen */
  VQ.lazy = function (e, fn, margin) {
    if (!e) return;
    if (!("IntersectionObserver" in window)) { fn(); return; }
    var done = false, run = function () { if (!done) { done = true; io.disconnect(); fn(); } };
    var io = new IntersectionObserver(function (es) {
      if (es.some(function (x) { return x.isIntersecting; })) run();
    }, { rootMargin: margin || "400px" });
    io.observe(e);
    /* mount everything once the page is idle, so a full-page capture or print is never blank */
    /* not for a figure inside a closed details block: it has no width yet, and opening the block makes it intersect */
    window.addEventListener("load", function () { setTimeout(function () { if (e.getClientRects().length) run(); }, 2500); });
    window.addEventListener("beforeprint", run);
  };

  /* text width (Be Vietnam Pro) and label placement, as H.textW and H.place of the housing atlas */
  var tcv, tcache = {};
  VQ.textW = function (s, px) {
    var font = (px || 12) + 'px "Be Vietnam Pro", system-ui, sans-serif', k = font + "|" + s;
    if (tcache[k] != null) return tcache[k];
    var w;
    try { if (!tcv) tcv = document.createElement("canvas").getContext("2d"); tcv.font = font; w = tcv.measureText(s).width; }
    catch (e) { w = s.length * (px || 12) * 0.56; }
    if (!document.fonts || !document.fonts.check || document.fonts.check(font)) tcache[k] = w;
    return w;
  };
  /* place(items, box): items [{x, y, w, h, pr, r?, block?}]; highest pr first; each label tries right, left, above, below
     of its anchor and is kept only inside box {w, h} and clear of earlier labels and blockers. Returns kept items with lx, ly. */
  VQ.place = function (items, box) {
    var PAD = 2, blocks = [], placed = [], kept = [];
    items.forEach(function (it) { if (it.block) blocks.push({ x: it.x - it.w / 2, y: it.y - it.h / 2, w: it.w, h: it.h }); });
    function hit(a, b) { return a.x < b.x + b.w + PAD && b.x < a.x + a.w + PAD && a.y < b.y + b.h + PAD && b.y < a.y + a.h + PAD; }
    items.map(function (it, i) { return { it: it, i: i }; }).filter(function (o) { return !o.it.block; })
      .sort(function (a, b) { return (b.it.pr || 0) - (a.it.pr || 0) || a.i - b.i; })
      .forEach(function (o) {
        var it = o.it, d = 6 + (it.r || 0), w = it.w, h = it.h;
        var c = [["right", it.x + d, it.y - h / 2], ["left", it.x - d - w, it.y - h / 2], ["above", it.x - w / 2, it.y - d - h], ["below", it.x - w / 2, it.y + d]];
        for (var k = 0; k < c.length; k++) {
          var r = { x: c[k][1], y: c[k][2], w: w, h: h };
          if (r.x < 0 || r.y < 0 || r.x + w > box.w || r.y + h > box.h) continue;
          if (blocks.some(function (b) { return hit(r, b); }) || placed.some(function (b) { return hit(r, b); })) continue;
          it.lx = r.x; it.ly = r.y; it.side = c[k][0]; placed.push(r); kept.push(it); return;
        }
      });
    return kept;
  };

  /* time controls, as the storm and housing atlases: Play / Pause / Resume, one step back or on, back to now, seconds per
     step, From / to. o: {n(), label(i), now: text of the "back" button, step: [en, vi] unit, show(i | null, ms), speed}.
     show(null) = the current forecast. Tween length = 45% of a step, at most 1.6 s (0.7 s for a single step); none under
     reduced motion. Returns {reset(), stop(), at()}. */
  var PTX = {
    en: { play: "Play", pause: "Pause", resume: "Resume", again: "Play again", speed: "Seconds per step", from: "From", to: "to" },
    vi: { play: "Chạy", pause: "Tạm dừng", resume: "Tiếp tục", again: "Chạy lại", speed: "Giây mỗi bước", from: "Từ", to: "đến" }
  };
  var pid = 0;
  VQ.player = function (fig, o) {
    var mk = function (t, c) { var e = document.createElement(t); if (c) e.className = c; return e; };
    var st = { i: null, a: 0, b: 0, timer: null, ended: false }, id = "vq-p" + (++pid);
    var bar = mk("div", "ao-bar hs-tbar"), play = mk("button", "se-btn"), prev = mk("button", "se-btn ao-step"),
      next = mk("button", "se-btn ao-step"), back = mk("button", "se-btn ao-step");
    [play, prev, next, back].forEach(function (b) { b.type = "button"; bar.appendChild(b); });
    var bar2 = mk("div", "ao-bar hs-tbar"), sp = mk("span", "ao-speed"), sl = mk("label"), rng = mk("input"), out = mk("output");
    rng.type = "range"; rng.min = 1; rng.max = 10; rng.step = 1; rng.value = (o.speed || 2); rng.id = id + "s"; sl.htmlFor = rng.id;
    sp.appendChild(sl); sp.appendChild(rng); sp.appendChild(out);
    var rg = mk("span", "ao-range"), l0 = mk("label"), l1 = mk("label"), s0 = mk("select", "sg-select sg-y"), s1 = mk("select", "sg-select sg-y");
    s0.id = id + "f"; s1.id = id + "t"; l0.htmlFor = s0.id; l1.htmlFor = s1.id;
    [l0, s0, l1, s1].forEach(function (e) { rg.appendChild(e); });
    bar2.appendChild(sp); bar2.appendChild(rg);
    var plot = o.before || fig.querySelector(".hs-plot");
    plot.parentNode.insertBefore(bar, plot); plot.parentNode.insertBefore(bar2, plot);
    var t = function (k) { return VQ.tx(PTX, k); };
    function labels() {
      play.textContent = st.timer ? t("pause") : st.ended ? t("again") : st.i != null ? t("resume") : t("play");
      play.setAttribute("aria-pressed", String(!!st.timer));
      var u = o.step[VQ.lang() === "vi" ? 1 : 0];
      prev.textContent = "◀ 1 " + u; next.textContent = "1 " + u + " ▶";
      back.textContent = o.now(); back.hidden = st.i == null && !st.timer;
      sl.textContent = t("speed"); out.textContent = rng.value + " s";
      l0.textContent = t("from"); l1.textContent = t("to");
    }
    function show(ms) { o.show(st.i, VQ.reduced() ? 0 : ms); labels(); }
    function opts() {
      var n = o.n();
      [s0, s1].forEach(function (s) { s.textContent = ""; for (var i = 0; i < n; i++) { var e = mk("option"); e.value = i; e.textContent = o.label(i); s.appendChild(e); } });
      s0.value = st.a; s1.value = st.b;
    }
    function stop() { if (st.timer) { clearTimeout(st.timer); st.timer = null; } }
    function tick() {
      if (st.i == null || st.i >= st.b) { stop(); st.ended = true; labels(); return; }
      st.i += 1; show(Math.min(1600, rng.value * 450));
      st.timer = setTimeout(tick, rng.value * 1000);
    }
    play.addEventListener("click", function () {
      if (st.timer) { stop(); labels(); return; }
      if (st.ended || st.i == null || st.i < st.a || st.i > st.b) st.i = st.a;
      st.ended = false; st.timer = setTimeout(tick, rng.value * 1000); show(700);
    });
    function step(d) {
      stop(); st.ended = false;
      var i = st.i == null ? (d > 0 ? st.a - 1 : st.b + 1) : st.i;
      st.i = Math.max(st.a, Math.min(st.b, i + d)); show(700);
    }
    prev.addEventListener("click", function () { step(-1); });
    next.addEventListener("click", function () { step(1); });
    back.addEventListener("click", function () { stop(); st.ended = false; st.i = null; show(700); });
    rng.addEventListener("input", function () { out.textContent = rng.value + " s"; });
    s0.addEventListener("change", function () { st.a = +s0.value; if (st.b < st.a) { st.b = st.a; s1.value = st.b; } stop(); st.ended = false; st.i = st.a; show(700); });
    s1.addEventListener("change", function () { st.b = +s1.value; if (st.a > st.b) { st.a = st.b; s0.value = st.a; } stop(); st.ended = false; st.i = st.b; show(700); });
    document.addEventListener("visibilitychange", function () { if (document.hidden && st.timer) { stop(); labels(); } });
    VQ.onLang(function () { var a = st.a, b = st.b; opts(); s0.value = a; s1.value = b; labels(); });
    function reset() { stop(); st.ended = false; st.i = null; st.a = 0; st.b = Math.max(0, o.n() - 1); opts(); labels(); }
    reset();
    if (o.start != null && o.start >= 0) { st.i = o.start; labels(); }
    return { reset: reset, stop: function () { stop(); labels(); }, at: function () { return st.i; }, bars: [bar, bar2] };
  };

  /* horizon pills: <div class="hs-bar" data-hz-pills></div> */
  VQ.pills = function (box, cur, onPick, list) {
    box.textContent = "";
    box.setAttribute("role", "group");
    (list || VQ.HZ).forEach(function (h) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "hs-pill";
      b.dataset.hz = h;
      b.setAttribute("aria-pressed", String(h === cur));
      b.textContent = VQ.t(h);
      b.addEventListener("click", function () { onPick(h); });
      box.appendChild(b);
    });
  };

  /* row height of a chart with clickable or hoverable rows: at least 44 px on touch screens */
  VQ.rowH = function (rh) {
    var touch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;
    return touch ? Math.max(44, rh) : Math.max(28, rh);
  };

  /* a chart's width: the figure's own box */
  VQ.width = function (el) { return Math.max(280, Math.floor(el.getBoundingClientRect().width)); };

  /* status line under the page title on every page while the model is not final (meta.status != "live") */
  function status() {
    VQ.load("data/meta.json").then(function (m) {
      var st = document.querySelector(".vq-devnote");
      if (!st) {
        var meta = document.querySelector(".hs-meta"), at = document.querySelector(".page-lede") || document.querySelector("h1.page-title");
        if (!meta && !at) return;
        st = document.createElement("p"); st.className = "vq-devnote";
        if (meta) meta.appendChild(st); else at.insertAdjacentElement("afterend", st);
      }
      st.textContent = m && m.status !== "live" ? VQ.t("dev") : "";
    }).catch(function () {});
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", status); else status();
  VQ.onLang(status);

  window.VQ = VQ;
  VQ.applyLocale();
})();
