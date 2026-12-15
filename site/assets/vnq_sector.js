/* vnquant v5 (docs/PLAN_v5.md giai đoạn 2): khung trang một ngành, sector.html?s=<mã ICB cấp 2> (ví dụ 8300).
   Các mã của ngành mô hình xếp hạng hôm nay (data/top_bottom.json, ước lượng nhân hệ số hiệu chỉnh của data/scoreboard.json)
   và IC trong ngành 2020–2022, 2022 (data/diag.json). Nút ghim ngành dùng chế độ so sánh (vnq_pin.js). */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { title: "{s}: how the model ranks this sector", lede: "Sector {c} (ICB level 2). {n} of its stocks are among the {k} liquid stocks the model ranks today.",
          none: "No sector code given: open this page from a sector link, for example sector.html?s=8300.", unknown: "Unknown sector code {c}.",
          verdict: "Model {m}: the median calibrated estimate for the month is {e} over the market; the highest is {a} ({ea}), the lowest {b} ({eb}). In 2020–2022 the model's month IC within this sector was {ic} ({ic22} in 2022).",
          stock: "Stock", month: "Month", quarter: "Quarter", year: "Year", rank: "Rank (month)", hz: "Horizon", ic: "IC 2020–2022", ic22: "IC 2022", nd: "Formation dates",
          tnote: "Estimates calibrated as on the opening chart of the main page; rank among all {k} ranked stocks.", icnote: "IC: rank agreement within the sector, mean over formation dates. The year horizon has no complete 2022 period before the holdout.",
          empty: "None of this sector's stocks is ranked today." },
    vi: { title: "{s}: mô hình xếp hạng ngành này ra sao", lede: "Ngành {c} (ICB cấp 2). {n} mã của ngành nằm trong {k} mã đủ thanh khoản được xếp hạng hôm nay.",
          none: "Chưa có mã ngành: mở trang này từ một liên kết ngành, ví dụ sector.html?s=8300.", unknown: "Không có mã ngành {c}.",
          verdict: "Mô hình {m}: ước lượng tầm tháng trung vị đã hiệu chỉnh là {e} so với thị trường; cao nhất {a} ({ea}), thấp nhất {b} ({eb}). Trong 2020–2022, IC tầm tháng của mô hình trong ngành là {ic} ({ic22} trong 2022).",
          stock: "Mã", month: "Tháng", quarter: "Quý", year: "Năm", rank: "Hạng (tháng)", hz: "Tầm", ic: "IC 2020–2022", ic22: "IC 2022", nd: "Số ngày lập",
          tnote: "Ước lượng đã hiệu chỉnh như ở hình mở đầu của trang chủ; hạng trong toàn bộ {k} mã được xếp hạng.", icnote: "IC: mức khớp thứ tự trong ngành, trung bình theo ngày lập. Tầm năm chưa có kỳ 2022 đầy đủ trước holdout.",
          empty: "Hôm nay không mã nào của ngành được xếp hạng." }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "–" : o[k]; }); };
  var HZN = ["month", "quarter", "year"], TB, SB, DG;
  function el(tag, cls, txt, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; if (parent) parent.appendChild(e); return e; }
  function code() { return new URLSearchParams(location.search).get("s") || ""; }
  function fac(k) { var c = SB && SB.calib && SB.calib[TB.model]; return c && c[HZN[k]] != null ? c[HZN[k]] : 1; }
  function est(o, k) { return o && o.m && o.m[k] != null ? o.m[k] / 100 * fac(k) : null; }

  function draw() {
    var c = code(), ti = document.querySelector(".vq-sc-title"), le = document.querySelector(".vq-sc-lede"), ve = document.querySelector(".vq-sc-verdict");
    if (!c) { ti.textContent = t("none"); return; }
    if (!VQ.SECTORS[c]) { ti.textContent = fill(t("unknown"), { c: c }); return; }
    var name = VQ.secName(c), en = VQ.SECTORS[c][0];
    document.title = name + " | vnquant";
    var rows = TB.stocks.filter(function (o) { return o.sec_en === en; }).sort(function (a, b) { return (a.r[0] || 1e9) - (b.r[0] || 1e9); });
    ti.textContent = fill(t("title"), { s: name });
    le.textContent = fill(t("lede"), { c: c, n: rows.length, k: VQ.num(TB.stocks.length) });
    var S = (((DG.sectors || {})["fm-0.9"] || {}).month || []).filter(function (x) { return x[0] === c; })[0];
    if (rows.length) {
      var e0 = rows.map(function (o) { return est(o, 0); }).filter(function (v) { return v != null; });
      var hi = rows[0], lo = rows[rows.length - 1];
      ve.textContent = fill(t("verdict"), { m: TB.model, e: VQ.pct(d3.median(e0), 1), a: hi.s, ea: VQ.pct(est(hi, 0), 1), b: lo.s, eb: VQ.pct(est(lo, 0), 1),
        ic: S ? VQ.num(S[3], 3) : "–", ic22: S && S[4] != null ? VQ.num(S[4], 3) : "–" });
    } else ve.textContent = t("empty");
    var pin = document.querySelector(".vq-sc-pin");
    if (pin && !pin.querySelector(".vq-pin-btn") && VQ.pinButton) VQ.pinButton(pin, "pins", c);
    /* stocks */
    var f = document.querySelector('[data-vq="sc-tbl"]'), box = f.querySelector(".vq-sc-t"); box.textContent = "";
    if (rows.length) {
      var tb = el("table", "vq-table"), hd = tb.createTHead().insertRow();
      [t("stock"), t("month"), t("quarter"), t("year"), t("rank")].forEach(function (h) { el("th", null, h, hd).scope = "col"; });
      var body = tb.createTBody();
      rows.forEach(function (o) {
        var r = body.insertRow(), th = el("th", null, null, r), a = el("a", null, o.s, th); th.scope = "row";
        a.href = "stock.html?s=" + encodeURIComponent(o.s); a.title = VQ.lang() === "vi" ? o.n_vi : (o.n_en || o.n_vi);
        [0, 1, 2].forEach(function (k) { var cc = r.insertCell(); cc.className = "num"; cc.textContent = est(o, k) == null ? "–" : VQ.pct(est(o, k), 1); });
        var cr = r.insertCell(); cr.className = "num"; cr.textContent = o.r[0] == null ? "–" : o.r[0] + "/" + TB.stocks.length;
      });
      var sc = el("div", "vq-scroll", null, box); sc.appendChild(tb); sc.tabIndex = 0;
    }
    f.querySelector(".hs-note").textContent = fill(t("tnote"), { k: VQ.num(TB.stocks.length) });
    /* IC by horizon */
    var g = document.querySelector('[data-vq="sc-ic"]'), b2 = g.querySelector(".vq-sc-ict"); b2.textContent = "";
    var t2 = el("table", "vq-table"), h2 = t2.createTHead().insertRow();
    [t("hz"), t("ic"), t("ic22"), t("nd")].forEach(function (h) { el("th", null, h, h2).scope = "col"; });
    var bd = t2.createTBody();
    HZN.forEach(function (hz) {
      var x = ((((DG.sectors || {})["fm-0.9"] || {})[hz]) || []).filter(function (q) { return q[0] === c; })[0], r = bd.insertRow();
      var th = el("th", null, t(hz), r); th.scope = "row";
      [x ? VQ.num(x[3], 3) : "–", x && x[4] != null ? VQ.num(x[4], 3) : "–", x ? String(x[5]) : "–"].forEach(function (v) { var cc = r.insertCell(); cc.className = "num"; cc.textContent = v; });
    });
    var s2 = el("div", "vq-scroll", null, b2); s2.appendChild(t2);
    g.querySelector(".hs-note").textContent = t("icnote");
  }
  function init() {
    Promise.all([VQ.load("data/top_bottom.json"), VQ.load("data/scoreboard.json"), VQ.load("data/diag.json")]).then(function (r) {
      TB = r[0]; SB = r[1]; DG = r[2]; draw(); VQ.onLang(draw);
    }).catch(function (e) { document.querySelectorAll(".hs-fig").forEach(function (f) { VQ.fail(f, e); }); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
