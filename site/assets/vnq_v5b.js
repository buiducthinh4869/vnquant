/* vnquant v5 (docs/PLAN_v5.md giai đoạn 2), phần (2) tiếp: bản đồ thất bại (IC theo năm × nhóm tín hiệu, theo ngành),
   hiệu chỉnh mười nhóm (trục đứng ±5% khi đủ chỗ) và mục Bayes (tiên nghiệm → hậu nghiệm κ, β của struct-1.0).
   Số lấy từ data/diag.json và data/scoreboard.json (VQ.dg, VQ.sb do vnq_v5.js nạp; file này tự nạp nếu chưa có). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: {
      model: "Model", all: "All signals", g_trend: "Trend", g_liquidity: "Liquidity, risk", g_flows: "Flows", g_fundamentals: "Fundamentals",
      g_A: "Value (A)", g_B: "Short-term (B)", ps: "pseudo", va: "validation",
      fmtake: "{m}, {h} horizon: IC was {a} in 2020–2021 and {b} in 2022. In 2022 the {g} group had the lowest IC ({c}).",
      fmnote: "Each cell: rank agreement (IC) between a group's part of the estimate and the outcome, mean over the formation dates of that year. Brown: higher estimates went with higher outcomes; slate: the reverse. 2015–2019 is pseudo out of sample: payoffs use only finished periods, but the settings were chosen on 2020–2022 and there are no financial statements before 2018 (empty cells). The 2022 year horizon is not complete before the holdout.",
      sctake: "In 2020–2022 IC within sectors ranged from {lo} ({a}) to {hi} ({b}).", sc22: " {n} of {k} sectors were below zero in 2022.", fmic: " Numbers in cells: IC × 100.", secl: "Sector pages:",
      scnote: "Filled dot: IC within the sector, 2020–2022. Hollow dot: 2022 only. Few stocks per sector, so single values are noisy.",
      v22: "2022", vv: "2020–2022",
      dctake: "{m}, {h} horizon, 2020–2022: the lowest tenth of estimates came out {a} against the average of all tenths, the highest tenth {b}.",
      dcnote: "Across: stocks sorted into ten groups by estimate on each date (1 = lowest). Dash: mean estimate; dot and line: mean outcome over the market with 90% range, both relative to the mean of the ten groups. The vertical axis is ±5% unless a value falls outside it.",
      bytake: "struct-1.0 starts in January 2015 with κ at {k0} and ends 2022 at {k1} (month horizon); P(κ > 0) = {p}.",
      bynote: "Model struct-1.0 only. Grey: belief before the validation (prior); colour: belief at the end of 2022 (posterior), each with its 90% interval; each row on its own scale, the vertical line is zero. κ: payoff to the value signal (ICC), β: payoff to the short-term signals. Not updated after 2022, because the holdout is still closed.",
      kappa: "κ (value)", beta: "β (short-term)", prior: "Jan 2015", post: "end 2022", ppos: "P(>0) {p}",
      month: "Month", quarter: "Quarter", year: "Year"
    },
    vi: {
      model: "Mô hình", all: "Mọi tín hiệu", g_trend: "Đà giá", g_liquidity: "Thanh khoản, rủi ro", g_flows: "Dòng tiền", g_fundamentals: "Cơ bản",
      g_A: "Giá trị (A)", g_B: "Ngắn hạn (B)", ps: "giả", va: "kiểm định",
      fmtake: "{m}, tầm {h}: IC là {a} trong 2020–2021 và {b} trong 2022. Năm 2022, nhóm {g} có IC thấp nhất ({c}).",
      fmnote: "Mỗi ô: mức khớp thứ tự (IC) giữa phần ước lượng của một nhóm và kết quả, trung bình theo các ngày lập trong năm. Nâu: ước lượng cao hơn đi kèm kết quả cao hơn; xám xanh: ngược lại. 2015–2019 là giả ngoài mẫu: phần bù chỉ dùng kỳ đã kết thúc, nhưng cấu hình chọn trên 2020–2022 và không có báo cáo tài chính trước 2018 (ô trống). Tầm năm của 2022 chưa đủ trước holdout.",
      sctake: "Trong 2020–2022, IC trong từng ngành từ {lo} ({a}) đến {hi} ({b}).", sc22: " {n} trên {k} ngành dưới 0 trong năm 2022.", fmic: " Số trong ô: IC × 100.", secl: "Trang ngành:",
      scnote: "Chấm đặc: IC trong ngành, 2020–2022. Chấm rỗng: riêng 2022. Mỗi ngành ít mã, nên từng giá trị dao động nhiều.",
      v22: "2022", vv: "2020–2022",
      dctake: "{m}, tầm {h}, 2020–2022: nhóm ước lượng thấp nhất có kết quả {a} so với trung bình mười nhóm, nhóm cao nhất {b}.",
      dcnote: "Trục ngang: các mã chia thành mười nhóm theo ước lượng trong từng ngày (1 = thấp nhất). Gạch: ước lượng trung bình; chấm và đoạn: kết quả vượt thị trường trung bình kèm khoảng 90%, cả hai so với trung bình mười nhóm. Trục đứng ±5%, trừ khi có giá trị nằm ngoài.",
      bytake: "struct-1.0 bắt đầu từ 01/2015 với κ ở {k0} và kết thúc 2022 ở {k1} (tầm tháng); P(κ > 0) = {p}.",
      bynote: "Chỉ mô hình struct-1.0. Xám: niềm tin trước đoạn kiểm định (tiên nghiệm); màu: niềm tin cuối 2022 (hậu nghiệm), kèm khoảng 90%; mỗi dòng một thang, vạch đứng là 0. κ: phần bù của tín hiệu giá trị (ICC), β: phần bù của các tín hiệu ngắn hạn. Chưa cập nhật sau 2022 vì holdout còn đóng.",
      kappa: "κ (giá trị)", beta: "β (ngắn hạn)", prior: "01/2015", post: "cuối 2022", ppos: "P(>0) {p}",
      month: "Tháng", quarter: "Quý", year: "Năm"
    }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "–" : o[k]; }); };
  var num = function (x, d) { return x == null ? "–" : VQ.num(x, d); };
  var DG = null, H = { fail: "quarter", dec: "month" }, M = "fm-0.9";
  function svgIn(box, W, Hh) { return d3.select(box).append("svg").attr("width", W).attr("height", Hh).attr("role", "img"); }
  function txc(bg) { var c = d3.lab(bg); return c.l < 58 ? "#fff" : VQ.C.ink; }

  /* ---------------------------------------------------------------- failure map */
  var fF = document.querySelector('[data-vq="failmap"]'), fS = document.querySelector('[data-vq="fsec"]');
  function drawFail() {
    if (!fF || !DG) return;
    VQ.pills(fF.querySelector(".vq-f-hz"), H.fail, function (h) { H.fail = h; drawFail(); drawSec(); }, VQ.HZ);
    var mp = fF.querySelector(".vq-f-m");
    mp.textContent = ""; mp.setAttribute("role", "group"); mp.setAttribute("aria-label", t("model"));
    VQ.MODELS.forEach(function (m) {
      var b = document.createElement("button"); b.type = "button"; b.className = "hs-pill"; b.textContent = m; b.setAttribute("aria-pressed", String(m === M));
      b.addEventListener("click", function () { M = m; drawFail(); drawSec(); }); mp.appendChild(b);
    });
    var F = ((DG.failmap || {})[M] || {})[H.fail]; if (!F) return;
    var years = DG.years, rows = [["all"].concat(F.rows.map(function (r) { return r[1]; }))];
    var gi = {}; F.group_ic.forEach(function (r) { gi[r[0]] = r; });
    F.groups.forEach(function (g, j) { rows.push([g].concat(years.map(function (y) { return gi[y] ? gi[y][j + 1] : null; }))); });
    var yIdx = {}; F.rows.forEach(function (r, i) { yIdx[r[0]] = i; });
    rows[0] = ["all"].concat(years.map(function (y) { return yIdx[y] == null ? null : F.rows[yIdx[y]][1]; }));
    var plot = fF.querySelector(".hs-plot"); plot.textContent = "";
    var W = VQ.width(plot), sm = W < 520, lw = sm ? 86 : 130, cw = (W - lw) / years.length, rh = sm ? 30 : 34, Hh = 22 + rows.length * rh + 4;
    var col = d3.scaleLinear().domain([-0.15, 0, 0.15]).range([VQ.C.down, "#f3f1ea", VQ.C.up]).clamp(true);
    var s = svgIn(plot, W, Hh).attr("aria-label", fF.querySelector(".hs-take").textContent);
    years.forEach(function (y, i) {
      s.append("text").attr("x", lw + i * cw + cw / 2).attr("y", 14).attr("text-anchor", "middle").attr("font-size", 11)
        .attr("fill", y <= DG.pseudo_until ? VQ.C.muted : VQ.C.ink).text(sm ? "’" + String(y).slice(2) : y);
    });
    rows.forEach(function (r, j) {
      var y0 = 22 + j * rh;
      s.append("text").attr("x", lw - 6).attr("y", y0 + rh / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", sm ? 10 : 12)
        .attr("font-weight", j ? 400 : 500).attr("fill", VQ.C.ink).text(t(r[0] === "all" ? "all" : "g_" + r[0]));
      years.forEach(function (yy, i) {
        var v = r[i + 1], x0 = lw + i * cw, g = s.append("g");
        g.append("rect").attr("x", x0 + 1).attr("y", y0 + 1).attr("width", cw - 2).attr("height", rh - 2).attr("fill", v == null ? "none" : col(v))
          .attr("stroke", v == null ? VQ.C.rule : "none");
        if (v != null) g.append("text").attr("x", x0 + cw / 2).attr("y", y0 + rh / 2).attr("text-anchor", "middle").attr("dominant-baseline", "middle")
          .attr("font-size", sm ? 9 : 11).attr("fill", txc(col(v))).text(VQ.num(v * 100, 0));
      });
    });
    var a = d3.mean(F.rows.filter(function (r) { return r[0] === 2020 || r[0] === 2021; }), function (r) { return r[1]; });
    var b = (F.rows.filter(function (r) { return r[0] === 2022; })[0] || [])[1], g22 = gi[2022], worst = null;
    if (g22) F.groups.forEach(function (g, j) { var v = g22[j + 1]; if (v != null && (worst == null || v < worst[1])) worst = [g, v]; });
    fF.querySelector(".hs-take").textContent = fill(t("fmtake"), { m: M, h: t(H.fail).toLowerCase(), a: num(a, 3), b: num(b, 3), g: worst ? t("g_" + worst[0]).toLowerCase() : "–", c: worst ? num(worst[1], 3) : "–" });
    s.attr("aria-label", fF.querySelector(".hs-take").textContent);
    fF.querySelector(".hs-note").textContent = t("fmnote") + t("fmic");
  }
  function drawSec() {
    if (!fS || !DG) return;
    var R = ((DG.sectors || {})[M] || {})[H.fail] || [], plot = fS.querySelector(".hs-plot"); plot.textContent = "";
    if (!R.length) return;
    var W = VQ.width(plot), sm = W < 520, lw = sm ? 128 : 210, rh = 24, Hh = R.length * rh + 26, vi = VQ.lang() === "vi";
    var e = Math.max(0.1, d3.max(R, function (r) { return Math.max(Math.abs(r[3] || 0), Math.abs(r[4] || 0)); }));
    var x = d3.scaleLinear().domain([-e, e]).range([lw, W - 10]), s = svgIn(plot, W, Hh);
    x.ticks(4).forEach(function (v) {
      s.append("line").attr("x1", x(v)).attr("x2", x(v)).attr("y1", 4).attr("y2", Hh - 20).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule);
      s.append("text").attr("x", x(v)).attr("y", Hh - 6).attr("text-anchor", "middle").attr("font-size", 10).attr("fill", VQ.C.muted).text(VQ.num(v, 2));
    });
    R.forEach(function (r, i) {
      var y = 6 + i * rh + rh / 2, nm = vi ? r[2] : r[1];
      s.append("a").attr("href", "sector.html?s=" + encodeURIComponent(r[0])).append("text").attr("x", lw - 6).attr("y", y).attr("text-anchor", "end").attr("dominant-baseline", "middle")
        .attr("font-size", sm ? 10 : 12).attr("fill", "#1f5f7a").attr("text-decoration", "underline").text(sm && nm.length > 22 ? nm.slice(0, 21) + "…" : nm);
      if (r[3] != null && r[4] != null) s.append("line").attr("x1", x(r[3])).attr("x2", x(r[4])).attr("y1", y).attr("y2", y).attr("stroke", VQ.C.rule).attr("stroke-width", 2);
      if (r[4] != null) s.append("circle").attr("cx", x(r[4])).attr("cy", y).attr("r", 4).attr("fill", "#faf9f5").attr("stroke", r[4] >= 0 ? VQ.C.up : VQ.C.down).attr("stroke-width", 1.5);
      if (r[3] != null) s.append("circle").attr("cx", x(r[3])).attr("cy", y).attr("r", 4.5).attr("fill", r[3] >= 0 ? VQ.C.up : VQ.C.down);
    });
    var v = R.filter(function (r) { return r[3] != null; }), lo = v[v.length - 1], hi = v[0], n22 = R.filter(function (r) { return r[4] != null; });
    fS.querySelector(".hs-take").textContent = fill(t("sctake"), { lo: num(lo[3], 3), a: vi ? lo[2] : lo[1], hi: num(hi[3], 3), b: vi ? hi[2] : hi[1],
      n: 0, k: 0 }) + (n22.length ? fill(t("sc22"), { n: n22.filter(function (r) { return r[4] < 0; }).length, k: n22.length }) : "");
    s.attr("aria-hidden", "true").attr("role", null);
    s.selectAll("a").attr("tabindex", -1);   /* keyboard and screen readers use the HTML links below */
    var ln = document.createElement("p"); ln.className = "small vq-seclinks"; ln.textContent = t("secl") + " ";
    R.forEach(function (r, i) {
      var a = document.createElement("a"); a.href = "sector.html?s=" + encodeURIComponent(r[0]); a.textContent = vi ? r[2] : r[1];
      ln.appendChild(a); if (i < R.length - 1) ln.appendChild(document.createTextNode(" · "));
    });
    plot.appendChild(ln);
    fS.querySelector(".hs-note").textContent = t("scnote");
  }

  /* ---------------------------------------------------------------- tenths */
  var fD = document.querySelector('[data-vq="dec10"]');
  function drawDec() {
    if (!fD || !DG || !VQ.dec10) return;
    VQ.pills(fD.querySelector(".vq-d-hz"), H.dec, function (h) { H.dec = h; drawDec(); }, VQ.HZ);
    var m = VQ.model ? VQ.model() : "fm-0.9", rows = (((DG.deciles || {})[m] || {})[H.dec]) || [], plot = fD.querySelector(".hs-plot");
    plot.textContent = "";
    if (!rows.length) return;
    var W = VQ.width(plot), r = VQ.dec10(plot, rows, W, Math.min(300, Math.max(220, W * 0.4)), {});
    var P = r.P, take = fill(t("dctake"), { m: m, h: t(H.dec).toLowerCase(), a: VQ.pct(P[0].y, 1), b: VQ.pct(P[9].y, 1) });
    fD.querySelector(".hs-take").textContent = take;
    d3.select(plot).select("svg").attr("role", "img").attr("aria-label", take).attr("aria-hidden", null);
    fD.querySelector(".hs-note").textContent = t("dcnote");
  }

  /* ---------------------------------------------------------------- Bayes */
  var fB = document.querySelector('[data-vq="bayes"]');
  function drawBayes() {
    if (!fB || !DG || !DG.posterior) return;
    var P = DG.posterior, plot = fB.querySelector(".hs-plot"); plot.textContent = "";
    var W = VQ.width(plot), sm = W < 520, cols = sm ? 1 : 2, pw = (W - (cols - 1) * 24) / cols, rh = 46, lw = 70;
    var box = d3.select(plot).append("div").attr("class", "vq-by");
    ["kappa", "beta"].forEach(function (par) {
      var cell = box.append("div").attr("class", "vq-by-c").style("width", pw + "px");
      cell.append("p").attr("class", "hs-tick").text(t(par));
      var s = cell.append("svg").attr("width", pw).attr("height", VQ.HZ.length * rh + 8).attr("role", "img");
      var lab = [], vw = 92;
      VQ.HZ.forEach(function (h, i) {
        var q = (P[h] || {})[par]; if (!q) return;
        var y = 6 + i * rh, c = VQ.MC["struct-1.0"];
        /* each row on its own scale: the three horizons differ by a factor of ten */
        var e = d3.max([q.prior, q.post].filter(Boolean), function (v) { return Math.abs(v[0]) + 1.645 * v[1]; }) || 0.1;
        var x = d3.scaleLinear().domain([-e, e]).range([lw, pw - vw]);
        s.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", y + 2).attr("y2", y + 34).attr("stroke", VQ.C.ink);
        s.append("text").attr("x", 0).attr("y", y + 14).attr("font-size", 12).attr("fill", VQ.C.ink).text(t(h));
        s.append("text").attr("x", 0).attr("y", y + 30).attr("font-size", 10).attr("fill", VQ.C.muted).text(fill(t("ppos"), { p: VQ.num(q.p_pos * 100, 0) + "%" }));
        [["prior", q.prior, VQ.C.none, y + 10], ["post", q.post, c, y + 26]].forEach(function (d) {
          if (!d[1]) return;
          s.append("line").attr("x1", x(d[1][0] - 1.645 * d[1][1])).attr("x2", x(d[1][0] + 1.645 * d[1][1])).attr("y1", d[3]).attr("y2", d[3])
            .attr("stroke", d[2]).attr("stroke-width", 3).attr("stroke-linecap", "round");
          s.append("circle").attr("cx", x(d[1][0])).attr("cy", d[3]).attr("r", 4).attr("fill", d[2]);
          s.append("text").attr("x", pw - 2).attr("y", d[3] + 4).attr("text-anchor", "end").attr("font-size", 10).attr("fill", d[0] === "post" ? VQ.C.ink : VQ.C.muted)
            .text(t(d[0]) + " " + num(d[1][0], 3));
        });
        lab.push(t(h) + " " + t("prior") + " " + num(q.prior[0], 3) + ", " + t("post") + " " + num(q.post[0], 3));
      });
      s.attr("aria-label", t(par) + ": " + lab.join("; "));
    });
    var k = (P.month || {}).kappa || {};
    fB.querySelector(".hs-take").textContent = fill(t("bytake"), { k0: num((k.prior || [])[0], 3), k1: num((k.post || [])[0], 3), p: k.p_pos == null ? "–" : VQ.num(k.p_pos * 100, 0) + "%" });
    fB.querySelector(".hs-note").textContent = t("bynote");
  }

  function drawAll() { drawFail(); drawSec(); drawDec(); drawBayes(); }
  function init() {
    var go = function (d) {
      DG = d;
      [fF, fS, fD, fB].forEach(function (f) { if (f) VQ.lazy(f, drawAll); });
      VQ.onLang(drawAll);
      VQ.on("state", function (e) { if (e.changed.indexOf("m") >= 0) drawDec(); });
      var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(drawAll, 150); });
    };
    (VQ.dg ? Promise.resolve(VQ.dg) : VQ.load("data/diag.json")).then(go).catch(function (e) { [fF, fS, fD, fB].forEach(function (f) { if (f) VQ.fail(f, e); }); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
