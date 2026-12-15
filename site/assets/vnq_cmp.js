/* vnquant v3, section 6: the two models side by side (model_compare.json). Cumulative top-minus-bottom spread after costs
   (month horizon, 2020–2022 validation, quintiles), the market as the zero line, the validation table per horizon, and the
   live ledger comparison once baskets come due. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { mkt: "zero spread", take: "Over 2020–2022, the highest fifth minus the lowest fifth, after costs, grew 100 to {a} for {ma} and to {b} for {mb} (month horizon, validation).",
          hz: "Horizon", model: "Model", ic: "Rank agreement (IC)", sp: "Top − bottom fifth, after costs", sl: "Slope within period", cov: "Inside 80% range",
          lose: "lower than fm-0.9", more: "struct-1.0 orders stocks less well (lower IC) at {a} of 3 horizons; its spread after costs is larger at {b} of 3.", live: "Live ledger: {n} baskets of v1.0 and {k} of fm-0.9 so far, {d} periods due.",
          nolive: "Live ledger: no basket is due yet for either model.", week: "Week", month: "Month", quarter: "Quarter", year: "Year" },
    vi: { mkt: "chênh lệch bằng 0", take: "Trên 2020–2022, nhóm một phần năm cao nhất trừ nhóm thấp nhất, sau chi phí, đi từ 100 lên {a} với {ma} và {b} với {mb} (tầm tháng, kiểm định).",
          hz: "Tầm", model: "Mô hình", ic: "Mức khớp thứ tự (IC)", sp: "Nhóm đỉnh − nhóm đáy, sau chi phí", sl: "Dốc trong kỳ", cov: "Trong khoảng 80%",
          lose: "thấp hơn fm-0.9", more: "struct-1.0 xếp thứ tự kém hơn (IC thấp hơn) ở {a} trên 3 tầm; chênh lệch sau chi phí lớn hơn ở {b} trên 3 tầm.", live: "Sổ ghi trực tiếp: đến nay có {n} rổ của v1.0 và {k} rổ của fm-0.9, {d} kỳ đã đến hạn.",
          nolive: "Sổ ghi trực tiếp: chưa có rổ nào đến hạn ở cả hai mô hình.", week: "Tuần", month: "Tháng", quarter: "Quý", year: "Năm" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var fig = document.querySelector('[data-vq="cmp"]');
  if (!fig) return;
  var D = null;
  function cum(s) { var v = 100; return s.filter(function (r) { return r[1] != null; }).map(function (r) { v *= 1 + r[1]; return [new Date(r[0]), v]; }); }
  function draw() {
    var plot = fig.querySelector(".hs-plot"), W = VQ.width(plot), H = Math.min(320, Math.max(220, W * 0.45)), m = { l: 40, r: 96, t: 12, b: 24 };
    plot.textContent = "";
    var S = {}, all = [];
    VQ.MODELS.forEach(function (mm) { var s = ((D.valid_spread || {})[mm] || {}).month; if (s) { S[mm] = cum(s); all = all.concat(S[mm]); } });
    if (!all.length) return;
    var x = d3.scaleTime().domain(d3.extent(all, function (r) { return r[0]; })).range([m.l, W - m.r]);
    var y = d3.scaleLinear().domain(d3.extent(all.map(function (r) { return r[1]; }).concat([100]))).nice().range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("width", W).attr("height", H).attr("role", "img");
    svg.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x).ticks(W < 500 ? 3 : 6).tickSizeOuter(0));
    svg.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return VQ.num(v, 0); }).tickSizeOuter(0));
    svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(100)).attr("y2", y(100)).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "4 3");
    svg.append("text").attr("class", "hs-tick").attr("x", m.l + 6).attr("y", y(100) - 6).text(t("mkt"));
    var lab = [];
    Object.keys(S).forEach(function (mm) {
      svg.append("path").datum(S[mm]).attr("fill", "none").attr("stroke", VQ.MC[mm]).attr("stroke-width", 2)
        .attr("d", d3.line().x(function (r) { return x(r[0]); }).y(function (r) { return y(r[1]); }));
      var l = S[mm][S[mm].length - 1];
      lab.push({ mm: mm, y: y(l[1]), v: l[1] });
    });
    lab.sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < lab.length; i++) if (lab[i].y - lab[i - 1].y < 14) lab[i].y = lab[i - 1].y + 14;
    lab.forEach(function (l) { svg.append("text").attr("class", "hs-tick").attr("fill", VQ.MC[l.mm]).attr("x", W - m.r + 4).attr("y", l.y + 4).text(l.mm); });
    var a = S["struct-1.0"], b = S["fm-0.9"], nl = 0, ns = 0;
    VQ.HZ4.forEach(function (hz) {
      var p = {}; D.rows.forEach(function (r) { if (r.horizon === hz) p[r.model] = r; });
      if (p["struct-1.0"] && p["fm-0.9"]) { if (p["struct-1.0"].ic_mean < p["fm-0.9"].ic_mean) nl++; if (p["struct-1.0"].q5_q1_net > p["fm-0.9"].q5_q1_net) ns++; }
    });
    fig.querySelector(".hs-take").textContent = a && b ? fill(t("take"), { a: VQ.num(a[a.length - 1][1], 0), ma: "struct-1.0", b: VQ.num(b[b.length - 1][1], 0), mb: "fm-0.9" }) + " " + fill(t("more"), { a: nl, b: ns }) : "";
    /* table */
    var tb = document.querySelector(".vq-cmp-t");   /* v5: bảng kỹ thuật nằm trong Phương pháp */
    if (tb) tb.textContent = "";
    var table = document.createElement("table"); table.className = "vq-table";
    var hd = table.createTHead().insertRow();
    [t("hz"), t("model"), t("ic"), t("sp"), t("sl"), t("cov")].forEach(function (h) { var th = document.createElement("th"); th.textContent = h; hd.appendChild(th); });
    var body = table.createTBody();
    VQ.HZ4.forEach(function (hz) {
      var rr = {};
      D.rows.forEach(function (r) { if (r.horizon === hz) rr[r.model] = r; });
      ["struct-1.0", "fm-0.9"].forEach(function (mm) {
        var r = rr[mm]; if (!r) return;
        var o = rr[mm === "struct-1.0" ? "fm-0.9" : "struct-1.0"] || {};
        var tr = body.insertRow();
        [mm === "struct-1.0" ? t(hz) : "", mm, VQ.num(r.ic_mean, 3),
         VQ.pct(r.q5_q1_net, 1), VQ.num(r.slope_within, 2), VQ.num(r.cover80 * 100, 0) + "%"].forEach(function (v) { tr.insertCell().textContent = v; });
      });
    });
    var wrap = document.createElement("div"); wrap.className = "vq-scroll"; wrap.appendChild(table); if (tb) tb.appendChild(wrap);
    var mp = fig.querySelector(".vq-mp"); if (mp && VQ.modelPills) VQ.modelPills(mp, function (mm) { VQ.set({ m: mm }); });
    var L = D.ledger || [], nb = {}, due = 0;
    L.forEach(function (r) { if (r.horizon === "month") nb[r.model_id] = (nb[r.model_id] || 0) + r.n_baskets; due += r.due || 0; });
    fig.querySelector(".hs-note").textContent = due ? fill(t("live"), { n: nb["struct-1.0"] || 0, k: nb["fm-0.9"] || 0, d: due }) : t("nolive");
  }
  VQ.load("data/model_compare.json").then(function (d) {
    D = d;
    VQ.lazy(fig, function () { draw(); VQ.onLang(draw); VQ.on("state", function (e) { if (e.changed.indexOf("m") >= 0) draw(); }); var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(draw, 150); }); });
  }).catch(function (e) { VQ.fail(fig, e); });
})();
