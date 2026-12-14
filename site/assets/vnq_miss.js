/* vnquant v3, section 3 (main figure) and its small copy on the opening screen: each forecast is a dot, estimate across,
   outcome up (month horizon, miss.json). The regression line and its 90% band are re-estimated as Play adds periods.
   Beside it, the error of each period split into the common part and the stock-specific part. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { x: "Estimate, %", y: "Outcome over the market, %", diag: "estimate = outcome (dashed)", fit: "fitted line, 90% band", few: "Up to {d}: too few periods for a fitted line yet.",
          take: "Up to {d}: a 1-point higher estimate went with a {b}-point higher outcome on average (90% band {lo} to {hi}). A slope of 1 would mean the estimates are right in scale.",
          dec: "Size of the error in {d} (root mean square, points)", common: "(i) common to the period: level and slope", idio: "(iii) specific to each stock",
          ev: "(ii) events the model did not see and (iv) execution are measured only for frozen baskets; none is due yet.",
          now: "All", src: "2020–2022 validation forecasts of {m}, month horizon, half of the stocks drawn. Not frozen forecasts; frozen ones are added as they come due. Open circles: average of each tenth of the estimates. Points beyond the axes are drawn at the edge." },
    vi: { x: "Ước lượng, %", y: "Kết quả vượt thị trường, %", diag: "ước lượng = kết quả (nét đứt)", fit: "đường hồi quy, dải 90%", few: "Đến {d}: chưa đủ kỳ để ước lượng đường hồi quy.",
          take: "Đến {d}: ước lượng cao hơn 1 điểm đi kèm kết quả cao hơn trung bình {b} điểm (dải 90% từ {lo} đến {hi}). Hệ số dốc bằng 1 nghĩa là ước lượng đúng tỷ lệ.",
          dec: "Độ lớn sai lệch kỳ {d} (căn trung bình bình phương, điểm)", common: "(i) chung của kỳ: mức và độ dốc", idio: "(iii) riêng từng mã",
          ev: "(ii) sự kiện mô hình không thấy và (iv) thực thi chỉ đo được với rổ đã đóng băng; chưa có rổ nào đến hạn.",
          now: "Tất cả", src: "Dự báo kiểm định 2020–2022 của {m}, tầm tháng, lấy một nửa số mã. Không phải dự báo đóng băng; dự báo đóng băng được thêm khi đến hạn. Vòng tròn rỗng: trung bình của từng nhóm mười phần trăm ước lượng. Điểm vượt trục được vẽ ở mép." }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var D = null, P = { i: null }, hl = "";

  function stepFmt(sc, n) {
    var tk = sc.ticks(n), st = tk.length > 1 ? Math.abs(tk[1] - tk[0]) : 1, d = Math.max(0, Math.ceil(-Math.log10(st) - 1e-9));
    return function (v) { return VQ.num(v, d); };
  }
  function scatter(el, M, k, opt) {
    var W = VQ.width(el), H = opt.mini ? Math.min(220, W * 0.6) : Math.min(440, Math.max(300, W * 0.7));
    var m = opt.mini ? { l: 30, r: 6, t: 6, b: 22 } : { l: 44, r: 10, t: 12, b: 44 };
    var pts = M.points.filter(function (p) { return p[0] <= k; });
    if (!M._xd) {
      var ax_ = M.points.map(function (p) { return Math.abs(p[1]); }).sort(d3.ascending), ay_ = M.points.map(function (p) { return Math.abs(p[2]); }).sort(d3.ascending);
      M._xd = Math.max(1, d3.quantile(ax_, 0.99)); M._yd = Math.max(5, d3.quantile(ay_, 0.98));
    }
    var X = M._xd;
    var x = d3.scaleLinear().domain([-X, X]).nice().range([m.l, W - m.r]).clamp(true);
    var y = d3.scaleLinear().domain([-M._yd, M._yd]).nice().range([H - m.b, m.t]).clamp(true);
    var svg = d3.select(el).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("role", "img");
    var ax = svg.selectAll("g.ax").data([0]).join("g").attr("class", "ax");
    ax.selectAll("g.xa").data([0]).join("g").attr("class", "xa").attr("transform", "translate(0," + (H - m.b) + ")")
      .call(d3.axisBottom(x).ticks(opt.mini ? 3 : 6).tickFormat(stepFmt(x, opt.mini ? 3 : 6)).tickSizeOuter(0));
    ax.selectAll("g.ya").data([0]).join("g").attr("class", "ya").attr("transform", "translate(" + m.l + ",0)")
      .call(d3.axisLeft(y).ticks(opt.mini ? 3 : 6).tickFormat(function (v) { return VQ.num(v, 0); }).tickSizeOuter(0));
    var dots = svg.selectAll("g.pts").data([0]).join("g").attr("class", "pts");
    dots.selectAll("circle").data(pts).join("circle").attr("r", opt.mini ? 1.4 : 2)
      .attr("cx", function (p) { return x(p[1]); }).attr("cy", function (p) { return y(p[2]); })
      .attr("fill", VQ.C.ink).attr("fill-opacity", function (p) { return p[0] === k ? 0.5 : 0.12; });
    ax.selectAll("line.dg").data([0]).join("line").attr("class", "dg").attr("x1", x(-X)).attr("y1", y(-X)).attr("x2", x(X)).attr("y2", y(X))
      .attr("stroke", VQ.C.muted).attr("stroke-dasharray", "3 3");
    /* averages of each tenth of the estimates, on the same scale */
    var srt = pts.slice().sort(function (a, b) { return a[1] - b[1]; }), dec = [];
    if (!opt.mini && srt.length >= 100) for (var q = 0; q < 10; q++) {
      var part = srt.slice(Math.floor(q * srt.length / 10), Math.floor((q + 1) * srt.length / 10));
      dec.push([d3.mean(part, function (p) { return p[1]; }), d3.mean(part, function (p) { return p[2]; })]);
    }
    svg.selectAll("circle.dec").data(dec).join("circle").attr("class", "dec").attr("r", 5).attr("fill", VQ.C.paper || "#faf9f5")
      .attr("stroke", VQ.C.ink).attr("stroke-width", 1.5).attr("cx", function (d) { return x(d[0]); }).attr("cy", function (d) { return y(d[1]); });
    var f = M.fit[k], xs = d3.range(-X, X + 1e-9, X / 24), few = !(f[4] > 0);
    var band = xs.map(function (v) { var s = Math.sqrt(Math.max(0, f[2] + 2 * v * f[3] + v * v * f[4])); var c = f[0] + f[1] * v; return [v, c - 1.645 * s, c + 1.645 * s, c]; });
    var dur = VQ.reduced() ? 0 : (opt.ms || 0), col = VQ.MC[opt.m] || VQ.C.ink;
    svg.selectAll("path.band").data(few ? [] : [band]).join("path").attr("class", "band").attr("fill", col).attr("fill-opacity", 0.18)
      .transition().duration(dur).attr("d", d3.area().x(function (d) { return x(d[0]); }).y0(function (d) { return y(d[1]); }).y1(function (d) { return y(d[2]); }));
    svg.selectAll("path.fit").data([band]).join("path").attr("class", "fit").attr("fill", "none").attr("stroke", col).attr("stroke-width", 2)
      .transition().duration(dur).attr("d", d3.line().x(function (d) { return x(d[0]); }).y(function (d) { return y(d[3]); }));
    var narrow = W < 560;
    if (!opt.mini) {
      ax.selectAll("text.xl").data([t("x")]).join("text").attr("class", "xl hs-tick").attr("x", W - m.r).attr("y", H - 6).attr("text-anchor", "end").text(String);
      ax.selectAll("text.yl").data([t("y")]).join("text").attr("class", "yl hs-tick").attr("x", m.l + 4).attr("y", m.t + 10).text(String);
      ax.selectAll("text.dl").data(narrow ? [] : [t("diag")]).join("text").attr("class", "dl hs-tick").attr("x", x(X * 0.9)).attr("y", y(X * 0.9) - 6).attr("text-anchor", "end").text(String);
      svg.selectAll("text.fl").data(narrow ? [] : [t("fit")]).join("text").attr("class", "fl hs-tick").attr("fill", col)
        .attr("x", x(-X * 0.95)).attr("y", y(band[1][2]) - 8).attr("text-anchor", "start").text(String);
    }
    return f;
  }

  function decomp(el, M, k) {
    var d = M.decomp[k], W = VQ.width(el), rows = [[t("common"), d[1]], [t("idio"), d[2]]];
    var mx = d3.max(M.decomp, function (r) { return Math.max(r[1], r[2]); });
    var x = d3.scaleLinear().domain([0, mx]).range([0, Math.max(60, W - 48)]);
    var svg = d3.select(el).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", 2 * 40 + 6);
    var g = svg.selectAll("g.r").data(rows).join(function (en) { var e = en.append("g").attr("class", "r"); e.append("text").attr("class", "hs-tick"); e.append("rect"); e.append("text").attr("class", "v hs-tick"); return e; });
    g.attr("transform", function (r, i) { return "translate(0," + (i * 40) + ")"; });
    g.select("text").attr("y", 12).text(function (r) { return r[0]; });
    g.select("rect").attr("y", 18).attr("height", 12).attr("fill", function (r, i) { return i ? VQ.C.muted : VQ.C.ink; })
      .transition().duration(VQ.reduced() ? 0 : 400).attr("width", function (r) { return x(r[1]); });
    g.select("text.v").attr("y", 29).transition().duration(VQ.reduced() ? 0 : 400).attr("x", function (r) { return x(r[1]) + 6; })
      .text(function (r) { return VQ.num(r[1], 1); });
  }

  var fig = document.querySelector('[data-vq="miss"]'), mini = document.querySelector('[data-vq="miss-mini"]');
  function model() { var m = VQ.model ? VQ.model() : "fm-0.9"; return D.models[m] ? m : Object.keys(D.models)[0]; }
  function draw(ms) {
    var m = model(), M = D.models[m], k = P.i == null ? M.dates.length - 1 : P.i;
    if (mini) scatter(mini.querySelector(".hs-plot"), M, M.dates.length - 1, { mini: true, m: m });
    if (!fig || !fig.dataset.on) return;
    if (VQ.modelPills) VQ.modelPills(fig.querySelector(".vq-mp"), function (mm) { VQ.set({ m: mm }); });
    var f = scatter(fig.querySelector(".hs-plot"), M, k, { m: m, ms: ms });
    var s = Math.sqrt(f[4]);
    fig.querySelector(".hs-take").textContent = !(f[4] > 0) ? fill(t("few"), { d: VQ.date(M.dates[k]) }) : fill(t("take"), { d: VQ.date(M.dates[k]), b: VQ.num(f[1], 2), lo: VQ.num(f[1] - 1.645 * s, 2), hi: VQ.num(f[1] + 1.645 * s, 2) });
    fig.querySelector(".vq-dec-h").textContent = fill(t("dec"), { d: VQ.date(M.dates[k]) });
    decomp(fig.querySelector(".vq-dec"), M, k);
    fig.querySelector(".vq-dec-n").textContent = t("ev");
    fig.querySelector(".hs-note").textContent = fill(t("src"), { m: VQ.modelName ? VQ.modelName(m) : m });
  }
  VQ.load("data/miss.json").then(function (d) {
    D = d;
    if (mini) { VQ.lazy(mini, function () { draw(0); }); }
    if (fig) VQ.lazy(fig, function () {
      fig.dataset.on = "1";
      VQ.player(fig, { n: function () { return D.models[model()].dates.length; }, label: function (i) { return VQ.date(D.models[model()].dates[i]); },
        now: function () { return t("now"); }, step: ["month", "tháng"], speed: 1, show: function (i, ms) { P.i = i; draw(ms == null ? 500 : ms); } });
      draw(0);
    });
    VQ.onLang(function () { draw(0); });
    VQ.on("state", function (e) { if (e.changed.indexOf("m") >= 0) draw(500); });
    var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(function () { draw(0); }, 150); });
  }).catch(function (e) { if (fig) VQ.fail(fig, e); });
})();
