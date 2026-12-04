/* vnquant section 3: how does the model rank the stocks? Every ranked stock as one dot (beeswarm): x = expected return
   over the market at the horizon of the sticky bar (VQ.st.h), size = market cap (square root), warm ramp by tenth of the
   ranking (grey when the horizon's grade is C). Axis from the 1st to the 99th percentile of the forecasts shown in Play.
   Top 5 and bottom 5 labelled (VQ.place); members of the frozen top and bottom baskets carry a dark outline.
   Play: earlier forecast dates (forecasts_*.json past), dots glide (none under reduced motion).
   Links: hover a dot or row -> "hover-stock" (every section highlights it); click -> section 6; sector filter VQ.st.sec.
   Data: data/forecasts_{month,quarter,year}.json (all, past, grade), data/screener.json (names, sector, cap), mechanisms.json (labels). */
(function () {
  "use strict";
  var VQ = window.VQ, d3 = window.d3;
  var fig = document.querySelector('[data-vq="rank"]');
  if (!fig) return;
  var TX = {
    en: {
      take: "At the {h} horizon the model ranks {a} highest. The top tenth is expected to beat the market by {t} on average and the bottom tenth to trail it by {b}, small next to the 80% range of a single stock.",
      takeNo: "At the {h} horizon the model ranks {a} highest, but it has not yet shown a clear difference between stocks at this horizon, so the dots are grey: {nc}.",
      takePast: "Forecast of {d}, rebuilt from data known on that date. Highest: {a}.",
      takeSec: "{sec}: {n} ranked stocks; highest {a}.",
      market: "Market", now: "Back to now", stocks: "{n} ranked stocks", step: ["date", "ngày"],
      fc: "Forecast", range: "80% range", to: "to", chance: "Chance of beating the market", rank: "Rank {r} of {n}",
      top3: "Largest pushes", cap: "Dot size: market cap", ramp: "Tenth of the ranking, lowest to highest",
      grey: "Grey: {nc} at this horizon", tableCap: "Top 20 of {d}", sym: "Stock", name: "Name", p: "Chance",
      note: "Forecasts over the market from the next session's open. Earlier dates are rebuilt with the same rules and only the data known on each date; they are not frozen rankings. Dots beyond the axis sit at its edge.",
      noteF: "Estimates over the market from the next session's open. Play runs through the frozen weekly rankings, unchanged since their date. Dots beyond the axis sit at its edge.",
      open: "Open {s} in section 6", bn: "{v} bn VND", tn: "{v} trillion VND"
    },
    vi: {
      take: "Ở tầm {h}, mô hình xếp {a} cao nhất. Nhóm mười phần trăm đứng đầu được kỳ vọng vượt thị trường trung bình {t}, nhóm cuối thua {b}; nhỏ so với khoảng 80% của từng mã.",
      takeNo: "Ở tầm {h}, mô hình xếp {a} cao nhất, nhưng ở tầm này mô hình chưa cho thấy khác biệt rõ giữa các mã, nên các chấm màu xám: {nc}.",
      takePast: "Dự báo ngày {d}, dựng lại từ dữ liệu đã biết vào ngày đó. Cao nhất: {a}.",
      takeSec: "{sec}: {n} mã được xếp hạng; cao nhất {a}.",
      market: "Thị trường", now: "Về hiện tại", stocks: "{n} mã được xếp hạng", step: ["date", "ngày"],
      fc: "Dự báo", range: "Khoảng 80%", to: "đến", chance: "Khả năng vượt thị trường", rank: "Hạng {r} trên {n}",
      top3: "Đẩy nhiều nhất", cap: "Cỡ chấm: vốn hóa", ramp: "Nhóm mười phần trăm, thấp đến cao",
      grey: "Xám: {nc} ở tầm này", tableCap: "20 mã đầu, dự báo ngày {d}", sym: "Mã", name: "Tên", p: "Khả năng",
      note: "Dự báo so với thị trường, tính từ giá mở cửa phiên kế tiếp. Các ngày trước được dựng lại theo cùng quy tắc, chỉ với dữ liệu đã biết vào từng ngày; đây không phải các bảng xếp hạng đã đóng băng. Chấm vượt ra ngoài trục nằm ở mép trục.",
      noteF: "Ước lượng so với thị trường, tính từ giá mở cửa phiên kế tiếp. Nút Chạy đi qua các bảng xếp hạng tuần đã đóng băng, không đổi từ ngày lập. Chấm vượt ra ngoài trục nằm ở mép trục.",
      open: "Mở {s} ở mục 6", bn: "{v} tỷ đồng", tn: "{v} nghìn tỷ đồng"
    }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var RAMP = d3.interpolateRgbBasis(["#d3bb8f", "#c49a62", "#ad7a45", "#8f5a32", "#6b3c26", "#45231c"]); /* housing price ramp without its lightest step */
  var D = { fc: {}, info: {}, lab: {}, bk: {} }, P = { i: null }, pos = {}, hov = "", tapped = "", layout = null, player = null, drawn = false;
  var plot = fig.querySelector(".hs-plot"), take = fig.querySelector(".hs-take"), leg = fig.querySelector(".hs-legend"),
    note = fig.querySelector(".hs-note"), tbox = fig.querySelector(".vq-top20"), cnt = fig.querySelector(".vq-tcount");

  var pass = function () { var g = D.fc[VQ.st.h].grade; return g && (g.grade === "A" || g.grade === "B"); };
  var nm = function (s) { var r = D.info[s]; return r ? (VQ.lang() === "vi" ? r.nv || r.ne : r.ne || r.nv) || s : s; };
  var inSec = function (s) { return !VQ.st.sec || (D.info[s] && D.info[s].sec === VQ.st.sec); };
  function money(v) {
    if (v == null || !isFinite(v)) return "–";
    return v >= 1e12 ? fill(tx("tn"), { v: VQ.num(v / 1e12, 1) }) : fill(tx("bn"), { v: VQ.num(v / 1e9, 0) });
  }

  /* the rows shown: the current forecast (all) or an earlier date of past (mu only), with the tenth computed here */
  function rows() {
    var f = D.fc[VQ.st.h], out;
    if (P.i == null) out = f.all.map(function (r) { return { s: r.s, mu: r.mu, r: r }; });
    else {
      var mu = f.past.mu[P.i];
      out = f.past.symbols.map(function (s, j) { return { s: s, mu: mu[j] }; }).filter(function (o) { return o.mu != null; });
    }
    var srt = out.slice().sort(function (a, b) { return b.mu - a.mu; });
    srt.forEach(function (o, k) { o.rank = k + 1; o.d = Math.min(10, Math.ceil((srt.length - k) / srt.length * 10)); });
    return srt;
  }
  function domain() {
    var f = D.fc[VQ.st.h], v = f.all.map(function (r) { return r.mu; });
    f.past.mu.forEach(function (a) { a.forEach(function (x) { if (x != null) v.push(x); }); });
    v.sort(d3.ascending);
    var cur = f.all.map(function (r) { return r.mu; });
    var lo = Math.min(d3.quantileSorted(v, 0.01), d3.min(cur)), hi = Math.max(d3.quantileSorted(v, 0.99), d3.max(cur)), pad = (hi - lo) * 0.04;
    return [Math.min(lo - pad, -pad), Math.max(hi + pad, pad)];
  }

  function draw(ms) {
    var f = D.fc[VQ.st.h], W = VQ.width(plot), narrow = W < 600, R = rows(), ok = pass();
    var m = { t: 26, r: 14, b: 30, l: 14 }, H = 460;
    var x = d3.scaleLinear().domain(domain()).range([m.l, W - m.r]);
    var caps = f.all.map(function (r) { return (D.info[r.s] || {}).cap || 0; });
    var rs = d3.scaleSqrt().domain([0, d3.max(caps) || 1]).range([narrow ? 1.8 : 2.2, narrow ? 8.5 : 11]);
    var cy = m.t + (H - m.t - m.b) / 2;
    var nodes = R.map(function (o) {
      var p = pos[o.s], r = rs((D.info[o.s] || {}).cap || 0);
      return { s: o.s, mu: o.mu, d: o.d, rank: o.rank, row: o.r, r: Math.max(r, narrow ? 1.8 : 2.2),
               tx: Math.max(m.l, Math.min(W - m.r, x(o.mu))), x: p ? p.x : x(o.mu), y: p ? p.y : cy };
    });
    var sim = d3.forceSimulation(nodes).force("x", d3.forceX(function (n) { return n.tx; }).strength(0.9))
      .force("y", d3.forceY(cy).strength(0.07)).force("c", d3.forceCollide(function (n) { return n.r + 0.6; }).iterations(2)).stop();
    for (var k = 0; k < 160; k++) sim.tick();
    nodes.forEach(function (n) { n.y = Math.max(m.t + n.r, Math.min(H - m.b - n.r, n.y)); n.x = Math.max(m.l + n.r, Math.min(W - m.r - n.r, n.x)); });
    /* fit the height to the swarm: no empty band above or below */
    var y0 = d3.min(nodes, function (n) { return n.y - n.r; }), y1 = d3.max(nodes, function (n) { return n.y + n.r; });
    var Hn = Math.max(narrow ? 200 : 220, Math.ceil(y1 - y0) + m.t + m.b + 24), dy = (m.t + 12) - y0 + Math.max(0, (Hn - m.t - m.b - 24 - (y1 - y0)) / 2);
    nodes.forEach(function (n) { n.y += dy; pos[n.s] = { x: n.x, y: n.y }; });
    H = Hn;

    var svg = d3.select(plot).selectAll("svg").data([0]).join("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img");
    svg.attr("aria-label", fill(tx("stocks"), { n: R.length }));
    var gA = svg.selectAll("g.ax").data([0]).join("g").attr("class", "ax vq-axis");
    gA.selectAll("*").remove();
    var ticks = x.ticks(narrow ? 5 : 8);
    ticks.forEach(function (t) {
      gA.append("line").attr("x1", x(t)).attr("x2", x(t)).attr("y1", m.t - 4).attr("y2", H - m.b).attr("stroke", VQ.C.rule);
      gA.append("text").attr("x", x(t)).attr("y", H - m.b + 16).attr("text-anchor", "middle").text(VQ.pct(t, Math.abs(x.domain()[1] - x.domain()[0]) < 0.04 ? 1 : 0));
    });
    gA.append("line").attr("class", "vq-zero").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m.t - 10).attr("y2", H - m.b);
    gA.append("text").attr("class", "vq-lab").attr("x", x(0)).attr("y", m.t - 14).attr("text-anchor", "middle").text(tx("market"));

    var gD = svg.selectAll("g.dots").data([0]).join("g").attr("class", "dots");
    var dur = VQ.reduced() ? 0 : (ms || 0);
    var col = function (n) { return ok ? RAMP((n.d - 1) / 9) : VQ.C.none; };
    var sel = gD.selectAll("circle").data(nodes, function (n) { return n.s; });
    sel.exit().transition().duration(dur).attr("opacity", 0).remove();
    var en = sel.enter().append("circle").attr("cx", function (n) { return n.x; }).attr("cy", function (n) { return n.y; }).attr("r", function (n) { return n.r; }).attr("opacity", 0);
    var bk = function (n) { return P.i == null && D.bk[n.s]; };
    en.merge(sel).attr("data-s", function (n) { return n.s; }).attr("stroke", function (n) { return bk(n) ? VQ.C.ink : "#faf9f5"; })
      .attr("stroke-width", function (n) { return bk(n) ? 1.5 : 0.6; })
      .sort(function (a, b) { return b.r - a.r; })
      .transition().duration(dur).attr("cx", function (n) { return n.x; }).attr("cy", function (n) { return n.y; }).attr("r", function (n) { return n.r; })
      .attr("fill", col).attr("opacity", function (n) { return inSec(n.s) ? 1 : 0.14; });

    /* labels: the top 5 and bottom 5 (of the chosen sector), placed clear of the dots and each other */
    var shown = nodes.filter(function (n) { return inSec(n.s); });
    var top = shown.slice(0, 5).concat(shown.slice(Math.max(5, shown.length - 5)));
    var items = nodes.map(function (n) { return { x: n.x, y: n.y, w: 2 * n.r, h: 2 * n.r, block: true }; });
    top.forEach(function (n, i) { items.push({ x: n.x, y: n.y, r: n.r, w: VQ.textW(n.s, 12) + 2, h: 14, pr: 10 - (i % 5), txt: n.s, n: n }); });
    var kept = VQ.place(items, { w: W, h: H - m.b + 4 });
    var gL = svg.selectAll("g.labs").data([0]).join("g").attr("class", "labs");
    gL.selectAll("*").remove();
    if (!dur) kept.forEach(function (p) { gL.append("text").attr("class", "vq-lab vq-halo").attr("x", p.lx + 1).attr("y", p.ly + 11).text(p.txt); });
    else setTimeout(function () { if (layout && layout.nodes === nodes) kept.forEach(function (p) { gL.append("text").attr("class", "vq-lab vq-halo").attr("x", p.lx + 1).attr("y", p.ly + 11).text(p.txt); }); }, dur);
    svg.selectAll("g.ring").data([0]).join("g").attr("class", "ring").attr("pointer-events", "none");
    layout = { nodes: nodes, svg: svg, del: d3.Delaunay.from(nodes, function (n) { return n.x; }, function (n) { return n.y; }), W: W };
    ring();
    text(nodes, ok);
    table(ok);
    legend(ok, rs);
  }

  function ring() {
    if (!layout) return;
    var g = layout.svg.select("g.ring");
    g.selectAll("*").remove();
    var n = layout.nodes.filter(function (o) { return o.s === hov; })[0];
    if (!n) return;
    g.append("circle").attr("cx", n.x).attr("cy", n.y).attr("r", n.r + 3).attr("fill", "none").attr("stroke", VQ.C.ink).attr("stroke-width", 1.6);
  }

  function text(nodes, ok) {
    var f = D.fc[VQ.st.h], h = VQ.t("next" + VQ.st.h), sec = nodes.filter(function (n) { return inSec(n.s); });
    var a = sec.slice(0, 3).map(function (n) { return n.s; }).join(", ");
    if (VQ.st.sec) take.textContent = fill(tx("takeSec"), { sec: VQ.secName(VQ.st.sec), n: VQ.num(sec.length), a: a });
    else if (P.i != null) take.textContent = fill(tx("takePast"), { d: VQ.date(f.past.dates[P.i]), a: a });
    else if (!ok) take.textContent = fill(tx("takeNo"), { h: h, a: a, nc: VQ.t("noclear") });
    else {
      var n10 = Math.max(1, Math.round(nodes.length / 10));
      take.textContent = fill(tx("take"), { h: h, a: a, t: VQ.pct(d3.mean(nodes.slice(0, n10), function (n) { return n.mu; }), 1),
        b: VQ.pct(Math.abs(d3.mean(nodes.slice(-n10), function (n) { return n.mu; })), 1, false) });
    }
    cnt.querySelector(".hs-tyear").textContent = VQ.date(P.i == null ? f.forecast_date : f.past.dates[P.i]);
    cnt.querySelector(".hs-tn").textContent = " · " + fill(tx("stocks"), { n: VQ.num(nodes.length) });
    note.textContent = tx(f.past_kind === "frozen" ? "noteF" : "note");
  }

  function legend(ok, rs) {
    leg.textContent = "";
    var add = function (el) { leg.appendChild(el); };
    var sp = document.createElement("span");
    if (ok) {
      var bx = document.createElement("span"); bx.style.cssText = "display:inline-flex;gap:1px";
      for (var i = 0; i < 10; i++) { var c = document.createElement("span"); c.className = "hs-sw"; c.style.background = RAMP(i / 9); c.style.width = "0.55rem"; bx.appendChild(c); }
      sp.appendChild(bx); sp.appendChild(document.createTextNode(tx("ramp")));
    } else {
      var g = document.createElement("span"); g.className = "hs-sw"; g.style.background = VQ.C.none; g.style.borderRadius = "50%";
      sp.appendChild(g); sp.appendChild(document.createTextNode(fill(tx("grey"), { nc: VQ.t("noclear") })));
    }
    add(sp);
    var s2 = document.createElement("span");
    [3, 7, 11].forEach(function (r) { var c = document.createElement("span"); c.style.cssText = "display:inline-block;border-radius:50%;border:1px solid " + VQ.C.muted + ";width:" + r + "px;height:" + r + "px"; s2.appendChild(c); });
    s2.appendChild(document.createTextNode(tx("cap"))); add(s2);
  }

  /* top 20 table: rank, code, name, forecast, 80% range on the table's own axis, chance */
  function table(ok) {
    var f = D.fc[VQ.st.h];
    if (!tbox) return;   /* v2: the baskets of section 1 replace the top-20 table */
    tbox.textContent = "";
    if (P.i != null) { tbox.hidden = true; return; }
    tbox.hidden = false;
    var list = f.all.filter(function (r) { return inSec(r.s); }).slice(0, 20);
    if (!list.length) return;
    var cap = document.createElement("p"); cap.className = "vq-tcap"; cap.textContent = fill(tx("tableCap"), { d: VQ.date(f.forecast_date) });
    tbox.appendChild(cap);
    var lo = Math.min(0, d3.min(list, function (r) { return r.lo; })), hi = Math.max(0, d3.max(list, function (r) { return r.hi; }));
    var BW = VQ.width(tbox) < 600 ? 96 : 180, x = d3.scaleLinear().domain([lo, hi]).nice(4).range([4, BW - 4]);
    var wrap = document.createElement("div"); wrap.className = "vq-tscroll";
    var tb = document.createElement("table"); tb.className = "vq-table vq-stab vq-top";
    var th = document.createElement("thead"), hr = document.createElement("tr");
    [["#", "num"], [tx("sym"), ""], [tx("name"), "vq-name-c"], [tx("fc"), "num"], [tx("range"), "vq-rng"], [tx("p"), "num"]].forEach(function (c) {
      var e = document.createElement("th"); e.textContent = c[0]; e.className = c[1]; hr.appendChild(e);
    });
    th.appendChild(hr);
    var ar = document.createElement("tr"); ar.className = "vq-axrow";
    for (var i = 0; i < 6; i++) {
      var td = document.createElement("th");
      if (i === 4) {
        var s = d3.create("svg").attr("width", BW).attr("height", 14).attr("aria-hidden", "true");
        x.ticks(3).forEach(function (t) { s.append("text").attr("x", x(t)).attr("y", 11).attr("text-anchor", "middle").attr("class", "vq-lab-m").style("font-size", "10px").text(VQ.pct(t, 0)); });
        td.appendChild(s.node());
      }
      ar.appendChild(td);
    }
    th.appendChild(ar); tb.appendChild(th);
    var body = document.createElement("tbody");
    list.forEach(function (r, k) {
      var tr = document.createElement("tr"), c = VQ.col(r.mu, ok);
      tr.tabIndex = 0; tr.setAttribute("role", "link"); tr.dataset.s = r.s;
      tr.setAttribute("aria-label", fill(tx("open"), { s: r.s }));
      var cell = function (t, cls, color) { var e = document.createElement("td"); e.textContent = t; if (cls) e.className = cls; if (color) e.style.color = color; tr.appendChild(e); return e; };
      cell(String(f.all.indexOf(r) + 1), "num");
      cell(r.s, "vq-sym-c");
      cell(nm(r.s), "vq-name-c");
      cell(VQ.pct(r.mu, 1), "num", ok ? c : null);
      var tdr = cell("", "vq-rng"), s = d3.create("svg").attr("width", BW).attr("height", 16).attr("aria-hidden", "true");
      s.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 1).attr("y2", 15).attr("stroke", VQ.C.ink).attr("stroke-width", 0.8);
      s.append("line").attr("x1", x(r.lo)).attr("x2", x(r.hi)).attr("y1", 8).attr("y2", 8).attr("stroke", ok ? c : VQ.C.none).attr("stroke-width", 2).attr("stroke-opacity", 0.45);
      s.append("circle").attr("cx", x(r.mu)).attr("cy", 8).attr("r", 3.2).attr("fill", ok ? c : VQ.C.none);
      tdr.appendChild(s.node());
      cell(VQ.pct(r.p, 0, false), "num");
      var go = function () { VQ.goStock(r.s); };
      tr.addEventListener("click", go);
      tr.addEventListener("keydown", function (e) { if (e.key === "Enter") go(); });
      tr.addEventListener("pointerenter", function () { VQ.hoverStock(r.s); });
      tr.addEventListener("pointerleave", function () { VQ.hoverStock(""); });
      tr.addEventListener("focus", function () { VQ.hoverStock(r.s); });
      tr.addEventListener("blur", function () { VQ.hoverStock(""); });
      body.appendChild(tr);
    });
    tb.appendChild(body); wrap.appendChild(tb); tbox.appendChild(wrap);
    mark();
  }
  function mark() { tbox.querySelectorAll("tbody tr").forEach(function (tr) { tr.classList.toggle("is-hov", tr.dataset.s === hov); }); }

  /* hover card on the plot: nearest dot within its radius + 10 px */
  function card(evt, n) {
    var r = n.row, rows = [];
    var info = D.info[n.s] || {};
    if (info.sec) rows.push({ text: VQ.secName(info.sec), muted: true });
    rows.push({ text: tx("fc") + ": " + VQ.pct(n.mu, 1) + " · " + fill(tx("rank"), { r: n.rank, n: layout.nodes.length }) });
    if (r) {
      rows.push({ text: tx("range") + ": " + VQ.pct(r.lo, 1) + " " + tx("to") + " " + VQ.pct(r.hi, 1) });
      rows.push({ text: tx("chance") + ": " + VQ.pct(r.p, 0, false) });
      if (r.k && r.k.length) rows.push({ text: tx("top3") + ": " + r.k.map(function (p) { return (D.lab[p[0]] || p[0]) + " " + VQ.pct(p[1], 2); }).join("; ") });
    }
    if (info.cap) rows.push({ text: money(info.cap), muted: true });
    VQ.tip(evt, n.s + " · " + nm(n.s), rows);
  }
  function find(evt) {
    if (!layout) return null;
    var b = plot.querySelector("svg").getBoundingClientRect(), sc = layout.W / b.width;
    var mx = (evt.clientX - b.left) * sc, my = (evt.clientY - b.top) * sc, i = layout.del.find(mx, my), n = layout.nodes[i];
    return n && Math.hypot(n.x - mx, n.y - my) <= n.r + 10 ? n : null;
  }
  plot.addEventListener("pointermove", function (e) {
    if (e.pointerType === "touch") return;
    var n = find(e);
    plot.style.cursor = n ? "pointer" : "default";
    if (n) { card(e, n); if (hov !== n.s) VQ.hoverStock(n.s); } else if (hov) { VQ.untip(); VQ.hoverStock(""); }
  });
  plot.addEventListener("pointerleave", function () { VQ.untip(); if (hov) VQ.hoverStock(""); });
  plot.addEventListener("click", function (e) {
    var n = find(e);
    if (!n) { VQ.untip(); tapped = ""; return; }
    if (e.pointerType === "touch" && tapped !== n.s) { tapped = n.s; card(e, n); VQ.hoverStock(n.s); return; }  /* touch: first tap shows the card, second opens */
    tapped = ""; VQ.untip(); VQ.goStock(n.s);
  });

  function redraw(ms) { try { draw(ms); drawn = true; } catch (e) { VQ.fail(fig, e); } }
  function start() {
    VQ.load("data/baskets.json").then(function (b) {
      if (b && b.basket) ["top", "bottom"].forEach(function (k) { b.basket[k].forEach(function (r) { D.bk[r.s] = k; }); });
      if (drawn) redraw(0);
    }).catch(function () {});
    Promise.all([VQ.load("data/screener.json"), VQ.load("data/mechanisms.json").catch(function () { return null; })]
      .concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
      .then(function (r) {
        var sc = r[0], C = sc.columns, ix = {};
        C.forEach(function (c, i) { ix[c] = i; });
        sc.rows.forEach(function (a) { D.info[a[ix.symbol]] = { nv: a[ix.name_vi], ne: a[ix.name_en], sec: a[ix.sector], cap: a[ix.cap] }; });
        function labs() { if (r[1]) r[1].features.forEach(function (f) { D.lab[f.key] = VQ.lang() === "vi" ? f.label_vi : f.label_en; }); }
        labs();
        VQ.HZ.forEach(function (h, i) { D.fc[h] = r[i + 2]; });
        player = VQ.player(fig, {
          n: function () { return D.fc[VQ.st.h].past.dates.length; },
          label: function (i) { return VQ.date(D.fc[VQ.st.h].past.dates[i]); },
          now: function () { return tx("now"); }, step: tx("step"), speed: 2, before: cnt,
          show: function (i, ms) { P.i = i; redraw(ms); }
        });
        redraw(0);
        VQ.onLang(function () { labs(); redraw(0); });
        VQ.on("state", function (d) {
          if (d.changed.indexOf("h") >= 0) { P.i = null; player.reset(); redraw(700); }
          else if (d.changed.indexOf("sec") >= 0) redraw(400);
        });
        var w = window.innerWidth;
        window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; pos = {}; redraw(0); } });
      }).catch(function (e) { VQ.fail(fig, e); });
  }
  VQ.on("hover-stock", function (d) { hov = d.s; if (drawn) { ring(); mark(); } });
  VQ.lazy(fig, start, "300px");
})();
