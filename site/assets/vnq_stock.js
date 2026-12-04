/* vnquant section 4, one stock (index.html#s=HPG, the stock in VQ.st.s): forecast at three horizons, profile, events,
   where the stock stands on each signal, past forecasts and what happened. Mounted when the section comes near. Data: data/stock/{SYM}.json, data/forecasts_*.json (grades), data/meta.json. */
(function () {
  "use strict";
  var VQ = window.VQ, d3 = window.d3;

  var TX = {
    en: {
      pick: "Stock code", go: "Show", notfound: "No forecast for {s}. Only liquid stocks are ranked.",
      lede: "{name} · {sector} · {board}",
      take1: "Over the {h}, {s} is expected to {dir} the market by {m}, rank {r} of {n}. In 8 past cases out of 10 like this one, the outcome fell between {lo} and {hi}.",
      take1none: "At the {h} horizon the model has not yet shown a clear difference between stocks, so {s}'s numbers are grey: {nc}.",
      beat: "beat", trail: "trail",
      chance: "Chance of beating the market", rankOf: "Rank {r} of {n}",
      pctl: "Higher than {p}% of ranked stocks",
      take2: "{s} stands highest on {a} and lowest on {b}, compared with the other ranked stocks.",
      take3: "Over the last {k} months, the forecast had the right sign {h} times out of {k}.",
      take3none: "Nothing to show yet. The last 36 months fall in the 2023–2026 test, which is opened only once, after the model settings are fixed.",
      fc: "Forecast", real: "What happened", month: "Month",
      unranked: "{s} is not ranked: only stocks with a median trading value of at least 1 billion VND a session over the last 20 sessions and at least 120 sessions of history get a forecast. Its profile is below.",
      PF: { pe: "P/E", pb: "P/B", roe: "ROE", roa: "ROA", margin: "Net margin", rev_g: "Revenue growth", ni_g: "Profit growth",
            cap: "Market value", adv20: "Average traded value", room_left: "Foreign room left", foreign_own: "Foreign ownership",
            fnet20: "Foreign net buying", pnet20: "Broker net buying" },
      grpVal: "Valuation and profitability", grpLiq: "Size, liquidity and flows",
      pctAll: "Higher than {p}% of {n} listed stocks", secMed: "Sector median: {v}",
      takeP: "{s} has a P/E of {pe} (sector median {spe}) and an ROE of {roe}, higher than {proe}% of listed stocks.",
      takePnoFS: "No financial statements known for {s} in the last two years, so only trading numbers are shown.",
      takeSec: " Among the {n} ranked stocks in {sec}, its month forecast ranks {r}.",
      noteP: "Statements: {q}. P/E is blank for a loss; profit growth is blank when the year-earlier profit was not positive. Values over 20 sessions: average per session for traded value, sum for net buying.",
      ev0: "No dividends, share issues or rights with an ex-date in the last 90 days or announced ahead.",
      ev1: "{n} event(s) from 90 days ago onward; {u} still to come.",
      kind: { DIV: "Dividend", ISS: "Share issue", RIGHTS: "Rights issue" }, coming: "coming",
      bn: "VND {v}bn", mn: "VND {v}m",
      note3: "Monthly forecasts rebuilt out of sample (the model saw only data before each date). Outcome: return over the market, open of the next session to the close a month later."
    },
    vi: {
      pick: "Mã cổ phiếu", go: "Xem", notfound: "Không có dự báo cho {s}. Chỉ các mã đủ thanh khoản được xếp hạng.",
      lede: "{name} · {sector} · {board}",
      take1: "Trong {h}, {s} được dự báo {dir} thị trường {m}, hạng {r} trên {n}. Với 8 trên 10 trường hợp tương tự trước đây, kết quả nằm trong khoảng {lo} đến {hi}.",
      take1none: "Ở tầm {h}, mô hình chưa cho thấy khác biệt rõ giữa các mã, nên số của {s} để màu xám: {nc}.",
      beat: "vượt", trail: "thua",
      chance: "Khả năng vượt thị trường", rankOf: "Hạng {r} trên {n}",
      pctl: "Cao hơn {p}% số mã được xếp hạng",
      take2: "So với các mã khác được xếp hạng, {s} đứng cao nhất ở {a} và thấp nhất ở {b}.",
      take3: "Trong {k} tháng gần nhất, dự báo đúng chiều {h} lần trên {k}.",
      take3none: "Chưa có gì để hiện. 36 tháng gần nhất thuộc lần thử 2023–2026, chỉ mở một lần sau khi chốt cấu hình mô hình.",
      fc: "Dự báo", real: "Thực tế", month: "Tháng",
      unranked: "{s} không được xếp hạng: chỉ các mã có giá trị giao dịch trung vị từ 1 tỷ đồng mỗi phiên trong 20 phiên gần nhất và có ít nhất 120 phiên lịch sử mới có dự báo. Hồ sơ của mã ở bên dưới.",
      PF: { pe: "P/E", pb: "P/B", roe: "ROE", roa: "ROA", margin: "Biên lợi nhuận ròng", rev_g: "Tăng trưởng doanh thu", ni_g: "Tăng trưởng lợi nhuận",
            cap: "Vốn hóa", adv20: "Giá trị giao dịch trung bình", room_left: "Room ngoại còn lại", foreign_own: "Sở hữu nước ngoài",
            fnet20: "Khối ngoại mua ròng", pnet20: "Tự doanh mua ròng" },
      grpVal: "Định giá và sinh lời", grpLiq: "Quy mô, thanh khoản và dòng tiền",
      pctAll: "Cao hơn {p}% trong {n} mã niêm yết", secMed: "Trung vị ngành: {v}",
      takeP: "{s} có P/E {pe} (trung vị ngành {spe}) và ROE {roe}, cao hơn {proe}% số mã niêm yết.",
      takePnoFS: "Chưa có báo cáo tài chính nào của {s} được biết trong hai năm gần nhất, nên chỉ hiện số liệu giao dịch.",
      takeSec: " Trong {n} mã được xếp hạng của ngành {sec}, dự báo tháng của mã này đứng thứ {r}.",
      noteP: "Báo cáo tài chính: {q}. P/E để trống khi lỗ; tăng trưởng lợi nhuận để trống khi lợi nhuận cùng kỳ năm trước không dương. Số 20 phiên: giá trị giao dịch là trung bình mỗi phiên, mua ròng là tổng.",
      ev0: "Không có cổ tức, phát hành thêm hay quyền mua nào có ngày không hưởng quyền trong 90 ngày qua hoặc đã công bố sắp tới.",
      ev1: "{n} sự kiện từ 90 ngày trước đến nay; {u} sự kiện sắp tới.",
      kind: { DIV: "Cổ tức", ISS: "Phát hành thêm", RIGHTS: "Quyền mua" }, coming: "sắp tới",
      bn: "{v} tỷ", mn: "{v} triệu",
      note3: "Dự báo tháng dựng lại ngoài mẫu (mô hình chỉ dùng dữ liệu trước mỗi ngày). Kết quả: lợi nhuận so với thị trường, từ giá mở cửa phiên kế tiếp đến giá đóng cửa một tháng sau."
    }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] !== undefined ? o[k] : ""; }); };
  var FT = {
    en: { MOM: "12-month momentum", REV: "Last month's move", ILLIQ: "Illiquidity", SIZE: "Size", BETA: "Beta", MAX: "Biggest one-day gain",
          LIMIT: "Days at the price limit", FFLOW: "Foreign net buying", ROOM: "Foreign room left", ROOMFULL: "Foreign room full",
          PROP: "Broker proprietary buying", BM: "Book value to price", EP: "Earnings to price", ROE: "Return on equity", INV: "Asset growth", ACC: "Accruals" },
    vi: { MOM: "Đà tăng 12 tháng", REV: "Biến động tháng trước", ILLIQ: "Kém thanh khoản", SIZE: "Quy mô", BETA: "Beta", MAX: "Phiên tăng mạnh nhất",
          LIMIT: "Số phiên chạm trần, sàn", FFLOW: "Khối ngoại mua ròng", ROOM: "Room ngoại còn lại", ROOMFULL: "Hết room ngoại",
          PROP: "Tự doanh mua ròng", BM: "Giá trị sổ sách trên giá", EP: "Lợi nhuận trên giá", ROE: "ROE", INV: "Tăng tài sản", ACC: "Dồn tích" }
  };
  var ft = function (k) { return VQ.tx(FT, k); };
  var PFG = [["grpVal", ["pe", "pb", "roe", "roa", "margin", "rev_g", "ni_g"]], ["grpLiq", ["cap", "adv20", "room_left", "foreign_own", "fnet20", "pnet20"]]];
  var MULT = { pe: 1, pb: 1 }, MONEY = { cap: 1, adv20: 1, fnet20: 1, pnet20: 1 }, SIGNED = { rev_g: 1, ni_g: 1, fnet20: 1, pnet20: 1 };
  /* value of a profile field in the current language: multiples, shares, or VND billions */
  function fv(k, v) {
    if (v === null || v === undefined) return "–";
    if (MULT[k]) return VQ.num(v, 1);
    if (MONEY[k]) {
      var small = Math.abs(v) < 1e9, a = Math.abs(v) / (small ? 1e6 : 1e9);
      var t = VQ.num(a, a >= 100 ? 0 : 1), sign = SIGNED[k] ? (v > 0 ? "+" : v < 0 ? "\u2212" : "") : (v < 0 ? "\u2212" : "");
      return sign + fill(tx(small ? "mn" : "bn"), { v: t });
    }
    return SIGNED[k] ? VQ.pct(v, 1) : VQ.pct(v, 1, false);
  }

  var st = { sym: null, data: null, fc: {}, meta: null };
  var f1 = document.querySelector('[data-vq="hz"]'), f2 = document.querySelector('[data-vq="sig"]'), f3 = document.querySelector('[data-vq="hist"]');
  var f4 = document.querySelector('[data-vq="prof"]'), f5 = document.querySelector('[data-vq="ev"]');
  var ranked = function () { return !!(st.data && st.data.horizons && Object.keys(st.data.horizons).length); };
  var pass = function (h) { var g = st.fc[h] && st.fc[h].grade && st.fc[h].grade.grade; return g === "A" || g === "B"; };

  function head() {
    var d = st.data, h1 = document.querySelector(".vq-sym"), lede = document.querySelector(".vq-lede");
    h1.textContent = st.sym || "";
    if (!d) { lede.textContent = st.sym ? fill(tx("notfound"), { s: st.sym }) : ""; return; }
    lede.textContent = [VQ.name(d), VQ.sector(d), d.board].filter(Boolean).join(" · ");
  }

  function hzRows() { return VQ.HZ.filter(function (h) { return st.data.horizons[h]; }).map(function (h) { return Object.assign({ hz: h }, st.data.horizons[h]); }); }

  function draw1() {
    var rows = hzRows(), plot = f1.querySelector(".hs-plot");
    var W = VQ.width(plot), narrow = W < 560, rh = VQ.rowH(40), m = { t: 26, r: 60, b: 8, l: narrow ? 56 : 90 };
    var H = m.t + rows.length * rh + m.b;
    var lo = d3.min(rows, function (r) { return r.lo80; }), hi = d3.max(rows, function (r) { return r.hi80; });
    var x = d3.scaleLinear().domain([Math.min(lo, 0), Math.max(hi, 0)]).nice().range([m.l, W - m.r]);
    plot.textContent = "";
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    var ax = svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (m.t - 8) + ")")
      .call(d3.axisTop(x).ticks(narrow ? 4 : 7).tickSize(0).tickFormat(function (v) { return VQ.pct(v, 0); }));
    ax.select(".domain").remove();
    svg.append("g").selectAll("line").data(x.ticks(narrow ? 4 : 7)).join("line").attr("x1", x).attr("x2", x)
      .attr("y1", m.t).attr("y2", H - m.b).attr("stroke", VQ.C.rule);
    svg.append("line").attr("class", "vq-zero").attr("x1", x(0)).attr("x2", x(0)).attr("y1", m.t - 2).attr("y2", H - m.b);
    var g = svg.append("g").selectAll("g").data(rows).join("g").attr("transform", function (r, i) { return "translate(0," + (m.t + i * rh + rh / 2) + ")"; });
    g.append("rect").attr("class", "vq-row-hit").attr("y", -rh / 2).attr("width", W).attr("height", rh).attr("tabindex", 0)
      .on("mousemove focus", function (evt, r) {
        VQ.tip(evt, VQ.t(r.hz) + " · " + st.sym, [
          { text: VQ.pct(r.mu) + (pass(r.hz) ? "" : " (" + VQ.t("noclear") + ")") },
          { text: "80%: " + VQ.pct(r.lo80) + " … " + VQ.pct(r.hi80) },
          { text: tx("chance") + ": " + VQ.num(r.p_beat * 100, 0) + "%" },
          { text: fill(tx("rankOf"), { r: r.rank, n: r.of }), muted: true }]);
      }).on("mouseleave blur", VQ.untip);
    g.append("text").attr("class", "vq-lab").attr("dy", "0.35em").attr("font-weight", 500).attr("pointer-events", "none").text(function (r) { return VQ.t(r.hz); });
    g.append("line").attr("pointer-events", "none").attr("x1", function (r) { return x(r.lo80); }).attr("x2", function (r) { return x(r.hi80); })
      .attr("stroke", function (r) { return VQ.col(r.mu, pass(r.hz)); }).attr("stroke-width", 2).attr("stroke-linecap", "round").attr("opacity", 0.45);
    g.append("circle").attr("pointer-events", "none").attr("cx", function (r) { return x(r.mu); }).attr("r", 6)
      .attr("fill", function (r) { return VQ.col(r.mu, pass(r.hz)); }).attr("stroke", "#faf9f5").attr("stroke-width", 2);
    g.append("text").attr("class", "vq-lab").attr("x", W).attr("text-anchor", "end").attr("dy", "0.35em").attr("pointer-events", "none")
      .text(function (r) { return VQ.pct(r.mu); });
    var r = st.data.horizons.month || rows[0];
    var hz = st.data.horizons.month ? "month" : rows[0].hz;
    f1.querySelector(".hs-take").textContent = pass(hz)
      ? fill(tx("take1"), { h: VQ.t("next" + hz), s: st.sym, dir: tx(r.mu >= 0 ? "beat" : "trail"), m: VQ.pct(Math.abs(r.mu), 1, false),
                           r: r.rank, n: r.of, lo: VQ.pct(r.lo80), hi: VQ.pct(r.hi80) })
      : fill(tx("take1none"), { h: VQ.t(hz).toLowerCase(), s: st.sym, nc: VQ.t("noclear") });
  }

  function draw2() {
    var p = st.data.feature_pct || {}, keys = Object.keys(p), plot = f2.querySelector(".hs-plot");
    var W = VQ.width(plot), narrow = W < 560, rh = VQ.rowH(28), m = { t: 26, r: 16, b: 8, l: narrow ? 150 : 210 };
    var H = m.t + keys.length * rh + m.b;
    var x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    plot.textContent = "";
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    var ax = svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (m.t - 8) + ")")
      .call(d3.axisTop(x).tickValues([0, 0.25, 0.5, 0.75, 1]).tickSize(0).tickFormat(function (v) { return VQ.num(v * 100) + "%"; }));
    ax.select(".domain").remove();
    var g = svg.append("g").selectAll("g").data(keys).join("g").attr("transform", function (k, i) { return "translate(0," + (m.t + i * rh + rh / 2) + ")"; });
    g.append("line").attr("x1", x(0)).attr("x2", x(1)).attr("stroke", VQ.C.rule).attr("stroke-width", 2).attr("stroke-linecap", "round");
    g.append("line").attr("x1", x(0.5)).attr("x2", x(0.5)).attr("y1", -6).attr("y2", 6).attr("stroke", VQ.C.muted);
    g.append("text").attr("class", "vq-lab").attr("dy", "0.35em").text(function (k) { return ft(k); });
    g.append("circle").attr("cx", function (k) { return x(p[k]); }).attr("r", 6).attr("fill", VQ.C.ink).attr("stroke", "#faf9f5").attr("stroke-width", 2)
      .attr("tabindex", 0).on("mousemove focus", function (evt, k) {
        VQ.tip(evt, ft(k), [{ text: fill(tx("pctl"), { p: VQ.num(p[k] * 100) }) }]);
      }).on("mouseleave blur", VQ.untip);
    var sorted = keys.slice().sort(function (a, b) { return p[b] - p[a]; });
    f2.querySelector(".hs-take").textContent = sorted.length
      ? fill(tx("take2"), { s: st.sym, a: ft(sorted[0]).toLowerCase(), b: ft(sorted[sorted.length - 1]).toLowerCase() }) : "";
  }

  function draw3() {
    var rows = (st.data.history || []).filter(function (r) { return r[2] !== null; }), plot = f3.querySelector(".hs-plot");
    var take = f3.querySelector(".hs-take");
    plot.textContent = "";
    if (!rows.length) { take.textContent = tx("take3none"); return; }
    var W = VQ.width(plot), narrow = W < 560, H = narrow ? 220 : 260, m = { t: 12, r: 12, b: 26, l: 46 };
    var x = d3.scaleBand().domain(rows.map(function (r) { return r[0]; })).range([m.l, W - m.r]).padding(0.25);
    var ext = d3.max(rows, function (r) { return Math.max(Math.abs(r[1] || 0), Math.abs(r[2])); }) || 0.05;
    var y = d3.scaleLinear().domain([-ext, ext]).nice().range([H - m.b, m.t]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    var ay = svg.append("g").attr("class", "vq-axis").attr("transform", "translate(" + m.l + ",0)")
      .call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat(function (v) { return VQ.pct(v, 0); }));
    ay.select(".domain").remove();
    var years = rows.map(function (r) { return r[0]; }).filter(function (d, i, a) { return i === 0 || d.slice(0, 4) !== a[i - 1].slice(0, 4); });
    svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (H - m.b) + ")")
      .call(d3.axisBottom(x).tickValues(years).tickSize(0).tickPadding(8).tickFormat(function (d) { return d.slice(0, 4); })).select(".domain").remove();
    svg.append("line").attr("class", "vq-zero").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(0)).attr("y2", y(0));
    svg.append("g").selectAll("rect").data(rows).join("rect")
      .attr("x", function (r) { return x(r[0]); }).attr("width", x.bandwidth())
      .attr("y", function (r) { return y(Math.max(0, r[2])); }).attr("height", function (r) { return Math.max(1, Math.abs(y(r[2]) - y(0))); })
      .attr("rx", 2).attr("fill", function (r) { return VQ.col(r[2], true); }).attr("opacity", 0.8)
      .attr("tabindex", 0).on("mousemove focus", function (evt, r) {
        VQ.tip(evt, VQ.date(r[0]), [{ text: tx("fc") + ": " + VQ.pct(r[1], 2) }, { text: tx("real") + ": " + VQ.pct(r[2], 1) }]);
      }).on("mouseleave blur", VQ.untip);
    svg.append("g").selectAll("circle").data(rows.filter(function (r) { return r[1] !== null; })).join("circle")
      .attr("pointer-events", "none").attr("cx", function (r) { return x(r[0]) + x.bandwidth() / 2; }).attr("cy", function (r) { return y(r[1]); })
      .attr("r", 4).attr("fill", VQ.C.ink).attr("stroke", "#faf9f5").attr("stroke-width", 2);
    var lg = f3.querySelector(".hs-legend");
    lg.textContent = "";
    [[VQ.C.ink, tx("fc"), true], [VQ.C.up, tx("real") + " (+)", false], [VQ.C.down, tx("real") + " (−)", false]].forEach(function (e) {
      var s = document.createElement("span"), sw = document.createElement("span");
      sw.className = "hs-sw"; sw.style.background = e[0]; if (e[2]) sw.style.borderRadius = "50%";
      s.appendChild(sw); s.appendChild(document.createTextNode(e[1])); lg.appendChild(s);
    });
    var hits = rows.filter(function (r) { return r[1] !== null && Math.sign(r[1]) === Math.sign(r[2]); }).length;
    take.textContent = fill(tx("take3"), { k: rows.length, h: hits });
    f3.querySelector(".hs-note").textContent = tx("note3");
  }

  function draw4() {
    var pf = st.data.profile, plot = f4.querySelector(".hs-plot");
    plot.textContent = "";
    if (!pf) return;
    var items = [];
    PFG.forEach(function (gr) {
      var ks = gr[1].filter(function (k) { return pf.values[k] !== null && pf.values[k] !== undefined; });
      if (ks.length) { items.push({ head: tx(gr[0]) }); ks.forEach(function (k) { items.push({ k: k }); }); }
    });
    var W = VQ.width(plot), narrow = W < 560, rh = VQ.rowH(28), m = { t: 26, r: narrow ? 92 : 120, b: 8, l: narrow ? 128 : 220 };
    var cut = function (t, w) { var n = Math.floor(w / 6.5); return t.length > n ? t.slice(0, n - 1) + "…" : t; };
    var H = m.t + items.length * rh + m.b;
    var x = d3.scaleLinear().domain([0, 1]).range([m.l, W - m.r]);
    var svg = d3.select(plot).append("svg").attr("viewBox", "0 0 " + W + " " + H).attr("height", H);
    svg.append("g").attr("class", "vq-axis").attr("transform", "translate(0," + (m.t - 8) + ")")
      .call(d3.axisTop(x).tickValues([0, 0.5, 1]).tickSize(0).tickFormat(function (v) { return VQ.num(v * 100) + "%"; })).select(".domain").remove();
    var g = svg.append("g").selectAll("g").data(items).join("g").attr("transform", function (d, i) { return "translate(0," + (m.t + i * rh + rh / 2) + ")"; });
    g.filter(function (d) { return d.head; }).append("text").attr("class", "vq-lab-m").attr("dy", "0.35em").text(function (d) { return d.head; });
    var r = g.filter(function (d) { return d.k; });
    r.append("rect").attr("class", "vq-row-hit").attr("y", -rh / 2).attr("width", W).attr("height", rh).attr("tabindex", 0)
      .on("mousemove focus", function (evt, d) {
        var rows = [{ text: fv(d.k, pf.values[d.k]) }];
        if (pf.pct[d.k] !== null && pf.pct[d.k] !== undefined) rows.push({ text: fill(tx("pctAll"), { p: VQ.num(pf.pct[d.k] * 100, 0), n: VQ.num(pf.of) }), muted: true });
        if (d.k === "pe" && pf.sector_pe_median) rows.push({ text: fill(tx("secMed"), { v: VQ.num(pf.sector_pe_median, 1) }), muted: true });
        VQ.tip(evt, tx("PF")[d.k], rows);
      }).on("mouseleave blur", VQ.untip);
    r.append("text").attr("class", "vq-lab").attr("dy", "0.35em").attr("pointer-events", "none").text(function (d) { return cut(tx("PF")[d.k], m.l - 10); });
    r.append("line").attr("pointer-events", "none").attr("x1", x(0)).attr("x2", x(1)).attr("stroke", VQ.C.rule).attr("stroke-width", 2).attr("stroke-linecap", "round");
    r.append("line").attr("pointer-events", "none").attr("x1", x(0.5)).attr("x2", x(0.5)).attr("y1", -6).attr("y2", 6).attr("stroke", VQ.C.muted);
    r.filter(function (d) { return pf.pct[d.k] !== null && pf.pct[d.k] !== undefined; }).append("circle").attr("pointer-events", "none")
      .attr("cx", function (d) { return x(pf.pct[d.k]); }).attr("r", 6).attr("fill", VQ.C.ink).attr("stroke", "#faf9f5").attr("stroke-width", 2);
    r.append("text").attr("class", "vq-lab").attr("x", W).attr("text-anchor", "end").attr("dy", "0.35em").attr("pointer-events", "none")
      .text(function (d) { return fv(d.k, pf.values[d.k]); });
    var v = pf.values, secName = VQ.sector(st.data);
    var take = pf.fs_quarter
      ? fill(tx("takeP"), { s: st.sym, pe: fv("pe", v.pe), spe: pf.sector_pe_median ? VQ.num(pf.sector_pe_median, 1) : "–", roe: fv("roe", v.roe),
                            proe: pf.pct.roe !== null && pf.pct.roe !== undefined ? VQ.num(pf.pct.roe * 100, 0) : "–" })
      : fill(tx("takePnoFS"), { s: st.sym });
    if (pf.sector_rank && secName) take += fill(tx("takeSec"), { n: pf.sector_rank.n, sec: secName.toLowerCase(), r: pf.sector_rank.r });
    f4.querySelector(".hs-take").textContent = take;
    f4.querySelector(".hs-note").textContent = fill(tx("noteP"), { q: pf.fs_quarter || "–" });
  }

  function draw5() {
    var ev = (st.data.profile && st.data.profile.events) || [], ul = f5.querySelector(".vq-events");
    ul.textContent = "";
    ul.style.cssText = "list-style:none;padding:0;margin:0.75rem 0 0;max-width:44rem";
    var up = ev.filter(function (e) { return e.upcoming; }).length;
    f5.querySelector(".hs-take").textContent = ev.length ? fill(tx("ev1"), { n: ev.length, u: up }) : tx("ev0");
    ev.slice().reverse().forEach(function (e) {
      var li = document.createElement("li"), d = document.createElement("span"), t = document.createElement("span");
      d.className = "vq-ev-date"; d.textContent = VQ.date(e.date) + (e.upcoming ? " · " + tx("coming") : "");
      d.style.cssText = "display:inline-block;min-width:9.5rem;margin-right:0.75rem;font-variant-numeric:tabular-nums;color:" + (e.upcoming ? VQ.C.ink : VQ.C.muted);
      var title = VQ.lang() === "vi" ? (e.title_vi || e.title_en) : (e.title_en || e.title_vi);
      t.textContent = (tx("kind")[e.kind] || e.kind) + (title ? ": " + title : "");
      li.style.cssText = "padding:0.45rem 0;border-top:1px solid " + VQ.C.rule + ";font-family:var(--sans);font-size:0.875rem";
      li.appendChild(d); li.appendChild(t); ul.appendChild(li);
    });
  }

  function drawAll() {
    head();
    var secs = document.querySelectorAll(".vq-needs-data");
    secs.forEach(function (s) { s.hidden = !st.data; });
    if (!st.data) return;
    var rk = ranked();
    [f2, f3].forEach(function (f) { f.hidden = !rk; f.previousElementSibling.hidden = !rk; });
    f1.querySelector(".hs-plot").hidden = !rk;
    if (!rk) f1.querySelector(".hs-plot").textContent = "";
    var jobs = [[f4, draw4], [f5, draw5]];
    if (rk) jobs = [[f1, draw1]].concat(jobs, [[f2, draw2], [f3, draw3]]);
    else f1.querySelector(".hs-take").textContent = fill(tx("unranked"), { s: st.sym });
    jobs.forEach(function (p) { try { p[1](); } catch (e) { VQ.fail(p[0], e); } });
  }

  function open(sym) {
    sym = (sym || "").toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 10);
    st.sym = sym || null;
    if (!sym) { st.data = null; drawAll(); return; }
    var ok = st.meta && st.meta.stocks.indexOf(sym) >= 0;
    if (!ok) { st.data = null; drawAll(); return; }
    VQ.load("data/stock/" + sym + ".json").then(function (d) { st.data = d; drawAll(); })
      .catch(function (e) { st.data = null; drawAll(); VQ.fail(f1, e); });
  }

  function start() { Promise.all([VQ.load("data/meta.json")].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
    .then(function (res) {
      st.meta = res[0];
      VQ.HZ.forEach(function (h, i) { st.fc[h] = res[i + 1]; });
      open(VQ.st.s || st.fc.month.top[0].symbol);
      VQ.onLang(drawAll);
      VQ.on("state", function (d) { if (d.changed.indexOf("s") >= 0 && VQ.st.s !== st.sym) open(VQ.st.s); });
      var w = window.innerWidth;
      window.addEventListener("resize", function () { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; drawAll(); } });
    })
    .catch(function (e) { VQ.fail(f1, e); }); }
  VQ.lazy(document.getElementById("stock"), start, "600px");
})();
