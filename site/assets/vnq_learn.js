/* vnquant v3, section 4 (what the model learned after each period: posterior bands of κ and β per horizon, ω by sector)
   and section 5 (is the stated confidence right: reliability of the probabilities, share outside the 80% range). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { kappa: "κ value (ICC)", beta: "β short-term (B)", v1: "v1.0", val: "validation run",
          takek: "P(κ > 0) in model v1.0: {l}. Per month of horizon, κ is {same} ({p}).", same: "about the same at every horizon", differ: "not the same across horizons",
          note4: "Lines and bands: the validation run, which starts from a prior centred on zero in 2015; from 2023 no outcome is used yet (the one-time test is closed), so the line stays flat and the band widens. The dot at the right: model v1.0, whose prior uses 2019–2022.",
          clear: "clear", noclear: "no clear difference yet",
          omega: "Persistence ω of excess ROE by sector, 90% band; the line is the common ω = {w}.",
          takew: "ω lies between {a} and {b} across sectors: about {h}% of a firm's ROE gap to the median is left after one year.",
          rel: "Stated probability of beating the market", freq: "Share that did beat it", out: "Share outside the 80% range",
          taker: "At the {h} horizon, the share that beat the market rose by {b} for each 1 of stated probability ({m}; 1 would be exact): {v}. Outside the 80% range: {o}% of outcomes (20% expected).",
          relok: "the stated probabilities ordered outcomes in the right direction", relweak: "the right direction, but far flatter than stated", relneg: "higher stated probabilities did not go with more outcomes above the market",
          src5: "Validation forecasts 2020–2022 (2023 onward not opened). Groups with fewer than 30 forecasts are not drawn.",
          line20: "20% expected", per: "per month", other: "Other" },
    vi: { kappa: "κ giá trị (ICC)", beta: "β ngắn hạn (B)", v1: "v1.0", val: "bản kiểm định",
          takek: "P(κ > 0) của mô hình v1.0: {l}. Tính theo mỗi tháng của tầm, κ {same} ({p}).", same: "gần như bằng nhau ở mọi tầm", differ: "khác nhau giữa các tầm",
          note4: "Đường và dải: bản kiểm định, bắt đầu từ prior quanh 0 năm 2015; từ 2023 chưa dùng kết quả nào (kiểm định một lần còn đóng), nên đường nằm ngang và dải nở ra. Chấm bên phải: mô hình v1.0, có prior từ 2019–2022.",
          clear: "rõ", noclear: "chưa thấy khác biệt rõ",
          omega: "Độ bền ω của ROE thặng dư theo ngành, dải 90%; đường dọc là ω chung = {w}.",
          takew: "ω nằm trong khoảng {a} đến {b} giữa các ngành: sau một năm còn khoảng {h}% khoảng cách ROE của doanh nghiệp so với trung vị.",
          rel: "Xác suất vượt thị trường đã nêu", freq: "Tỷ lệ thực tế đã vượt", out: "Tỷ lệ ngoài khoảng 80%",
          taker: "Ở tầm {h}, mỗi 1 đơn vị xác suất nêu ra đi kèm tỷ lệ vượt thị trường thực tế tăng {b} ({m}; bằng 1 là khớp): {v}. Ngoài khoảng 80%: {o}% kết quả (kỳ vọng 20%).",
          relok: "xác suất nêu ra xếp đúng chiều kết quả", relweak: "đúng chiều nhưng thoải hơn nhiều so với mức nêu", relneg: "xác suất nêu ra cao hơn không đi kèm nhiều kết quả vượt thị trường hơn",
          src5: "Dự báo kiểm định 2020–2022 (từ 2023 chưa mở). Nhóm có dưới 30 dự báo không được vẽ.",
          line20: "kỳ vọng 20%", per: "mỗi tháng", other: "Khác" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var HN = { week: 0.25, month: 1, quarter: 3, year: 12 };
  var CK = "#5a4ac4", CB = "#2a6fc0";
  var P = null, C = null, cur = { h: "month" };

  /* ------------------------------------------------ section 4 */
  var f4 = document.querySelector('[data-vq="learn"]'), fw = document.querySelector('[data-vq="omega"]');
  function panel(el, hz, W) {
    var path = P.path[hz] || [], v1 = P.v1[hz] || {}, H = 170, m = { l: 50, r: 20, t: 22, b: 22 };
    var div = d3.select(el).append("div").attr("class", "vq-sm");
    var svg = div.append("svg").attr("width", W).attr("height", H);
    svg.append("text").attr("class", "hs-tick vq-smh").attr("x", 0).attr("y", 11).text(VQ.t(hz));
    var dts = path.map(function (r) { return new Date(r[0]); });
    var x = d3.scaleTime().domain([d3.min(dts), new Date(v1.as_of || "2026-12-01")]).range([m.l, W - m.r]);
    var vals = [];
    path.forEach(function (r) { if (r[1] != null) vals.push(r[1] - 1.645 * r[2], r[1] + 1.645 * r[2]); vals.push(r[3] - 1.645 * r[4], r[3] + 1.645 * r[4]); });
    ["kappa", "beta"].forEach(function (k) { if (v1[k]) vals.push(v1[k][0] - 1.645 * v1[k][1], v1[k][0] + 1.645 * v1[k][1]); });
    var y = d3.scaleLinear().domain(d3.extent(vals.concat([0]))).nice().range([H - m.b, m.t]);
    svg.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x).ticks(4).tickSizeOuter(0));
    svg.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y).ticks(4).tickFormat(function (v) { return VQ.pct(v, Math.abs(y.domain()[1]) < 0.05 ? 1 : 0); }).tickSizeOuter(0));
    var xh = x(new Date("2023-01-01")), xe = x(new Date(v1.as_of || "2026-12-01"));
    if (xh < xe) svg.insert("rect", ":first-child").attr("x", xh).attr("width", xe - xh).attr("y", m.t).attr("height", H - m.b - m.t).attr("fill", VQ.C.rule).attr("fill-opacity", 0.5);
    svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0)).attr("stroke", VQ.C.muted);
    [[1, 2, CK, "kappa"], [3, 4, CB, "beta"]].forEach(function (s) {
      var rows = path.filter(function (r) { return r[s[0]] != null; });
      if (!rows.length) return;
      svg.append("path").datum(rows).attr("fill", s[2]).attr("fill-opacity", 0.15)
        .attr("d", d3.area().x(function (r) { return x(new Date(r[0])); }).y0(function (r) { return y(r[s[0]] - 1.645 * r[s[1]]); }).y1(function (r) { return y(r[s[0]] + 1.645 * r[s[1]]); }));
      svg.append("path").datum(rows).attr("fill", "none").attr("stroke", s[2]).attr("stroke-width", 1.5)
        .attr("d", d3.line().x(function (r) { return x(new Date(r[0])); }).y(function (r) { return y(r[s[0]]); }));
      var e = v1[s[3]];
      if (e) {
        var xx = x(new Date(v1.as_of || "2026-12-01"));
        svg.append("line").attr("x1", xx).attr("x2", xx).attr("y1", y(e[0] - 1.645 * e[1])).attr("y2", y(e[0] + 1.645 * e[1])).attr("stroke", s[2]).attr("stroke-width", 2);
        svg.append("circle").attr("cx", xx).attr("cy", y(e[0])).attr("r", 3.5).attr("fill", s[2]);
        svg.append("text").attr("class", "hs-tick").attr("x", xx + 5).attr("y", y(e[0]) + 4).attr("fill", s[2]).text(s[3] === "kappa" ? "κ" : "β");
      }
    });
  }
  function draw4() {
    if (!f4) return;
    var plot = f4.querySelector(".hs-plot"), W = VQ.width(plot);
    plot.textContent = "";
    var cols = W >= 760 ? 2 : 1, w = Math.floor((W - (cols - 1) * 16) / cols);
    VQ.HZ4.forEach(function (hz) { panel(plot, hz, w); });
    var ks = ["month", "quarter", "year"].filter(function (h) { return P.v1[h] && P.v1[h].kappa; });
    f4.querySelector(".hs-take").textContent = fill(t("takek"), {
      l: ks.map(function (h) { var p = P.v1[h].kappa[2]; return VQ.t(h).toLowerCase() + " " + VQ.num(p * 100, 0) + "% (" + (p >= 0.9 ? t("clear") : t("noclear")) + ")"; }).join(", "),
      p: ks.map(function (h) { return VQ.t(h).toLowerCase() + " " + VQ.pct(P.v1[h].kappa[0] / HN[h], 1); }).join(", "),
      same: (function () { var v = ks.map(function (h) { return P.v1[h].kappa[0] / HN[h]; }); return d3.min(v) > 0 && d3.max(v) / d3.min(v) < 1.25 ? t("same") : t("differ"); })() });
    var n4 = f4.querySelector(".hs-note"); if (n4) n4.textContent = t("note4");
    f4.querySelector(".hs-legend").innerHTML = "";
    [[CK, t("kappa")], [CB, t("beta")]].forEach(function (l) {
      var s = document.createElement("span"); s.className = "vq-key"; s.style.setProperty("--k", l[0]); s.textContent = l[1];
      f4.querySelector(".hs-legend").appendChild(s);
    });
  }
  function drawW() {
    if (!fw) return;
    var plot = fw.querySelector(".hs-plot"), W = VQ.width(plot), rows = P.omega.slice().sort(function (a, b) { return b[1] - a[1]; });
    var narrow = W < 560, rh = VQ.rowH(narrow ? 36 : 22), lw = narrow ? 8 : 210, H = rows.length * rh + 28;
    var x = d3.scaleLinear().domain([0, 1.1]).range([lw, W - 40]);
    plot.textContent = "";
    var svg = d3.select(plot).append("svg").attr("width", W).attr("height", H);
    svg.append("g").attr("transform", "translate(0," + (H - 20) + ")").call(d3.axisBottom(x).ticks(5).tickFormat(function (v) { return VQ.num(v, 1); }).tickSizeOuter(0));
    svg.append("line").attr("x1", x(P.omega_all[0])).attr("x2", x(P.omega_all[0])).attr("y1", 0).attr("y2", H - 20).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "3 3");
    var g = svg.selectAll("g.r").data(rows).join("g").attr("class", "r").attr("transform", function (r, i) { return "translate(0," + (i * rh + rh / 2) + ")"; });
    g.append("text").attr("class", "hs-tick").attr("x", narrow ? 0 : lw - 8).attr("y", narrow ? -10 : 0).attr("dy", "0.32em").attr("text-anchor", narrow ? "start" : "end")
      .text(function (r) { return VQ.secName(r[0]) || t("other"); });
    g.append("line").attr("x1", function (r) { return x(r[2]); }).attr("x2", function (r) { return x(r[3]); }).attr("stroke", VQ.C.ink).attr("stroke-opacity", 0.4).attr("stroke-width", 2);
    g.append("circle").attr("cx", function (r) { return x(r[1]); }).attr("r", 4).attr("fill", VQ.C.ink);
    fw.querySelector(".hs-note").textContent = fill(t("omega"), { w: VQ.num(P.omega_all[0], 2) });
    var ws = rows.filter(function (r) { return r[4]; }).map(function (r) { return r[1]; });
    fw.querySelector(".hs-take").textContent = fill(t("takew"), { a: VQ.num(d3.min(ws), 2), b: VQ.num(d3.max(ws), 2), h: VQ.num(P.omega_all[0] * 100, 0) });
  }

  /* ------------------------------------------------ section 5 */
  var f5 = document.querySelector('[data-vq="trust"]');
  function draw5() {
    if (!f5) return;
    VQ.pills(f5.querySelector(".vq-hz4"), cur.h, function (h) { cur.h = h; if (h !== "week") VQ.set({ h: h }); draw5(); }, VQ.HZ4);
    var plot = f5.querySelector(".hs-plot"), W = VQ.width(plot);
    plot.textContent = "";
    plot.style.display = "flex"; plot.style.flexWrap = "wrap"; plot.style.gap = "16px 24px";
    var two = W >= 640, w = two ? Math.floor((W - 24) / 2) : W, H = Math.min(280, w * 0.8), m = { l: 40, r: 10, t: 14, b: 36 };
    var s1 = d3.select(plot).append("svg").attr("width", w).attr("height", H).attr("class", "vq-inl");
    var x = d3.scaleLinear().domain([0, 1]).range([m.l, w - m.r]), y = d3.scaleLinear().domain([0, 1]).range([H - m.b, m.t]);
    s1.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x).ticks(5).tickFormat(function (v) { return VQ.num(v * 100, 0) + "%"; }).tickSizeOuter(0));
    s1.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return VQ.num(v * 100, 0) + "%"; }).tickSizeOuter(0));
    s1.append("line").attr("x1", x(0)).attr("y1", y(0)).attr("x2", x(1)).attr("y2", y(1)).attr("stroke", VQ.C.rule).attr("stroke-dasharray", "3 3");
    s1.append("text").attr("class", "hs-tick").attr("x", w - m.r).attr("y", H - 4).attr("text-anchor", "end").text(t("rel"));
    s1.append("text").attr("class", "hs-tick").attr("x", m.l + 4).attr("y", m.t + 8).text(t("freq"));
    var s2 = d3.select(plot).append("svg").attr("width", w).attr("height", H).attr("class", "vq-inl");
    var all = [];
    VQ.MODELS.forEach(function (mm) { var c = (C[mm] || {})[cur.h]; if (c) all = all.concat(c.outside80); });
    var x2 = d3.scaleTime().domain(d3.extent(all, function (r) { return new Date(r[0]); })).range([m.l, w - m.r]);
    var y2 = d3.scaleLinear().domain([0, Math.max(0.6, d3.max(all, function (r) { return r[1]; }) || 0.6)]).range([H - m.b, m.t]);
    s2.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x2).ticks(4).tickSizeOuter(0));
    s2.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y2).ticks(5).tickFormat(function (v) { return VQ.num(v * 100, 0) + "%"; }).tickSizeOuter(0));
    s2.append("line").attr("x1", m.l).attr("x2", w - m.r).attr("y1", y2(0.2)).attr("y2", y2(0.2)).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "4 3");
    s2.append("text").attr("class", "hs-tick").attr("x", m.l + 4).attr("y", y2(0.2) + 14).text(t("line20"));
    s2.append("text").attr("class", "hs-tick").attr("x", m.l + 4).attr("y", m.t + 8).text(t("out"));
    var mm0 = VQ.model ? VQ.model() : "fm-0.9", sum = null;
    VQ.MODELS.forEach(function (mm) {
      var c = (C[mm] || {})[cur.h];
      if (!c) return;
      var col = VQ.MC[mm];
      var rel = c.reliability.filter(function (r) { return r[2] >= 30; });
      s1.append("path").datum(rel).attr("fill", "none").attr("stroke", col).attr("stroke-width", 1.5)
        .attr("d", d3.line().x(function (r) { return x(r[0]); }).y(function (r) { return y(r[1]); }));
      s1.selectAll(null).data(rel).join("circle").attr("cx", function (r) { return x(r[0]); }).attr("cy", function (r) { return y(r[1]); })
        .attr("r", function (r) { return Math.max(2, Math.min(6, Math.sqrt(r[2]) / 8)); }).attr("fill", col);
      s2.append("path").datum(c.outside80).attr("fill", "none").attr("stroke", col).attr("stroke-width", 1.5)
        .attr("d", d3.line().x(function (r) { return x2(new Date(r[0])); }).y(function (r) { return y2(r[1]); }));
      if (mm === mm0) {
        var sw = d3.sum(c.reliability, function (r) { return r[2]; }), mx = d3.sum(c.reliability, function (r) { return r[0] * r[2]; }) / sw,
          my = d3.sum(c.reliability, function (r) { return r[1] * r[2]; }) / sw, sxy = 0, sxx = 0;
        c.reliability.forEach(function (r) { sxy += r[2] * (r[0] - mx) * (r[1] - my); sxx += r[2] * (r[0] - mx) * (r[0] - mx); });
        var b = sxx > 0 ? sxy / sxx : NaN;
        sum = { h: VQ.t(cur.h).toLowerCase(), m: mm, b: VQ.num(b, 2), v: t(b > 0.5 ? "relok" : b > 0 ? "relweak" : "relneg"),
                o: VQ.num(d3.mean(c.outside80, function (r) { return r[1]; }) * 100, 0) };
      }
    });
    f5.querySelector(".hs-take").textContent = sum ? fill(t("taker"), sum) : "";
    f5.querySelector(".hs-note").textContent = t("src5");
    var lg = f5.querySelector(".hs-legend"); lg.textContent = "";
    VQ.MODELS.forEach(function (mm) { var s = document.createElement("span"); s.className = "vq-key"; s.style.setProperty("--k", VQ.MC[mm]); s.textContent = VQ.modelName ? VQ.modelName(mm) : mm; lg.appendChild(s); });
  }

  function all() { if (P) { draw4(); drawW(); } if (C) draw5(); }
  Promise.all([VQ.load("data/posterior.json"), VQ.load("data/calib_v3.json")]).then(function (r) {
    P = r[0]; C = r[1];
    [f4, fw, f5].forEach(function (f) { if (f) VQ.lazy(f, function () { f.dataset.on = 1; all(); }); });
    VQ.onLang(all);
    cur.h = VQ.st.h;
    VQ.on("state", function (e) {
      if (e.changed.indexOf("h") >= 0 && cur.h !== VQ.st.h) cur.h = VQ.st.h;
      if ((e.changed.indexOf("m") >= 0 || e.changed.indexOf("h") >= 0) && C && f5 && f5.dataset.on) draw5();
    });
    var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(all, 150); });
  }).catch(function (e) { [f4, fw, f5].forEach(function (f) { if (f) VQ.fail(f, e); }); });
})();
