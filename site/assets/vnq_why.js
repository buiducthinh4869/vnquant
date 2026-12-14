/* vnquant section 2: why? Heatmap of sectors (rows, ICB level 2, at least 3 ranked stocks) by signal group (columns).
   A cell = average push of the group on the forecasts of the sector's ranked stocks (forecasts_*.json all[].g, the same
   decomposition as the stock page; the missing-data part and the common part are left out and named in the note).
   Muted diverging colours on paper (up brown, down slate), grey when the horizon's grade is C. Rows sorted by the sector's
   average forecast. Hover a cell: the stocks that push most. Click a row: VQ.set({sec}) filters sections 1 and 3 (click
   again to clear). hover-stock outlines the row of that stock's sector. */
(function () {
  "use strict";
  var VQ = window.VQ, d3 = window.d3;
  var fig = document.querySelector('[data-vq="why"]');
  if (!fig) return;
  var TX = {
    en: { short: { trend: "Trend", liquidity: "Liquidity", flows: "Flows", fundamentals: "Fundamentals" }, avg: "Average forecast",
          take: "At the {h} horizon, {a} has the highest average forecast ({v}), mostly from {g}. {b} has the lowest ({w}).",
          takeNo: "At the {h} horizon the model has not yet shown a clear difference between stocks, so the cells are grey: {nc}. The signs still show which group pushes each sector's forecasts up or down.",
          n: "{n} ranked stocks", most: "Pushes most:", click: "Click to show only this sector in the baskets and the ranking; click again for all.",
          note: "Cells leave out the part of each forecast that comes from missing data and the part common to all stocks; the full split of one stock is on its page. Sectors with fewer than 3 ranked stocks are not shown.",
          sel: "Showing: {s}" },
    vi: { short: { trend: "Xu hướng", liquidity: "Thanh khoản", flows: "Dòng tiền", fundamentals: "Cơ bản" }, avg: "Dự báo trung bình",
          take: "Ở tầm {h}, {a} có dự báo trung bình cao nhất ({v}), chủ yếu từ nhóm {g}. {b} thấp nhất ({w}).",
          takeNo: "Ở tầm {h}, mô hình chưa cho thấy khác biệt rõ giữa các mã, nên các ô màu xám: {nc}. Dấu trong ô vẫn cho biết nhóm nào đẩy dự báo của ngành lên hay xuống.",
          n: "{n} mã được xếp hạng", most: "Đẩy nhiều nhất:", click: "Bấm để chỉ hiện ngành này ở rổ theo dõi và hình xếp hạng; bấm lần nữa để hiện mọi ngành.",
          note: "Các ô không gồm phần dự báo đến từ dữ liệu thiếu và phần chung cho mọi mã; phân tách đầy đủ của từng mã ở trang của mã. Ngành có dưới 3 mã được xếp hạng không hiện.",
          sel: "Đang hiện: {s}" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var D = { fc: {}, info: {} }, hovSec = "", plot = fig.querySelector(".hs-plot");
  var pass = function () { var g = D.fc[VQ.st.h].grade; return g && (g.grade === "A" || g.grade === "B"); };

  function data() {
    var by = {};
    D.fc[VQ.st.h].all.forEach(function (r) {
      var sec = (D.info[r.s] || {}).sec;
      if (!sec) return;
      (by[sec] = by[sec] || []).push(r);
    });
    return Object.keys(by).filter(function (c) { return by[c].length >= 3; }).map(function (c) {
      var L = by[c], o = { sec: c, n: L.length, list: L, mu: d3.mean(L, function (r) { return r.mu; }), g: {} };
      VQ.GROUPS.forEach(function (g) { o.g[g] = d3.mean(L, function (r) { return r.g[g] || 0; }); });
      return o;
    }).sort(function (a, b) { return b.mu - a.mu; });
  }

  function draw() {
    var S = data(), ok = pass(), W = VQ.width(plot), narrow = W < 600;
    var lw = narrow ? 112 : 230, mw = narrow ? 50 : 110, rh = VQ.rowH(30), m = { t: 40, r: 4, b: 6, l: lw };
    var cw = (W - lw - mw - m.r) / VQ.GROUPS.length, H = m.t + S.length * rh + m.b;
    var vmax = d3.max(S, function (s) { return d3.max(VQ.GROUPS, function (g) { return Math.abs(s.g[g]); }); }) || 1e-4;
    var tone = function (v) {
      var t = Math.min(1, Math.abs(v) / vmax) * 0.85;
      return d3.interpolateRgb("#faf9f5", ok ? (v >= 0 ? VQ.C.up : VQ.C.down) : "#8d8a83")(t);
    };
    var ink = function (v) { return Math.min(1, Math.abs(v) / vmax) * 0.85 > 0.55 ? "#faf9f5" : VQ.C.ink; };
    plot.textContent = "";
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    VQ.GROUPS.forEach(function (g, j) {
      var x = lw + j * cw;
      svg.append("rect").attr("x", x + 2).attr("y", m.t - 8).attr("width", cw - 4).attr("height", 3).attr("fill", VQ.C.groups[g]);
      svg.append("text").attr("class", "vq-lab").attr("x", x + cw / 2).attr("y", m.t - 14).attr("text-anchor", "middle").text(tx("short")[g]);
    });
    svg.append("text").attr("class", "vq-lab-m").attr("x", W - m.r).attr("y", m.t - 14).attr("text-anchor", "end").text(narrow ? "μ" : tx("avg"));
    S.forEach(function (s, i) {
      var y = m.t + i * rh, on = VQ.st.sec === s.sec, dim = VQ.st.sec && !on;
      var g = svg.append("g").attr("class", "vq-hrow").attr("tabindex", 0).attr("role", "button").attr("data-sec", s.sec)
        .attr("aria-pressed", String(on)).attr("aria-label", VQ.secName(s.sec) + ". " + tx("click")).style("cursor", "pointer");
      g.append("rect").attr("x", 0).attr("y", y).attr("width", W).attr("height", rh).attr("fill", "transparent");
      var name = VQ.secName(s.sec), mx = lw - 8, t = name;
      while (VQ.textW(t, narrow ? 11 : 12) > mx && t.length > 3) t = t.slice(0, -2);
      if (t !== name) t = t.replace(/\s+$/, "") + "…";
      g.append("text").attr("class", on ? "vq-lab" : (dim ? "vq-lab-m" : "vq-lab")).attr("x", 0).attr("y", y + rh / 2).attr("dy", "0.34em")
        .style("font-weight", on ? 500 : null).text(t);
      VQ.GROUPS.forEach(function (gk, j) {
        var v = s.g[gk], x = lw + j * cw;
        var c = g.append("g").attr("class", "vq-cell").attr("data-g", gk).attr("opacity", dim ? 0.35 : 1);
        c.append("rect").attr("x", x + 1).attr("y", y + 1).attr("width", cw - 2).attr("height", rh - 2).attr("fill", tone(v));
        c.append("text").attr("x", x + cw / 2).attr("y", y + rh / 2).attr("dy", "0.34em").attr("text-anchor", "middle")
          .attr("fill", ink(v)).style("font-size", narrow ? "10px" : null).text(VQ.pct(v, narrow ? 2 : 2));
      });
      g.append("text").attr("x", W - m.r).attr("y", y + rh / 2).attr("dy", "0.34em").attr("text-anchor", "end").attr("opacity", dim ? 0.4 : 1)
        .attr("fill", ok ? VQ.col(s.mu, true) : VQ.C.muted).style("font-size", narrow ? "10px" : null).text(VQ.pct(s.mu, narrow ? 1 : 2));
      if (on) g.append("rect").attr("x", lw - 1).attr("y", y + 0.5).attr("width", W - lw - m.r + 1).attr("height", rh - 1).attr("fill", "none").attr("stroke", VQ.C.ink).attr("stroke-width", 1.2);
      g.append("rect").attr("class", "vq-hovsec").attr("x", lw - 1).attr("y", y + 0.5).attr("width", W - lw - m.r + 1).attr("height", rh - 1)
        .attr("fill", "none").attr("stroke", VQ.C.ink).attr("stroke-dasharray", "3 2").attr("display", "none");
      var pick = function () { VQ.untip(); VQ.set({ sec: on ? "" : s.sec }); };
      g.on("click", pick).on("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
      g.selectAll(".vq-cell").on("pointermove", function (e) { cellTip(e, s, this.getAttribute("data-g")); })
        .on("pointerleave", function () { VQ.untip(); });
      g.on("focus", function (e) { cellTip(e, s, null); }).on("blur", function () { VQ.untip(); });
    });
    var take = fig.querySelector(".hs-take"), h = VQ.t("next" + VQ.st.h);
    if (!S.length) take.textContent = "";
    else if (!ok) take.textContent = fill(tx("takeNo"), { h: h, nc: VQ.t("noclear") });
    else {
      var a = S[0], b = S[S.length - 1], gmax = VQ.GROUPS.slice().sort(function (p, q) { return a.g[q] - a.g[p]; })[0];
      take.textContent = fill(tx("take"), { h: h, a: VQ.secName(a.sec), v: VQ.pct(a.mu, 2), g: VQ.t(gmax).toLowerCase(), b: VQ.secName(b.sec), w: VQ.pct(b.mu, 2) });
    }
    var leg = fig.querySelector(".hs-legend");
    leg.textContent = "";
    VQ.GROUPS.forEach(function (g) { var sp = document.createElement("span"), sw = document.createElement("span"); sw.className = "hs-sw"; sw.style.background = VQ.C.groups[g]; sp.appendChild(sw); sp.appendChild(document.createTextNode(VQ.t(g))); leg.appendChild(sp); });
    fig.querySelector(".hs-note").textContent = tx("note");
    outline();
  }

  function cellTip(e, s, g) {
    var rows = [{ text: fill(tx("n"), { n: s.n }), muted: true }];
    if (g) {
      rows.unshift({ text: VQ.t(g) + ": " + VQ.pct(s.g[g], 2) });
      var top = s.list.slice().sort(function (a, b) { return Math.abs(b.g[g] || 0) - Math.abs(a.g[g] || 0); }).slice(0, 5);
      rows.push({ text: tx("most") });
      top.forEach(function (r) { rows.push({ text: r.s + "  " + VQ.pct(r.g[g] || 0, 2) }); });
    } else rows.unshift({ text: tx("avg") + ": " + VQ.pct(s.mu, 2) });
    rows.push({ text: tx("click"), muted: true });
    VQ.tip(e, VQ.secName(s.sec), rows);
  }
  function outline() { plot.querySelectorAll(".vq-hrow").forEach(function (g) { g.querySelector(".vq-hovsec").setAttribute("display", g.getAttribute("data-sec") === hovSec ? null : "none"); }); }

  function redraw() { try { draw(); } catch (e) { VQ.fail(fig, e); } }
  function start() {
    Promise.all([VQ.load("data/screener.json")].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
      .then(function (r) {
        var C = r[0].columns, iS = C.indexOf("symbol"), iC = C.indexOf("sector");
        r[0].rows.forEach(function (a) { D.info[a[iS]] = { sec: a[iC] }; });
        VQ.HZ.forEach(function (h, i) { D.fc[h] = r[i + 1]; });
        redraw();
        VQ.onLang(redraw);
        VQ.on("state", function (d) { if (d.changed.indexOf("h") >= 0 || d.changed.indexOf("sec") >= 0) redraw(); });
        VQ.on("hover-stock", function (d) { hovSec = d.s && D.info[d.s] ? D.info[d.s].sec || "" : ""; outline(); });
        var w = window.innerWidth;
        window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; redraw(); } });
      }).catch(function (e) { VQ.fail(fig, e); });
  }
  VQ.lazy(fig, start, "400px");
})();
