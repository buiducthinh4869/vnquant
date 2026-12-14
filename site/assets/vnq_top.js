/* vnquant v4 (docs/PLAN_v4.md): opening section, the five stocks the model ranks furthest above the market and the five
   furthest below, at a chosen horizon. Three linked figures: term curves, stock × horizon matrix, one small curve per stock.
   Data: data/top_bottom.json. Colours fixed by PLAN_v4. Every motion follows a change of the data; nothing runs by
   itself after the first draw. prefers-reduced-motion: no tweens. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { hz0: "Week", hz1: "Month", hz2: "Quarter", hz3: "Year", h0: "week", h1: "month", h2: "quarter", h3: "year",
          rankby: "Rank by", play: "▶ Step through the four horizons", pause: "❚❚ Pause", all: "Show all {n} stocks",
          cone: "Show the 80% range", past: "Past rankings", now: "Back to today", model: "Model",
          m_fm: "fm-0.9 (benchmark)", m_st: "struct-1.0 (new)", today: "today", x1: "1 week", x2: "1 month", x3: "1 quarter",
          x4: "1 year", s1: "week", s2: "month", s3: "qtr", s4: "year", mkt: "Market", up: "Furthest above the market:", dn: "Furthest below the market:",
          take: "At the {h} horizon, {m} ranks {a} highest ({x} over the market) and {b} lowest ({y}). The gap between the two is {g} percentage points.",
          takep: "On {d}, the model ranked {a} highest at the month horizon ({x}) and {b} lowest ({y}), out of {n} stocks.",
          week: "At the week horizon the gaps between stocks are very small; the model can hardly tell them apart.",
          gate: "At this horizon the model has not passed its test: no clear difference yet.",
          rebuilt: "Rebuilt with today's rules for that date, not a table published at the time. Only the month horizon is kept for past dates.",
          frozen: "The table frozen on that date. Only the month horizon is kept for past dates.",
          slider: "Ranking date", heat: "Stock × horizon", heatn: "darker means further above or below the market",
          sm: "Each stock's curve", smn: "from week to year", est: "Estimate", estp: "Month estimate on {d}",
          rank: "Rank at the {h} horizon {r} of {n}", pbeat: "P(beats the market) {p}", prof: "P/E {pe} · P/B {pb} · ROE {roe}",
          profnow: "today", cap: "market cap VND {c} bn", spark: "Month rank, last {k} rankings: {a} → {b}",
          open: "Open the stock page", close: "Close",
          days: "{n} sessions", weeks: "about {n} weeks", months: "{n} months",
          note: "Estimated return over the market from the open of {f}, model {m}, {n} liquid stocks. At the month horizon the 80% range of a typical stock runs from about {lo} to {hi}, far wider than the gaps between the lines.",
          aria: "Term curves of the five stocks ranked highest and the five ranked lowest" },
    vi: { hz0: "Tuần", hz1: "Tháng", hz2: "Quý", hz3: "Năm", h0: "tuần", h1: "tháng", h2: "quý", h3: "năm",
          rankby: "Xếp theo tầm", play: "▶ Chạy qua bốn tầm", pause: "❚❚ Tạm dừng", all: "Hiện cả {n} mã",
          cone: "Hiện khoảng 80%", past: "Xem các kỳ trước", now: "Về hôm nay", model: "Mô hình",
          m_fm: "fm-0.9 (đối chứng)", m_st: "struct-1.0 (mới)", today: "hôm nay", x1: "1 tuần", x2: "1 tháng", x3: "1 quý",
          x4: "1 năm", s1: "tuần", s2: "tháng", s3: "quý", s4: "năm", mkt: "Thị trường", up: "Vượt thị trường nhiều nhất:", dn: "Kém thị trường nhiều nhất:",
          take: "Ở tầm {h}, {m} xếp {a} cao nhất ({x} so với thị trường) và {b} thấp nhất ({y}). Chênh lệch giữa hai mã là {g} điểm phần trăm.",
          takep: "Ngày {d}, mô hình xếp {a} cao nhất ở tầm tháng ({x}) và {b} thấp nhất ({y}), trong {n} mã.",
          week: "Ở tầm tuần, chênh lệch giữa các mã rất nhỏ; mô hình gần như không phân biệt được.",
          gate: "Ở tầm này mô hình chưa qua phép thử: chưa thấy khác biệt rõ.",
          rebuilt: "Bảng dựng lại bằng quy tắc hiện tại cho ngày đó, không phải bảng đã công bố lúc ấy. Các kỳ trước chỉ có tầm tháng.",
          frozen: "Bảng đã đóng băng vào ngày đó. Các kỳ trước chỉ có tầm tháng.",
          slider: "Ngày xếp hạng", heat: "Ma trận mã × tầm", heatn: "màu đậm là vượt hoặc kém thị trường nhiều",
          sm: "Đường kỳ hạn của từng mã", smn: "từ tuần đến năm", est: "Dự báo", estp: "Ước lượng tầm tháng ngày {d}",
          rank: "Hạng tầm {h} {r}/{n}", pbeat: "P(vượt thị trường) {p}", prof: "P/E {pe} · P/B {pb} · ROE {roe}",
          profnow: "hiện tại", cap: "vốn hóa {c} tỷ đ", spark: "Hạng tầm tháng, {k} kỳ gần nhất: {a} → {b}",
          open: "Mở trang của mã", close: "Đóng",
          days: "{n} phiên", weeks: "khoảng {n} tuần", months: "{n} tháng",
          note: "Lợi suất vượt thị trường kỳ vọng, tính từ phiên mở cửa {f}, mô hình {m}, {n} mã đủ thanh khoản. Ở tầm tháng, khoảng 80% của một mã điển hình rộng từ khoảng {lo} đến {hi}, lớn hơn nhiều so với chênh lệch giữa các đường.",
          aria: "Đường kỳ hạn của năm mã xếp cao nhất và năm mã xếp thấp nhất" }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var UPS = ["#5a2c12", "#7a401d", "#9a5b2c", "#b77a4c", "#cf9b6f"], DNS = ["#1d3445", "#2e4a5c", "#4b6675", "#6b8796", "#93aab6"];
  var OTHER = "#b9b5ac", INK = "#23272b", DAYS = [0, 5, 21, 63, 252];
  var D, S = { hz: 1, model: "", all: false, wide: false, past: false, pi: 0 }, rows = [], ten = [], prevTen = {}, colOf = {};
  var hov = null, pin = null, fig, el = {}, L = {}, playing = null, drawn = false, cone = null;
  var T = function (ms) { return VQ.reduced() ? 0 : ms; };
  var coarse = window.matchMedia && matchMedia("(pointer: coarse)").matches;
  var small = function () { return L.W < 600; };
  var pc = function (v, d) { if (v == null) return "–"; var s = VQ.num(v, d); return (v > 0 && /[1-9]/.test(s) ? "+" : "") + s + "%"; };
  var dp = function (h) { return h === 0 ? 2 : 1; };
  var hzNow = function () { return S.past ? 1 : S.hz; };
  var nm = function (o) { return VQ.lang() === "vi" ? o.n_vi : o.n_en; };
  var mName = function (m) { return t(m === "fm-0.9" ? "m_fm" : "m_st"); };
  var same = function (u) { return u; }, gone = function (x) { return x.classed("out", true).transition().duration(T(250)).attr("opacity", 0).remove(); };
  function mk(tag, cls, txt, parent) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    if (parent) parent.appendChild(e);
    return e;
  }

  /* data */
  function est(o) { return S.model === D.model ? o : (o.alt || {})[S.model] || null; }
  function hasPast() { return !!(D.past && D.past.dates.length >= 4 && S.model === D.past.model); }
  function build() {
    rows = [];
    if (S.past) {
      var P = D.past, k = S.pi;
      D.stocks.forEach(function (o, i) {
        var v = P.m[k][i];
        if (v != null) rows.push({ s: o.s, o: o, m: [null, v, null, null], r: [null, P.r[k][i], null, null], p: [null, null, null, null] });
      });
    } else {
      D.stocks.forEach(function (o) {
        var e = est(o);
        if (e && e.m[S.hz] != null && e.r[S.hz] != null) rows.push({ s: o.s, o: o, m: e.m, r: e.r, p: e.p, lo: e.lo, hi: e.hi });
      });
    }
    var h = hzNow();
    var s = rows.slice().sort(function (a, b) { return a.r[h] - b.r[h]; });
    var top = s.slice(0, 5), bot = s.slice(-5).reverse();
    prevTen = {};
    ten.forEach(function (r) { prevTen[r.s] = 1; });
    colOf = {};
    top.forEach(function (r, i) { colOf[r.s] = UPS[i]; });
    bot.forEach(function (r, i) { colOf[r.s] = DNS[i]; });
    ten = top.concat(bot.slice().reverse());
    if (hov) hov = ten.concat(rows).filter(function (r) { return r.s === hov.s; })[0] || null;
    cone = null;
    if (!S.past) {
      var md = function (k, key) { return d3.median(rows, function (r) { return r[key] && r[key][k]; }); };
      cone = [0, 1, 2, 3].map(function (k) { return [md(k, "lo"), md(k, "hi")]; });
    }
  }
  function pts(r) {
    var a = [[L.X(0), L.y(0)]];
    for (var k = 0; k < 4; k++) if (r.m[k] != null) a.push([L.X(DAYS[k + 1]), L.y(r.m[k])]);
    return a;
  }
  function valAt(r, ld) {
    var px = [0], pv = [0];
    for (var k = 0; k < 4; k++) if (r.m[k] != null) { px.push(Math.log(1 + DAYS[k + 1])); pv.push(r.m[k]); }
    for (var i = 1; i < px.length; i++) if (ld <= px[i]) return pv[i - 1] + (pv[i] - pv[i - 1]) * Math.max(0, (ld - px[i - 1]) / (px[i] - px[i - 1]));
    return pv[pv.length - 1];
  }
  function lastY(r) { for (var k = 3; k >= 0; k--) if (r.m[k] != null) return L.y(r.m[k]); return L.y(0); }

  /* controls */
  function pill(box, label, on, fn, extra) {
    var b = mk("button", "hs-pill" + (extra ? " " + extra : ""), label, box);
    b.type = "button";
    b.setAttribute("aria-pressed", String(!!on));
    b.addEventListener("click", fn);
    return b;
  }
  function controls() {
    var bar = el.bar, ae = document.activeElement, fi = ae && bar.contains(ae) ? [].indexOf.call(bar.querySelectorAll("button"), ae) : -1;
    bar.textContent = "";
    var g1 = mk("div", "vq-tb-grp", null, bar);
    g1.setAttribute("role", "group");
    mk("span", "vq-tb-lb", t("rankby"), g1);
    [0, 1, 2, 3].forEach(function (h) { pill(g1, t("hz" + h), !S.past && S.hz === h, function () { stop(); go(h); }); });
    el.play = pill(g1, playing ? t("pause") : t("play"), !!playing, function () { playing ? stop() : play(); }, "vq-tb-play");
    var g2 = mk("div", "vq-tb-grp", null, bar);
    pill(g2, fill(t("all"), { n: VQ.num(rows.length) }), S.all, function () { S.all = !S.all; update(600); });
    if (!S.past) pill(g2, t("cone"), S.wide, function () { S.wide = !S.wide; update(700); });
    if (hasPast() && S.hz === 1) pill(g2, S.past ? t("now") : t("past"), S.past, function () { setPast(!S.past); });
    if (D.models.length > 1 && !S.past) {
      var g3 = mk("div", "vq-tb-grp", null, bar);
      g3.setAttribute("role", "group");
      mk("span", "vq-tb-lb", t("model"), g3);
      D.models.forEach(function (m) { pill(g3, mName(m), S.model === m, function () { if (S.model !== m) { S.model = m; if (!hasPast()) S.past = false; update(700); } }); });
    }
    if (fi >= 0) { var nb = bar.querySelectorAll("button")[fi]; if (nb) nb.focus(); }
    el.pastRow.hidden = !S.past;
    if (S.past) {
      el.lab.textContent = VQ.date(D.past.dates[S.pi]);
      el.kind.textContent = t(D.past.kind === "frozen" ? "frozen" : "rebuilt");
      el.rng.setAttribute("aria-label", t("slider"));
      el.rng.setAttribute("aria-valuetext", VQ.date(D.past.dates[S.pi]));
    }
  }
  function setPast(on) {
    stop();
    S.past = on && hasPast();
    if (S.past) { S.hz = 1; S.pi = D.past.dates.length - 1; el.rng.max = S.pi; el.rng.value = S.pi; }
    update(600);
  }
  function go(h) { S.hz = h; if (h !== 1) S.past = false; update(700); }
  function stop() {
    if (playing) { clearInterval(playing); playing = null; }
    if (el.prog) { el.prog.style.transition = "none"; el.prog.style.width = "0"; }
    if (el.play) { el.play.textContent = t("play"); el.play.setAttribute("aria-pressed", "false"); }
  }
  function play() {
    S.past = false;
    var k = 0;
    var step = function () {
      if (k > 3) { stop(); return; }
      go(k);
      el.prog.style.transition = "none";
      el.prog.style.width = (k * 25) + "%";
      var w = (k + 1) * 25;
      requestAnimationFrame(function () { el.prog.style.transition = VQ.reduced() ? "none" : "width 3.5s linear"; el.prog.style.width = w + "%"; });
      k++;
    };
    playing = setInterval(step, 3500);
    step();
    el.play.textContent = t("pause");
    el.play.setAttribute("aria-pressed", "true");
  }

  /* card: tooltip that follows the mouse, or a card under the chart on touch and small screens */
  function cardNodes(r, box) {
    var o = r.o, h = hzNow();
    box.textContent = "";
    mk("div", "vq-tb-ca", o.s + " · " + nm(o), box);
    mk("div", "vq-tb-cm", [VQ.lang() === "vi" ? o.sec_vi : o.sec_en, o.bd, o.cap == null ? null : fill(t("cap"), { c: VQ.num(o.cap) })].filter(Boolean).join(" · "), box);
    if (S.past) mk("div", null, fill(t("estp"), { d: VQ.date(D.past.dates[S.pi]) }) + ": " + pc(r.m[1], 2), box);
    else mk("div", null, t("est") + ": " + [0, 1, 2, 3].map(function (k) { return t("hz" + k) + " " + pc(r.m[k], dp(k)); }).join(" · "), box);
    var n = S.past ? D.past.n[S.pi] : rows.length;
    mk("div", null, fill(t("rank"), { h: t("h" + h), r: r.r[h], n: n }) + (S.past ? "" : " · " + fill(t("pbeat"), { p: VQ.num(r.p[h], 0) + "%" })), box);
    mk("div", "vq-tb-cm", fill(t("prof"), { pe: VQ.num(o.pe, 1), pb: VQ.num(o.pb, 2), roe: o.roe == null ? "–" : VQ.num(o.roe, 1) + "%" }) + (S.past ? " (" + t("profnow") + ")" : ""), box);
    spark(o, box);
    return box;
  }
  function spark(o, box) {
    if (!hasPast()) return;
    var i = D.stocks.indexOf(o), end = S.past ? S.pi + 1 : D.past.dates.length, k0 = Math.max(0, end - 8);
    var v = [], n = [];
    for (var k = k0; k < end; k++) { v.push(D.past.r[k][i]); n.push(D.past.n[k]); }
    var ok = v.filter(function (x) { return x != null; });
    if (ok.length < 2) return;
    var row = mk("div", "vq-tb-sp", null, box);
    var W = 88, H = 22, NS = "http://www.w3.org/2000/svg", sv = document.createElementNS(NS, "svg");
    sv.setAttribute("width", W); sv.setAttribute("height", H); sv.setAttribute("aria-hidden", "true");
    var xs = function (j) { return 3 + j * (W - 6) / Math.max(1, v.length - 1); }, ys = function (j) { return 3 + (v[j] - 1) / Math.max(1, n[j] - 1) * (H - 6); };
    var d = "", c = colOf[o.s] || INK;
    v.forEach(function (x, j) { if (x != null) d += (d ? "L" : "M") + xs(j).toFixed(1) + "," + ys(j).toFixed(1); });
    var mid = document.createElementNS(NS, "line");
    mid.setAttribute("x1", 0); mid.setAttribute("x2", W); mid.setAttribute("y1", H / 2); mid.setAttribute("y2", H / 2); mid.setAttribute("stroke", "#e4e1d8");
    var p = document.createElementNS(NS, "path");
    p.setAttribute("d", d); p.setAttribute("fill", "none"); p.setAttribute("stroke", c); p.setAttribute("stroke-width", "1.5");
    sv.appendChild(mid); sv.appendChild(p);
    row.appendChild(sv);
    mk("span", "vq-tb-cm", fill(t("spark"), { k: v.length, a: ok[0], b: ok[ok.length - 1] }), row);
  }
  function showTip(r, ev) {
    var tip = el.tip;
    if (!r) { tip.hidden = true; return; }
    if (small() || coarse || (ev && ev.pointerType === "touch")) { tip.hidden = true; return showCard(r); }
    cardNodes(r, tip);
    tip.hidden = false;
    var b = fig.getBoundingClientRect(), cx, cy;
    if (ev && ev.clientX != null && !(ev.clientX === 0 && ev.clientY === 0)) { cx = ev.clientX; cy = ev.clientY; }
    else { var e = (ev && ev.target && ev.target.getBoundingClientRect) ? ev.target.getBoundingClientRect() : b; cx = e.right; cy = e.top; }
    var x = cx - b.left + 16, y = cy - b.top + 16, w = tip.offsetWidth;
    if (x + w > b.width) x = cx - b.left - w - 16;
    tip.style.left = Math.max(0, x) + "px";
    tip.style.top = y + "px";
  }
  function showCard(r) {
    pin = r;
    var c = el.card;
    c.hidden = false;
    var body = mk("div", "vq-tb-cbody");
    cardNodes(r, body);
    c.textContent = "";
    c.appendChild(body);
    var acts = mk("div", "vq-tb-cact", null, c);
    var a = mk("a", null, t("open"), acts);
    a.href = "stock.html?s=" + encodeURIComponent(r.s);
    var x = mk("button", "hs-pill", t("close"), acts);
    x.type = "button";
    x.addEventListener("click", function () { pin = null; c.hidden = true; setHover(null); });
  }
  function setHover(r, ev) {
    if (r !== hov) { hov = r; paint(); }
    if (r || !pin) showTip(r, ev);
  }
  function openStock(r) { if (r) location.href = "stock.html?s=" + encodeURIComponent(r.s); }
  function bindStock(sel) {
    sel.attr("tabindex", 0).attr("role", "button")
      .on("pointerenter", function (e, d) { if (e.pointerType === "mouse") setHover(d.r || d, e); })
      .on("pointermove", function (e, d) { if (e.pointerType === "mouse") showTip(d.r || d, e); })
      .on("pointerleave", function (e) { if (e.pointerType === "mouse") setHover(null, e); })
      .on("focus", function (e, d) { setHover(d.r || d, { target: this }); })
      .on("blur", function () { if (!pin) setHover(null); })
      .on("click", function (e, d) { var r = d.r || d; if (small() || coarse || e.pointerType === "touch") { setHover(r, e); showCard(r); } else openStock(r); })
      .on("keydown", function (e, d) { if (e.key === "Enter") openStock(d.r || d); if (e.key === "Escape") { this.blur(); setHover(null); } });
  }

  /* main figure: term curves */
  function layout() {
    var W = Math.max(280, el.main.clientWidth), sm = W < 600;
    L = { W: W, H: sm ? 320 : 420, mg: { l: sm ? 40 : 50, r: sm ? 46 : 124, t: 16, b: 30 } };
    var mg = L.mg, H = L.H;
    L.x = d3.scaleLinear().domain([0, Math.log(253)]).range([mg.l, W - mg.r]);
    L.X = function (d) { return L.x(Math.log(1 + d)); };
    L.y = d3.scaleLinear().range([H - mg.b, mg.t]);
    d3.select(el.main).selectAll("svg").remove();
    var M = L.M = d3.select(el.main).append("svg").attr("width", W).attr("height", H).attr("viewBox", "0 0 " + W + " " + H)
      .attr("role", "img").style("touch-action", "pan-y");
    L.gCone = M.append("path").attr("fill", OTHER).attr("opacity", 0);
    L.gGrid = M.append("g");
    L.band = L.gGrid.append("rect").attr("y", mg.t).attr("height", H - mg.t - mg.b).attr("width", 28).attr("fill", "#efe9dc").attr("opacity", 0.7);
    DAYS.forEach(function (d, i) {
      if (i) L.gGrid.append("line").attr("x1", L.X(d)).attr("x2", L.X(d)).attr("y1", mg.t).attr("y2", H - mg.b).attr("stroke", "#e4e1d8");
      L.gGrid.append("text").attr("class", "xl").attr("data-i", i).attr("x", L.X(d)).attr("y", H - 9).attr("font-size", sm ? 11 : 12)
        .attr("text-anchor", i ? (i === 4 && sm ? "end" : "middle") : "start").attr("fill", "#6b6f72");
    });
    L.gAll = M.append("g");
    L.gMk = M.append("g");
    L.mk = L.gMk.append("line").attr("x1", mg.l).attr("x2", W - mg.r).attr("stroke", INK).attr("stroke-width", 1.8);
    L.mkT = L.gMk.append("text").attr("x", sm ? mg.l + 4 : W - mg.r + 8).attr("font-size", sm ? 11 : 12).attr("font-weight", 500).attr("fill", INK).attr("dominant-baseline", "middle");
    L.gTen = M.append("g");
    L.gCur = M.append("g").style("pointer-events", "none");
    L.curL = L.gCur.append("line").attr("y1", mg.t).attr("y2", H - mg.b).attr("stroke", INK).attr("stroke-width", 0.8).attr("stroke-dasharray", "3 3").attr("opacity", 0);
    L.curT = L.gCur.append("text").attr("y", mg.t + 10).attr("font-size", 11).attr("fill", INK).attr("text-anchor", "middle").attr("opacity", 0);
    L.gLab = M.append("g");
    L.gAx = M.append("g").attr("transform", "translate(" + mg.l + ",0)");
    M.on("pointermove", function (ev) {
      if (ev.pointerType !== "mouse" && ev.pointerType !== "pen") return;
      var p = d3.pointer(ev), mx = p[0], my = p[1];
      if (mx < mg.l || mx > W - mg.r) { setHover(null, ev); cursor(null); return; }
      var ld = L.x.invert(mx);
      cursor(ld, mx);
      setHover(nearest(ld, my, 14), ev);
    }).on("pointerleave", function (ev) { if (ev.pointerType === "mouse") { setHover(null, ev); cursor(null); } })
      .on("click", function (ev) {
        var p = d3.pointer(ev), r = nearest(L.x.invert(Math.max(mg.l, Math.min(W - mg.r, p[0]))), p[1], 22);
        if (ev.pointerType === "mouse" && !small()) { openStock(r); return; }
        if (r) { setHover(r, ev); showCard(r); }
      });
  }
  function nearest(ld, my, lim) {
    var best = null, bd = lim;
    (S.all ? rows : ten).forEach(function (r) { var d = Math.abs(L.y(valAt(r, ld)) - my); if (d < bd) { bd = d; best = r; } });
    return best;
  }
  function cursor(ld, mx) {
    if (ld == null) { L.curL.attr("opacity", 0); L.curT.attr("opacity", 0); labels(null, null); return; }
    var days = Math.exp(ld) - 1;
    L.curL.attr("x1", mx).attr("x2", mx).attr("opacity", 0.6);
    L.curT.attr("x", mx).attr("opacity", 1).text(days < 1 ? t("today") : days < 7 ? fill(t("days"), { n: Math.round(days) })
      : days < 40 ? fill(t("weeks"), { n: Math.round(days / 21 * 4) }) : fill(t("months"), { n: Math.round(days / 21) }));
    labels(null, ld);
  }
  function labels(tr, ld) {
    var sm = small(), H = L.H, mg = L.mg;
    var A = ten.map(function (r) { return { r: r, v: ld == null ? r.m[S.past ? 1 : 3] : valAt(r, ld), yy: lastY(r) }; }).sort(function (a, b) { return a.yy - b.yy; });
    var gap = sm ? 13 : 14, i;
    for (i = 1; i < A.length; i++) if (A[i].yy - A[i - 1].yy < gap) A[i].yy = A[i - 1].yy + gap;
    for (i = A.length - 1; i >= 0; i--) { var lim = H - mg.b - (A.length - 1 - i) * gap; if (A[i].yy > lim) A[i].yy = lim; }
    for (i = 0; i < A.length; i++) { var lo = mg.t + 6 + i * gap; if (A[i].yy < lo) A[i].yy = lo; }
    var my = L.y(0);
    A.forEach(function (d) { if (Math.abs(d.yy - my) < 13) my = d.yy + (my > d.yy ? 14 : -14); });
    var fmt = function (d, v) { return sm ? d.r.s : d.r.s + " " + pc(v, Math.abs(v) < 1 ? 2 : 1); };
    var sel = L.gLab.selectAll("text").data(A, function (d) { return d.r.s; })
      .join(function (e) { return e.append("text").attr("x", L.W - mg.r + 8).attr("font-size", sm ? 11 : 12).attr("dominant-baseline", "middle").attr("y", function (d) { return d.yy; }).attr("opacity", 0); });
    sel.attr("fill", function (d) { return colOf[d.r.s]; });
    if (tr) {
      sel.transition(tr).attr("opacity", 1).attr("y", function (d) { return d.yy; }).textTween(function (d) {
        var p = this._v == null ? 0 : this._v, ip = d3.interpolateNumber(p, d.v);
        this._v = d.v;
        return function (u) { return fmt(d, ip(u)); };
      });
      L.mkT.transition(tr).attr("y", sm ? L.y(0) - 9 : my);
    } else { sel.attr("opacity", 1).attr("y", function (d) { return d.yy; }).text(function (d) { this._v = d.v; return fmt(d, d.v); }); L.mkT.attr("y", sm ? L.y(0) - 9 : my); }
  }
  function drawMain(dur, instant) {
    var h = hzNow(), mg = L.mg, line = d3.line().curve(d3.curveMonotoneX);
    var vis = S.all ? rows : ten, ex = d3.extent(vis.flatMap(function (r) { return r.m.filter(function (v) { return v != null; }); }).concat([0]));
    if (S.wide && cone) {
      ex = [Math.min(ex[0], d3.min(cone, function (c) { return c[0]; })), Math.max(ex[1], d3.max(cone, function (c) { return c[1]; }))];
      L.y.domain([ex[0] * 1.05, ex[1] * 1.05]);
    } else L.y.domain([ex[0] * 1.12 || -0.1, ex[1] * 1.12 || 0.1]);
    var tr = L.M.transition().duration(T(dur)).ease(d3.easeCubicInOut);
    L.M.attr("aria-label", t("aria"));
    L.band.transition(tr).attr("x", L.X(DAYS[h + 1]) - 14);
    L.gGrid.selectAll("text.xl").text(function () { var i = +this.dataset.i; return i ? t((small() ? "s" : "x") + i) : t("today"); })
      .transition(tr).attr("fill", function () { return +this.dataset.i === h + 1 ? INK : "#6b6f72"; })
      .attr("font-weight", function () { return +this.dataset.i === h + 1 ? 500 : 400; });
    var span = L.y.domain()[1] - L.y.domain()[0], fd = span < 2 ? 2 : span < 12 ? 1 : 0;
    L.gAx.transition(tr).call(d3.axisLeft(L.y).ticks(small() ? 5 : 6).tickFormat(function (v) { return pc(v, fd); }))
      .call(function (g) { g.select(".domain").remove(); g.selectAll("text").attr("fill", "#6b6f72").attr("font-size", 11); g.selectAll("line").attr("stroke", "#c9c4b8"); });
    if (cone) L.gCone.transition(tr).attr("opacity", S.wide ? 0.2 : 0).attr("d", d3.area().curve(d3.curveMonotoneX)
      .x(function (d) { return d[0]; }).y0(function (d) { return d[1]; }).y1(function (d) { return d[2]; })(DAYS.map(function (d, i) {
        return [L.X(d), L.y(i ? cone[i - 1][0] : 0), L.y(i ? cone[i - 1][1] : 0)]; })));
    else L.gCone.attr("opacity", 0);
    L.mk.transition(tr).attr("y1", L.y(0)).attr("y2", L.y(0));
    L.mkT.text(t("mkt"));
    var others = S.all ? rows.filter(function (r) { return !colOf[r.s]; }) : [];
    L.gAll.selectAll("path").data(others, function (d) { return d.s; }).join(
      function (e) { return e.append("path").attr("fill", "none").attr("stroke", OTHER).attr("stroke-width", 0.7).attr("opacity", 0)
        .attr("d", function () { return line(DAYS.map(function (d) { return [L.X(d), L.y(0)]; })); }); },
      same,
      function (x) { return x.transition(tr).attr("opacity", 0).remove(); })
      .transition(tr).delay(function (d, i) { return T(Math.min(i * 2, 300)); }).attr("opacity", 0.4).attr("d", function (r) { return line(pts(r)); });
    L.gTen.selectAll("g.ln:not(.out)").data(ten, function (d) { return d.s; }).join(
      function (e) {
        var g = e.append("g").attr("class", "ln");
        g.append("path").attr("fill", "none").attr("stroke-linecap", "round").attr("stroke-width", 1.9);
        g.append("circle").attr("class", "ring").attr("r", 3).attr("fill", "none").attr("stroke-width", 1.2).attr("opacity", 0);
        return g;
      },
      same,
      function (x) { return x.classed("out", true).transition(tr).attr("opacity", 0).remove(); })
      .each(function (r, i) {
        var g = d3.select(this), c = colOf[r.s], fresh = !instant && !prevTen[r.s], p = g.select("path");
        var ks = [0, 1, 2, 3].filter(function (k) { return r.m[k] != null; });
        if (fresh) {
          p.interrupt().attr("stroke", c).attr("d", line(pts(r)));
          var len = p.node().getTotalLength();
          p.attr("stroke-dasharray", len + " " + len).attr("stroke-dashoffset", VQ.reduced() ? 0 : len)
            .transition().delay(T(dur * 0.4 + i * 70)).duration(T(900)).ease(d3.easeCubicOut).attr("stroke-dashoffset", 0)
            .on("end", function () { d3.select(this).attr("stroke-dasharray", null); });
        } else p.attr("stroke-dasharray", null).transition(tr).attr("stroke", c).attr("d", line(pts(r)));
        g.selectAll("circle.d").data(ks, function (k) { return k; }).join(function (e) { return e.append("circle").attr("class", "d").attr("r", 0)
          .attr("cx", function (k) { return L.X(DAYS[k + 1]); }).attr("cy", L.y(0)); })
          .attr("fill", c).transition(tr).delay(fresh ? T(dur * 0.4 + i * 70 + 700) : 0)
          .attr("cx", function (k) { return L.X(DAYS[k + 1]); }).attr("cy", function (k) { return L.y(r.m[k]); })
          .attr("r", function (k) { return k === h ? 4 : 2.4; });
        var rg = g.select("circle.ring").attr("stroke", c).attr("cx", L.X(DAYS[h + 1])).attr("cy", L.y(r.m[h]));
        if (!VQ.reduced() && !instant) rg.interrupt().attr("r", 4).attr("opacity", 0.9).transition().delay(dur + i * 40).duration(900).ease(d3.easeCubicOut).attr("r", 13).attr("opacity", 0);
        else rg.interrupt().attr("opacity", 0);
      });
    labels(VQ.reduced() || instant ? null : tr, null);
  }

  /* matrix: stock × horizon */
  function drawHeat(dur) {
    var box = el.heat, W = Math.max(260, box.clientWidth), rh = coarse || L.W < 600 ? 44 : 24, h = hzNow();
    var mxv = [0, 1, 2, 3].map(function (k) { return d3.max(rows, function (r) { return r.m[k] == null ? 0 : Math.abs(r.m[k]); }) || 1; });
    var heat = function (v, k) {
      var q = Math.pow(Math.min(1, Math.abs(v) / mxv[k]), 0.8);
      return v >= 0 ? d3.interpolateRgb("#f4ede4", "#5a2c12")(q) : d3.interpolateRgb("#edf1f3", "#1d3445")(q);
    };
    var H = 26 + 10 * rh + 8, sv = d3.select(box).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("viewBox", "0 0 " + W + " " + H);
    var cx = d3.scaleBand().domain([0, 1, 2, 3]).range([64, W - 2]).padding(0.07);
    sv.selectAll("text.hd").data([0, 1, 2, 3]).join("text").attr("class", "hd").attr("y", 14).attr("text-anchor", "middle").attr("font-size", 12)
      .attr("x", function (k) { return cx(k) + cx.bandwidth() / 2; }).text(function (k) { return t("hz" + k); })
      .attr("font-weight", function (k) { return k === h ? 500 : 400; }).attr("fill", function (k) { return k === h ? INK : "#6b6f72"; });
    var Y = function (i) { return 22 + i * rh + (i >= 5 ? 8 : 0); };
    var rowsSel = sv.selectAll("g.row:not(.out)").data(ten.map(function (r) { return { r: r, s: r.s }; }), function (d) { return d.s; }).join(
      function (e) {
        var g = e.append("g").attr("class", "row vq-tb-foc").attr("opacity", 0).attr("transform", function (d, i) { return "translate(0," + Y(i) + ")"; });
        g.append("rect").attr("class", "hit").attr("x", 0).attr("y", 0).attr("width", W).attr("height", rh).attr("fill", "transparent");
        g.append("rect").attr("class", "sw").attr("x", 0).attr("y", rh / 2 - 7).attr("width", 9).attr("height", 14).attr("rx", 2);
        g.append("text").attr("class", "nm").attr("x", 58).attr("y", rh / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", 12).attr("font-weight", 500).attr("fill", INK);
        [0, 1, 2, 3].forEach(function (k) {
          g.append("rect").attr("class", "c c" + k).attr("y", 1).attr("height", rh - 3).attr("rx", 2).attr("fill", "#f2efe8");
          g.append("text").attr("class", "t t" + k).attr("y", rh / 2).attr("text-anchor", "middle").attr("dominant-baseline", "middle").attr("font-size", 11);
        });
        return g;
      },
      same,
      gone);
    bindStock(rowsSel);
    rowsSel.attr("aria-label", function (d) { return d.s + " " + [0, 1, 2, 3].map(function (k) { return t("hz" + k) + " " + pc(d.r.m[k], dp(k)); }).join(", "); });
    rowsSel.select("rect.hit").attr("width", W).attr("height", rh);
    rowsSel.transition("pos").duration(T(dur)).attr("opacity", 1).attr("transform", function (d, i) { return "translate(0," + Y(i) + ")"; });
    rowsSel.select("rect.sw").attr("fill", function (d) { return colOf[d.s]; });
    rowsSel.select("text.nm").text(function (d) { return d.s; });
    rowsSel.each(function (d, i) {
      var g = d3.select(this), r = d.r;
      [0, 1, 2, 3].forEach(function (k) {
        var v = r.m[k], q = v == null ? 0 : Math.abs(v) / mxv[k];
        g.select("rect.c" + k).attr("x", cx(k)).attr("width", cx.bandwidth()).attr("stroke", k === h ? INK : "none").attr("stroke-width", 1)
          .transition().delay(T(k * 90 + i * 25)).duration(T(450)).attr("fill", v == null ? "#f2efe8" : heat(v, k));
        var tx = g.select("text.t" + k).attr("x", cx(k) + cx.bandwidth() / 2).attr("fill", q > 0.5 ? "#fff" : "#333"), n = tx.node();
        if (v == null) { tx.interrupt().text("–"); n._v = null; return; }
        var prev = n._v == null ? 0 : n._v;
        n._v = v;
        if (VQ.reduced() || !dur) tx.interrupt().text(pc(v, dp(k)));
        else tx.transition().delay(T(k * 90 + i * 25)).duration(T(600)).textTween(function () { var ip = d3.interpolateNumber(prev, v); return function (u) { return pc(ip(u), dp(k)); }; });
      });
    });
  }

  /* small multiples: one curve per stock, 2 rows × 5 */
  function drawSmall(dur) {
    var box = el.sm, W = Math.max(260, box.clientWidth), h = hzNow(), gap = W < 400 ? 6 : 10, w = (W - 4 * gap) / 5, hh = 100;
    var ext = d3.max(ten, function (r) { return d3.max(r.m, function (v) { return v == null ? 0 : Math.abs(v); }); }) || 1;
    var yy = d3.scaleLinear().domain([-ext, ext]).range([hh - 26, 8]), xx = d3.scalePoint().domain([-1, 0, 1, 2, 3]).range([4, w - 4]);
    var H = 2 * (hh + 22) + 14, sv = d3.select(box).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("viewBox", "0 0 " + W + " " + H);
    var line = d3.line().curve(d3.curveMonotoneX);
    var pos = function (d, i) { return "translate(" + ((i % 5) * (w + gap)) + "," + (i < 5 ? 4 : hh + 32) + ")"; };
    var sm = sv.selectAll("g.sm:not(.out)").data(ten.map(function (r) { return { r: r, s: r.s }; }), function (d) { return d.s; }).join(
      function (e) {
        var s = e.append("g").attr("class", "sm vq-tb-foc").attr("opacity", 0).attr("transform", pos);
        s.append("rect").attr("class", "hit").attr("x", -3).attr("y", -3).attr("fill", "transparent");
        s.append("line").attr("class", "z").attr("x1", 0).attr("stroke", INK).attr("stroke-width", 0.8).attr("opacity", 0.45);
        s.append("path").attr("fill", "none").attr("stroke-width", 1.8);
        s.append("text").attr("class", "nm").attr("y", hh - 8).attr("text-anchor", "middle").attr("font-size", 12).attr("font-weight", 500).attr("fill", INK);
        s.append("text").attr("class", "v").attr("y", hh + 7).attr("text-anchor", "middle").attr("font-size", 11);
        return s;
      },
      same,
      gone);
    bindStock(sm);
    sm.attr("aria-label", function (d) { return d.s + " " + pc(d.r.m[h], dp(h)); });
    sm.transition("pos").duration(T(dur)).attr("opacity", 1).attr("transform", pos);
    sm.select("rect.hit").attr("width", w + 6).attr("height", hh + 22);
    sm.select("line.z").attr("x2", w).attr("y1", yy(0)).attr("y2", yy(0));
    sm.select("text.nm").attr("x", w / 2).text(function (d) { return d.s; });
    sm.each(function (d) {
      var s = d3.select(this), r = d.r, c = colOf[r.s], ks = [0, 1, 2, 3].filter(function (k) { return r.m[k] != null; });
      s.select("path").attr("stroke", c).transition().duration(T(dur)).attr("d", line([[xx(-1), yy(0)]].concat(ks.map(function (k) { return [xx(k), yy(r.m[k])]; }))));
      s.selectAll("circle").data(ks, function (k) { return k; }).join(function (e) { return e.append("circle").attr("cx", function (k) { return xx(k); }).attr("cy", yy(0)); })
        .attr("fill", c).transition().duration(T(dur)).attr("cx", function (k) { return xx(k); }).attr("cy", function (k) { return yy(r.m[k]); })
        .attr("r", function (k) { return k === h ? 3.6 : 1.8; });
      var v = s.select("text.v").attr("x", w / 2).attr("fill", c), n = v.node(), prev = n._v == null ? 0 : n._v, to = r.m[h];
      n._v = to;
      if (VQ.reduced() || !dur) v.interrupt().text(pc(to, dp(h)));
      else v.transition().duration(T(dur)).textTween(function () { var ip = d3.interpolateNumber(prev, to); return function (u) { return pc(ip(u), dp(h)); }; });
    });
  }

  /* text, legend, highlight */
  function texts() {
    var h = hzNow(), a = ten[0], b = ten[9];
    if (S.past) el.take.textContent = fill(t("takep"), { d: VQ.date(D.past.dates[S.pi]), a: a.s, b: b.s, x: pc(a.m[1], 2), y: pc(b.m[1], 2), n: VQ.num(D.past.n[S.pi]) });
    else el.take.textContent = fill(t("take"), { h: t("h" + h), m: S.model, a: a.s, b: b.s, x: pc(a.m[h], dp(h)), y: pc(b.m[h], dp(h)), g: VQ.num(a.m[h] - b.m[h], dp(h)) });
    var extra = [];
    if (!S.past && h === 0) extra.push(t("week"));
    else if (!S.past && !(D.gate[S.model] || [])[h]) extra.push(t("gate"));
    el.take2.textContent = extra.join(" ");
    var lg = d3.select(el.lg).html("");
    var part = function (label, arr) {
      lg.append("span").attr("class", "vq-tb-lgl").text(label);
      var b2 = lg.selectAll(null).data(arr.map(function (r) { return { r: r, s: r.s }; })).enter().append("span").attr("class", "vq-tb-key vq-tb-foc");
      b2.append("i").style("background", function (d) { return colOf[d.s]; });
      b2.append("b").text(function (d) { return d.s; });
      b2.attr("aria-label", function (d) { return d.s + " " + pc(d.r.m[h], dp(h)); });
      bindStock(b2);
    };
    part(t("up"), ten.slice(0, 5));
    part(t("dn"), ten.slice(5).reverse());
    el.capE.firstChild.textContent = t("heat") + " ";
    el.capE.lastChild.textContent = "· " + t("heatn");
    el.capF.firstChild.textContent = t("sm") + " ";
    el.capF.lastChild.textContent = "· " + t("smn");
    var o = D.stocks.map(est).filter(Boolean), md = function (k) { return d3.median(o, function (e) { return e[k] && e[k][1]; }); };
    el.note.textContent = fill(t("note"), { f: VQ.date(D.first_session), m: S.model, n: VQ.num(o.length), lo: pc(md("lo"), 0), hi: pc(md("hi"), 0) });
  }
  function paint() {
    var on = function (d) { return !hov || hov.s === (d.s || (d.r && d.r.s)); };
    L.gTen.selectAll("g.ln:not(.out)").each(function (r) {
      d3.select(this).interrupt("fade").transition("fade").duration(T(180)).attr("opacity", on(r) ? 1 : 0.15);
      d3.select(this).select("path").attr("stroke-width", hov && hov.s === r.s ? 3.2 : 1.9);
    });
    L.gAll.selectAll("path").attr("opacity", function (d) { return hov && hov.s === d.s ? 1 : (hov ? 0.12 : 0.4); })
      .attr("stroke", function (d) { return hov && hov.s === d.s ? INK : OTHER; }).attr("stroke-width", function (d) { return hov && hov.s === d.s ? 2 : 0.7; });
    d3.select(el.heat).selectAll("g.row:not(.out)").transition("fade").duration(T(180)).attr("opacity", function (d) { return on(d) ? 1 : 0.28; });
    d3.select(el.sm).selectAll("g.sm:not(.out)").transition("fade").duration(T(180)).attr("opacity", function (d) { return on(d) ? 1 : 0.28; });
    d3.select(el.lg).selectAll(".vq-tb-key").classed("vq-tb-dim", function (r) { return !on(r); });
  }

  function update(dur, instant) {
    if (!D) return;
    build();
    controls();
    drawMain(dur, instant);
    drawHeat(instant ? 0 : dur);
    drawSmall(instant ? 0 : dur);
    texts();
    paint();
    if (pin) { var p = rows.filter(function (r) { return r.s === pin.s; })[0]; if (p) showCard(p); else { pin = null; el.card.hidden = true; } }
  }

  function mount(f) {
    fig = f;
    el.bar = f.querySelector(".vq-tb-bar");
    el.pastRow = f.querySelector(".vq-tb-past");
    el.rng = f.querySelector(".vq-tb-past input");
    el.lab = f.querySelector(".vq-tb-date");
    el.kind = f.querySelector(".vq-tb-kind");
    el.prog = f.querySelector(".vq-tb-prog i");
    el.take = f.querySelector(".hs-take");
    el.take2 = f.querySelector(".vq-tb-take2");
    el.lg = f.querySelector(".vq-tb-lg");
    el.main = f.querySelector(".vq-tb-main");
    el.card = f.querySelector(".vq-tb-card");
    el.heat = f.querySelector(".vq-tb-heat");
    el.sm = f.querySelector(".vq-tb-sm");
    el.capE = f.querySelector(".vq-tb-capE");
    el.capF = f.querySelector(".vq-tb-capF");
    el.note = f.querySelector(".hs-note");
    el.tip = mk("div", "vq-tb-tip", null, f);
    el.tip.hidden = true;
    var raf = 0;
    el.rng.addEventListener("input", function () {
      S.pi = +el.rng.value;
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(function () { update(350); });
    });
    VQ.load("data/top_bottom.json").then(function (d) {
      D = d;
      S.model = VQ.MODELS && VQ.st && VQ.st.m && d.models.indexOf(VQ.st.m) >= 0 ? VQ.st.m : d.model;
      if (d.past) { el.rng.min = 0; el.rng.max = d.past.dates.length - 1; }
      layout();
      var w = el.main.clientWidth;
      var first = function () {
        if (drawn) return;
        drawn = true;
        update(900);        
      };
      if ("IntersectionObserver" in window) {
        var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); first(); } }, { threshold: 0 });
        io.observe(f);
      } else first();
      if (window.ResizeObserver) new ResizeObserver(function () {
        var nw = el.main.clientWidth;
        if (Math.abs(nw - w) < 2 || !drawn) return;
        w = nw;
        layout();
        update(0, true);
      }).observe(el.main);
      VQ.onLang(function () { if (drawn) { layout(); update(0, true); } });
      document.addEventListener("keydown", function (e) { if (e.key === "Escape" && pin) { pin = null; el.card.hidden = true; setHover(null); } });
    }).catch(function (e) { VQ.fail(f, e); });
  }

  function init() { var f = document.querySelector('[data-vq="top"]'); if (f && window.d3) mount(f); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
