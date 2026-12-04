/* vnquant section 3: which signals are paying off? Small multiples, one per signal, one shared y scale: the payoff added up
   month by month (sum of the monthly Fama–MacBeth λ̂ from the first month with data). Signals with an expected sign of −
   are drawn the way the idea bets (low minus high), so a rising line always means the idea has been paying.
   Pale bands: months whose market volatility (σ_m at formation) is above the median. Thin lines: start of the check years,
   of the one-time test and of live forecasts. Grey line: the signal did not pass its gate in 2010–2019 (mechanisms.json
   features[].gate). Hover: guide line through every panel with that month's λ̂ (as hs-guide in the housing atlas).
   Play: a cursor sweeps the months; the bar chart under the panels shows that month's payoff of every signal.
   Also fills the numbers table in About (.vq-mech-table). Data: data/mechanisms.json (features, cum). */
(function () {
  "use strict";
  var VQ = window.VQ, d3 = window.d3;
  var fig = document.querySelector('[data-vq="cum"]');
  if (!fig) return;
  var TX = {
    en: { take: "In 2010–2019 {list} passed the test, in the direction set before estimation. Since 2020 {chg} turned the other way.",
          takeNone: "In 2010–2019 no signal passed its test, so every line is grey: {nc}.",
          takeChg0: "Since 2020 none of them has turned the other way.",
          lowhigh: "low minus high", highlow: "high minus low", nosign: "no sign set: high minus low",
          valid: "check", holdout: "test", live: "live", now: "Back to all months", step: ["month", "tháng"],
          month: "Payoff in {m}", cum: "Added up to then", bars: "Payoff of each signal in {m}", hiv: "High market swings",
          grey: "Grey: {nc} in 2010–2019", nodata: "no data yet",
          note: "Payoffs per month, over the market, for a portfolio long the stocks on the idea's side of the signal and short the other side (signals ranked from −0.5 to +0.5). Added up without compounding. Months with high market swings: market volatility over the last 21 sessions above its median.",
          up: "+", down: "−", none: "none set", pass: "passed", t: "t", months: "{n} months",
          expect: "Expected sign" },
    vi: { take: "Trong 2010–2019, {list} qua kiểm định, theo đúng chiều đặt trước khi ước lượng. Từ 2020, {chg} đổi chiều.",
          takeNone: "Trong 2010–2019 chưa tín hiệu nào qua kiểm định, nên mọi đường màu xám: {nc}.",
          takeChg0: "Từ 2020, chưa tín hiệu nào trong số đó đổi chiều.",
          lowhigh: "thấp trừ cao", highlow: "cao trừ thấp", nosign: "không đặt chiều: cao trừ thấp",
          valid: "kiểm định", holdout: "kiểm tra", live: "thực", now: "Về mọi tháng", step: ["month", "tháng"],
          month: "Sinh lời tháng {m}", cum: "Cộng dồn đến tháng đó", bars: "Sinh lời của từng tín hiệu trong tháng {m}", hiv: "Thị trường biến động mạnh",
          grey: "Xám: {nc} trong 2010–2019", nodata: "chưa có dữ liệu",
          note: "Sinh lời mỗi tháng so với thị trường của danh mục mua các mã ở phía tín hiệu đặt cược và bán các mã ở phía kia (tín hiệu xếp hạng từ −0,5 đến +0,5). Cộng dồn, không tính lãi kép. Tháng biến động mạnh: độ biến động thị trường 21 phiên trên trung vị.",
          up: "+", down: "−", none: "không đặt", pass: "qua kiểm định", t: "t", months: "{n} tháng",
          expect: "Chiều kỳ vọng" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var M, P = { i: null }, L = null, hovI = null;
  var plot = fig.querySelector(".hs-plot"), cbar = fig.querySelector(".vq-cumbar"), cnt = fig.querySelector(".vq-tcount");
  var lab = function (f) { return VQ.lang() === "vi" ? f.label_vi : f.label_en; };
  var ok = function (f) { return f.gate === "pass"; };
  var sgn = function (f) { return f.prior_sign < 0 ? -1 : 1; };
  var mon = function (iso) { var p = iso.split("-"); return VQ.lang() === "vi" ? p[1] + "/" + p[0] : ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+p[1] - 1] + " " + p[0]; };

  /* series per signal: monthly payoff on the idea's side and its running sum (null before the first month with data) */
  function series() {
    var c = M.cum;
    return M.features.filter(function (f) { return c.lam[f.key]; }).map(function (f) {
      var s = 0, seen = false, k = sgn(f);
      var v = c.lam[f.key].map(function (x) { if (x != null) { seen = true; s += k * x; } return seen ? s : null; });
      var raw = c.lam[f.key].map(function (x) { return x == null ? null : k * x; });
      return { f: f, cum: v, m: raw, any: seen };
    });
  }

  function draw() {
    var c = M.cum, S = series(), W = VQ.width(plot), cols = W >= 900 ? 4 : W >= 560 ? 3 : 2;
    var gap = 14, pw = (W - gap * (cols - 1)) / cols, ph = W < 560 ? 92 : 108, th = 30, ah = 16, rows = Math.ceil(S.length / cols);
    var H = rows * (th + ph + ah + 10);
    var dates = c.dates.map(function (d) { return new Date(d); });
    var x = d3.scaleTime().domain([dates[0], dates[dates.length - 1]]).range([0, pw]);
    var all = []; S.forEach(function (s) { s.cum.forEach(function (v) { if (v != null) all.push(v); }); });
    var y = d3.scaleLinear().domain(d3.extent(all.concat([0]))).nice(4).range([ph, 0]);
    plot.textContent = "";
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img")
      .attr("aria-label", fill(tx("months"), { n: dates.length }));
    var hiRuns = [], a = null;
    c.hi_vol.forEach(function (h, i) { if (h && a == null) a = i; if ((!h || i === c.hi_vol.length - 1) && a != null) { hiRuns.push([a, h ? i : i - 1]); a = null; } });
    /* fewer stripes: join runs less than 3 months apart, drop single months */
    hiRuns = hiRuns.reduce(function (o, r) { var l = o[o.length - 1]; if (l && r[0] - l[1] <= 3) l[1] = r[1]; else o.push(r.slice()); return o; }, [])
      .filter(function (r) { return r[1] > r[0]; });
    var bx = { valid: new Date(c.bounds.valid), holdout: new Date(c.bounds.holdout), live: new Date(c.bounds.live) };
    var panels = [];
    S.forEach(function (s, i) {
      var cx = (i % cols) * (pw + gap), cy = Math.floor(i / cols) * (th + ph + ah + 10);
      var g = svg.append("g").attr("transform", "translate(" + cx + "," + (cy + th) + ")");
      var col = ok(s.f) ? VQ.C.groups[s.f.group] : VQ.C.none;
      var name = lab(s.f), t = name;
      while (VQ.textW(t, 12) > pw && t.length > 3) t = t.slice(0, -2);
      if (t !== name) t = t.replace(/\s+$/, "") + "…";
      svg.append("text").attr("class", "vq-lab").attr("x", cx).attr("y", cy + 12).style("font-weight", 500).text(t);
      svg.append("text").attr("class", "vq-lab-m").attr("x", cx).attr("y", cy + 25).style("font-size", "10.5px")
        .text(s.f.prior_sign < 0 ? tx("lowhigh") : s.f.prior_sign > 0 ? tx("highlow") : tx("nosign"));
      hiRuns.forEach(function (r) { g.append("rect").attr("x", x(dates[r[0]])).attr("width", Math.max(1, x(dates[r[1]]) - x(dates[r[0]]) + pw / dates.length)).attr("y", 0).attr("height", ph).attr("fill", "#f3f0e8"); });
      y.ticks(3).forEach(function (v) { g.append("line").attr("x1", 0).attr("x2", pw).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule).attr("stroke-width", v === 0 ? 0.8 : 1); });
      if (i % cols === 0) [y.domain()[1], y.domain()[0]].forEach(function (v) { if (v !== 0) g.append("text").attr("class", "vq-lab-m").attr("x", 2).attr("y", y(v) < 12 ? y(v) + 11 : y(v) - 3).style("font-size", "10px").text(VQ.pct(v, 0)); });
      ["valid", "holdout", "live"].forEach(function (k) {
        if (bx[k] > dates[dates.length - 1] && k !== "valid") return;
        var xv = x(bx[k]);
        if (xv < 0 || xv > pw) return;
        g.append("line").attr("x1", xv).attr("x2", xv).attr("y1", 0).attr("y2", ph).attr("stroke", VQ.C.muted).attr("stroke-width", 0.6);
        if (i === 0) g.append("text").attr("class", "vq-lab-m").attr("x", xv + 3).attr("y", 10).style("font-size", "10px").text(tx(k));
      });
      if (!s.any) g.append("text").attr("class", "vq-lab-m").attr("x", pw / 2).attr("y", ph / 2).attr("text-anchor", "middle").text(tx("nodata"));
      var line = d3.line().defined(function (v) { return v != null; }).x(function (v, j) { return x(dates[j]); }).y(function (v) { return y(v); });
      g.append("path").attr("d", line(s.cum)).attr("fill", "none").attr("stroke", col).attr("stroke-width", 1.6).attr("stroke-linejoin", "round");
      var ax = g.append("g").attr("transform", "translate(0," + ph + ")");
      [2010, 2015, 2020].forEach(function (yr) { var xv = x(new Date(yr + "-01-01")); if (xv >= 0 && xv <= pw) ax.append("text").attr("class", "vq-lab-m").attr("x", xv).attr("y", 13).attr("text-anchor", "middle").style("font-size", "10px").text(yr); });
      var guide = g.append("g").attr("display", "none");
      guide.append("line").attr("y1", 0).attr("y2", ph).attr("stroke", "#1f5f7a").attr("stroke-width", 1);
      guide.append("circle").attr("r", 3).attr("fill", col);
      guide.append("text").attr("class", "vq-lab vq-halo").attr("y", 11).style("font-size", "10.5px");
      g.append("rect").attr("width", pw).attr("height", ph).attr("fill", "transparent").attr("data-i", i);
      panels.push({ s: s, g: g, guide: guide, cx: cx, cy: cy + th });
    });
    L = { x: x, y: y, dates: dates, panels: panels, pw: pw, ph: ph, W: W };
    svg.on("pointermove", function (e) {
      var pt = d3.pointer(e), p = panels.filter(function (q) { return pt[0] >= q.cx && pt[0] <= q.cx + pw && pt[1] >= q.cy && pt[1] <= q.cy + ph; })[0];
      if (!p) { hovI = null; guides(); VQ.untip(); return; }
      var d = x.invert(pt[0] - p.cx), j = d3.bisector(function (z) { return z; }).center(dates, d);
      hovI = j; guides();
      var s = p.s, rows = [{ text: fill(tx("month"), { m: mon(c.dates[j]) }) + ": " + (s.m[j] == null ? "–" : VQ.pct(s.m[j], 2)) },
        { text: tx("cum") + ": " + (s.cum[j] == null ? "–" : VQ.pct(s.cum[j], 1)) }];
      if (!ok(s.f)) rows.push({ text: VQ.t("noclear"), muted: true });
      VQ.tip(e, lab(s.f), rows);
    }).on("pointerleave", function () { hovI = null; guides(); VQ.untip(); });
    guides();
    text(S);
  }

  /* guide: hovered month, else the Play cursor */
  function guides() {
    if (!L) return;
    var j = hovI != null ? hovI : P.i;
    L.panels.forEach(function (p) {
      if (j == null) { p.guide.attr("display", "none"); return; }
      var xv = L.x(L.dates[j]), v = p.s.cum[j], m = p.s.m[j];
      p.guide.attr("display", null);
      p.guide.select("line").attr("x1", xv).attr("x2", xv);
      p.guide.select("circle").attr("cx", xv).attr("cy", v == null ? -99 : L.y(v));
      p.guide.select("text").attr("x", xv > L.pw * 0.6 ? xv - 4 : xv + 4).attr("text-anchor", xv > L.pw * 0.6 ? "end" : "start")
        .text(m == null ? "" : VQ.pct(m, 1));
    });
    bars(j == null ? M.cum.dates.length - 1 : j);
  }

  /* this month: which signals paid, which cost (sorted; colour only for signals that passed their gate) */
  function bars(j) {
    var S = series().filter(function (s) { return s.m[j] != null; }).sort(function (a, b) { return b.m[j] - a.m[j]; });
    var W = VQ.width(cbar), narrow = W < 560, lw = narrow ? 128 : 220, rh = 18, m = { t: 44, r: 46, b: 4 };
    var H = m.t + S.length * rh + m.b, ext = d3.max(S, function (s) { return Math.abs(s.m[j]); }) || 0.01;
    var x = d3.scaleLinear().domain([-ext, ext]).range([lw + 44, W - m.r]);
    cbar.textContent = "";
    var svg = d3.select(cbar).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("aria-hidden", "true");
    svg.append("text").attr("class", "vq-lab").attr("x", 0).attr("y", 26).style("font-size", "14px").style("font-weight", 500).text(fill(tx("bars"), { m: mon(M.cum.dates[j]) }));
    svg.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m.t - 2).attr("y2", H - m.b).attr("stroke", VQ.C.ink).attr("stroke-width", 0.8);
    S.forEach(function (s, i) {
      var v = s.m[j], yy = m.t + i * rh, c = VQ.col(v, ok(s.f));
      var t = lab(s.f); while (VQ.textW(t, 11) > lw - 8 && t.length > 3) t = t.slice(0, -2);
      svg.append("text").attr("class", "vq-lab").attr("x", lw - 6).attr("y", yy + rh / 2).attr("dy", "0.34em").attr("text-anchor", "end").style("font-size", "11px").text(t === lab(s.f) ? t : t + "…");
      svg.append("rect").attr("x", Math.min(x(0), x(v))).attr("width", Math.abs(x(v) - x(0))).attr("y", yy + 4).attr("height", rh - 8).attr("fill", c);
      svg.append("text").attr("x", v >= 0 ? x(v) + 4 : x(v) - 4).attr("y", yy + rh / 2).attr("dy", "0.34em").attr("text-anchor", v >= 0 ? "start" : "end")
        .attr("fill", VQ.C.ink).style("font-size", "10.5px").text(VQ.pct(v, 1));
    });
  }

  function text(S) {
    var pass = S.filter(function (s) { return ok(s.f); });
    var take = fig.querySelector(".hs-take");
    if (!pass.length) take.textContent = fill(tx("takeNone"), { nc: VQ.t("noclear") });
    else {
      var chg = pass.filter(function (s) { return s.f.valid && s.f.valid.mean != null && s.f.train.mean != null && Math.sign(s.f.valid.mean) !== Math.sign(s.f.train.mean); });
      var t = fill(tx("take"), { list: pass.map(function (s) { return lab(s.f); }).join(", "), chg: chg.map(function (s) { return lab(s.f); }).join(", ") });
      if (!chg.length) t = t.replace(/(\.)[^.]*\.$/, "$1 " + tx("takeChg0"));
      take.textContent = t;
    }
    var j = P.i == null ? M.cum.dates.length - 1 : P.i;
    cnt.querySelector(".hs-tyear").textContent = mon(M.cum.dates[j]);
    cnt.querySelector(".hs-tn").textContent = P.i == null ? " · " + fill(tx("months"), { n: VQ.num(M.cum.dates.length) }) : "";
    var leg = fig.querySelector(".hs-legend");
    leg.textContent = "";
    VQ.GROUPS.forEach(function (g) { var sp = document.createElement("span"), sw = document.createElement("span"); sw.className = "hs-sw"; sw.style.background = VQ.C.groups[g]; sp.appendChild(sw); sp.appendChild(document.createTextNode(VQ.t(g))); leg.appendChild(sp); });
    var gs = document.createElement("span"), gw = document.createElement("span"); gw.className = "hs-sw"; gw.style.background = VQ.C.none; gs.appendChild(gw); gs.appendChild(document.createTextNode(fill(tx("grey"), { nc: VQ.t("noclear") }))); leg.appendChild(gs);
    var hs = document.createElement("span"), hw = document.createElement("span"); hw.className = "hs-sw"; hw.style.background = "#f0ece2"; hw.style.border = "1px solid " + VQ.C.rule; hs.appendChild(hw); hs.appendChild(document.createTextNode(tx("hiv"))); leg.appendChild(hs);
    fig.querySelector(".hs-note").textContent = tx("note");
  }

  /* numbers behind the figure, in About */
  function table() {
    var tb = document.querySelector(".vq-mech-table tbody");
    if (!tb) return;
    tb.textContent = "";
    M.features.forEach(function (f) {
      var tr = document.createElement("tr");
      [lab(f), f.prior_sign > 0 ? tx("up") : f.prior_sign < 0 ? tx("down") : tx("none"),
       VQ.pct(f.train.mean, 2), VQ.num(f.train.t, 2), VQ.pct(f.valid.mean, 2), VQ.num(f.valid.t, 2),
       ok(f) ? tx("pass") : VQ.t("noclear")].forEach(function (v, i) {
        var td = document.createElement("td"); td.textContent = v; if (i >= 2 && i <= 5) td.className = "num"; tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  }

  function redraw() { try { draw(); } catch (e) { VQ.fail(fig, e); } }
  VQ.load("data/mechanisms.json").then(function (d) {
    M = d;
    table(); VQ.onLang(table);
    VQ.lazy(fig, function () {
      VQ.player(fig, {
        n: function () { return M.cum.dates.length; }, label: function (i) { return mon(M.cum.dates[i]); },
        now: function () { return tx("now"); }, step: tx("step"), speed: 1, before: cnt,
        show: function (i) { P.i = i; guides(); text(series()); }
      });
      redraw();
      VQ.onLang(redraw);
      var w = window.innerWidth;
      window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; redraw(); } });
    }, "400px");
  }).catch(function (e) { VQ.fail(fig, e); });
})();
