/* vnquant v4 (docs/PLAN_v4.md): opening section, the five stocks the model ranks furthest above the market and the five
   furthest below, at a chosen horizon. Three linked figures: term curves, stock × horizon matrix, one small curve per stock.
   Data: data/top_bottom.json. Colours fixed by PLAN_v4. Every motion follows a change of the data; nothing runs by
   itself after the first draw. prefers-reduced-motion: no tweens. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = VQ.TX_TOP;
  var t = k => VQ.tx(TX, k);
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var UPS = ["#5a2c12", "#7a401d", "#9a5b2c", "#b77a4c", "#cf9b6f"], DNS = ["#1d3445", "#2e4a5c", "#4b6675", "#6b8796", "#93aab6"];
  var txc = c => c === "#cf9b6f" || c === "#93aab6" ? d3.color(c).darker(0.9).formatHex() : c;
  var OTHER = "#b9b5ac", INK = "#23272b", DAYS = [0, 5, 21, 63, 252];
  var D, S = { hz: 1, model: "", all: true, wide: false, past: false, pi: 0 }, rows = [], ten = [], prevTen = {}, colOf = {};
  var hov = null, pin = null, selP = null, fig, el = {}, L = {}, playing = null, drawn = false, cone = null;
  var T = ms => VQ.reduced() ? 0 : ms;
  var coarse = window.matchMedia && matchMedia("(pointer: coarse)").matches;
  var small = function () { return L.W < 600; };
  var pc = function (v, d) { if (v == null) return "–"; var s = VQ.num(v, d); return (v > 0 && /[1-9]/.test(s) ? "+" : "") + s + "%"; };
  var dp = h => h === 0 ? 2 : 1;
  var hzNow = function () { return S.past ? 1 : S.hz; };
  var nm = o => VQ.lang() === "vi" ? o.n_vi : o.n_en;
  var mName = m => t(m === "fm-0.9" ? "m_fm" : "m_st");
  var byS = d => d.s, kX = k => L.X(DAYS[k + 1]), same = u => u, gone = x => x.classed("out", true).transition().duration(T(250)).attr("opacity", 0).remove();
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
    if (hov) hov = ten.concat(rows).filter(r => r.s === hov.s)[0] || null;
    cone = null;
    if (!S.past) {
      var md = function (k, key) { return d3.median(rows, r => r[key] && r[key][k]); };
      cone = [0, 1, 2, 3].map(k => [md(k, "lo"), md(k, "hi")]);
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
    [0, 1, 2, 3].forEach(function (h) { pill(g1, t("hz" + h), !S.past && S.hz === h, function () { stop(); S.past = false; go(h); }); });
    var sh = small();
    el.play = pill(g1, playing ? (sh ? "❚❚" : t("pause")) : (sh ? "▶" : t("play")), !!playing, function () { playing ? stop() : play(); }, "vq-tb-play");
    if (sh) el.play.setAttribute("aria-label", t("play"));
    var g2 = mk("div", "vq-tb-grp", null, bar);
    pill(g2, fill(t(sh ? "allS" : "all"), { n: VQ.num(rows.length) }), S.all, function () { S.all = !S.all; update(600); });
    if (!S.past) pill(g2, sh ? "80%" : t("cone"), S.wide, function () { S.wide = !S.wide; update(700); });
    if (hasPast() && S.hz === 1) pill(g2, S.past ? t("now") : t(sh ? "pastS" : "past"), S.past, function () { setPast(!S.past); });
    if (D.models.length > 1 && !S.past) {
      var g3 = mk("div", "vq-tb-grp", null, bar);
      g3.setAttribute("role", "group");
      mk("span", "vq-tb-lb", t("model"), g3);
      D.models.forEach(function (m) { pill(g3, sh ? m : mName(m), S.model === m, function () { if (S.model !== m) { setModel(m); if (VQ.set) VQ.set({ m: m }); } }); });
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
  function setModel(m) { if (!D || S.model === m || D.models.indexOf(m) < 0) return; S.model = m; if (!hasPast()) S.past = false; update(700); }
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
    if (el.play) { el.play.textContent = small() ? "▶" : t("play"); el.play.setAttribute("aria-pressed", "false"); }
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
    el.play.textContent = small() ? "❚❚" : t("pause");
    el.play.setAttribute("aria-pressed", "true");
  }

  /* card: tooltip that follows the mouse, or a card under the chart on touch and small screens */
  function cardNodes(r, box) {
    var o = r.o, h = hzNow();
    box.textContent = "";
    mk("div", "vq-tb-ca", o.s + " · " + nm(o), box);
    mk("div", "vq-tb-cm", [VQ.lang() === "vi" ? o.sec_vi : o.sec_en, o.bd, o.cap == null ? null : fill(t("cap"), { c: VQ.num(o.cap) })].filter(Boolean).join(" · "), box);
    if (S.past) mk("div", null, fill(t("estp"), { d: VQ.date(D.past.dates[S.pi]) }) + ": " + pc(r.m[1], 2), box);
    else mk("div", null, t("est") + ": " + [0, 1, 2, 3].map(k => t("hz" + k) + " " + pc(r.m[k], dp(k))).join(" · "), box);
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
    var ok = v.filter(x => x != null);
    if (ok.length < 2) return;
    var row = mk("div", "vq-tb-sp", null, box);
    var W = 88, H = 22, NS = "http://www.w3.org/2000/svg", sv = document.createElementNS(NS, "svg");
    sv.setAttribute("width", W); sv.setAttribute("height", H); sv.setAttribute("aria-hidden", "true");
    var xs = j => 3 + j * (W - 6) / Math.max(1, v.length - 1), ys = j => 3 + (v[j] - 1) / Math.max(1, n[j] - 1) * (H - 6);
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
    if (wideOn()) { tip.hidden = true; return panel(r); }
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
  function wideOn() { return !!(el.panel && el.panel.offsetWidth > 0); }
  /* side panel (wide screens): the hovered stock, else the clicked one, else rank 1 */
  function panel(r) {
    if (!wideOn() || !ten.length) return;
    var find = function (s) { return rows.filter(function (x) { return x.s === s; })[0]; };
    r = (r && find(r.s)) || (selP && find(selP.s)) || ten[0];
    var b = el.panel, o = r.o, h = hzNow(), c = colOf[o.s] || INK;
    b.textContent = "";
    var hd = mk("div", "vq-tp-h", null, b);
    mk("span", "vq-tp-s", o.s, hd).style.color = txc(c);
    mk("span", "vq-tb-cm", fill(t("pnl"), { r: r.r[h], n: VQ.num(S.past ? D.past.n[S.pi] : rows.length), h: t("h" + h) }), hd);
    mk("div", "vq-tp-n", nm(o), b);
    mk("div", "vq-tb-cm", [VQ.lang() === "vi" ? o.sec_vi : o.sec_en, o.bd, o.cap == null ? null : fill(t("cap"), { c: VQ.num(o.cap) })].filter(Boolean).join(" · "), b);
    mk("div", "vq-tp-lb", t("prng"), b);
    var W = Math.max(220, b.clientWidth - (parseFloat(getComputedStyle(b).paddingLeft) || 0)), rh = 30, x1 = 58, x2 = W - 96;
    var sv = d3.select(b).append("svg").attr("width", W).attr("height", 4 * rh + 18).attr("aria-hidden", "true");
    sv.append("text").attr("x", W - 2).attr("y", 10).attr("text-anchor", "end").attr("font-size", 11).attr("fill", "#6b6f72").text(S.past ? "" : t("pp"));
    [0, 1, 2, 3].forEach(function (k) {
      var y0 = 16 + k * rh, yc = y0 + rh / 2, v = r.m[k], lo = r.lo && r.lo[k], hi = r.hi && r.hi[k];
      var g = sv.append("g");
      if (k === h) g.append("rect").attr("x", 0).attr("y", y0 + 2).attr("width", W).attr("height", rh - 4).attr("rx", 3).attr("fill", "#efe9dc");
      g.append("text").attr("x", 6).attr("y", yc).attr("dominant-baseline", "middle").attr("font-size", 12).attr("font-weight", k === h ? 500 : 400).attr("fill", INK).text(t("hz" + k));
      if (v == null) { g.append("text").attr("x", (x1 + x2) / 2).attr("y", yc).attr("dominant-baseline", "middle").attr("text-anchor", "middle").attr("fill", "#6b6f72").text("–"); return; }
      var e = Math.max(Math.abs(v) * 1.4, lo == null ? 0 : Math.abs(lo), hi == null ? 0 : Math.abs(hi)) || 1, sc = d3.scaleLinear().domain([-e, e]).range([x1, x2]);
      g.append("line").attr("x1", sc(0)).attr("x2", sc(0)).attr("y1", y0 + 6).attr("y2", y0 + rh - 6).attr("stroke", INK).attr("stroke-width", 1);
      if (lo != null) g.append("line").attr("x1", sc(lo)).attr("x2", sc(hi)).attr("y1", yc).attr("y2", yc).attr("stroke", OTHER).attr("stroke-width", 3).attr("stroke-linecap", "round");
      g.append("circle").attr("cx", sc(v)).attr("cy", yc).attr("r", k === h ? 5 : 4).attr("fill", c);
      g.append("text").attr("x", x2 + 10).attr("y", yc).attr("dominant-baseline", "middle").attr("font-size", 12).attr("fill", txc(c)).text(pc(v, dp(k)));
      if (!S.past) g.append("text").attr("x", W - 2).attr("y", yc).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", 11).attr("fill", "#6b6f72").text(VQ.num(r.p[k], 0) + "%");
    });
    mk("div", "vq-tb-cm", fill(t("prof"), { pe: VQ.num(o.pe, 1), pb: VQ.num(o.pb, 2), roe: o.roe == null ? "–" : VQ.num(o.roe, 1) + "%" }) + (S.past ? " (" + t("profnow") + ")" : ""), b);
    spark(o, b);
    var a = mk("a", "vq-tp-a", t("open"), b);
    a.href = "stock.html?s=" + encodeURIComponent(o.s);
    mk("p", "vq-tb-cm vq-tp-hint", t("hint"), b);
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
      .on("click", function (e, d) { var r = d.r || d; if (small() || coarse || e.pointerType === "touch") { setHover(r, e); showCard(r); } else if (wideOn()) { selP = r; panel(r); } else openStock(r); })
      .on("keydown", function (e, d) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openStock(d.r || d); } if (e.key === "Escape") { pin = null; el.card.hidden = true; setHover(null); } });
  }

  /* main figure: term curves */
  function layout() {
    var W = Math.max(280, el.main.clientWidth), sm = W < 600;
    L = { W: W, H: sm ? 320 : 460, mg: { l: sm ? 40 : 50, r: sm ? 46 : 124, t: 16, b: 30 } };
    var mg = L.mg, H = L.H;
    L.x = d3.scaleLinear().domain([0, Math.log(253)]).range([mg.l, W - mg.r]);
    L.X = d => L.x(Math.log(1 + d));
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
    L.brk = M.append("g").style("pointer-events", "none");
    L.brkP = L.brk.append("path").attr("fill", "none").attr("stroke", INK).attr("stroke-width", 1);
    L.brkT = L.brk.append("text").attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", sm ? 11 : 12).attr("fill", INK)
      .attr("stroke", "#faf9f5").attr("stroke-width", 4).attr("paint-order", "stroke").attr("stroke-linejoin", "round");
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
        if (ev.pointerType === "mouse" && wideOn()) { if (r) { selP = r; panel(r); } return; }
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
    var sel = L.gLab.selectAll("text").data(A, d => d.r.s)
      .join(function (e) { return e.append("text").attr("x", L.W - mg.r + 8).attr("font-size", sm ? 11 : 12).attr("dominant-baseline", "middle").attr("y", d => d.yy).attr("opacity", 0); });
    sel.attr("fill", d => txc(colOf[d.r.s]));
    if (tr) {
      sel.transition(tr).attr("opacity", 1).attr("y", d => d.yy).textTween(function (d) {
        var p = this._v == null ? 0 : this._v, ip = d3.interpolateNumber(p, d.v);
        this._v = d.v;
        return u => fmt(d, ip(u));
      });
      L.mkT.transition(tr).attr("y", sm ? L.y(0) - 9 : my);
    } else { sel.attr("opacity", 1).attr("y", d => d.yy).text(function (d) { this._v = d.v; return fmt(d, d.v); }); L.mkT.attr("y", sm ? L.y(0) - 9 : my); }
  }
  function drawMain(dur, instant) {
    var h = hzNow(), mg = L.mg, line = d3.line().curve(d3.curveMonotoneX);
    var vis = S.all ? rows : ten, ex = d3.extent(vis.flatMap(function (r) { return r.m.filter(v => v != null); }).concat([0]));
    if (S.wide && cone) {
      ex = [Math.min(ex[0], d3.min(cone, c => c[0])), Math.max(ex[1], d3.max(cone, c => c[1]))];
      L.y.domain([ex[0] * 1.05, ex[1] * 1.05]);
    } else L.y.domain([ex[0] * 1.12 || -0.1, ex[1] * 1.12 || 0.1]);
    var tr = L.M.transition().duration(T(dur)).ease(d3.easeCubicInOut);
    L.M.attr("aria-labelledby", "h-top");
    L.band.transition(tr).attr("x", L.X(DAYS[h + 1]) - 14);
    L.gGrid.selectAll("text.xl").text(function () { var i = +this.dataset.i; return i ? t((small() ? "s" : "x") + i) : t("today"); })
      .transition(tr).attr("fill", function () { return +this.dataset.i === h + 1 ? INK : "#6b6f72"; })
      .attr("font-weight", function () { return +this.dataset.i === h + 1 ? 500 : 400; });
    var span = L.y.domain()[1] - L.y.domain()[0], fd = span < 2 ? 2 : span < 12 ? 1 : 0;
    L.gAx.transition(tr).call(d3.axisLeft(L.y).ticks(small() ? 5 : 6).tickFormat(v => pc(v, fd)))
      .call(function (g) { g.select(".domain").remove(); g.selectAll("text").attr("fill", "#6b6f72").attr("font-size", 11); g.selectAll("line").attr("stroke", "#c9c4b8"); });
    if (cone) L.gCone.transition(tr).attr("opacity", S.wide ? 0.2 : 0).attr("d", d3.area().curve(d3.curveMonotoneX)
      .x(d => d[0]).y0(d => d[1]).y1(d => d[2])(DAYS.map(function (d, i) {
        return [L.X(d), L.y(i ? cone[i - 1][0] : 0), L.y(i ? cone[i - 1][1] : 0)]; })));
    else L.gCone.attr("opacity", 0);
    L.mk.transition(tr).attr("y1", L.y(0)).attr("y2", L.y(0));
    L.mkT.text(t("mkt"));
    var others = S.all ? rows.filter(r => !colOf[r.s]) : [];
    L.gAll.selectAll("path").data(others, byS).join(
      function (e) { return e.append("path").attr("fill", "none").attr("stroke", OTHER).attr("stroke-width", 0.7).attr("opacity", 0)
        .attr("d", function () { return line(DAYS.map(d => [L.X(d), L.y(0)])); }); },
      same,
      x => x.transition(tr).attr("opacity", 0).remove())
      .transition(tr).delay(function (d, i) { return T(Math.min(i * 2, 300)); }).attr("opacity", 0.4).attr("d", r => line(pts(r)));
    L.gTen.selectAll("g.ln:not(.out)").data(ten, byS).join(
      function (e) {
        var g = e.append("g").attr("class", "ln");
        g.append("path").attr("fill", "none").attr("stroke-linecap", "round").attr("stroke-width", 1.9);
        g.append("circle").attr("class", "ring").attr("r", 3).attr("fill", "none").attr("stroke-width", 1.2).attr("opacity", 0);
        return g;
      },
      same,
      x => x.classed("out", true).transition(tr).attr("opacity", 0).remove())
      .each(function (r, i) {
        var g = d3.select(this), c = colOf[r.s], fresh = !instant && !prevTen[r.s], p = g.select("path");
        var ks = [0, 1, 2, 3].filter(k => r.m[k] != null);
        if (fresh) {
          p.interrupt().attr("stroke", c).attr("d", line(pts(r)));
          var len = p.node().getTotalLength();
          p.attr("stroke-dasharray", len + " " + len).attr("stroke-dashoffset", VQ.reduced() ? 0 : len)
            .transition().delay(T(dur * 0.4 + i * 70)).duration(T(900)).ease(d3.easeCubicOut).attr("stroke-dashoffset", 0)
            .on("end", function () { d3.select(this).attr("stroke-dasharray", null); });
        } else p.attr("stroke-dasharray", null).transition(tr).attr("stroke", c).attr("d", line(pts(r)));
        g.selectAll("circle.d").data(ks, k => k).join(e => e.append("circle").attr("class", "d").attr("r", 0)
          .attr("cx", kX).attr("cy", L.y(0)))
          .attr("fill", c).transition(tr).delay(fresh ? T(dur * 0.4 + i * 70 + 700) : 0)
          .attr("cx", kX).attr("cy", k => L.y(r.m[k]))
          .attr("r", k => k === h ? 4 : 2.4);
        var rg = g.select("circle.ring").attr("stroke", c).attr("cx", L.X(DAYS[h + 1])).attr("cy", L.y(r.m[h]));
        if (!VQ.reduced() && !instant) rg.interrupt().attr("r", 4).attr("opacity", 0.9).transition().delay(dur + i * 40).duration(900).ease(d3.easeCubicOut).attr("r", 13).attr("opacity", 0);
        else rg.interrupt().attr("opacity", 0);
      });
    var A = ten[0], B = ten[9], xb = L.X(DAYS[h + 1]) - 20, ya = L.y(A.m[h]), yb = L.y(B.m[h]);
    L.brkP.transition(tr).attr("d", "M" + (xb + 5) + "," + ya + "H" + xb + "V" + yb + "H" + (xb + 5));
    L.brkT.text(fill(t(small() ? "gaps" : "gap"), { g: VQ.num(A.m[h] - B.m[h], dp(h)) })).transition(tr).attr("x", xb - 6).attr("y", Math.abs((ya + yb) / 2 - L.y(0)) < 12 ? L.y(0) - 13 : (ya + yb) / 2);
    labels(VQ.reduced() || instant ? null : tr, null);
  }

  /* matrix: stock × horizon */
  function drawHeat(dur) {
    var box = el.heat, W = Math.max(260, box.clientWidth), rh = coarse || L.W < 600 ? 44 : 24, h = hzNow();
    var mxv = [0, 1, 2, 3].map(function (k) { return d3.max(rows, r => r.m[k] == null ? 0 : Math.abs(r.m[k])) || 1; });
    var heat = function (v, k) {
      var q = Math.pow(Math.min(1, Math.abs(v) / mxv[k]), 0.8);
      return v >= 0 ? d3.interpolateRgb("#f4ede4", "#5a2c12")(q) : d3.interpolateRgb("#edf1f3", "#1d3445")(q);
    };
    var H = 26 + 10 * rh + 8, sv = d3.select(box).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("viewBox", "0 0 " + W + " " + H);
    var cx = d3.scaleBand().domain([0, 1, 2, 3]).range([64, W - 2]).padding(0.07);
    sv.selectAll("text.hd").data([0, 1, 2, 3]).join("text").attr("class", "hd").attr("y", 14).attr("text-anchor", "middle").attr("font-size", 12)
      .attr("x", k => cx(k) + cx.bandwidth() / 2).text(k => t("hz" + k))
      .attr("font-weight", k => k === h ? 500 : 400).attr("fill", k => k === h ? INK : "#6b6f72");
    var Y = i => 22 + i * rh + (i >= 5 ? 8 : 0);
    var rowsSel = sv.selectAll("g.row:not(.out)").data(ten.map(function (r) { return { r: r, s: r.s }; }), byS).join(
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
    rowsSel.attr("aria-label", function (d) { return d.s + " " + [0, 1, 2, 3].map(k => t("hz" + k) + " " + pc(d.r.m[k], dp(k))).join(", "); });
    rowsSel.select("rect.hit").attr("width", W).attr("height", rh);
    rowsSel.transition("pos").duration(T(dur)).attr("opacity", 1).attr("transform", function (d, i) { return "translate(0," + Y(i) + ")"; });
    rowsSel.select("rect.sw").attr("fill", d => colOf[d.s]);
    rowsSel.select("text.nm").text(byS);
    rowsSel.each(function (d, i) {
      var g = d3.select(this), r = d.r;
      [0, 1, 2, 3].forEach(function (k) {
        var v = r.m[k], q = v == null ? 0 : Math.abs(v) / mxv[k];
        g.select("rect.c" + k).attr("x", cx(k)).attr("width", cx.bandwidth()).attr("stroke", k === h ? INK : "none").attr("stroke-width", 1)
          .transition().delay(T(k * 90 + i * 25)).duration(T(450)).attr("fill", v == null ? "#f2efe8" : heat(v, k));
        var tx = g.select("text.t" + k).attr("x", cx(k) + cx.bandwidth() / 2).attr("fill", v != null && d3.hsl(heat(v, k)).l < 0.55 ? "#fff" : "#333"), n = tx.node();
        if (v == null) { tx.interrupt().text("–"); n._v = null; return; }
        var prev = n._v == null ? 0 : n._v;
        n._v = v;
        if (VQ.reduced() || !dur) tx.interrupt().text(pc(v, dp(k)));
        else tx.transition().delay(T(k * 90 + i * 25)).duration(T(600)).textTween(function () { var ip = d3.interpolateNumber(prev, v); return u => pc(ip(u), dp(k)); });
      });
    });
  }

  /* small multiples: one curve per stock, 2 rows × 5 */
  function drawSmall(dur) {
    var box = el.sm, W = Math.max(260, box.clientWidth), h = hzNow(), gap = W < 400 ? 6 : 10, w = (W - 4 * gap) / 5, hh = 100;
    var ext = d3.max(ten, function (r) { return d3.max(r.m, v => v == null ? 0 : Math.abs(v)); }) || 1;
    var yy = d3.scaleLinear().domain([-ext, ext]).range([hh - 26, 8]), xx = d3.scalePoint().domain([-1, 0, 1, 2, 3]).range([4, w - 4]);
    var H = 2 * (hh + 22) + 14, sv = d3.select(box).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H).attr("viewBox", "0 0 " + W + " " + H);
    var line = d3.line().curve(d3.curveMonotoneX);
    var pos = function (d, i) { return "translate(" + ((i % 5) * (w + gap)) + "," + (i < 5 ? 4 : hh + 32) + ")"; };
    var sm = sv.selectAll("g.sm:not(.out)").data(ten.map(function (r) { return { r: r, s: r.s }; }), byS).join(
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
    sm.attr("aria-label", d => d.s + " " + pc(d.r.m[h], dp(h)));
    sm.transition("pos").duration(T(dur)).attr("opacity", 1).attr("transform", pos);
    sm.select("rect.hit").attr("width", w + 6).attr("height", hh + 22);
    sm.select("line.z").attr("x2", w).attr("y1", yy(0)).attr("y2", yy(0));
    sm.select("text.nm").attr("x", w / 2).text(byS);
    sm.each(function (d) {
      var s = d3.select(this), r = d.r, c = colOf[r.s], ks = [0, 1, 2, 3].filter(k => r.m[k] != null);
      s.select("path").attr("stroke", c).transition().duration(T(dur)).attr("d", line([[xx(-1), yy(0)]].concat(ks.map(k => [xx(k), yy(r.m[k])]))));
      s.selectAll("circle").data(ks, k => k).join(function (e) { return e.append("circle").attr("cx", k => xx(k)).attr("cy", yy(0)); })
        .attr("fill", c).transition().duration(T(dur)).attr("cx", k => xx(k)).attr("cy", k => yy(r.m[k]))
        .attr("r", k => k === h ? 3.6 : 1.8);
      var v = s.select("text.v").attr("x", w / 2).attr("fill", txc(c)), n = v.node(), prev = n._v == null ? 0 : n._v, to = r.m[h];
      n._v = to;
      if (VQ.reduced() || !dur) v.interrupt().text(pc(to, dp(h)));
      else v.transition().duration(T(dur)).textTween(function () { var ip = d3.interpolateNumber(prev, to); return u => pc(ip(u), dp(h)); });
    });
  }

  /* text, legend, highlight */
  function texts() {
    var h = hzNow(), a = ten[0], b = ten[9];
    if (S.past) el.take.textContent = fill(t("takep"), { d: VQ.date(D.past.dates[S.pi]), a: a.s, b: b.s, x: pc(a.m[1], 1), y: pc(b.m[1], 1), n: VQ.num(D.past.n[S.pi]) });
    else el.take.textContent = fill(t("take"), { h: t("h" + h), m: mName(S.model), a: a.s, b: b.s, x: pc(a.m[h], dp(h)), y: pc(b.m[h], dp(h)), g: VQ.num(a.m[h] - b.m[h], dp(h)) });
    var extra = [];
    if (!S.past && h === 0) extra.push(t("week"));
    else if (!S.past && !(D.gate[S.model] || [])[h]) extra.push(t("gate"));
    el.take2.textContent = extra.join(" ");
    var lg = d3.select(el.lg).html("");
    var part = function (label, arr) {
      lg.append("span").attr("class", "vq-tb-lgl").text(label);
      var b2 = lg.selectAll(null).data(arr.map(function (r) { return { r: r, s: r.s }; })).enter().append("span").attr("class", "vq-tb-key vq-tb-foc");
      b2.append("i").style("background", d => colOf[d.s]);
      b2.append("b").text(byS);
      b2.attr("aria-label", d => d.s + " " + pc(d.r.m[h], dp(h)));
      bindStock(b2);
    };
    part(t("up"), ten.slice(0, 5));
    part(t("dn"), ten.slice(5).reverse());
    el.capE.firstChild.textContent = t("heat") + " ";
    el.capE.lastChild.textContent = "· " + t("heatn");
    el.capF.firstChild.textContent = t("sm") + " ";
    el.capF.lastChild.textContent = "· " + t("smn");
    var o = D.stocks.map(est).filter(Boolean), md = function (k) { return d3.median(o, e => e[k] && e[k][1]); };
    el.note.textContent = S.past ? t("notep") : fill(t("note"), { f: VQ.date(D.first_session), m: S.model, n: VQ.num(o.length), lo: pc(md("lo"), 0), hi: pc(md("hi"), 0) });
  }
  function paint() {
    var on = d => !hov || hov.s === (d.s || (d.r && d.r.s));
    L.gTen.selectAll("g.ln:not(.out)").each(function (r) {
      d3.select(this).interrupt("fade").transition("fade").duration(T(180)).attr("opacity", on(r) ? 1 : 0.15);
      d3.select(this).select("path").attr("stroke-width", hov && hov.s === r.s ? 3.2 : 1.9);
    });
    L.gAll.selectAll("path").attr("opacity", d => hov && hov.s === d.s ? 1 : (hov ? 0.12 : 0.4))
      .attr("stroke", d => hov && hov.s === d.s ? INK : OTHER).attr("stroke-width", d => hov && hov.s === d.s ? 2 : 0.7);
    d3.select(el.heat).selectAll("g.row:not(.out)").transition("fade").duration(T(180)).attr("opacity", d => on(d) ? 1 : 0.28);
    d3.select(el.sm).selectAll("g.sm:not(.out)").transition("fade").duration(T(180)).attr("opacity", d => on(d) ? 1 : 0.28);
    d3.select(el.lg).selectAll(".vq-tb-key").classed("vq-tb-dim", r => !on(r));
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
    panel(hov);
    if (pin) { var p = rows.filter(r => r.s === pin.s)[0]; if (p) showCard(p); else { pin = null; el.card.hidden = true; } }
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
    el.note = f.querySelector(".vq-tb-note");
    el.panel = f.querySelector(".vq-tb-panel");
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
        var io = new IntersectionObserver(function (es) { if (es.some(e => e.isIntersecting)) { io.disconnect(); first(); } }, { threshold: 0 });
        io.observe(f);
      } else first();
      if (window.ResizeObserver) new ResizeObserver(function () {
        var nw = el.main.clientWidth;
        if (Math.abs(nw - w) < 2 || !drawn) return;
        w = nw;
        layout();
        update(0, true);
      }).observe(el.main);
      if (VQ.on) VQ.on("state", function (e) { if ((e.changed || []).indexOf("m") >= 0 && VQ.st.m) setModel(VQ.st.m); });
      VQ.onLang(function () { if (drawn) { layout(); update(0, true); } });
      document.addEventListener("keydown", function (e) { if (e.key === "Escape" && pin) { pin = null; el.card.hidden = true; setHover(null); } });
    }).catch(function (e) { VQ.fail(f, e); });
  }

  function init() { var f = document.querySelector('[data-vq="top"]'); if (f && window.d3) mount(f); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
