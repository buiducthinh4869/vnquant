/* vnquant v3, stock page (stock.html?s=XXX): summary card of both models, ICC against the sector median, ROE and the
   forecast fade at the sector's ω, contributions of block A (value) and block B (short term), past forecasts against outcomes.
   Reads stock/{SYM}.json key "v3". */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { hz: "Horizon", rank: "Rank", est: "Estimate", rng: "80% range", p: "P(beat)", none: "This stock has no v1.0 data.",
          icc: "ICC of the stock", sec: "sector median", takei: "ICC on {d}: {a} points from the market median; the sector median is {b}.",
          roe: "ROE, 4 quarters", fade: "fade at ω = {w}", taker: "Last ROE {a}. With ω = {w} the gap to the median ({m}) shrinks by about {k}% a year.",
          A: "Block A (value, ICC)", B: "Block B (short term)", takea: "Over the last 12 months, block A added {a} points to the month estimate on average and block B {b}.",
          fc: "Estimate", out: "Outcome", takep: "{n} past month estimates of the validation run (2019–2022) have a due outcome; {k} had the right sign.", nopast: "No past estimate of v1.0 has a due outcome yet.", med: "market median", cap: "The estimated ω is {w}; the ICC caps it at 0.94.", M: "no ICC", Ml: "Missing ICC (indicator)",
          takem: "In {n} of these months the stock had no ICC: then block A is empty and the missing-ICC indicator added {m} points on average.",
          titlecard: "{s}: rank {a} of {n} by fm-0.9 and {b} by struct-1.0 at the month horizon.",
          v1from: "model v1.0 →", valid: "← validation run" },
    vi: { hz: "Tầm", rank: "Hạng", est: "Ước lượng", rng: "Khoảng 80%", p: "P(vượt)", none: "Mã này chưa có dữ liệu của v1.0.",
          icc: "ICC của mã", sec: "trung vị ngành", takei: "ICC ngày {d}: {a} điểm so với trung vị thị trường; trung vị ngành là {b}.",
          roe: "ROE 4 quý", fade: "đường phai với ω = {w}", taker: "ROE gần nhất {a}. Với ω = {w}, khoảng cách tới trung vị ({m}) thu hẹp khoảng {k}% mỗi năm.",
          A: "Khối A (giá trị, ICC)", B: "Khối B (ngắn hạn)", takea: "Trong 12 tháng gần nhất, khối A cộng trung bình {a} điểm vào ước lượng tầm tháng và khối B {b} điểm.",
          fc: "Ước lượng", out: "Kết quả", takep: "{n} ước lượng tầm tháng của bản kiểm định (2019–2022) đã có kết quả; {k} đúng dấu.", nopast: "Chưa có ước lượng nào trước đây của v1.0 đến hạn.", med: "trung vị thị trường", cap: "ω ước lượng là {w}; ICC giới hạn ở 0,94.", M: "thiếu ICC", Ml: "Thiếu ICC (biến chỉ báo)",
          takem: "Trong {n} tháng đó mã không có ICC: khi ấy khối A để trống và biến chỉ báo thiếu ICC cộng trung bình {m} điểm.",
          titlecard: "{s}: hạng {a} trên {n} theo fm-0.9 và {b} theo struct-1.0 ở tầm tháng.",
          v1from: "mô hình v1.0 →", valid: "← bản kiểm định" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var F = {}; ["card", "sicc", "roe", "ab", "past"].forEach(function (k) { F[k] = document.querySelector('[data-vq="' + k + '"]'); });
  if (!F.card) return;
  var cur = null, meta = null;
  function title() {
    var h = document.querySelector(".vq-st-title"), l = document.querySelector(".vq-st-lede"), s = VQ.st.s;
    if (!h) return;
    var nm = meta && VQ.name ? VQ.name(meta) : ""; h.textContent = s ? s + (nm && nm !== s ? " · " + nm : "") : "";
    l.textContent = meta ? [VQ.sector ? VQ.sector(meta) : "", meta.board].filter(Boolean).join(" · ") : "";
    if (s) { document.title = s + " | vnquant"; document.documentElement.setAttribute("data-title-en", s + " | vnquant"); document.documentElement.setAttribute("data-title-vi", s + " | vnquant"); }
  }

  function lines(fig, series, opt) {
    var plot = fig.querySelector(".hs-plot"), W = VQ.width(plot), H = opt.H || 220, narrow = W < 560, m = { l: 40, r: narrow ? 12 : 110, t: 16, b: 24 };
    var lg = fig.querySelector(".hs-legend");
    if (lg) {
      lg.textContent = "";
      series.concat(opt.extra || []).forEach(function (s) {
        var k = document.createElement("span"); k.className = "vq-key" + (s.dot ? " vq-key-dot" : ""); k.style.setProperty("--k", s.c); k.textContent = s.long || s.n; lg.appendChild(k);
      });
    }
    plot.textContent = "";
    var all = [].concat.apply([], series.map(function (s) { return s.d; }));
    if (!all.length) return;
    var x = (opt.x || d3.scaleTime()).domain(opt.xd || d3.extent(all, function (r) { return r[0]; })).range([m.l, W - m.r]);
    var y = d3.scaleLinear().domain(opt.yd || d3.extent(all.map(function (r) { return r[1]; }).concat(opt.zero ? [0] : []))).nice().range([H - m.b, m.t]).clamp(true);
    var yt = y.ticks(5), ys = yt.length > 1 ? Math.abs(yt[1] - yt[0]) : 1, yd = Math.max(0, Math.ceil(-Math.log10(ys) - 1e-9));
    var svg = d3.select(plot).append("svg").attr("width", W).attr("height", H).attr("role", "img");
    svg.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x).ticks(W < 500 ? 3 : 6).tickSizeOuter(0).tickFormat(opt.xf || null));
    svg.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return VQ.num(v, yd); }).tickSizeOuter(0));
    if (opt.split) {
      var xs = x(new Date(opt.split));
      if (xs > m.l && xs < W - m.r) {
        svg.append("line").attr("x1", xs).attr("x2", xs).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "2 3");
        svg.append("text").attr("class", "hs-tick").attr("x", xs + 4).attr("y", m.t + 8).text(t("v1from"));
        if (!narrow) svg.append("text").attr("class", "hs-tick").attr("x", xs - 4).attr("y", m.t + 8).attr("text-anchor", "end").text(t("valid"));
      }
    }
    if (opt.zero) svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", VQ.C.muted);
    series.forEach(function (s) {
      if (!s.d.length) return;
      svg.append("path").datum(s.d).attr("fill", "none").attr("stroke", s.c).attr("stroke-width", s.w || 1.8).attr("stroke-dasharray", s.dash || null)
        .attr("d", d3.line().defined(function (r) { return r[1] != null; }).x(function (r) { return x(r[0]); }).y(function (r) { return y(r[1]); }));
      if (narrow) return;
      var dd = s.d.filter(function (r) { return r[1] != null; }); if (!dd.length) return;
      var l = s.start ? dd[0] : dd[dd.length - 1];
      svg.append("text").attr("class", "hs-tick").attr("fill", s.c).attr("x", x(l[0]) + (s.start ? 0 : 4)).attr("y", y(l[1]) + (s.start ? -8 : 4) + (s.dy || 0)).text(s.n);
    });
    return { svg: svg, x: x, y: y };
  }

  function card(o) {
    var box = F.card.querySelector(".hs-plot");
    box.textContent = "";
    var tb = document.createElement("table"); tb.className = "vq-table";
    var h = tb.createTHead().insertRow();
    [t("hz"), t("rank"), t("est"), t("rng"), t("p")].forEach(function (x) { var th = document.createElement("th"); th.textContent = x; h.appendChild(th); });
    var b = tb.createTBody();
    VQ.MODELS.forEach(function (mm) {
      var hr = b.insertRow(), hc = hr.insertCell(); hc.colSpan = 5; hc.className = "vq-grp"; hc.textContent = VQ.modelName ? VQ.modelName(mm) : mm;
      VQ.HZ4.forEach(function (hz) {
        var r = ((o.now || {})[mm] || {})[hz];
        var tr = b.insertRow();
        [VQ.t(hz), r ? r[0] + "/" + r[1] : "–", r ? VQ.pct(r[2], 1) : "–",
         r ? VQ.pct(r[3], 0) + "…" + VQ.pct(r[4], 0) : "–", r && r[5] != null ? VQ.num(r[5] * 100, 0) + "%" : "–"].forEach(function (v, j) { var c = tr.insertCell(); c.textContent = v; if (j) c.className = "num"; });
      });
    });
    var w = document.createElement("div"); w.className = "vq-scroll"; w.appendChild(tb); box.appendChild(w);
  }

  function draw() {
    var o = cur || {};
    [F.sicc, F.roe, F.ab, F.past].forEach(function (f) { if (f) { f.querySelector(".hs-take").textContent = ""; f.querySelector(".hs-plot").textContent = ""; } });
    if (!cur) { F.card.querySelector(".hs-take").textContent = t("none"); F.card.querySelector(".hs-plot").textContent = ""; return; }
    var f9 = ((o.now || {})["fm-0.9"] || {}).month, s1 = ((o.now || {})["struct-1.0"] || {}).month;
    F.card.querySelector(".hs-take").textContent = f9 && s1 ? fill(t("titlecard"), { s: VQ.st.s, a: f9[0], n: f9[1], b: s1[0] }) : "";
    card(o);
    if (o.icc && o.icc.length && F.sicc) {
      var d1 = o.icc.map(function (r) { return [new Date(r[0]), r[1]]; }), d2 = o.icc.map(function (r) { return [new Date(r[0]), r[2]]; });
      lines(F.sicc, [{ d: d2, c: VQ.C.muted, n: t("sec"), dash: "4 3", dy: 10 }, { d: d1, c: VQ.C.ink, n: VQ.st.s }], { zero: true });
      var l = o.icc[o.icc.length - 1];
      F.sicc.querySelector(".hs-take").textContent = fill(t("takei"), { d: VQ.date(l[0]), a: (l[1] > 0 ? "+" : "") + VQ.num(l[1], 1), b: (l[2] > 0 ? "+" : "") + VQ.num(l[2], 1) });
    }
    if (o.roe && o.roe.length && F.roe) {
      var hist = o.roe.map(function (r) { return [new Date(r[0]), r[1]]; }), s = [{ d: hist, c: VQ.C.ink, n: t("roe"), start: true }];
      if (o.fade) {
        var t0 = new Date(o.fade.date);
        var fd = o.fade.path.map(function (p) { var d = new Date(t0); d.setFullYear(d.getFullYear() + p[0]); return [d, p[1]]; });
        var wu = Math.min(0.94, Math.max(0, o.fade.omega));
        s.push({ d: fd, c: "#5a4ac4", n: fill(t("fade"), { w: VQ.num(wu, 2) }), dash: "5 3" });
        s.push({ d: [[hist[0][0], o.fade.med], [fd[fd.length - 1][0], o.fade.med]], c: VQ.C.muted, n: t("med"), dash: "2 3", w: 1 });
        F.roe.querySelector(".hs-take").textContent = fill(t("taker"), { a: VQ.num(hist[hist.length - 1][1], 1) + "%", w: VQ.num(wu, 2),
          m: VQ.num(o.fade.med, 1) + "%", k: VQ.num((1 - wu) * 100, 0) }) + (wu < o.fade.omega ? " " + fill(t("cap"), { w: VQ.num(o.fade.omega, 2) }) : "");
      }
      lines(F.roe, s, { zero: true });
    }
    if (o.ab && o.ab.length && F.ab) {
      var col = function (i) { return o.ab.map(function (r) { return [new Date(r[0]), r[i] === undefined ? null : r[i]]; }); };
      var ser = [{ d: col(1), c: "#5a4ac4", n: "A", long: t("A") }, { d: col(2), c: "#2a6fc0", n: "B", long: t("B") }];
      if (o.ab[0].length > 3) ser.push({ d: col(3), c: VQ.C.muted, n: t("M"), long: t("Ml"), dash: "4 3" });
      lines(F.ab, ser, { zero: true, split: "2023-01-01" });
      var rec = o.ab.slice(-12), mean = function (i) { return d3.mean(rec, function (r) { return r[i] == null ? 0 : r[i]; }) || 0; };
      var nmiss = rec.filter(function (r) { return r[1] == null; }).length;
      F.ab.querySelector(".hs-take").textContent = fill(t("takea"), { a: VQ.num(mean(1), 2), b: VQ.num(mean(2), 2) })
        + (nmiss ? " " + fill(t("takem"), { n: nmiss, m: VQ.num(mean(3), 2) }) : "");
    }
    if (o.past && o.past.length && F.past) {
      var due = o.past.filter(function (r) { return r[2] != null; });
      var ov = due.map(function (q) { return q[2]; }).sort(d3.ascending), ev = o.past.map(function (q) { return q[1]; });
      var yd2 = due.length ? [Math.min(d3.min(ev), d3.quantile(ov, 0.05)), Math.max(d3.max(ev), d3.quantile(ov, 0.95))] : null;
      var r = lines(F.past, [{ d: o.past.map(function (q) { return [new Date(q[0]), q[1]]; }), c: VQ.MC["struct-1.0"], n: t("fc") }], { zero: true, H: 240, yd: yd2, split: "2023-01-01", extra: [{ c: VQ.C.ink, n: t("out"), dot: true }] });
      if (r && due.length) {
        r.svg.selectAll("circle.o").data(due).join("circle").attr("class", "o").attr("r", 2.5).attr("cx", function (q) { return r.x(new Date(q[0])); })
          .attr("cy", function (q) { return r.y(q[2]); }).attr("fill", VQ.C.ink).attr("fill-opacity", 0.5);
      }
      var k = due.filter(function (q) { return (q[1] >= 0) === (q[2] >= 0); }).length;
      F.past.querySelector(".hs-take").textContent = due.length ? fill(t("takep"), { n: due.length, k: k }) : t("nopast");
    }
  }
  function open(s) {
    if (!s) { cur = null; draw(); return; }
    VQ.load("data/stock/" + s + ".json").then(function (d) { cur = d.v3 || null; meta = d; title(); draw(); }).catch(function () { cur = null; meta = null; title(); draw(); });
  }
  VQ.lazy(F.card, function () {
    open(VQ.st.s);
    VQ.on("state", function (d) { if (d.changed.indexOf("s") >= 0) open(VQ.st.s); });
    VQ.onLang(function () { title(); draw(); });
    var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(draw, 150); });
  }, "600px");
})();
