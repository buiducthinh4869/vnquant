/* vnquant section 5, second figure: streamgraph of net buying by sector, month by month, for foreign investors or for
   securities firms trading on their own account (pills). Positive months stack above zero, negative below
   (d3.stackOffsetDiverging). The six sectors with the largest total absolute flow get a colour (validated categorical
   palette of the storm atlas) and a label on the area; the rest are one grey band "other sectors".
   Data: data/mechanisms.json, flows {months, sessions, sectors, foreign, prop}: VND billion per sector and month,
   sums over stocks (no single stock, no daily series). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { foreign: "Foreign investors", prop: "Securities firms", other: "Other sectors", unit: "VND bn, net buying per month",
          take: "Over the last 12 months, {who} bought the most, net, in {a} ({va}) and sold the most, net, in {b} ({vb}).",
          none: "No flow data for this group yet.", part: "{n} sessions so far", note: "Sums over the stocks of each sector, purchases minus sales in value. The last month may be incomplete." },
    vi: { foreign: "Khối ngoại", prop: "Tự doanh", other: "Ngành khác", unit: "tỷ đồng, mua ròng mỗi tháng",
          take: "Trong 12 tháng gần nhất, {who} mua ròng nhiều nhất ở ngành {a} ({va}) và bán ròng nhiều nhất ở ngành {b} ({vb}).",
          none: "Chưa có số liệu dòng tiền cho nhóm này.", part: "mới có {n} phiên", note: "Cộng trên các mã của từng ngành, giá trị mua trừ giá trị bán. Tháng cuối có thể chưa đủ phiên." }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var PAL = ["#2a6fc0", "#d9632e", "#179a6c", "#c98a00", "#c95f8c", "#5a4ac4"], OTHER = "#b9b5ac";
  var fig = document.querySelector('[data-vq="flows"]');
  if (!fig) return;
  var F = null, who = "foreign", w0 = 0;

  function bn(v) { return (v > 0 ? "+" : "") + VQ.num(v, Math.abs(v) < 10 ? 1 : 0) + " " + (VQ.lang() === "vi" ? "tỷ" : "bn"); }

  function series() {
    var X = F[who];
    if (!X) return null;
    var tot = F.sectors.map(function (c, i) { return [i, d3.sum(X[i], function (v) { return Math.abs(v || 0); })]; }).sort(function (a, b) { return b[1] - a[1]; });
    var keep = tot.slice(0, 6).filter(function (t) { return t[1] > 0; }).map(function (t) { return t[0]; });
    var rows = F.months.map(function (m, j) {
      var o = { m: m, j: j, other: 0 };
      F.sectors.forEach(function (c, i) { var v = X[i][j] || 0; if (keep.indexOf(i) >= 0) o[c] = v; else o.other += v; });
      return o;
    });
    return { keys: keep.map(function (i) { return F.sectors[i]; }).concat(["other"]), rows: rows, X: X };
  }

  function draw() {
    var plot = fig.querySelector(".hs-plot"), take = fig.querySelector(".hs-take"), leg = fig.querySelector(".hs-legend"), note = fig.querySelector(".hs-note");
    var bar = fig.querySelector(".vq-fwho");
    bar.textContent = "";
    ["foreign", "prop"].forEach(function (k) {
      var b = document.createElement("button"); b.type = "button"; b.className = "hs-pill"; b.textContent = tx(k);
      b.setAttribute("aria-pressed", String(k === who)); b.addEventListener("click", function () { who = k; draw(); }); bar.appendChild(b);
    });
    plot.textContent = ""; leg.textContent = ""; take.textContent = ""; note.textContent = tx("note");
    var S = series();
    if (!S) { take.textContent = tx("none"); return; }
    var W = VQ.width(plot), narrow = W < 600, H = narrow ? 260 : 320, m = { t: 14, r: narrow ? 8 : 120, b: 24, l: 48 };
    var col = function (k) { var i = S.keys.indexOf(k); return k === "other" ? OTHER : PAL[i]; };
    var stack = d3.stack().keys(S.keys).offset(d3.stackOffsetDiverging)(S.rows);
    var lo = d3.min(stack, function (l) { return d3.min(l, function (p) { return p[0]; }); }), hi = d3.max(stack, function (l) { return d3.max(l, function (p) { return p[1]; }); });
    var x = d3.scalePoint().domain(S.rows.map(function (r) { return r.m; })).range([m.l, W - m.r]);
    var y = d3.scaleLinear().domain([Math.min(0, lo), Math.max(0, hi)]).nice(4).range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img").attr("aria-label", tx(who) + ", " + tx("unit"));
    y.ticks(4).forEach(function (v) {
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule).attr("stroke-width", v === 0 ? 0.8 : 1);
      svg.append("text").attr("class", "vq-lab-m").attr("x", m.l - 6).attr("y", y(v)).attr("dy", "0.34em").attr("text-anchor", "end").text(VQ.num(v));
    });
    S.rows.forEach(function (r, j) { if (r.m.slice(5) === "01") svg.append("text").attr("class", "vq-lab-m").attr("x", x(r.m)).attr("y", H - 6).attr("text-anchor", "middle").text(r.m.slice(0, 4)); });
    var area = d3.area().curve(d3.curveMonotoneX).x(function (p) { return x(p.data.m); }).y0(function (p) { return y(p[0]); }).y1(function (p) { return y(p[1]); });
    svg.append("g").selectAll("path").data(stack).join("path").attr("d", area).attr("fill", function (l) { return col(l.key); }).attr("fill-opacity", 0.85)
      .attr("stroke", "#faf9f5").attr("stroke-width", 0.5);
    /* direct labels at the right end (wide screens), legend always */
    var name = function (k) { return k === "other" ? tx("other") : VQ.secName(k); };
    if (!narrow) {
      var last = S.rows.length - 1, ends = stack.map(function (l) { var p = l[last]; return { k: l.key, y: y((p[0] + p[1]) / 2), h: Math.abs(y(p[0]) - y(p[1])) }; })
        .filter(function (e) { return e.h > 2; }).sort(function (a, b) { return a.y - b.y; });
      for (var i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
      ends.forEach(function (e) { svg.append("text").attr("class", "vq-lab").attr("x", W - m.r + 6).attr("y", e.y).attr("dy", "0.34em").attr("fill", col(e.k)).style("font-size", "11px").text(name(e.k)); });
    }
    S.keys.forEach(function (k) {
      var sp = document.createElement("span"), sw = document.createElement("i");
      sp.className = "vq-key"; sw.style.background = col(k); sp.appendChild(sw); sp.appendChild(document.createTextNode(name(k))); leg.appendChild(sp);
    });
    var u = document.createElement("span"); u.className = "vq-key"; u.textContent = "· " + tx("unit"); leg.appendChild(u);
    /* hover: month card */
    var guide = svg.append("line").attr("y1", m.t).attr("y2", H - m.b).attr("stroke", "#1f5f7a").attr("display", "none");
    svg.append("rect").attr("x", m.l).attr("y", m.t).attr("width", W - m.r - m.l).attr("height", H - m.t - m.b).attr("fill", "transparent")
      .on("pointermove", function (ev) {
        var px = d3.pointer(ev)[0], j = Math.max(0, Math.min(S.rows.length - 1, Math.round((px - m.l) / (x.step() || 1)))), r = S.rows[j];
        guide.attr("display", null).attr("x1", x(r.m)).attr("x2", x(r.m));
        var lines = S.keys.map(function (k) { return { text: name(k) + ": " + bn(r[k]) }; });
        if (F.sessions && j === S.rows.length - 1) lines.push({ text: fill(tx("part"), { n: F.sessions[j] }), muted: true });
        VQ.tip(ev, tx(who) + " · " + r.m.slice(5) + "/" + r.m.slice(0, 4), lines);
      })
      .on("pointerleave", function () { guide.attr("display", "none"); VQ.untip(); });
    /* take: last 12 months, by sector (all sectors, not only the coloured ones) */
    var n = F.months.length, sums = F.sectors.map(function (c, i) { return [c, d3.sum(S.X[i].slice(Math.max(0, n - 12)), function (v) { return v || 0; })]; })
      .sort(function (a, b) { return b[1] - a[1]; });
    if (sums.length > 1) take.textContent = fill(tx("take"), { who: tx(who).toLowerCase(), a: VQ.secName(sums[0][0]), va: bn(sums[0][1]), b: VQ.secName(sums[sums.length - 1][0]), vb: bn(sums[sums.length - 1][1]) });
  }

  VQ.onLang(function () { if (F) draw(); });
  window.addEventListener("resize", function () { var w = VQ.width(fig); if (F && Math.abs(w - w0) > 20) { w0 = w; draw(); } });
  VQ.lazy(fig, function () {
    VQ.load("data/mechanisms.json").then(function (d) {
      if (!d.flows) return;
      F = d.flows; fig.hidden = false; w0 = VQ.width(fig); draw();
    }).catch(function (e) { VQ.fail(fig, e); });
  });
})();
