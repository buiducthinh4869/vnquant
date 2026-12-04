/* vnquant screener: one row per listed stock that traded in the last 20 sessions, with valuation, profitability,
   trading and flow numbers, in a details block of section 1 (mounted when opened). Data: data/screener.json (columns + rows).
   Sort, filter, column sets in the table; the sector is page state (VQ.st.sec); a row opens the stock in section 4. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { overview: "Overview", value: "Valuation and profitability", flows: "Liquidity and flows",
          all: "All", allSec: "All sectors", allBoard: "All exchanges", more: "Show {k} more", qph: "Code or name",
          take: "{n} stocks shown, with median P/E {pe} and median ROE {roe}.", takeNone: "No stock matches these filters.",
          gate: "The month forecast has not yet shown a clear difference between stocks, so it is grey: {nc}.",
          src: "Computed from Vietcap data at {d}. Values in VND billion.",
          symbol: "Code", name: "Name", sector: "Sector", mu: "Forecast, month", pe: "P/E", pb: "P/B", roe: "ROE", roa: "ROA",
          margin: "Net margin", rev_g: "Revenue growth", ni_g: "Profit growth", cap: "Market cap", adv20: "Trading value",
          room_left: "Foreign room left", foreign_own: "Foreign ownership", fnet20: "Foreign net, 20 sessions",
          pnet20: "Broker net, 20 sessions", rankOf: "rank {r}", open: "Open {s}" },
    vi: { overview: "Tổng quan", value: "Định giá và sinh lời", flows: "Thanh khoản và dòng tiền",
          all: "Tất cả", allSec: "Mọi ngành", allBoard: "Mọi sàn", more: "Xem thêm {k} mã", qph: "Mã hoặc tên",
          take: "Đang hiện {n} mã, P/E trung vị {pe} và ROE trung vị {roe}.", takeNone: "Không có mã nào khớp bộ lọc.",
          gate: "Dự báo tháng chưa cho thấy khác biệt rõ giữa các mã, nên để màu xám: {nc}.",
          src: "Tính từ dữ liệu Vietcap ngày {d}. Đơn vị giá trị: tỷ đồng.",
          symbol: "Mã", name: "Tên", sector: "Ngành", mu: "Dự báo tháng", pe: "P/E", pb: "P/B", roe: "ROE", roa: "ROA",
          margin: "Biên lợi nhuận", rev_g: "Tăng trưởng doanh thu", ni_g: "Tăng trưởng lợi nhuận", cap: "Vốn hóa", adv20: "Giá trị giao dịch",
          room_left: "Room ngoại còn lại", foreign_own: "Sở hữu nước ngoài", fnet20: "Khối ngoại ròng 20 phiên",
          pnet20: "Tự doanh ròng 20 phiên", rankOf: "hạng {r}", open: "Mở {s}" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] !== undefined ? o[k] : ""; }); };

  var VIEWS = {
    overview: ["sector", "mu", "pe", "pb", "roe", "cap", "adv20"],
    value: ["pe", "pb", "roe", "roa", "margin", "rev_g", "ni_g"],
    flows: ["cap", "adv20", "room_left", "foreign_own", "fnet20", "pnet20"]
  };
  var BOARDS = [["HSX", "HOSE"], ["HNX", "HNX"], ["UPCOM", "UPCoM"]];
  var PAGE = 50;
  var bn = function (v, sign) {
    if (v === null || v === undefined || !isFinite(v)) return "–";
    var b = v / 1e9, d = Math.abs(b) < 10 ? 1 : 0, s = VQ.num(b, d);
    return sign && b > 0 && s.replace(/[0.,]/g, "") !== "" ? "+" + s : s;
  };
  /* how each column is read, shown and sorted */
  var FMT = {
    mu: function (r) { return VQ.pct(r.mu_month, 1); },
    pe: function (r) { return VQ.num(r.pe, 1); }, pb: function (r) { return VQ.num(r.pb, 1); },
    roe: function (r) { return VQ.pct(r.roe, 1, false); }, roa: function (r) { return VQ.pct(r.roa, 1, false); },
    margin: function (r) { return VQ.pct(r.margin, 1, false); },
    rev_g: function (r) { return VQ.pct(r.rev_g, 1); }, ni_g: function (r) { return VQ.pct(r.ni_g, 1); },
    cap: function (r) { return bn(r.cap); }, adv20: function (r) { return bn(r.adv20); },
    room_left: function (r) { return VQ.pct(r.room_left, 1, false); }, foreign_own: function (r) { return VQ.pct(r.foreign_own, 1, false); },
    fnet20: function (r) { return bn(r.fnet20, true); }, pnet20: function (r) { return bn(r.pnet20, true); }
  };
  var KEY = { mu: "mu_month" };
  var val = function (r, c) {
    if (c === "symbol") return r.symbol;
    if (c === "name") return VQ.name(r) || "";
    if (c === "sector") return secName(r.sector);
    var v = r[KEY[c] || c];
    return v === null || v === undefined || !isFinite(v) ? null : v;
  };

  var fig = document.querySelector('[data-vq="screen"]');
  var el = {
    pills: fig.querySelector("[data-view-pills]"), q: fig.querySelector("[data-q]"), sector: fig.querySelector("[data-sector]"),
    board: fig.querySelector("[data-board]"), ranked: fig.querySelector("[data-ranked]"), take: fig.querySelector(".hs-take"),
    thead: fig.querySelector("thead"), tbody: fig.querySelector("tbody"), more: fig.querySelector("[data-more]"), src: fig.querySelector(".hs-src")
  };
  var data, rows = [], shown = PAGE;
  var st = { view: "overview", sort: "cap", dir: "desc", sector: "", board: "", q: "", ranked: "" };

  var secName = function (code) {
    if (!code || !data.sectors[code]) return "";
    return data.sectors[code][VQ.lang()] || data.sectors[code].en;
  };
  var pass = function () { return data.grade_month === "A" || data.grade_month === "B"; };
  /* accent-insensitive match (đ → d) */
  var fold = function (s) { return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase(); };

  function save() {   /* only the sector is page state (VQ.st.sec, shared with sections 1 to 3); the rest stays in the table */
    if ((VQ.st.sec || "") !== (st.sector || "")) VQ.set({ sec: st.sector });
  }

  function controls() {
    el.pills.textContent = "";
    el.pills.setAttribute("role", "group");
    Object.keys(VIEWS).forEach(function (v) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "hs-pill"; b.textContent = tx(v);
      b.setAttribute("aria-pressed", String(v === st.view));
      b.addEventListener("click", function () { st.view = v; save(); controls(); draw(); });
      el.pills.appendChild(b);
    });
    var opt = function (sel, list, cur) {
      sel.textContent = "";
      list.forEach(function (o) {
        var e = document.createElement("option"); e.value = o[0]; e.textContent = o[1];
        if (o[0] === cur) e.selected = true;
        sel.appendChild(e);
      });
    };
    var present = {};
    data.rows.forEach(function (r) { if (r.sector) present[r.sector] = true; });
    var secs = Object.keys(present).map(function (c) { return [c, secName(c)]; })
      .sort(function (a, b) { return a[1].localeCompare(b[1], VQ.lang()); });
    opt(el.sector, [["", tx("allSec")]].concat(secs), st.sector);
    opt(el.board, [["", tx("allBoard")]].concat(BOARDS), st.board);
    el.q.value = st.q;
    el.q.placeholder = tx("qph");
    el.ranked.checked = st.ranked === "1";
  }

  function filtered() {
    var q = fold(st.q.trim());
    return data.rows.filter(function (r) {
      if (st.sector && r.sector !== st.sector) return false;
      if (st.board && r.board !== st.board) return false;
      if (st.ranked === "1" && r.rank_month === null) return false;
      if (q && fold(r.symbol).indexOf(q) !== 0 && fold(r.name_vi).indexOf(q) < 0 && fold(r.name_en).indexOf(q) < 0) return false;
      return true;
    });
  }

  function sorted(list) {
    var c = st.sort, s = st.dir === "asc" ? 1 : -1;
    return list.slice().sort(function (a, b) {
      var x = val(a, c), y = val(b, c);
      if (x === null || x === "") return (y === null || y === "") ? 0 : 1;   /* blanks last in both directions */
      if (y === null || y === "") return -1;
      if (typeof x === "string") return s * x.localeCompare(y, VQ.lang());
      return s * (x - y);
    });
  }

  function median(list, k) {
    var v = list.map(function (r) { return r[k]; }).filter(function (x) { return x !== null && isFinite(x); }).sort(function (a, b) { return a - b; });
    if (!v.length) return null;
    var m = Math.floor(v.length / 2);
    return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
  }

  function head(cols) {
    el.thead.textContent = "";
    var tr = document.createElement("tr");
    cols.forEach(function (c) {
      var th = document.createElement("th");
      th.scope = "col";
      if (c === "symbol") th.className = "vq-sticky";
      if (c === "sector") th.className = "vq-sec-c";
      if (FMT[c]) th.classList.add("num");
      if (st.sort === c) th.setAttribute("aria-sort", st.dir === "asc" ? "ascending" : "descending");
      var b = document.createElement("button");
      b.type = "button"; b.className = "vq-sort";
      b.textContent = tx(c) + (st.sort === c ? (st.dir === "asc" ? " ↑" : " ↓") : "");
      b.addEventListener("click", function () {
        if (st.sort === c) st.dir = st.dir === "asc" ? "desc" : "asc";
        else { st.sort = c; st.dir = FMT[c] ? "desc" : "asc"; }
        shown = PAGE; save(); draw();
      });
      th.appendChild(b);
      tr.appendChild(th);
    });
    el.thead.appendChild(tr);
  }

  function cell(tr, text, cls, color) {
    var td = document.createElement("td");
    td.textContent = text;
    if (cls) td.className = cls;
    if (color) td.style.color = color;
    tr.appendChild(td);
    return td;
  }

  function draw() {
    var cols = ["symbol", "name"].concat(VIEWS[st.view]);
    var list = sorted(filtered());
    head(cols);
    el.tbody.textContent = "";
    var ok = pass();
    list.slice(0, shown).forEach(function (r) {
      var tr = document.createElement("tr");
      tr.tabIndex = 0;
      tr.setAttribute("role", "link");
      tr.setAttribute("aria-label", fill(tx("open"), { s: r.symbol }));
      var go = function () { VQ.goStock(r.symbol); };
      tr.addEventListener("pointerenter", function () { VQ.hoverStock(r.symbol); });
      tr.addEventListener("pointerleave", function () { VQ.hoverStock(""); });
      tr.addEventListener("click", go);
      tr.addEventListener("keydown", function (e) { if (e.key === "Enter") go(); });
      cols.forEach(function (c) {
        if (c === "symbol") return cell(tr, r.symbol, "vq-sticky vq-sym-c");
        if (c === "name") return cell(tr, VQ.name(r) || "", "vq-name-c");
        if (c === "sector") return cell(tr, secName(r.sector) || "–", "vq-sec-c");
        if (c === "mu") {
          var col = r.mu_month === null ? null : VQ.col(r.mu_month, ok);
          var td = cell(tr, FMT.mu(r), "num", col);
          if (r.rank_month !== null) td.title = fill(tx("rankOf"), { r: r.rank_month });
          return td;
        }
        cell(tr, FMT[c](r), "num");
      });
      el.tbody.appendChild(tr);
    });
    var left = list.length - shown;
    el.more.hidden = left <= 0;
    el.more.parentNode.hidden = left <= 0;
    el.more.textContent = fill(tx("more"), { k: VQ.num(Math.min(PAGE, left)) });
    var t = list.length ? fill(tx("take"), { n: VQ.num(list.length), pe: VQ.num(median(list, "pe"), 1), roe: VQ.pct(median(list, "roe"), 1, false) })
      : tx("takeNone");
    if (list.length && VIEWS[st.view].indexOf("mu") >= 0 && !ok) t += " " + fill(tx("gate"), { nc: VQ.t("noclear") });
    el.take.textContent = t;
    el.src.textContent = fill(tx("src"), { d: VQ.date(data.data_date) });
  }

  function bind() {
    var timer;
    el.q.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () { st.q = el.q.value; shown = PAGE; save(); draw(); }, 150);
    });
    el.sector.addEventListener("change", function () { st.sector = el.sector.value; shown = PAGE; save(); draw(); });
    el.board.addEventListener("change", function () { st.board = el.board.value; shown = PAGE; save(); draw(); });
    el.ranked.addEventListener("change", function () { st.ranked = el.ranked.checked ? "1" : ""; shown = PAGE; save(); draw(); });
    el.more.addEventListener("click", function () { shown += PAGE; draw(); });
  }

  st.sector = VQ.st.sec || "";

  function start() { VQ.load("data/screener.json").then(function (d0) {
    var d = data = Object.assign({}, d0);   /* the cached object is shared with other sections: do not change it */
    var ix = {};
    d.columns.forEach(function (c, i) { ix[c] = i; });
    d.rows = d0.rows.map(function (a) {
      var o = {};
      d.columns.forEach(function (c) { o[c] = a[ix[c]]; });
      return o;
    });
    if (["symbol", "name", "sector", "mu"].concat(Object.keys(FMT)).indexOf(st.sort) < 0) st.sort = "cap";
    controls(); bind(); draw();
    VQ.onLang(function () { controls(); draw(); });
    VQ.on("state", function (c) { if (c.changed.indexOf("sec") >= 0 && (VQ.st.sec || "") !== st.sector) { st.sector = VQ.st.sec || ""; el.sector.value = st.sector; shown = PAGE; draw(); } });
  }).catch(function (e) { VQ.fail(fig, e); }); }
  var det = fig.closest("details");
  if (det && !det.open) det.addEventListener("toggle", function once() { det.removeEventListener("toggle", once); start(); });
  else start();
})();
