/* vnquant v5 (docs/PLAN_v5.md giai đoạn 2): chế độ so sánh. Ghim tối đa 4 mã (#pin=HPG,FPT) hoặc 3 ngành (#pins=8300,1700);
   trạng thái nằm trong hash và đi theo mọi liên kết nội bộ (index, stock, sector). Thanh ghim ở cuối màn hình, bấm
   So sánh để mở bảng. Số lấy từ data/top_bottom.json, data/scoreboard.json, data/diag.json.
   Trang mã (body.vq-stockpage): thêm câu nhận định sinh từ dữ liệu dưới tiêu đề và nút ghim. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { pin: "Pin to compare", unpin: "Unpin", pinned: "Pinned", cmp: "Compare", hide: "Hide", clear: "Clear",
          full: "At most {n} {k} can be pinned; unpin one first.", stocks: "stocks", sectors: "sectors",
          stock: "Stock", sector: "Sector", month: "Month", quarter: "Quarter", year: "Year", rank: "Rank (month)",
          ic: "IC 2020–22 (month)", ic22: "IC 2022", n: "Ranked stocks", med: "Median estimate, month",
          cal: "Estimates calibrated as on the opening chart.", notr: "not ranked today",
          sv: "Model {m} ranks {s} {r} of {n} at the {h} horizon, with a calibrated estimate of {e} over the market. In 2020–2022, stocks in this rank group beat the market {p} of the time; track record at this horizon: {v}.",
          svn: "{s} is not among the {n} liquid stocks the model ranks today, so it has no estimate.", rm: "Remove {s}", secp: "Sector page: {s} →",
          v_signal: "signal", v_weak: "weak signal", v_none: "no clear difference yet", v_reverse: "wrong direction" },
    vi: { pin: "Ghim để so sánh", unpin: "Bỏ ghim", pinned: "Đã ghim", cmp: "So sánh", hide: "Ẩn", clear: "Xóa hết",
          full: "Chỉ ghim được tối đa {n} {k}; hãy bỏ ghim một mục trước.", stocks: "mã", sectors: "ngành",
          stock: "Mã", sector: "Ngành", month: "Tháng", quarter: "Quý", year: "Năm", rank: "Hạng (tháng)",
          ic: "IC 2020–22 (tháng)", ic22: "IC 2022", n: "Số mã được xếp hạng", med: "Ước lượng trung vị, tháng",
          cal: "Ước lượng đã hiệu chỉnh như ở hình mở đầu.", notr: "không được xếp hạng hôm nay",
          sv: "Mô hình {m} xếp {s} hạng {r}/{n} ở tầm {h}, ước lượng đã hiệu chỉnh {e} so với thị trường. Trong 2020–2022, các mã cùng nhóm hạng vượt thị trường {p} số lần; kết quả ở tầm này: {v}.",
          svn: "{s} không nằm trong {n} mã đủ thanh khoản mô hình xếp hạng hôm nay, nên chưa có ước lượng.", rm: "Bỏ {s}", secp: "Trang ngành: {s} →",
          v_signal: "có tín hiệu", v_weak: "tín hiệu yếu", v_none: "chưa thấy khác biệt", v_reverse: "ngược chiều" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "–" : o[k]; }); };
  var HZN = ["month", "quarter", "year"], MAX = { pin: 4, pins: 3 };
  var TB = null, SB = null, DG = null, open = false, bar = null;

  function list(key) { var v = VQ.hash()[key]; return v ? String(v).split(",").filter(Boolean).slice(0, MAX[key]) : []; }
  function save(key, arr) { var o = {}; o[key] = arr.join(","); VQ.setHash(o); render(); syncButtons(); }
  VQ.pinned = function (key, v) { return list(key).indexOf(v) >= 0; };
  VQ.togglePin = function (key, v) {
    var a = list(key), i = a.indexOf(v);
    if (i >= 0) a.splice(i, 1);
    else if (a.length >= MAX[key]) { flash(fill(t("full"), { n: MAX[key], k: t(key === "pin" ? "stocks" : "sectors") })); return; }
    else a.push(v);
    save(key, a);
  };
  /* a pin button for stock or sector v; kept in sync with the hash */
  VQ.pinButton = function (parent, key, v) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "hs-pill vq-pin-btn"; b.dataset.pinKey = key; b.dataset.pinV = v;
    b.addEventListener("click", function () { VQ.togglePin(key, v); });
    parent.appendChild(b); syncButtons(); return b;
  };
  function syncButtons() {
    document.querySelectorAll(".vq-pin-btn").forEach(function (b) {
      var on = VQ.pinned(b.dataset.pinKey, b.dataset.pinV);
      b.setAttribute("aria-pressed", String(on)); b.textContent = on ? "✓ " + t("pinned") : "+ " + t("pin");
    });
  }
  function flash(msg) { if (!bar) return; var p = bar.querySelector(".vq-pin-msg"); p.textContent = msg; setTimeout(function () { p.textContent = ""; }, 4000); }

  /* ---------------------------------------------------------------- hash follows internal links */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    if (!a) return;
    var href = a.getAttribute("href");
    if (!/^(index|stock|sector)\.html/.test(href)) return;
    var p = list("pin"), q = list("pins");
    if (!p.length && !q.length) return;
    var base = href.split("#")[0], h = href.indexOf("#") >= 0 ? href.slice(href.indexOf("#") + 1) : "";
    var kv = h.split("&").filter(function (x) { return x && !/^pins?=/.test(x); });
    if (p.length) kv.push("pin=" + p.join(","));
    if (q.length) kv.push("pins=" + q.join(","));
    a.setAttribute("href", base + "#" + kv.join("&"));
  }, true);

  /* ---------------------------------------------------------------- data helpers */
  function fac(k) { var c = SB && SB.calib && SB.calib[TB.model]; return c && c[HZN[k]] != null ? c[HZN[k]] : 1; }
  function stockRow(s) { return TB ? TB.stocks.filter(function (o) { return o.s === s; })[0] || null : null; }
  function nk(k) { return TB.stocks.filter(function (o) { return o.r && o.r[k] != null; }).length; }   /* ranked by the default model */
  function est(o, k) { return o && o.m && o.m[k] != null ? o.m[k] / 100 * fac(k) : null; }
  function secName(code) { return VQ.secName ? VQ.secName(code) : code; }
  function secRows(code) {
    var en = VQ.SECTORS && VQ.SECTORS[code] ? VQ.SECTORS[code][0] : null;
    return TB ? TB.stocks.filter(function (o) { return o.sec_en === en; }) : [];
  }
  function beat(r, n, hz) { return VQ.TB && VQ.TB.beat ? VQ.TB.beat(SB, TB.model, hz, r, n) : null; }

  /* ---------------------------------------------------------------- bar and table */
  function el(tag, cls, txt, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; if (parent) parent.appendChild(e); return e; }
  function render() {
    var p = list("pin"), q = list("pins");
    if (!bar) {
      bar = el("div", "vq-pinbar", null, document.body);
      bar.setAttribute("role", "region"); bar.setAttribute("aria-label", t("cmp"));
    }
    bar.hidden = !p.length && !q.length;
    bar.textContent = "";
    if (bar.hidden) return;
    var w = el("div", "wrap", null, bar);
    /* on a phone the closed bar shows only a count, so it stays one row high */
    var narrow = window.innerWidth < 600 && !open;
    el("span", "small", t("pinned") + ":" + (narrow ? " " + (p.length + q.length) : ""), w);
    if (!narrow) {
      p.forEach(function (s) { chip(w, s, "stock.html?s=" + encodeURIComponent(s), "pin"); });
      q.forEach(function (c) { chip(w, secName(c), "sector.html?s=" + encodeURIComponent(c), "pins", c); });
    }
    var bc = el("button", "hs-pill", t(open ? "hide" : "cmp"), w); bc.type = "button"; bc.setAttribute("aria-expanded", String(open));
    bc.addEventListener("click", function () { open = !open; render(); });
    var bx = el("button", "hs-pill", t("clear"), w); bx.type = "button";
    bx.addEventListener("click", function () { open = false; VQ.setHash({ pin: "", pins: "" }); render(); syncButtons(); });
    el("span", "small vq-pin-msg", "", w).setAttribute("aria-live", "polite");
    if (open && TB) table(w, p, q);
  }
  function chip(w, label, href, key, v) {
    var c = el("span", "vq-pin-chip", null, w), a = el("a", null, label, c); a.href = href;
    var x = el("button", null, "×", c); x.type = "button"; x.setAttribute("aria-label", fill(t("rm"), { s: label }));
    x.addEventListener("click", function () { VQ.togglePin(key, v || label); });
  }
  function table(w, p, q) {
    var box = el("div", "vq-pin-tbl", null, w); box.style.flexBasis = "100%";
    var pc = function (x) { return x == null ? "–" : VQ.pct(x, 1); };
    if (p.length) {
      var tb = el("table", "vq-table"), hd = tb.createTHead().insertRow();
      [t("stock"), t("sector"), t("month"), t("quarter"), t("year"), t("rank")].forEach(function (h) { el("th", null, h, hd).scope = "col"; });
      var body = tb.createTBody();
      p.forEach(function (s) {
        var o = stockRow(s), r = body.insertRow(), th = el("th", null, s, r); th.scope = "row";
        r.insertCell().textContent = o ? (VQ.lang() === "vi" ? o.sec_vi : o.sec_en) : t("notr");
        [0, 1, 2].forEach(function (k) { var c = r.insertCell(); c.className = "num"; c.textContent = pc(est(o, k)); });
        var c = r.insertCell(); c.className = "num"; c.textContent = o && o.r && o.r[0] != null ? o.r[0] + "/" + nk(0) : "–";
      });
      var sc = el("div", "vq-scroll", null, box); sc.appendChild(tb); sc.tabIndex = 0;
    }
    if (q.length) {
      var t2 = el("table", "vq-table"), h2 = t2.createTHead().insertRow();
      [t("sector"), t("n"), t("med"), t("ic"), t("ic22")].forEach(function (h) { el("th", null, h, h2).scope = "col"; });
      var b2 = t2.createTBody(), S = (((DG || {}).sectors || {})["fm-0.9"] || {}).month || [];
      q.forEach(function (code) {
        var rows = secRows(code), d = S.filter(function (x) { return x[0] === code; })[0], r = b2.insertRow();
        var th = el("th", null, secName(code), r); th.scope = "row";
        var med = rows.length ? d3.median(rows, function (o) { return est(o, 0); }) : null;
        [String(rows.length), pc(med), d ? VQ.num(d[3], 3) : "–", d && d[4] != null ? VQ.num(d[4], 3) : "–"].forEach(function (v) { var c = r.insertCell(); c.className = "num"; c.textContent = v; });
      });
      var s2 = el("div", "vq-scroll", null, box); s2.appendChild(t2); s2.tabIndex = 0;
    }
    el("p", "small", t("cal"), box);
  }

  /* ---------------------------------------------------------------- stock page: verdict sentence and pin */
  function stockPage() {
    if (!document.body.classList.contains("vq-stockpage")) return;
    var s = VQ.st.s, head = document.querySelector(".at-head.at-top");
    if (!s || !head) return;
    var p = head.querySelector(".vq-st-verdict") || el("p", "hs-take vq-st-verdict", null, head);
    var o = stockRow(s), k = Math.max(0, HZN.indexOf(VQ.st.h)), n = nk(k);
    if (!o || !o.r || o.r[k] == null) p.textContent = fill(t("svn"), { s: s, n: VQ.num(n) });
    else {
      var bt = beat(o.r[k], n, HZN[k]), row = SB && SB.rows[TB.model] ? SB.rows[TB.model][HZN[k]] : null;
      p.textContent = fill(t("sv"), { m: TB.model, s: s, r: o.r[k], n: VQ.num(n), h: t(HZN[k]).toLowerCase(), e: VQ.pct(est(o, k), 1),
        p: bt ? VQ.num(bt.p * 100, 0) + "%" : "–", v: row ? t("v_" + row.verdict) : "–" });
    }
    if (!head.querySelector(".vq-pin-btn")) {
      VQ.pinButton(head, "pin", s);
      var code = o && VQ.SECTORS ? Object.keys(VQ.SECTORS).filter(function (c) { return VQ.SECTORS[c][0] === o.sec_en; })[0] : null;
      if (code) { var a = el("a", "vq-pin-sec", null, head); a.href = "sector.html?s=" + code; a.dataset.code = code; }
    }
    var sl = head.querySelector(".vq-pin-sec"); if (sl) sl.textContent = fill(t("secp"), { s: VQ.secName(sl.dataset.code) });
  }

  function init() {
    Promise.all([VQ.load("data/top_bottom.json"), VQ.load("data/scoreboard.json").catch(function () { return null; }),
                 VQ.dg ? Promise.resolve(VQ.dg) : VQ.load("data/diag.json").catch(function () { return null; })]).then(function (r) {
      TB = r[0]; SB = r[1]; DG = r[2];
      render(); stockPage(); syncButtons();
      VQ.onLang(function () { render(); stockPage(); syncButtons(); });
      VQ.on("state", function (e) { if (e.changed.indexOf("s") >= 0 || e.changed.indexOf("h") >= 0) stockPage(); });
      window.addEventListener("hashchange", function () { render(); syncButtons(); });
    }).catch(function () { render(); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
