/* vnquant section 7, historical tests (never live results, never added to section 2):
   calib: one small panel per horizon; each dot is a tenth of the ranking: x = mean estimate (calibrated with only what was
          known on each date), y = mean actual return over the market; the diagonal is a perfect match. Tuning years
          (2020–2022) in ink; the one-time test (2023 to Nov 2026) in brown if opened.
   icy:   rank IC by year for the horizon of the bar, coloured only if the horizon passed its grade; plus the Deflated
          Sharpe of the month test portfolio and the number of settings tried.
   Data: data/track_record.json (calib, ic_year, dsr), data/forecasts_*.json (grades). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { valid: "2020–2022 (tuning)", holdout: "2023–Nov 2026 (one-time test)", est: "estimate", act: "actual",
          cal: "On the tuning years, the tenths ranked higher by the model also did better on average at the {h} horizon in {k} of 9 steps between neighbouring tenths.",
          icy: "Rank IC by year, {h} horizon. Mean {m}.", dsr: "Test portfolio, month horizon, 2020–2022: Sharpe ratio per month {sr} on {n} months; Deflated Sharpe {d} after {t} settings tried.",
          dsrnone: "Deflated Sharpe: not enough data.", tip: "tenth {d}: estimate {e}, actual {a}, n = {n}" },
    vi: { valid: "2020–2022 (chọn cấu hình)", holdout: "01/2023–11/2026 (thử một lần)", est: "ước lượng", act: "thực tế",
          cal: "Trên đoạn chọn cấu hình, ở tầm {h}, nhóm mười phần trăm xếp cao hơn cũng có kết quả trung bình cao hơn ở {k} trên 9 bước giữa hai nhóm liền kề.",
          icy: "Rank IC theo năm, tầm {h}. Trung bình {m}.", dsr: "Danh mục thử, tầm tháng, 2020–2022: Sharpe mỗi tháng {sr} trên {n} tháng; Deflated Sharpe {d} sau {t} cấu hình đã thử.",
          dsrnone: "Deflated Sharpe: chưa đủ dữ liệu.", tip: "nhóm {d}: ước lượng {e}, thực tế {a}, n = {n}" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var fc = document.querySelector('[data-vq="calib"]'), fi = document.querySelector('[data-vq="icy"]');
  if (!fc || !fi) return;
  var T = null, FC = {}, w0 = 0;
  var SEGC = { valid: "#23272b", holdout: "#9a5b2c" };
  function ok(h) { var g = FC[h] && FC[h].grade; return g && (g.grade === "A" || g.grade === "B"); }

  function calib() {
    var plot = fc.querySelector(".hs-plot"), W = VQ.width(plot), cols = W < 600 ? 1 : 3, gap = 24;
    var pw = Math.floor((W - gap * (cols - 1)) / cols), ph = Math.min(220, pw * 0.8), m = { t: 22, r: 8, b: 30, l: 44 };
    plot.textContent = "";
    var all = [];
    VQ.HZ.forEach(function (h) { var c = (T[h] || {}).calib || {}; Object.keys(c).forEach(function (s) { c[s].forEach(function (r) { all.push(r[1], r[2]); }); }); });
    if (!all.length) return;
    var ext = d3.extent(all), pad = (ext[1] - ext[0]) * 0.08, dom = [ext[0] - pad, ext[1] + pad];
    var rows = Math.ceil(VQ.HZ.length / cols), H = rows * (ph + 8);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img").attr("aria-label", tx("est") + " / " + tx("act"));
    var take = [];
    VQ.HZ.forEach(function (h, i) {
      var cx = (i % cols) * (pw + gap), cy = Math.floor(i / cols) * (ph + 8);
      var g = svg.append("g").attr("transform", "translate(" + cx + "," + cy + ")");
      var x = d3.scaleLinear().domain(dom).range([m.l, pw - m.r]), y = d3.scaleLinear().domain(dom).range([ph - m.b, m.t]);
      g.append("text").attr("class", "vq-lab").attr("x", m.l).attr("y", 13).style("font-weight", 500).text(VQ.t(h));
      x.ticks(3).forEach(function (v) {
        g.append("line").attr("x1", x(v)).attr("x2", x(v)).attr("y1", m.t).attr("y2", ph - m.b).attr("stroke", VQ.C.rule);
        g.append("text").attr("class", "vq-lab-m").attr("x", x(v)).attr("y", ph - m.b + 13).attr("text-anchor", "middle").style("font-size", "10px").text(VQ.pct(v, 0));
      });
      y.ticks(3).forEach(function (v) {
        g.append("line").attr("x1", m.l).attr("x2", pw - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", VQ.C.rule);
        g.append("text").attr("class", "vq-lab-m").attr("x", m.l - 4).attr("y", y(v)).attr("dy", "0.34em").attr("text-anchor", "end").style("font-size", "10px").text(VQ.pct(v, 0));
      });
      g.append("line").attr("x1", x(dom[0])).attr("y1", y(dom[0])).attr("x2", x(dom[1])).attr("y2", y(dom[1])).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "3,3");
      g.append("text").attr("class", "vq-lab-m").attr("x", pw - m.r).attr("y", ph - 4).attr("text-anchor", "end").style("font-size", "10px").text(tx("est") + " →");
      var c = (T[h] || {}).calib || {};
      ["valid", "holdout"].forEach(function (s) {
        var d = c[s]; if (!d) return;
        var col = ok(h) ? SEGC[s] : VQ.C.none;
        g.append("path").datum(d).attr("fill", "none").attr("stroke", col).attr("stroke-width", 1).attr("stroke-opacity", 0.5)
          .attr("d", d3.line().x(function (r) { return x(r[1]); }).y(function (r) { return y(r[2]); }));
        g.selectAll(null).data(d).join("circle").attr("cx", function (r) { return x(r[1]); }).attr("cy", function (r) { return y(r[2]); })
          .attr("r", 3.2).attr("fill", s === "valid" ? col : "#faf9f5").attr("stroke", col).attr("stroke-width", 1.3).attr("tabindex", 0)
          .on("pointerenter focus", function (ev, r) { VQ.tip(ev, VQ.t(h) + " · " + tx(s), [{ text: fill(tx("tip"), { d: r[0], e: VQ.pct(r[1], 1), a: VQ.pct(r[2], 1), n: VQ.num(r[3]) }) }]); })
          .on("pointerleave blur", VQ.untip);
        if (s === "valid") { var k = 0; for (var j = 1; j < d.length; j++) if (d[j][2] > d[j - 1][2]) k++; take.push(fill(tx("cal"), { h: VQ.t(h).toLowerCase(), k: k })); }
      });
    });
    fc.querySelector(".hs-take").textContent = take[0] || "";
    var leg = fc.querySelector(".hs-legend"); leg.textContent = "";
    ["valid", "holdout"].forEach(function (s) {
      if (!VQ.HZ.some(function (h) { return ((T[h] || {}).calib || {})[s]; })) return;
      var sp = document.createElement("span"), sw = document.createElement("i");
      sp.className = "vq-key"; sw.style.background = s === "valid" ? SEGC.valid : "#faf9f5"; sw.style.border = "1.3px solid " + SEGC[s];
      sp.appendChild(sw); sp.appendChild(document.createTextNode(tx(s))); leg.appendChild(sp);
    });
  }

  function icy() {
    var h = VQ.st.h, rec = T[h] || {}, d = rec.ic_year || [], plot = fi.querySelector(".hs-plot");
    plot.textContent = "";
    var W = VQ.width(plot), H = 200, m = { t: 12, r: 8, b: 24, l: 40 };
    var x = d3.scaleBand().domain(d.map(function (r) { return r[0]; })).range([m.l, W - m.r]).padding(0.25);
    var ext = d3.max(d, function (r) { return Math.abs(r[1] || 0); }) || 0.05;
    var y = d3.scaleLinear().domain([-ext, ext]).nice(4).range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H).attr("role", "img").attr("aria-label", "rank IC");
    y.ticks(4).forEach(function (v) {
      svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule).attr("stroke-width", v === 0 ? 0.8 : 1);
      svg.append("text").attr("class", "vq-lab-m").attr("x", m.l - 4).attr("y", y(v)).attr("dy", "0.34em").attr("text-anchor", "end").text(VQ.num(v, 2));
    });
    d.forEach(function (r) {
      svg.append("rect").attr("x", x(r[0])).attr("width", x.bandwidth()).attr("y", y(Math.max(0, r[1]))).attr("height", Math.max(1, Math.abs(y(r[1]) - y(0))))
        .attr("fill", VQ.col(r[1], ok(h))).attr("fill-opacity", r[3] === "holdout" ? 0.55 : 1).attr("tabindex", 0)
        .on("pointerenter focus", function (ev) { VQ.tip(ev, String(r[0]), [{ text: "IC " + VQ.num(r[1], 3) + ", n = " + r[2] }, { text: tx(r[3]), muted: true }]); })
        .on("pointerleave blur", VQ.untip);
      svg.append("text").attr("class", "vq-lab-m").attr("x", x(r[0]) + x.bandwidth() / 2).attr("y", H - 6).attr("text-anchor", "middle").style("font-size", "10px").text(String(r[0]).slice(W < 500 ? 2 : 0));
    });
    var mean = d.length ? d3.mean(d, function (r) { return r[1]; }) : null;
    var ds = (T.month || {}).dsr;
    fi.querySelector(".hs-take").textContent = fill(tx("icy"), { h: VQ.t(h).toLowerCase(), m: VQ.num(mean, 3) });
    fi.querySelector(".hs-note").textContent = ds && ds.dsr != null ? fill(tx("dsr"), { sr: VQ.num(ds.sr_month, 2), n: ds.n_months, d: VQ.num(ds.dsr, 2), t: VQ.num(ds.n_trials) }) : tx("dsrnone");
  }

  function drawAll() { try { calib(); } catch (e) { VQ.fail(fc, e); } try { icy(); } catch (e) { VQ.fail(fi, e); } }
  VQ.lazy(document.getElementById("track"), function () {
    Promise.all([VQ.load("data/track_record.json")].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
      .then(function (r) {
        T = r[0]; VQ.HZ.forEach(function (h, i) { FC[h] = r[i + 1]; });
        w0 = VQ.width(fc); drawAll();
        VQ.onLang(drawAll);
        VQ.on("state", function (d) { if (d.changed.indexOf("h") >= 0) icy(); });
        window.addEventListener("resize", function () { var w = VQ.width(fc); if (Math.abs(w - w0) > 20) { w0 = w; drawAll(); } });
      }).catch(function (e) { VQ.fail(fc, e); VQ.fail(fi, e); });
  }, "600px");
})();
