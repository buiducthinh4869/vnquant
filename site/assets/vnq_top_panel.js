/* vnq_top_panel.js: bảng chi tiết bên phải của mục #top và tỷ lệ vượt thực tế theo nhóm hạng (v5).
   Tách khỏi vnq_top.js để mỗi file < 40 KB. Số lấy từ data/scoreboard.json (beat: tỷ lệ vượt thị trường
   thực tế của 5 mã đầu, 5 mã cuối, mười nhóm trên đoạn kiểm định 2020–2022). */
(function () {
  "use strict";
  window.VQ = window.VQ || {};

  /* Tỷ lệ vượt thực tế của nhóm hạng chứa mã có hạng r trong n mã; null khi thiếu dữ liệu.
     Hạng 1 = ước lượng cao nhất; nhóm mười phần trăm 1 = thấp nhất (như diag_deciles.csv). */
  function beat(SB, model, hz, r, n) {
    var b = SB && SB.beat && SB.beat[model] && SB.beat[model][hz];
    if (!b || r == null || !n) return null;
    if (r <= 5 && b.top5 != null) return { p: b.top5, g: "top5" };
    if (r > n - 5 && b.bottom5 != null) return { p: b.bottom5, g: "bottom5" };
    var d = Math.min(9, Math.floor((n - r + 1) / n * 10)) + 1;   /* = floor of the ascending percentile, as in diag */
    return b.dec && b.dec[d - 1] != null ? { p: b.dec[d - 1], g: "dec", d: d } : null;
  }

  function panel(c, r) {
    var t = c.t, fill = c.fill, mk = c.mk, S = c.S, D = c.D, rows = c.rows, h = c.h;
    var find = function (s) { return rows.filter(function (x) { return x.s === s; })[0]; };
    r = (r && find(r.s)) || (c.sel && find(c.sel.s)) || c.ten[0];
    var b = c.el.panel, o = r.o, col = c.colOf[o.s] || c.INK, n = S.past ? D.past.n[S.pi] : rows.length;
    b.textContent = "";
    var hd = mk("div", "vq-tp-h", null, b);
    mk("span", "vq-tp-s", o.s, hd).style.color = c.txc(col);
    mk("span", "vq-tb-cm", fill(t("pnl"), { r: r.r[h], n: VQ.num(n), h: t("h" + (h + 1)) }), hd);
    mk("div", "vq-tp-n", VQ.lang() === "vi" ? o.n_vi : o.n_en, b);
    mk("div", "vq-tb-cm", [VQ.lang() === "vi" ? o.sec_vi : o.sec_en, o.bd, o.cap == null ? null : fill(t("cap"), { c: VQ.num(o.cap) })].filter(Boolean).join(" · "), b);
    mk("div", "vq-tp-lb", t(S.cal && c.SB ? "prngc" : "prng"), b);
    var W = Math.max(220, b.clientWidth - (parseFloat(getComputedStyle(b).paddingLeft) || 0)), rh = 30, x1 = 58, x2 = W - 96;
    var sv = d3.select(b).append("svg").attr("width", W).attr("height", 3 * rh + 18).attr("aria-hidden", "true");
    sv.append("text").attr("x", W - 2).attr("y", 10).attr("text-anchor", "end").attr("font-size", 11).attr("fill", "#6b6f72").text(S.past ? "" : t("pp"));
    [0, 1, 2].forEach(function (k) {
      var y0 = 16 + k * rh, yc = y0 + rh / 2, v = r.m[k], lo = r.lo && r.lo[k], hi = r.hi && r.hi[k];
      var g = sv.append("g");
      if (k === h) g.append("rect").attr("x", 0).attr("y", y0 + 2).attr("width", W).attr("height", rh - 4).attr("rx", 3).attr("fill", "#efe9dc");
      g.append("text").attr("x", 6).attr("y", yc).attr("dominant-baseline", "middle").attr("font-size", 12).attr("font-weight", k === h ? 500 : 400).attr("fill", c.INK).text(t(c.hl(k)));
      if (v == null) { g.append("text").attr("x", (x1 + x2) / 2).attr("y", yc).attr("dominant-baseline", "middle").attr("text-anchor", "middle").attr("fill", "#6b6f72").text("–"); return; }
      var e = Math.max(Math.abs(v) * 1.4, lo == null ? 0 : Math.abs(lo), hi == null ? 0 : Math.abs(hi)) || 1, sc = d3.scaleLinear().domain([-e, e]).range([x1, x2]);
      g.append("line").attr("x1", sc(0)).attr("x2", sc(0)).attr("y1", y0 + 6).attr("y2", y0 + rh - 6).attr("stroke", c.INK).attr("stroke-width", 1);
      if (lo != null) g.append("line").attr("x1", sc(lo)).attr("x2", sc(hi)).attr("y1", yc).attr("y2", yc).attr("stroke", c.OTHER).attr("stroke-width", 3).attr("stroke-linecap", "round");
      g.append("circle").attr("cx", sc(v)).attr("cy", yc).attr("r", k === h ? 5 : 4).attr("fill", col);
      g.append("text").attr("x", x2 + 10).attr("y", yc).attr("dominant-baseline", "middle").attr("font-size", 12).attr("fill", c.txc(col)).text(c.pc(v, c.dp(k)));
      var nk = D.stocks.filter(function (x) { var e = S.model === D.model ? x : (x.alt || {})[S.model]; return e && e.r && e.r[k] != null; }).length;
      var bt = S.past ? null : beat(c.SB, S.model, c.HZN[k], r.r[k], nk);
      if (bt) g.append("text").attr("x", W - 2).attr("y", yc).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", 11).attr("fill", "#6b6f72").text(VQ.num(bt.p * 100, 0) + "%");
    });
    if (!S.past && c.SB) mk("div", "vq-tb-cm", t("ppn"), b);
    mk("div", "vq-tb-cm", fill(t("prof"), { pe: VQ.num(o.pe, 1), pb: VQ.num(o.pb, 2), roe: o.roe == null ? "–" : VQ.num(o.roe, 1) + "%" }) + (S.past ? " (" + t("profnow") + ")" : ""), b);
    c.spark(o, b);
    var a = mk("a", "vq-tp-a", t("open"), b);
    a.href = "stock.html?s=" + encodeURIComponent(o.s);
    if (VQ.pinButton) VQ.pinButton(b, "pin", o.s);
    mk("p", "vq-tb-cm vq-tp-hint", t("hint"), b);
  }

  /* Nhãn nhóm hạng cho câu tỷ lệ vượt. */
  function groupLabel(t, fill, bt) { return bt.g === "dec" ? fill(t("gDec"), { d: bt.d }) : t(bt.g === "top5" ? "gTop" : "gBot"); }

  VQ.TB = { beat: beat, panel: panel, groupLabel: groupLabel };
})();
