/* vnquant section 5, track record (horizon from the sticky bar, VQ.st.h; mounted when the section comes near): 1 rank agreement per period (rank IC), 2 the top-N test portfolio after costs vs the market,
   3 the grade of each horizon. Data: data/track_record.json, data/forecasts_*.json, data/meta.json. */
(function () {
  "use strict";
  var VQ = window.VQ, d3 = window.d3;
  var TX = {
    en: { valid: "2020–2022 check", holdout: "2023–2026 test, opened once", live: "Live", train: "Build years",
          take1: "In the check years, the ranking lined up with what happened {pos} times out of {n} ({h}). The average agreement was {m}{gate}.",
          gateNo: ", which is {nc}", gateYes: ", clearly above zero", gateNeg: ", clearly below zero: the ranking tended to point the wrong way",
          noHoldout: "The 2023–2026 test is not opened yet. It is opened once, after the settings are fixed; until then only the check years are shown.",
          take2no: " The ranking has not passed its test at this horizon, so the line is grey: {nc}.",
          take1none: "No periods with known outcomes yet.",
          ic: "Rank agreement", period: "Period",
          take2: "Over {k} months the top {N} stocks, after fees and tax, grew 100 to {p}; the market grew 100 to {m}.",
          port: "Top {N} after costs", mkt: "Market",
          note2: "Equal weights, bought at the next session's open. A stock stays while it ranks in the top {M}. Fees 0.15% each way and 0.1% tax on sales. A stock that opens at its ceiling price cannot be bought; one that opens at its floor cannot be sold.",
          grade: "Grade", gradeOf: { A: "A: the ranking lines up well", B: "B: it lines up, weakly", C: "C: no clear agreement yet" } },
    vi: { valid: "Kiểm tra 2020–2022", holdout: "Thử 2023–2026, mở một lần", live: "Thực tế", train: "Năm xây mô hình",
          take1: "Trong các năm kiểm tra, thứ hạng khớp chiều với kết quả {pos} lần trên {n} ({h}). Mức khớp trung bình là {m}{gate}.",
          gateNo: ", tức là {nc}", gateYes: ", cao hơn 0 rõ", gateNeg: ", thấp hơn 0 rõ: thứ hạng thường ngược chiều với kết quả",
          noHoldout: "Lần thử 2023–2026 chưa mở. Lần thử này chỉ mở một lần, sau khi chốt cấu hình; trước đó trang chỉ hiện các năm kiểm tra.",
          take2no: " Ở tầm này thứ hạng chưa qua kiểm định, nên đường màu xám: {nc}.",
          take1none: "Chưa có kỳ nào đã biết kết quả.",
          ic: "Mức khớp thứ hạng", period: "Kỳ",
          take2: "Qua {k} tháng, {N} mã đứng đầu, sau phí và thuế, tăng từ 100 lên {p}; thị trường tăng từ 100 lên {m}.",
          port: "{N} mã đầu, sau chi phí", mkt: "Thị trường",
          note2: "Tỷ trọng bằng nhau, mua ở giá mở cửa phiên kế tiếp. Mã được giữ khi còn trong top {M}. Phí 0,15% mỗi chiều và thuế bán 0,1%. Mã mở cửa ở giá trần không mua được; mã mở cửa ở giá sàn không bán được.",
          grade: "Mức", gradeOf: { A: "A: thứ hạng khớp tốt", B: "B: có khớp, nhưng yếu", C: "C: chưa thấy khớp rõ" } }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] !== undefined ? o[k] : ""; }); };
  var st = { hz: "month", tr: null, fc: {}, meta: null };
  var f1 = document.querySelector('[data-vq="ic"]'), f2 = document.querySelector('[data-vq="port"]'), f3 = document.querySelector('[data-vq="grades"]');
  var SEG = { valid: "#efede6", holdout: "#e6e2d6", live: "#dcd6c6" };

  function bands(svg, x, rows, y0, y1, dateOf) {
    ["valid", "holdout", "live"].forEach(function (s) {
      var r = rows.filter(function (p) { return p.seg === s; });
      if (!r.length) return;
      var a = x(dateOf(r[0])), b = x(dateOf(r[r.length - 1]));
      svg.append("rect").attr("x", a).attr("width", Math.max(2, b - a)).attr("y", y0).attr("height", y1 - y0).attr("fill", SEG[s]);
      svg.append("text").attr("class", "vq-lab-m").attr("x", a + 4).attr("y", y0 + 12).text(tx(s));
    });
  }

  function gradePass(h) { var g = st.fc[h] && st.fc[h].grade; return !!g && (g.grade === "A" || g.grade === "B"); }

  function draw1() {
    var rec = st.tr[st.hz], plot = f1.querySelector(".hs-plot");
    var rows = rec.ic.filter(function (p) { return p[2] !== "train"; }).map(function (p) { return { d: new Date(p[0]), iso: p[0], v: p[1], seg: p[2] }; });
    plot.textContent = "";
    var take = f1.querySelector(".hs-take");
    if (!rows.length) { take.textContent = tx("take1none"); return; }
    var W = VQ.width(plot), H = W < 560 ? 220 : 280, m = { t: 20, r: 8, b: 24, l: 40 };
    var bw0 = Math.max(1, (W - m.l - m.r) / rows.length - 1);
    var x = d3.scaleTime().domain(d3.extent(rows, function (p) { return p.d; })).range([m.l + bw0 / 2 + 2, W - m.r - bw0 / 2]);
    var ext = d3.max(rows, function (p) { return Math.abs(p.v); }) || 0.1;
    var y = d3.scaleLinear().domain([-ext, ext]).nice().range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    bands(svg, x, rows, m.t, H - m.b, function (p) { return p.d; });
    var ay = svg.append("g").attr("class", "vq-axis").attr("transform", "translate(" + m.l + ",0)")
      .call(d3.axisLeft(y).ticks(5).tickSize(0).tickFormat(function (v) { return VQ.num(v, 1); }));
    ay.select(".domain").remove();
    svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (H - m.b) + ")")
      .call(d3.axisBottom(x).ticks(d3.timeYear.every(W < 560 ? 2 : 1)).tickSize(0).tickPadding(8).tickFormat(d3.timeFormat("%Y"))).select(".domain").remove();
    svg.append("line").attr("class", "vq-zero").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0));
    var bw = bw0;
    var seg = rec.ic_valid, pass = gradePass(st.hz), neg = seg && seg.t <= -2 && seg.mean < 0;
    svg.append("g").selectAll("rect").data(rows).join("rect")
      .attr("x", function (p) { return x(p.d) - bw / 2; }).attr("width", bw)
      .attr("y", function (p) { return y(Math.max(0, p.v)); }).attr("height", function (p) { return Math.max(1, Math.abs(y(p.v) - y(0))); })
      .attr("fill", function (p) { return VQ.col(p.v, pass); })
      .attr("tabindex", 0)
      .on("mousemove focus", function (evt, p) { VQ.tip(evt, VQ.date(p.iso), [{ text: tx("ic") + ": " + VQ.num(p.v, 2) }, { text: tx(p.seg), muted: true }]); })
      .on("mouseleave blur", VQ.untip);
    var v = rows.filter(function (p) { return p.seg === "valid"; });
    take.textContent = seg ? fill(tx("take1"), {
      pos: v.filter(function (p) { return p.v > 0; }).length, n: v.length, h: VQ.t(st.hz).toLowerCase(),
      m: VQ.num(seg.mean, 3), gate: pass ? tx("gateYes") : neg ? tx("gateNeg") : fill(tx("gateNo"), { nc: VQ.t("noclear") }) }) : tx("take1none");
    f1.querySelector(".hs-note").textContent = rows.some(function (p) { return p.seg === "holdout"; }) ? "" : tx("noHoldout");
  }

  function draw2() {
    var rec = st.tr.month, plot = f2.querySelector(".hs-plot");
    var rows = (rec.portfolio || []).map(function (p) { return { d: new Date(p[0]), iso: p[0], net: p[1], mkt: p[2], seg: p[4] }; });
    plot.textContent = "";
    if (!rows.length) return;
    var a = 100, b = 100;
    rows.forEach(function (p) { a *= 1 + (p.net || 0); b *= 1 + (p.mkt || 0); p.P = a; p.M = b; });
    var W = VQ.width(plot), H = W < 560 ? 240 : 300, m = { t: 20, r: W < 560 ? 70 : 120, b: 24, l: 40 };
    var x = d3.scaleTime().domain(d3.extent(rows, function (p) { return p.d; })).range([m.l, W - m.r]);
    var y = d3.scaleLog().domain([d3.min(rows, function (p) { return Math.min(p.P, p.M, 100); }) * 0.95, d3.max(rows, function (p) { return Math.max(p.P, p.M, 100); }) * 1.05]).range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    bands(svg, x, rows, m.t, H - m.b, function (p) { return p.d; });
    var ay = svg.append("g").attr("class", "vq-axis").attr("transform", "translate(" + m.l + ",0)")
      .call(d3.axisLeft(y).ticks(5, "~s").tickSize(0).tickFormat(function (v) { return VQ.num(v); }));
    ay.select(".domain").remove();
    svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (H - m.b) + ")")
      .call(d3.axisBottom(x).ticks(d3.timeYear.every(W < 560 ? 2 : 1)).tickSize(0).tickPadding(8).tickFormat(d3.timeFormat("%Y"))).select(".domain").remove();
    svg.append("line").attr("stroke", VQ.C.muted).attr("stroke-dasharray", "2 3").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(100)).attr("y2", y(100));
    var pass = gradePass("month");
    var series = [["P", pass ? VQ.C.up : VQ.C.none, fill(tx("port"), { N: st.meta.config.N })], ["M", VQ.C.ink, tx("mkt")]];
    series.forEach(function (s) {
      svg.append("path").attr("d", d3.line().x(function (p) { return x(p.d); }).y(function (p) { return y(p[s[0]]); })(rows))
        .attr("fill", "none").attr("stroke", s[1]).attr("stroke-width", 2);
      var last = rows[rows.length - 1];
      svg.append("text").attr("class", "vq-lab vq-halo").attr("x", x(last.d) + 6).attr("y", y(last[s[0]])).attr("dy", "0.35em").text(VQ.num(last[s[0]]));
    });
    var hit = svg.append("g");
    /* keyboard: one focusable point per year-end, same tooltip as the hover */
    var tipAt = function (evt, p) {
      cross.attr("x1", x(p.d)).attr("x2", x(p.d)).attr("opacity", 1);
      VQ.tip(evt, VQ.date(p.iso), [{ text: series[0][2] + ": " + VQ.num(p.P) }, { text: tx("mkt") + ": " + VQ.num(p.M) }, { text: tx(p.seg), muted: true }]);
    };
    var cross = hit.append("line").attr("stroke", VQ.C.muted).attr("y1", m.t).attr("y2", H - m.b).attr("opacity", 0);
    hit.append("rect").attr("x", m.l).attr("width", W - m.l - m.r).attr("y", m.t).attr("height", H - m.t - m.b).attr("fill", "transparent")
      .on("mousemove", function (evt) {
        var t = x.invert(d3.pointer(evt, svg.node())[0]);
        tipAt(evt, rows.reduce(function (a2, q) { return Math.abs(q.d - t) < Math.abs(a2.d - t) ? q : a2; }, rows[0]));
      })
      .on("mouseleave", function () { cross.attr("opacity", 0); VQ.untip(); });
    var ends = rows.filter(function (p, i) { return i === rows.length - 1 || rows[i + 1].d.getFullYear() !== p.d.getFullYear(); });
    hit.selectAll("circle").data(ends).join("circle").attr("cx", function (p) { return x(p.d); }).attr("cy", function (p) { return y(p.P); })
      .attr("r", 4).attr("fill", "transparent").attr("tabindex", 0)
      .on("focus", tipAt).on("blur", function () { cross.attr("opacity", 0); VQ.untip(); });
    var lg = f2.querySelector(".hs-legend");
    lg.textContent = "";
    series.forEach(function (s) {
      var e = document.createElement("span"), sw = document.createElement("span");
      sw.className = "hs-sw"; sw.style.background = s[1]; sw.style.height = "3px";
      e.appendChild(sw); e.appendChild(document.createTextNode(s[2])); lg.appendChild(e);
    });
    var last = rows[rows.length - 1];
    f2.querySelector(".hs-take").textContent = fill(tx("take2"), { k: rows.length, N: st.meta.config.N, p: VQ.num(last.P), m: VQ.num(last.M) })
      + (pass ? "" : fill(tx("take2no"), { nc: VQ.t("noclear") }));
    f2.querySelector(".hs-note").textContent = fill(tx("note2"), { M: st.meta.config.M });
  }

  function draw3() {
    var tb = f3.querySelector("tbody");
    tb.textContent = "";
    VQ.HZ.forEach(function (h) {
      var g = st.fc[h].grade, tr = document.createElement("tr");
      [VQ.t(h), tx("gradeOf")[g.grade], VQ.num(g.ic_mean, 3), VQ.num(g.ic_t, 2), VQ.num(g.n)].forEach(function (v, i) {
        var td = document.createElement("td"); td.textContent = v; if (i >= 2) td.className = "num"; tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  }

  function drawAll() {
    st.hz = VQ.st.h;
    [[f1, draw1], [f2, draw2], [f3, draw3]].forEach(function (p) { if (!p[0]) return; try { p[1](); } catch (e) { VQ.fail(p[0], e); } });
  }
  function start() { Promise.all([VQ.load("data/track_record.json"), VQ.load("data/meta.json")].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
    .then(function (r) {
      st.tr = r[0]; st.meta = r[1];
      VQ.HZ.forEach(function (h, i) { st.fc[h] = r[i + 2]; });
      drawAll(); VQ.onLang(drawAll);
      VQ.on("state", function (d) { if (d.changed.indexOf("h") >= 0) drawAll(); });
      var w = window.innerWidth;
      window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; drawAll(); } });
    }).catch(function (e) { [f1, f2, f3].forEach(function (f) { if (f) VQ.fail(f, e); }); }); }
  VQ.lazy(document.getElementById("track"), start, "600px");
})();
