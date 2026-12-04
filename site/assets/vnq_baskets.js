/* vnquant section 1: the model's frozen top and bottom baskets of the month, side by side, same size, same columns.
   Data: data/baskets.json (frozen estimates, never recomputed; risk and trading value at the data date).
   Each basket: a summary line per horizon (mean estimate, mean 80% range, mean probability, mean rank), then a table of
   its 20 stocks: estimates for month, quarter and year with a thin 80% range bar on one scale per horizon, probability;
   a second view shows risk (volatility 252 sessions, max drawdown 3 years, beta) and trading value. Horizons of grade C
   are grey and the take sentence says so. Rows hover-link to every figure; click opens the stock in section 6. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { h2: "1. The model's baskets for {m}", h2none: "1. The model's baskets", top: "Top basket", bottom: "Bottom basket",
          topsub: "the 20 stocks ranked highest", botsub: "the 20 stocks ranked lowest",
          est: "Estimates", risk: "Risk and trading", code: "Stock", p: "Prob.", vol: "Volatility", mdd: "Max drawdown 3y",
          beta: "Beta", adv: "Value/session", newt: "new", held: "held", out: "Left the basket this month: {l}.", outnone: "No stock left the basket this month.",
          sum: "{h}: mean estimate {mu} over the market (80% range {lo} to {hi}), probability of beating the market {p}, mean rank {r} of {n}.",
          gradeC: "At the {h} horizon the model has not yet shown a clear edge.",
          take: "Formed on {f}, applied from the open of {s}. Model version {v}. Frozen file {file}.",
          trial: "Trial before launch: not counted in the results.",
          none: "No basket has been frozen yet. The first basket forms on the last Friday of the month and applies from the next session's open.",
          tipr: "rank {r} of {n} · 80% range {lo} to {hi} · probability {p}", bn: "bn", na: "–" },
    vi: { h2: "1. Rổ theo dõi của mô hình, tháng {m}", h2none: "1. Rổ theo dõi của mô hình", top: "Rổ đỉnh", bottom: "Rổ đáy",
          topsub: "20 mã xếp cao nhất", botsub: "20 mã xếp thấp nhất",
          est: "Ước lượng", risk: "Rủi ro và giao dịch", code: "Mã", p: "Xác suất", vol: "Biến động", mdd: "Sụt giảm tối đa 3 năm",
          beta: "Beta", adv: "Giá trị/phiên", newt: "mới", held: "giữ", out: "Ra khỏi rổ tháng này: {l}.", outnone: "Không mã nào ra khỏi rổ tháng này.",
          sum: "{h}: ước lượng trung bình {mu} so với thị trường (khoảng 80% từ {lo} đến {hi}), xác suất vượt thị trường {p}, hạng trung bình {r} trên {n}.",
          gradeC: "Ở tầm {h}, mô hình chưa cho thấy lợi thế rõ.",
          take: "Hình thành ngày {f}, áp dụng từ giá mở cửa phiên {s}. Phiên bản mô hình {v}. File đóng băng {file}.",
          trial: "Bản thử trước ra mắt, không tính vào kết quả.",
          none: "Chưa có rổ nào được đóng băng. Rổ đầu tiên hình thành phiên thứ Sáu cuối tháng và áp dụng từ giá mở cửa phiên kế tiếp.",
          tipr: "hạng {r} trên {n} · khoảng 80% từ {lo} đến {hi} · xác suất {p}", bn: "tỷ", na: "–" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var sec = document.getElementById("baskets");
  if (!sec) return;
  var fig = sec.querySelector('[data-vq="baskets"]');
  var D = null, view = "est";
  var NS = "http://www.w3.org/2000/svg";

  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function sv(tag, at) { var e = document.createElementNS(NS, tag); Object.keys(at || {}).forEach(function (k) { e.setAttribute(k, at[k]); }); return e; }
  function nm(r) { return VQ.lang() === "vi" ? (r.name_vi || r.name_en || r.s) : (r.name_en || r.name_vi || r.s); }
  function gradeOk(h) { return D.grades && (D.grades[h] === "A" || D.grades[h] === "B"); }
  function monthLabel(iso) { var p = iso.split("-"); return VQ.lang() === "vi" ? p[1] + "/" + p[0] : VQ.date(iso).replace(/^\d+ /, ""); }

  /* one scale per horizon over both baskets: the 80% ranges of all 40 stocks */
  function scales(b) {
    var o = {};
    VQ.HZ.forEach(function (h) {
      var lo = 0, hi = 0;
      ["top", "bottom"].forEach(function (side) { b[side].forEach(function (r) { var e = r.est[h]; if (e) { lo = Math.min(lo, e.lo); hi = Math.max(hi, e.hi); } }); });
      o[h] = [lo, hi];
    });
    return o;
  }
  function rangeBar(e, dom, ok) {
    var W = 92, H = 10, x = function (v) { return 2 + (W - 4) * (v - dom[0]) / ((dom[1] - dom[0]) || 1); };
    var s = sv("svg", { width: W, height: H, "aria-hidden": "true", "class": "vq-rbar" });
    s.appendChild(sv("line", { x1: x(0), x2: x(0), y1: 0, y2: H, stroke: VQ.C.rule }));
    var c = VQ.col(e.mu, ok);
    s.appendChild(sv("line", { x1: x(e.lo), x2: x(e.hi), y1: H / 2, y2: H / 2, stroke: c, "stroke-width": 2, "stroke-opacity": 0.45 }));
    s.appendChild(sv("circle", { cx: x(e.mu), cy: H / 2, r: 2.6, fill: c }));
    return s;
  }

  function summary(box, b, side) {
    var s = b.summary[side] || {};
    VQ.HZ.forEach(function (h) {
      var o = s[h];
      if (!o) return;
      var p = el("p", "vq-bsum" + (gradeOk(h) ? "" : " is-grey"));
      p.textContent = fill(tx("sum"), { h: VQ.t(h), mu: VQ.pct(o.mu, 1), lo: VQ.pct(o.lo, 1), hi: VQ.pct(o.hi, 1),
                                        p: VQ.pct(o.p, 0, false), r: VQ.num(o.rank_mean, 0), n: VQ.num(o.n) });
      box.appendChild(p);
    });
  }

  function table(b, side, dom) {
    var wrap = el("div", "vq-tscroll"), t = el("table", "vq-table vq-btab"), th = el("thead"), tb = el("tbody"), tr = el("tr");
    var cols = view === "est" ? [tx("code")].concat(VQ.HZ.map(function (h) { return VQ.t(h); }), [tx("p")])
                              : [tx("code"), tx("vol"), tx("mdd"), tx("beta"), tx("adv")];
    cols.forEach(function (c, i) { var e = el("th", i ? "num" : "", c); e.scope = "col"; tr.appendChild(e); });
    th.appendChild(tr); t.appendChild(th); t.appendChild(tb);
    b[side].forEach(function (r) {
      var row = el("tr", "vq-brow");
      row.tabIndex = 0; row.dataset.s = r.s;
      var c0 = el("td", "vq-bcode"), code = el("span", "vq-bsym", r.s), tag = el("span", "vq-btag" + (r.new ? " is-new" : ""), r.new ? tx("newt") : tx("held"));
      var sub = el("span", "vq-bsub", VQ.secName(r.sector) || "");
      c0.appendChild(code); c0.appendChild(tag); c0.appendChild(sub); c0.title = nm(r);
      row.appendChild(c0);
      if (view === "est") {
        VQ.HZ.forEach(function (h) {
          var e = r.est[h], td = el("td", "num vq-bcell");
          if (!e) { td.textContent = tx("na"); row.appendChild(td); return; }
          var ok = gradeOk(h), v = el("span", "vq-bval", VQ.pct(e.mu, 1));
          v.style.color = VQ.col(e.mu, ok);
          td.appendChild(v); td.appendChild(rangeBar(e, dom[h], ok));
          td.addEventListener("pointerenter", function (ev) {
            VQ.tip(ev, r.s + " · " + VQ.t(h), [{ text: fill(tx("tipr"), { r: VQ.num(e.rank), n: VQ.num(b.summary[side][h] ? b.summary[side][h].n : null),
              lo: VQ.pct(e.lo, 1), hi: VQ.pct(e.hi, 1), p: VQ.pct(e.p, 0, false) }) }]);
          });
          td.addEventListener("pointerleave", VQ.untip);
          row.appendChild(td);
        });
        var m = r.est.month;
        row.appendChild(el("td", "num", m ? VQ.pct(m.p, 0, false) : tx("na")));
      } else {
        row.appendChild(el("td", "num", VQ.pct(r.vol, 0, false)));
        row.appendChild(el("td", "num", VQ.pct(r.mdd3, 0)));
        row.appendChild(el("td", "num", VQ.num(r.beta, 2)));
        row.appendChild(el("td", "num", r.adv20 == null ? tx("na") : VQ.num(r.adv20 / 1e9, r.adv20 < 1e10 ? 1 : 0) + " " + tx("bn")));
      }
      row.addEventListener("pointerenter", function () { VQ.hoverStock(r.s); });
      row.addEventListener("pointerleave", function () { VQ.hoverStock(""); });
      row.addEventListener("click", function () { VQ.goStock(r.s); });
      row.addEventListener("keydown", function (e) { if (e.key === "Enter") VQ.goStock(r.s); });
      tb.appendChild(row);
    });
    wrap.appendChild(t);
    return wrap;
  }

  function draw() {
    var h2 = sec.querySelector("h2");
    var plot = fig.querySelector(".hs-plot"), take = fig.querySelector(".hs-take"), note = fig.querySelector(".hs-note");
    plot.textContent = ""; take.textContent = ""; note.textContent = "";
    var b = D && D.basket;
    if (!b) { h2.textContent = tx("h2none"); take.textContent = tx("none"); return; }
    h2.textContent = fill(tx("h2"), { m: monthLabel(b.formed_on) });
    var grey = VQ.HZ.filter(function (h) { return !gradeOk(h); }).map(function (h) { return fill(tx("gradeC"), { h: VQ.t(h).toLowerCase() }); });
    take.textContent = (b.status !== "official" ? tx("trial") + " " : "") + grey.join(" ");
    note.textContent = fill(tx("take"), { f: VQ.date(b.formed_on), s: VQ.date(b.first_session), v: b.model_version, file: b.file });
    var bar = el("div", "hs-bar vq-bview");
    [["est", tx("est")], ["risk", tx("risk")]].forEach(function (p) {
      var btn = el("button", "hs-pill", p[1]); btn.type = "button"; btn.setAttribute("aria-pressed", String(view === p[0]));
      btn.addEventListener("click", function () { view = p[0]; draw(); });
      bar.appendChild(btn);
    });
    plot.appendChild(bar);
    var grid = el("div", "vq-bgrid"), dom = scales(b);
    ["top", "bottom"].forEach(function (side) {
      var col = el("div", "vq-bcol");
      var hd = el("h3", "vq-bh", tx(side) + " " + (side === "top" ? "T-" : "B-") + b.id);
      col.appendChild(hd);
      col.appendChild(el("p", "vq-bsubh", tx(side === "top" ? "topsub" : "botsub")));
      summary(col, b, side);
      col.appendChild(table(b, side, dom));
      var outl = b[side + "_out"] || [];
      col.appendChild(el("p", "vq-bout", outl.length ? fill(tx("out"), { l: outl.join(", ") }) : tx("outnone")));
      grid.appendChild(col);
    });
    plot.appendChild(grid);
  }

  VQ.on("hover-stock", function (d) {
    fig.querySelectorAll(".vq-brow").forEach(function (r) { r.classList.toggle("is-hov", !!d.s && r.dataset.s === d.s); });
  });
  VQ.onLang(function () { if (D) draw(); });
  VQ.load("data/baskets.json").then(function (d) { D = d; draw(); }).catch(function (e) { VQ.fail(fig, e); });
})();
