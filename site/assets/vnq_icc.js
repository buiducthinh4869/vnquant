/* vnquant v3, section 2: implied cost of capital (ICC, relative to the cross-section median) against the return over the
   market in the 12 months after (icc.json). Play steps through quarter-end frames. Pending outcomes sit hollow on the axis. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { x: "Implied return (ICC) relative to the median, %", y: "Return over the market, next 12 months, %", pend: "not due yet",
          take: "{d}: {n} stocks with an ICC. Among the {k} with a due outcome, the rank correlation between ICC and the 12-month return over the market is {r}.",
          takep: "{d}: {n} stocks with an ICC. Their 12-month outcomes are not due yet, or fall in years not yet opened for testing (2023 to Nov 2026).",
          now: "Latest", sec: "Sector", icc: "ICC vs median", exc: "Next 12 months",
          icall: "Over {n} month ends from {a} to {b}, the average rank correlation between ICC and the 12-month return over the market is {r} (t = {t}): {v}. Before 2022 only stocks still listed are covered.",
          icok: "higher ICC went with higher returns on average", icno: "no clear difference yet" },
    vi: { x: "Lợi suất hàm ý (ICC) so với trung vị, %", y: "Lợi suất vượt thị trường 12 tháng sau, %", pend: "chưa đến hạn",
          take: "{d}: {n} mã có ICC. Trong {k} mã đã có kết quả, tương quan hạng giữa ICC và lợi suất vượt thị trường 12 tháng sau là {r}.",
          takep: "{d}: {n} mã có ICC. Kết quả 12 tháng của các mã này chưa đến hạn, hoặc thuộc những năm chưa mở để kiểm định (2023 đến 11/2026).",
          now: "Mới nhất", sec: "Ngành", icc: "ICC so với trung vị", exc: "12 tháng sau",
          icall: "Trên {n} cuối tháng từ {a} đến {b}, tương quan hạng trung bình giữa ICC và lợi suất vượt thị trường 12 tháng sau là {r} (t = {t}): {v}. Trước 2022 chỉ có các mã còn niêm yết.",
          icok: "ICC cao hơn đi kèm lợi suất cao hơn khi tính trung bình", icno: "chưa thấy khác biệt rõ" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var fig = document.querySelector('[data-vq="icc"]');
  if (!fig) return;
  var D = null, P = { i: null }, hl = "";

  function rho(a, b) {
    var rk = function (v) { var o = v.map(function (x, i) { return [x, i]; }).sort(function (p, q) { return p[0] - q[0]; }), r = new Array(v.length);
      o.forEach(function (p, j) { r[p[1]] = j; }); return r; };
    var ra = rk(a), rb = rk(b), n = a.length, ma = d3.mean(ra), mb = d3.mean(rb), sab = 0, saa = 0, sbb = 0;
    for (var i = 0; i < n; i++) { sab += (ra[i] - ma) * (rb[i] - mb); saa += (ra[i] - ma) * (ra[i] - ma); sbb += (rb[i] - mb) * (rb[i] - mb); }
    return sab / Math.sqrt(saa * sbb);
  }
  function draw(ms) {
    var fr = D.frames[P.i == null ? D.frames.length - 1 : P.i];
    var plot = fig.querySelector(".hs-plot"), W = VQ.width(plot), H = Math.min(460, Math.max(300, W * 0.62));
    var m = { l: 44, r: 10, t: 12, b: 52 };
    var all = [].concat.apply([], D.frames.map(function (f) { return f.rows; }));
    var xs = all.map(function (r) { return r[2]; }).sort(d3.ascending), ys = all.filter(function (r) { return r[3] != null; }).map(function (r) { return r[3]; }).sort(d3.ascending);
    var x = d3.scaleLinear().domain([d3.quantile(xs, 0.01), d3.quantile(xs, 0.99)]).nice().range([m.l, W - m.r]).clamp(true);
    var y = d3.scaleLinear().domain([Math.max(-100, d3.quantile(ys, 0.01)), Math.min(150, d3.quantile(ys, 0.98))]).nice().range([H - m.b - 14, m.t]).clamp(true);
    var svg = d3.select(plot).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("role", "img");
    var ax = svg.selectAll("g.ax").data([0]).join("g").attr("class", "ax");
    ax.selectAll("g.xa").data([0]).join("g").attr("class", "xa").attr("transform", "translate(0," + (H - m.b) + ")")
      .call(d3.axisBottom(x).ticks(W < 500 ? 4 : 7).tickFormat(function (v) { return VQ.num(v, 0); }).tickSizeOuter(0));
    ax.selectAll("g.ya").data([0]).join("g").attr("class", "ya").attr("transform", "translate(" + m.l + ",0)")
      .call(d3.axisLeft(y).ticks(6).tickFormat(function (v) { return VQ.num(v, 0); }).tickSizeOuter(0));
    ax.selectAll("line.z").data([0]).join("line").attr("class", "z").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0))
      .attr("stroke", VQ.C.rule);
    ax.selectAll("text.xl").data([t("x")]).join("text").attr("class", "xl hs-tick").attr("x", W - m.r).attr("y", H - 8).attr("text-anchor", "end").text(String);
    ax.selectAll("text.yl").data([t("y")]).join("text").attr("class", "yl hs-tick").attr("x", m.l + 4).attr("y", m.t + 10).text(String);
    ax.selectAll("text.pl").data([t("pend")]).join("text").attr("class", "pl hs-tick").attr("x", m.l + 4).attr("y", H - m.b - 18).text(String);
    var dur = VQ.reduced() ? 0 : (ms || 0), sec = VQ.st.sec;
    var c = svg.selectAll("circle.d").data(fr.rows, function (r) { return r[0]; }).join(
      function (en) { return en.append("circle").attr("class", "d").attr("r", 3.2).attr("cx", function (r) { return x(r[2]); })
        .attr("cy", H - m.b - 6).attr("tabindex", 0); },
      function (u) { return u; }, function (ex) { ex.remove(); });
    c.transition().duration(dur).attr("cx", function (r) { return x(r[2]); })
      .attr("cy", function (r) { return r[3] == null ? H - m.b - 6 : y(r[3]); });
    c.attr("fill", function (r) { return r[3] == null ? "none" : (sec && r[1] === sec ? "#1f5f7a" : VQ.C.ink); })
      .attr("fill-opacity", function (r) { return sec && r[1] !== sec ? 0.12 : 0.45; })
      .attr("stroke", function (r) { return r[3] == null ? VQ.C.muted : "none"; })
      .classed("vq-hl", function (r) { return r[0] === hl; })
      .on("mouseenter focus", function (ev, r) { VQ.hoverStock(r[0]); VQ.tip(ev, r[0], [[t("sec"), VQ.secName(r[1])], [t("icc"), VQ.num(r[2], 1) + "%"], [t("exc"), r[3] == null ? t("pend") : VQ.num(r[3], 1) + "%"]]); })
      .on("mouseleave blur", function () { VQ.hoverStock(""); VQ.untip(); })
      .on("click", function (ev, r) { VQ.goStock(r[0]); })
      .on("keydown", function (ev, r) { if (ev.key === "Enter") VQ.goStock(r[0]); });
    var due = fr.rows.filter(function (r) { return r[3] != null; });
    var take = fig.querySelector(".hs-take");
    take.textContent = due.length >= 20 ? fill(t("take"), { d: VQ.date(fr.date), n: fr.rows.length, k: due.length,
      r: VQ.num(rho(due.map(function (r) { return r[2]; }), due.map(function (r) { return r[3]; })), 2) })
      : fill(t("takep"), { d: VQ.date(fr.date), n: fr.rows.length });
    var ic = (D.ic || {}).year;
    var note = fig.querySelector(".hs-note");
    if (note && ic) note.textContent = fill(t("icall"), { r: VQ.num(ic[0], 2), t: VQ.num(ic[1], 1), n: ic[2], a: VQ.date(ic[3]), b: VQ.date(ic[4]), v: t(Math.abs(ic[1]) >= 2 ? "icok" : "icno") });
  }
  VQ.on("hover-stock", function (d) { hl = d.s; d3.selectAll('[data-vq="icc"] circle.d').classed("vq-hl", function (r) { return r[0] === hl; }); });
  VQ.on("state", function (e) { if (D && e.changed.indexOf("sec") >= 0) draw(0); });
  VQ.load("data/icc.json").then(function (d) {
    D = d;
    var lastDue = -1;
    D.frames.forEach(function (f, i) { if (f.rows.filter(function (r) { return r[3] != null; }).length >= 20) lastDue = i; });
    P.i = lastDue >= 0 ? lastDue : null;
    D.start = P.i;
    VQ.lazy(fig, function () {
      VQ.player(fig, { n: function () { return D.frames.length; }, label: function (i) { return VQ.date(D.frames[i].date); },
        now: function () { return t("now"); }, step: ["quarter", "quý"], speed: 1, start: D.start, show: function (i, ms) { P.i = i; draw(ms == null ? 500 : ms); } });
      draw(0);
      VQ.onLang(function () { draw(0); });
      var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(function () { draw(0); }, 150); });
    });
  }).catch(function (e) { VQ.fail(fig, e); });
})();
