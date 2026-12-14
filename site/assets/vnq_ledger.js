/* vnquant section 2: results so far, from data/ledger.json (written by `python -m vnq score`, never by hand).
   Official results start at the launch (first basket of model version 1.0). Everything before sits in the trial block,
   drawn by the same code, never added to the official numbers. Parts, per group:
   cumulative value of the top chain, bottom chain, spread and market (100 at launch, after costs, version lines);
   totals to date; passes per horizon (binomial test from 24 due baskets); share outside the 80% range next to 20%;
   failure criteria H1 to H4; the full ledger (every basket, newest first; a row opens its 40 stocks; hash, commit, CSV);
   the miss ledger of the latest due month with its four-part split. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { none: "No basket has reached its due date yet.", launch: "Launch: {d}.", nolaunch: "Expected launch: the first session of the first basket of model version 1.0.",
          trialh: "Trial before launch, not counted in the results", trialnone: "No trial basket yet.",
          tot: "Since {d}: top basket {t} ({tm} over the market), bottom basket {b} ({bm} over the market), spread top minus bottom {s}. Market {m}.",
          top: "Top chain", bottom: "Bottom chain", spread: "Spread", market: "Market", ver: "v{v}",
          cnt: ["Horizon", "Due", "Top passed", "Bottom passed", "Spread passed", "Outside 80% range", "Binomial p"],
          exp: "expected 20%", crit: "Failure criteria, written before any result", st: { pass: "met", warning: "warning", violation: "violated", insufficient: "not enough data yet" },
          c: ["Share outside the 80% range above 30%, after at least 100 observations", "Out-of-sample calibration slope below 1, statistically clear",
              "Top basket below the bottom basket, after costs, 6 months in a row", "A signal's payoff against its prior sign for 12 months, t < −2"],
          led: ["Basket", "Formed", "Version", "Status", "Top (1) abs.", "Top (2) vs market", "Top (3) vs sector", "Bottom (2) vs market", "Spread", "Right direction", "Outside 80%", "File"],
          due: "due", tracking: "tracking", settling: "due, sale pending", pending: "not started", pass: "passed", fail: "not passed",
          csv: "Download the ledger (CSV)", commit: "commit", tamper: "changed since frozen",
          stk: ["Stock", "Side", "Estimate", "Actual vs market", "vs sector", "Range 80%", "Right direction", "Note"],
          dl: "delisted, last price kept", blk: "not bought: ceiling or no trade at the open", wt: "sale waited: floor",
          miss: "Miss ledger, basket {id}", missnone: "No miss in the latest due basket.",
          mh: ["Stock", "Side", "Estimate", "Actual", "(i) Mispriced signals", "(ii) Events the model did not see", "(iii) Stock-specific", "(iv) Execution"],
          missnote: "With an 80% range, about 2 in 10 outcomes are expected outside it even when the model is right. Any explanation beyond these four parts is a hypothesis.",
          cor: "corrected on {d}: {o} → {n} ({r})", top_: "top", bottom_: "bottom" },
    vi: { none: "Chưa có rổ nào đến hạn.", launch: "Ngày ra mắt: {d}.", nolaunch: "Ngày ra mắt dự kiến: phiên áp dụng đầu tiên của rổ đầu tiên phiên bản 1.0.",
          trialh: "Bản thử trước ra mắt, không tính vào kết quả", trialnone: "Chưa có rổ thử nào.",
          tot: "Từ {d}: rổ đỉnh {t} ({tm} so với thị trường), rổ đáy {b} ({bm} so với thị trường), chênh lệch đỉnh trừ đáy {s}. Thị trường {m}.",
          top: "Chuỗi rổ đỉnh", bottom: "Chuỗi rổ đáy", spread: "Chênh lệch", market: "Thị trường", ver: "v{v}",
          cnt: ["Tầm", "Đến hạn", "Đỉnh đạt", "Đáy đạt", "Chênh lệch đạt", "Ngoài khoảng 80%", "p nhị thức"],
          exp: "kỳ vọng 20%", crit: "Tiêu chí kết luận mô hình thất bại, ghi trước khi có kết quả", st: { pass: "đạt", warning: "cảnh báo", violation: "vi phạm", insufficient: "chưa đủ dữ liệu" },
          c: ["Tỷ lệ kết quả ngoài khoảng 80% trên 30%, sau ít nhất 100 quan sát", "Hệ số dốc hiệu chỉnh ngoài mẫu dưới 1, có ý nghĩa thống kê",
              "Rổ đỉnh thua rổ đáy, sau chi phí, 6 tháng liên tiếp", "Phần bù một cơ chế ngược dấu tiên nghiệm 12 tháng, t < −2"],
          led: ["Rổ", "Hình thành", "Phiên bản", "Trạng thái", "Đỉnh (1) tuyệt đối", "Đỉnh (2) so thị trường", "Đỉnh (3) so ngành", "Đáy (2) so thị trường", "Chênh lệch", "Đúng hướng", "Ngoài 80%", "File"],
          due: "đã đến hạn", tracking: "đang theo dõi", settling: "đến hạn, chờ bán", pending: "chưa bắt đầu", pass: "đạt", fail: "không đạt",
          csv: "Tải sổ ghi (CSV)", commit: "commit", tamper: "đã bị sửa sau khi đóng băng",
          stk: ["Mã", "Rổ", "Ước lượng", "Thực tế so thị trường", "So ngành", "Khoảng 80%", "Đúng hướng", "Ghi chú"],
          dl: "hủy niêm yết, giữ giá khớp cuối", blk: "không mua được: giá trần hoặc không khớp lúc mở cửa", wt: "bán chậm: giá sàn",
          miss: "Sổ sai lệch, rổ {id}", missnone: "Rổ đến hạn gần nhất không có sai lệch nào.",
          mh: ["Mã", "Rổ", "Ước lượng", "Thực tế", "(i) Cơ chế định giá sai", "(ii) Sự kiện mô hình không thấy", "(iii) Biến động riêng", "(iv) Thực thi"],
          missnote: "Với khoảng 80%, khoảng 2 trong 10 kết quả được kỳ vọng nằm ngoài khoảng ngay cả khi mô hình đúng. Lời giải thích ngoài bốn phần này là giả thuyết.",
          cor: "sửa ngày {d}: {o} → {n} ({r})", top_: "đỉnh", bottom_: "đáy" }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var REPO = "https://github.com/buiducthinh4869/vnquant/commit/";
  var sec = document.getElementById("ledger");
  if (!sec) return;
  var fig = sec.querySelector('[data-vq="ledger"]'), trialBox = sec.querySelector('[data-vq="trial"]');
  var D = null, open = {};
  var COL = { top: "#9a5b2c", bottom: "#4e6876", spread: "#23272b", market: "#6b6f72" };

  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function yes(v) { return v === true ? tx("pass") : v === false ? tx("fail") : "–"; }

  function chart(box, g) {
    var rows = g.cumulative || [];
    if (rows.length < 2 || !window.d3) return;
    var d3 = window.d3, W = VQ.width(box), H = Math.round(Math.min(320, Math.max(220, W * 0.42)));
    var m = { t: 12, r: 92, b: 26, l: 44 };
    var x = d3.scaleTime().domain(d3.extent(rows, function (r) { return new Date(r[0]); })).range([m.l, W - m.r]);
    var all = []; rows.forEach(function (r) { all.push(r[1], r[2], r[3], r[4]); });
    var y = d3.scaleLinear().domain(d3.extent(all)).nice().range([H - m.b, m.t]);
    var svg = d3.select(box).append("svg").attr("width", W).attr("height", H).attr("class", "vq-led-chart")
      .attr("role", "img").attr("aria-label", tx("tot").split(":")[0]);
    svg.append("g").attr("transform", "translate(0," + (H - m.b) + ")").call(d3.axisBottom(x).ticks(Math.max(2, Math.floor(W / 140))).tickSizeOuter(0));
    svg.append("g").attr("transform", "translate(" + m.l + ",0)").call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return VQ.num(v); }));
    svg.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(100)).attr("y2", y(100)).attr("stroke", VQ.C.rule);
    /* version lines: first session of a basket whose model version differs from the one before */
    var bs = (g.baskets || []).slice().reverse(), prev = null;
    bs.forEach(function (b) {
      var fs = b.horizons.month && b.horizons.month.top && b.horizons.month.top.first_session;
      if (prev !== null && b.model_version !== prev && fs) {
        var xv = x(new Date(fs));
        svg.append("line").attr("x1", xv).attr("x2", xv).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", VQ.C.muted).attr("stroke-dasharray", "2,3");
        svg.append("text").attr("x", xv + 3).attr("y", m.t + 9).attr("class", "vq-ax-note").text(fill(tx("ver"), { v: b.model_version }));
      }
      prev = b.model_version;
    });
    var keys = ["market", "bottom", "top", "spread"], idx = { top: 1, bottom: 2, spread: 3, market: 4 };
    var ends = [];
    keys.forEach(function (k) {
      var ln = d3.line().x(function (r) { return x(new Date(r[0])); }).y(function (r) { return y(r[idx[k]]); });
      svg.append("path").datum(rows).attr("d", ln).attr("fill", "none").attr("stroke", COL[k])
        .attr("stroke-width", k === "spread" ? 2 : 1.5).attr("stroke-dasharray", k === "market" ? "4,3" : null);
      var last = rows[rows.length - 1];
      ends.push({ k: k, y: y(last[idx[k]]), v: last[idx[k]] });
    });
    ends.sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach(function (e) {
      svg.append("text").attr("x", W - m.r + 6).attr("y", e.y + 4).attr("class", "vq-ax-lab").attr("fill", COL[e.k]).text(tx(e.k) + " " + VQ.num(e.v, 1));
    });
  }

  function counts(box, g) {
    var t = el("table", "vq-table"), th = el("tr");
    tx("cnt").forEach(function (c) { th.appendChild(el("th", null, c)); });
    t.appendChild(el("thead")).appendChild(th);
    var tb = t.appendChild(el("tbody"));
    VQ.HZ.forEach(function (h) {
      var c = (g.counts || {})[h]; if (!c) return;
      var tr = el("tr"), o = c.outside80 || {};
      [VQ.t(h), VQ.num(c.due), c.top_pass + "/" + c.due, c.bottom_pass + "/" + c.due, c.spread_pass + "/" + c.due,
       (o.rate == null ? "–" : VQ.pct(o.rate, 0, false)) + " (" + tx("exp") + ", n = " + VQ.num(o.n) + ")",
       c.binom_p ? ["top", "bottom", "spread"].map(function (k) { return VQ.num(c.binom_p[k], 2); }).join(" · ") : "–"]
        .forEach(function (v, i) { tr.appendChild(el("td", i ? "num" : null, v)); });
      tb.appendChild(tr);
    });
    box.appendChild(el("div", "vq-tscroll")).appendChild(t);
  }

  function criteria(box, g) {
    box.appendChild(el("h3", "vq-led-h3", tx("crit")));
    var ul = box.appendChild(el("ul", "vq-crit"));
    (g.criteria || []).forEach(function (c) {
      var li = el("li", "vq-crit-" + c.status);
      li.appendChild(el("span", "vq-crit-s", tx("st")[c.status] || c.status));
      li.appendChild(el("span", null, "H" + c.id + ". " + tx("c")[c.id - 1]));
      ul.appendChild(li);
    });
  }

  function stockRows(tb, b, hz, ncol) {
    var r = b.horizons[hz];
    if (!r) return;
    ["top", "bottom"].forEach(function (side) {
      var x = r[side] || {};
      (x.stocks || []).forEach(function (s) {
        var tr = el("tr", "vq-led-sub");
        var note = [s.delisted ? tx("dl") : "", (x.blocked_buys || []).indexOf(s.s) >= 0 ? tx("blk") : "", (x.waited_sells || []).indexOf(s.s) >= 0 ? tx("wt") : ""]
          .filter(Boolean).join("; ");
        [s.s, tx(side + "_"), VQ.pct(s.mu, 1), VQ.pct(s.exc, 1), VQ.pct(s.exc_sec, 1),
         VQ.pct(s.lo, 1) + " … " + VQ.pct(s.hi, 1), yes(s.right) + (s.out80 ? " · " + tx("led")[10].toLowerCase() : ""), note]
          .forEach(function (v, i) { tr.appendChild(el("td", i >= 2 && i <= 5 ? "num" : null, v)); });
        tr.firstChild.colSpan = 1;
        tr.lastChild.colSpan = Math.max(1, ncol - 7);
        tb.appendChild(tr);
      });
    });
  }

  function ledgerTable(box, g, gid) {
    var hz = VQ.st.h, t = el("table", "vq-table vq-led"), th = el("tr");
    tx("led").forEach(function (c) { th.appendChild(el("th", null, c)); });
    t.appendChild(el("thead")).appendChild(th);
    var tb = t.appendChild(el("tbody")), n = tx("led").length;
    (g.baskets || []).forEach(function (b) {
      var r = b.horizons[hz] || {}, tp = r.top || {}, bt = r.bottom || {}, sp = r.spread || {};
      var tr = el("tr", "vq-led-row"), key = gid + b.id;
      tr.tabIndex = 0; tr.setAttribute("aria-expanded", String(!!open[key]));
      var fileTd = el("td");
      fileTd.appendChild(el("span", "vq-hash", (b.sha256 || "").slice(0, 10)));
      if (!b.intact) fileTd.appendChild(el("span", "vq-tamper", " " + tx("tamper")));
      if (b.commit) { var a = el("a", null, " " + tx("commit")); a.href = REPO + b.commit; a.rel = "noopener"; fileTd.appendChild(a); }
      var stt = tx(r.status || "pending") + ((r.corrections || []).length ? " *" : "");
      [b.top_id + " / " + b.bottom_id, VQ.date(b.formed_on), b.model_version, stt, VQ.pct(tp.net, 1), VQ.pct(tp.exc, 1) + " · " + yes(tp.pass),
       VQ.pct(tp.exc_sec, 1), VQ.pct(bt.exc, 1) + " · " + yes(bt.pass), VQ.pct(sp.exc, 1) + " · " + yes(sp.pass),
       (tp.n_right || 0) + (bt.n_right || 0) + "/" + ((tp.n || 0) + (bt.n || 0)), String((tp.n_out80 || 0) + (bt.n_out80 || 0))]
        .forEach(function (v, i) { tr.appendChild(el("td", i >= 4 && i <= 10 ? "num" : null, v)); });
      tr.appendChild(fileTd);
      var toggle = function () { open[key] = !open[key]; draw(); };
      tr.addEventListener("click", function (e) { if (e.target.tagName !== "A") toggle(); });
      tr.addEventListener("keydown", function (e) { if (e.key === "Enter") toggle(); });
      tb.appendChild(tr);
      (r.corrections || []).forEach(function (c) {
        var cr = el("tr", "vq-led-sub"), td = el("td", null, "* " + fill(tx("cor"), { d: VQ.date(c.at.slice(0, 10)), o: VQ.pct(c.old_spread, 2), n: VQ.pct(c.new_spread, 2), r: c.reason }));
        td.colSpan = n; cr.appendChild(td); tb.appendChild(cr);
      });
      if (open[key]) {
        var hr = el("tr", "vq-led-sub vq-led-subh");
        tx("stk").forEach(function (c) { hr.appendChild(el("th", null, c)); });
        hr.lastChild.colSpan = n - 7;
        tb.appendChild(hr);
        stockRows(tb, b, hz, n);
      }
    });
    box.appendChild(el("div", "vq-tscroll")).appendChild(t);
  }

  function misses(box, g) {
    var hz = "month", b = (g.baskets || []).filter(function (x) { return x.horizons[hz] && x.horizons[hz].status === "due"; })[0];
    if (!b) return;
    box.appendChild(el("h3", "vq-led-h3", fill(tx("miss"), { id: b.id })));
    var rows = [];
    ["top", "bottom"].forEach(function (side) { (b.horizons[hz][side].stocks || []).forEach(function (s) { if (s.miss) rows.push([side, s]); }); });
    if (!rows.length) { box.appendChild(el("p", "hs-take", tx("missnone"))); return; }
    var t = el("table", "vq-table"), th = el("tr");
    tx("mh").forEach(function (c) { th.appendChild(el("th", null, c)); });
    t.appendChild(el("thead")).appendChild(th);
    var tb = t.appendChild(el("tbody"));
    rows.forEach(function (p) {
      var s = p[1], d = s.decomp || {}, tr = el("tr");
      var mech = (d.top_mechanisms || []).map(function (m) { return m[0] + " " + VQ.pct(m[1], 1); }).join(", ");
      var ev = (s.events || []).map(function (e) { return VQ.date(e.date) + " " + e.kind + (e.title ? ": " + e.title : ""); }).join("; ") || "–";
      [s.s, tx(p[0] + "_"), VQ.pct(s.mu, 1), VQ.pct(s.exc, 1), VQ.pct(d.mispricing, 1) + (mech ? " (" + mech + ")" : ""), ev,
       VQ.pct(d.idio, 1), d.execution == null ? "–" : VQ.pct(d.execution, 1)]
        .forEach(function (v, i) { tr.appendChild(el("td", i === 2 || i === 3 || i === 6 || i === 7 ? "num" : null, v)); });
      tb.appendChild(tr);
    });
    box.appendChild(el("div", "vq-tscroll")).appendChild(t);
    box.appendChild(el("p", "hs-note", tx("missnote")));
  }

  function totals(g) {
    var c = g.cumulative || [];
    if (!c.length) return "";
    var L = c[c.length - 1], f = function (v) { return VQ.pct(v / 100 - 1, 1); }, o = function (v) { return VQ.pct((v - L[4]) / 100, 1); };
    return fill(tx("tot"), { d: VQ.date(c[0][0]), t: f(L[1]), tm: o(L[1]), b: f(L[2]), bm: o(L[2]), s: f(L[3]), m: f(L[4]) });
  }

  function group(box, g, gid) {
    box.textContent = "";
    var take = box.appendChild(el("p", "hs-take"));
    var due = (g.baskets || []).some(function (b) { return b.horizons.month && b.horizons.month.status === "due"; });
    take.textContent = [g.launch ? fill(tx("launch"), { d: VQ.date(g.launch) }) : "", due ? totals(g) : tx("none")].filter(Boolean).join(" ");
    if (!(g.baskets || []).length) return;
    if ((g.cumulative || []).length) chart(box.appendChild(el("div", "hs-plot")), g);
    counts(box, g);
    if (gid === "o") criteria(box, g);
    ledgerTable(box, g, gid);
    misses(box, g);
  }

  function draw() {
    if (!D) return;
    var main = fig.querySelector(".vq-led-main");
    var off = D.official || {};
    group(main, off, "o");
    if (!off.launch) main.querySelector(".hs-take").textContent = tx("none") + " " + tx("nolaunch");
    if (!off.baskets || !off.baskets.length) criteria(main, off.criteria && off.criteria.length ? off : { criteria: [1, 2, 3, 4].map(function (i) { return { id: i, status: "insufficient" }; }) });
    var a = fig.querySelector(".vq-csv");
    a.textContent = tx("csv");
    trialBox.querySelector("h3").textContent = tx("trialh");
    var tb = trialBox.querySelector(".vq-led-trial"), tr = D.trial || {};
    if (!(tr.baskets || []).length) { tb.textContent = ""; tb.appendChild(el("p", "hs-take", tx("trialnone"))); }
    else group(tb, tr, "t");
  }

  VQ.on("state", function (d) { if (d.changed.indexOf("h") >= 0) draw(); });
  VQ.onLang(draw);
  var w0 = 0;
  window.addEventListener("resize", function () { var w = VQ.width(fig); if (Math.abs(w - w0) > 20) { w0 = w; draw(); } });
  VQ.lazy(sec, function () {
    VQ.load("data/ledger.json").then(function (d) { D = d; w0 = VQ.width(fig); draw(); }).catch(function (e) { VQ.fail(fig, e); });
  });
})();
