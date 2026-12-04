/* vnquant section 6, three more figures for the chosen stock (VQ.st.s):
   rel: return relative to the market over 5 years as an index (100 at the start; not a price), with the 80% fan of the
        current month, quarter and year estimates at the end (grey when the horizon's grade is C);
   contrib: stacked area of the four signal groups' contributions to the month estimate over the last 36 months
        (calibrated with the slope known on each date; diverging stack, + above zero, − below);
   bk: every time the stock was in a frozen top or bottom basket, with the estimate then and the result (ledger.json).
   Data: data/stock/{SYM}.json (rel, contrib, horizons), data/ledger.json (stocks), data/forecasts_*.json (grades). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { rel: "{s} relative to the market: {v} over 5 years (index 100 at the start).", relnone: "No five-year record for this stock yet.",
          fan: "Fan: the 80% range of the current estimates for the next month, quarter and year.",
          cont: "Over the last {n} months the largest push on the month estimate came from {g}.", contnone: "This stock has not been ranked in the last 36 months.",
          bk: "{s} was in a frozen basket {n} times.", bknone: "{s} has not been in a frozen basket yet.",
          h: ["Basket", "Side", "Horizon", "Status", "Estimate", "Result vs market", "Right direction", "In the 80% range"],
          top: "top", bottom: "bottom", due: "due", tracking: "tracking", yes: "yes", no: "no", base: "Common to all stocks", missing: "Missing data" },
    vi: { rel: "{s} so với thị trường: {v} sau 5 năm (chỉ số 100 ở đầu kỳ).", relnone: "Mã này chưa có đủ dữ liệu 5 năm.",
          fan: "Hình quạt: khoảng 80% của ước lượng hiện tại cho tháng, quý và năm tới.",
          cont: "Trong {n} tháng gần nhất, phần đóng góp lớn nhất vào ước lượng tháng đến từ nhóm {g}.", contnone: "Mã này chưa được xếp hạng trong 36 tháng gần nhất.",
          bk: "{s} đã nằm trong rổ đóng băng {n} lần.", bknone: "{s} chưa nằm trong rổ đóng băng nào.",
          h: ["Rổ", "Phía", "Tầm", "Trạng thái", "Ước lượng", "Kết quả so thị trường", "Đúng hướng", "Trong khoảng 80%"],
          top: "đỉnh", bottom: "đáy", due: "đã đến hạn", tracking: "đang theo dõi", yes: "có", no: "không", base: "Chung cho mọi mã", missing: "Thiếu dữ liệu" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var sec = document.getElementById("stock");
  if (!sec) return;
  var F = { rel: sec.querySelector('[data-vq="rel"]'), contrib: sec.querySelector('[data-vq="contrib"]'), bk: sec.querySelector('[data-vq="bk"]') };
  var S = { data: null, led: null, fc: {}, sym: "" };
  var SESS = { month: 21, quarter: 63, year: 252 };

  function ok(h) { var f = S.fc[h]; return f && f.grade && (f.grade.grade === "A" || f.grade.grade === "B"); }
  function reset(f) { if (!f) return; ["hs-take", "hs-legend", "hs-note"].forEach(function (c) { var e = f.querySelector("." + c); if (e) e.textContent = ""; }); var p = f.querySelector(".hs-plot"); if (p) p.textContent = ""; }

  function rel() {
    var f = F.rel; reset(f);
    var d = S.data, r = d && d.rel;
    if (!r || r.length < 20) { f.querySelector(".hs-take").textContent = tx("relnone"); return; }
    var plot = f.querySelector(".hs-plot"), W = VQ.width(plot), H = W < 600 ? 220 : 280, m = { t: 12, r: W < 600 ? 44 : 70, b: 24, l: 40 };
    var t0 = new Date(r[0][0]), tN = new Date(r[r.length - 1][0]), last = r[r.length - 1][1];
    var day = 864e5 * 365.25 / 252, fan = VQ.HZ.map(function (h) { var e = d.horizons[h]; return e ? { h: h, t: new Date(+tN + SESS[h] * day), lo: last * (1 + e.lo80), mu: last * (1 + e.mu), hi: last * (1 + e.hi80) } : null; }).filter(Boolean);
    var tEnd = fan.length ? fan[fan.length - 1].t : tN;
    var x = d3.scaleTime().domain([t0, tEnd]).range([m.l, W - m.r]);
    var vals = r.map(function (p) { return p[1]; }).concat(fan.map(function (p) { return p.lo; }), fan.map(function (p) { return p.hi; }), [100]);
    var ext = d3.extent(vals), pad = Math.pow(ext[1] / ext[0], 0.06);
    var y = d3.scaleLog().domain([ext[0] / pad, ext[1] * pad]).range([H - m.b, m.t]);
    var yt = [5, 10, 20, 30, 50, 70, 100, 150, 200, 300, 500, 700, 1000, 1500, 2000].filter(function (v) { return v >= y.domain()[0] && v <= y.domain()[1]; });
    yt = yt.filter(function (v, i) { return i === 0 || y(yt[i - 1]) - y(v) >= 16 || v === 100; });
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img").attr("aria-label", d.symbol);
    yt.forEach(function (v) {
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 100 ? VQ.C.ink : VQ.C.rule).attr("stroke-width", v === 100 ? 0.8 : 1);
      svg.append("text").attr("class", "vq-lab-m").attr("x", m.l - 5).attr("y", y(v)).attr("dy", "0.34em").attr("text-anchor", "end").text(VQ.num(v));
    });
    x.ticks(W < 600 ? 4 : 6).forEach(function (t) { svg.append("text").attr("class", "vq-lab-m").attr("x", x(t)).attr("y", H - 6).attr("text-anchor", "middle").text(t.getFullYear()); });
    svg.append("path").datum(r).attr("fill", "none").attr("stroke", VQ.C.ink).attr("stroke-width", 1.4)
      .attr("d", d3.line().x(function (p) { return x(new Date(p[0])); }).y(function (p) { return y(p[1]); }));
    if (fan.length) {
      var pts = [{ t: tN, lo: last, hi: last, mu: last }].concat(fan), c = ok("month") ? VQ.col(fan[0].mu - last, true) : VQ.C.none;
      svg.append("path").datum(pts).attr("fill", c).attr("fill-opacity", 0.18)
        .attr("d", d3.area().x(function (p) { return x(p.t); }).y0(function (p) { return y(p.lo); }).y1(function (p) { return y(p.hi); }));
      svg.append("path").datum(pts).attr("fill", "none").attr("stroke", c).attr("stroke-dasharray", "3,3")
        .attr("d", d3.line().x(function (p) { return x(p.t); }).y(function (p) { return y(p.mu); }));
      var lastLab = null;
      fan.slice().reverse().forEach(function (p) {
        svg.append("circle").attr("cx", x(p.t)).attr("cy", y(p.mu)).attr("r", 2.5).attr("fill", ok(p.h) ? VQ.col(p.mu - last, true) : VQ.C.none);
        var lb = VQ.t(p.h) + " " + VQ.pct(p.mu / last - 1, 1), wl = VQ.textW(lb, 10);
        var ly = y(p.mu) + (p === fan[fan.length - 1] ? 0 : (fan.length - fan.indexOf(p) - 1) * 12 + 12);
        if (lastLab != null && Math.abs(ly - lastLab) < 12) ly = lastLab + 12;
        lastLab = ly;
        var lx = Math.min(x(p.t) + 4, W - wl - 2);
        svg.append("text").attr("class", "vq-lab-m").attr("x", lx).attr("y", ly).attr("dy", "0.34em").style("font-size", "10px").text(lb);
      });
    }
    f.querySelector(".hs-take").textContent = fill(tx("rel"), { s: d.symbol, v: VQ.pct(last / r[0][1] - 1, 0) });
    f.querySelector(".hs-note").textContent = tx("fan");
  }

  function contrib() {
    var f = F.contrib; reset(f);
    var c = S.data && S.data.contrib;
    if (!c || c.length < 3) { f.querySelector(".hs-take").textContent = tx("contnone"); return; }
    var keys = VQ.GROUPS.concat(["missing", "base"]);
    var rows = c.map(function (p) { var o = { t: new Date(p[0]) }; keys.forEach(function (k) { o[k] = p[1][k] || 0; }); return o; });
    var col = function (k) { return k === "base" ? "#d8d4ca" : k === "missing" ? VQ.C.none : VQ.C.groups[k]; };
    var plot = f.querySelector(".hs-plot"), W = VQ.width(plot), H = W < 600 ? 200 : 240, m = { t: 10, r: 10, b: 24, l: 44 };
    var st = d3.stack().keys(keys).offset(d3.stackOffsetDiverging)(rows);
    var x = d3.scaleTime().domain(d3.extent(rows, function (r) { return r.t; })).range([m.l, W - m.r]);
    var lo = d3.min(st, function (l) { return d3.min(l, function (p) { return p[0]; }); }), hi = d3.max(st, function (l) { return d3.max(l, function (p) { return p[1]; }); });
    var y = d3.scaleLinear().domain([Math.min(0, lo), Math.max(0, hi)]).nice(4).range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img").attr("aria-label", S.data.symbol);
    y.ticks(4).forEach(function (v) {
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule).attr("stroke-width", v === 0 ? 0.8 : 1);
      svg.append("text").attr("class", "vq-lab-m").attr("x", m.l - 5).attr("y", y(v)).attr("dy", "0.34em").attr("text-anchor", "end").text(VQ.pct(v, 1));
    });
    x.ticks(W < 600 ? 3 : 6).forEach(function (t) { svg.append("text").attr("class", "vq-lab-m").attr("x", x(t)).attr("y", H - 6).attr("text-anchor", "middle").text(t.getFullYear()); });
    svg.append("g").selectAll("path").data(st).join("path").attr("fill", function (l) { return col(l.key); }).attr("fill-opacity", 0.85)
      .attr("d", d3.area().curve(d3.curveStepAfter).x(function (p) { return x(p.data.t); }).y0(function (p) { return y(p[0]); }).y1(function (p) { return y(p[1]); }));
    var leg = f.querySelector(".hs-legend");
    keys.forEach(function (k) {
      var sp = document.createElement("span"), sw = document.createElement("i");
      sp.className = "vq-key"; sw.style.background = col(k); sp.appendChild(sw);
      sp.appendChild(document.createTextNode(k === "base" ? tx("base") : k === "missing" ? tx("missing") : VQ.t(k))); leg.appendChild(sp);
    });
    var tot = VQ.GROUPS.map(function (g) { return [g, d3.sum(rows, function (r) { return Math.abs(r[g]); })]; }).sort(function (a, b) { return b[1] - a[1]; });
    f.querySelector(".hs-take").textContent = fill(tx("cont"), { n: rows.length, g: VQ.t(tot[0][0]).toLowerCase() });
  }

  function bk() {
    var f = F.bk; reset(f);
    var box = f.querySelector(".hs-plot"), s = S.sym, L = (S.led && S.led.stocks && S.led.stocks[s]) || [];
    f.querySelector(".hs-take").textContent = fill(tx(L.length ? "bk" : "bknone"), { s: s, n: L.length });
    if (!L.length) return;
    var t = document.createElement("table"), th = document.createElement("tr");
    t.className = "vq-table";
    tx("h").forEach(function (c) { var e = document.createElement("th"); e.textContent = c; th.appendChild(e); });
    t.appendChild(document.createElement("thead")).appendChild(th);
    var tb = t.appendChild(document.createElement("tbody"));
    L.slice().reverse().forEach(function (r) {
      var tr = document.createElement("tr");
      [(r.side === "top" ? "T-" : "B-") + r.id, tx(r.side), VQ.t(r.horizon), tx(r.status) || r.status, VQ.pct(r.mu, 1), VQ.pct(r.exc, 1),
       r.right == null ? "–" : tx(r.right ? "yes" : "no"), r.out80 == null ? "–" : tx(r.out80 ? "no" : "yes")]
        .forEach(function (v) { var td = document.createElement("td"); td.textContent = v; tr.appendChild(td); });
      tb.appendChild(tr);
    });
    var w = document.createElement("div"); w.className = "vq-tscroll"; w.appendChild(t); box.appendChild(w);
  }

  function drawAll() { try { rel(); contrib(); bk(); } catch (e) { VQ.fail(F.rel, e); } }
  function open(sym) {
    if (!sym) return;
    S.sym = sym;
    VQ.load("data/stock/" + sym + ".json").then(function (d) { if (S.sym === sym) { S.data = d; drawAll(); } }).catch(function () { S.data = null; drawAll(); });
  }
  var w0 = 0;
  VQ.lazy(sec, function () {
    Promise.all([VQ.load("data/ledger.json").catch(function () { return null; })].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
      .then(function (r) {
        S.led = r[0]; VQ.HZ.forEach(function (h, i) { S.fc[h] = r[i + 1]; });
        open(VQ.st.s); w0 = VQ.width(sec);
        VQ.on("state", function (d) { if (d.changed.indexOf("s") >= 0) open(VQ.st.s); });
        VQ.onLang(drawAll);
        window.addEventListener("resize", function () { var w = VQ.width(sec); if (Math.abs(w - w0) > 20) { w0 = w; drawAll(); } });
      }).catch(function (e) { VQ.fail(F.rel, e); });
  }, "600px");
})();
