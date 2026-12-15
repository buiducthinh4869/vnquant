/* vnquant v5 (docs/PLAN_v5.md giai đoạn 2): bảng "Tin được đến đâu?" dưới #top (data/scoreboard.json) và các thẻ
   "Mô hình làm gì": dữ liệu → tín hiệu → λ → ước lượng → hiệu chỉnh → kết quả (data/diag.json). Mọi số lấy từ JSON. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: {
      hz: "Horizon", ic: "Rank agreement (IC)", wins: "Periods won, after costs", sp: "Top − bottom fifth, after costs (90% range)",
      ind: "Independent periods", inf: "Estimates too wide by", ver: "Verdict", month: "Month", quarter: "Quarter", year: "Year",
      v_signal: "Signal", v_weak: "Weak signal", v_none: "No clear difference yet", v_reverse: "Wrong direction", na: "no range: under 5 independent periods",
      sbtake: "Model {m}, validation 2020–2022 (rank by raw estimate). {s}",
      sbsum: "{n} of 3 horizons show a signal under the rule set before the test.",
      sbnote: "Verdict rule, set before the test: no clear difference yet if |t| < 1 or fewer than 5 independent periods; weak signal if 1 ≤ t < 2 (or t ≥ 2 with fewer than 10 independent periods); signal if t ≥ 2 with at least 10 independent periods. t: top − bottom fifth after costs divided by its standard error, Newey–West or block bootstrap, whichever gives the smaller |t|; wrong direction if t ≤ −1 with at least 5 independent periods. Independent periods: formation dates whose outcome windows do not overlap (up to 10%). Too wide by: 1 / b_within, how many times the gap between two stocks' estimates exceeds the gap that came true on the same date. Costs: 0.4% per round trip times the share of new names. 2020–2022 also served to choose the settings, so these results are optimistic.",
      wins_v: "{w} of {n}", inf_v: "×{x}", inf_n: "narrower (×{x})",
      s1: "Data", s2: "Signals", s3: "Payoffs (λ)", s4: "Estimate", s5: "Calibration", s6: "Result",
      d1: "Daily trading data feed the signals (never published); quarterly financial statements from 2018 are used only from the session after their release.",
      d2: "Sixteen signals in four groups describe each stock on each date: trend, liquidity and risk, investor flows, fundamentals.",
      d3: "Each period a cross-section regression gives the payoff to each signal; the model smooths these over time and pulls them toward the sign set in advance.",
      d4: "The estimate for a stock is the sum of its signals times their payoffs. Example: the stock ranked first at the quarter horizon.",
      d5: "Within each date, estimates are compared with outcomes: the slope says how much of the gap between two stocks' estimates came true.",
      d6: "Each period the highest fifth is compared with the lowest fifth after costs; IC measures how well the order matched, year by year.",
      c1: "Bars: share of {y} annual reports with each item. Revenue is present in {a}–{b}% of annual reports {y0}–{y1}, short-term debt in {c}–{d}%, interest expense in {e}–{f}%. No statements before {y0}.",
      c2: "In 2020–2022 the {g} group lined up with outcomes most clearly (IC {ic}); {k} of {n} groups were clearly different from zero.",
      c3: "{n} of {m} payoffs were clearly different from zero in 2020–2022. Turned against their earlier sign in 2022: {f}.",
      c3n: "{n} of {m} payoffs were clearly different from zero in 2020–2022; none turned against its earlier sign in 2022.",
      c4: "{s} on {d}: raw estimate {mu} over the market for the quarter, {mc} after calibration (×{b}, as on the opening chart); fundamentals add {f} points{k}.", ledby: ", led by {k}",
      c5: "Gap that came true: {b} of the estimated gap; the opening chart multiplies estimates by it.",
      c6: "{v}: top − bottom fifth {q} per period after costs, {n} independent periods. IC by year: 2020 {a}, 2021 {b}, 2022 {c}.",
      g_trend: "trend", g_liquidity: "liquidity, risk", g_flows: "flows", g_fundamentals: "fundamentals", g_A: "value (A)", g_B: "short-term (B)",
      base: "base", missing: "missing data", total: "raw estimate", calv: "calibrated", rev: "revenue", std: "short-term debt", intx: "interest",
      eq: "How it is computed",
      e1: "y(i,t) = return of stock i − return of the market, from the open of the session after date t, over the horizon (21, 63 or 252 sessions). A statement counts from known_date = latest of its release, creation and update dates + 1 session.",
      e2: "z(i,k,t): signal k of stock i, ranked across stocks on date t and scaled to [−0.5, 0.5]. Clearly different from zero: |t| ≥ 2. Groups: trend (MOM, REV, MAX, LIMIT), liquidity and risk (ILLIQ, SIZE, BETA), flows (FFLOW, ROOM, ROOMFULL, PROP), fundamentals (BM, EP, ROE, INV, ACC).",
      e3: "λ(k,t) from regressing y on z across stocks, one period at a time (Fama–MacBeth). Payoff used at date T: λ̂(k,T) = w · EWMA_h of λ(k,s) over periods s whose outcome ended before T + (1 − w) · prior of known sign. Only finished periods enter.",
      e4: "μ̂(i,T) = Σ_k λ̂(k,T) · z(i,k,T). Contribution of a group = sum over its signals. Last bar: calibrated estimate b_within · μ̂ (card 5).",
      e5: "y(i,t) − ȳ(t) = b_within · (μ̂(i,t) − μ̄(t)) + e(i,t), standard error of Driscoll–Kraay type (Newey–West lags on sums by date) {se}; calibrated estimate = b_within · μ̂. Tenths: stocks sorted by μ̂ on each date.",
      e6: "Q5 − Q1 = mean y of the top fifth − mean y of the bottom fifth − 0.4% × share of new names. 90% range: moving-block bootstrap, 2,000 draws, block = horizon.",
      pseudo: "2015–19: pseudo out of sample"
    },
    vi: {
      hz: "Tầm", ic: "Mức khớp thứ tự (IC)", wins: "Số kỳ thắng, sau phí", sp: "Nhóm đỉnh − nhóm đáy, sau phí (khoảng 90%)",
      ind: "Số kỳ độc lập", inf: "Ước lượng rộng hơn thực tế", ver: "Nhận định", month: "Tháng", quarter: "Quý", year: "Năm",
      v_signal: "Có tín hiệu", v_weak: "Tín hiệu yếu", v_none: "Chưa thấy khác biệt", v_reverse: "Ngược chiều", na: "không tính khoảng: dưới 5 kỳ độc lập",
      sbtake: "Mô hình {m}, đoạn kiểm định 2020–2022 (xếp theo ước lượng thô). {s}",
      sbsum: "{n} trên 3 tầm có tín hiệu theo quy tắc ghi trước khi kiểm định.",
      sbnote: "Quy tắc nhận định, ghi trước khi kiểm định: chưa thấy khác biệt khi |t| < 1 hoặc dưới 5 kỳ độc lập; tín hiệu yếu khi 1 ≤ t < 2 (hoặc t ≥ 2 nhưng dưới 10 kỳ độc lập); có tín hiệu khi t ≥ 2 và ít nhất 10 kỳ độc lập. t: chênh lệch nhóm đỉnh − nhóm đáy sau phí chia sai số chuẩn, Newey–West hoặc bootstrap khối, lấy số cho |t| nhỏ hơn; ngược chiều khi t ≤ −1 với ít nhất 5 kỳ độc lập. Kỳ độc lập: các ngày lập có khoảng kết quả không chồng nhau (cho phép 10%). Rộng hơn thực tế: 1 / b_within, số lần chênh lệch ước lượng giữa hai mã lớn hơn chênh lệch đã xảy ra trong cùng ngày. Phí: 0,4% mỗi vòng mua bán nhân tỷ lệ mã mới. 2020–2022 cũng dùng để chọn cấu hình, nên kết quả này lạc quan.",
      wins_v: "{w}/{n}", inf_v: "×{x}", inf_n: "hẹp hơn (×{x})",
      s1: "Dữ liệu", s2: "Tín hiệu", s3: "Phần bù (λ)", s4: "Ước lượng", s5: "Hiệu chỉnh", s6: "Kết quả",
      d1: "Dữ liệu giao dịch hằng ngày dùng để tính tín hiệu (không công bố); báo cáo tài chính quý từ 2018 chỉ được dùng từ phiên sau ngày công bố.",
      d2: "Mười sáu tín hiệu trong bốn nhóm mô tả mỗi mã ở mỗi ngày: đà giá, thanh khoản và rủi ro, dòng tiền nhà đầu tư, cơ bản.",
      d3: "Mỗi kỳ, hồi quy theo mặt cắt cho phần bù của từng tín hiệu; mô hình làm mượt theo thời gian và kéo về dấu đã định trước.",
      d4: "Ước lượng của một mã là tổng tín hiệu nhân phần bù. Ví dụ: mã xếp hạng 1 ở tầm quý.",
      d5: "Trong từng ngày, ước lượng được so với kết quả: độ dốc cho biết bao nhiêu phần chênh lệch ước lượng giữa hai mã đã thành hiện thực.",
      d6: "Mỗi kỳ, nhóm một phần năm cao nhất được so với nhóm thấp nhất sau phí; IC đo thứ tự khớp đến đâu, theo từng năm.",
      c1: "Thanh: tỷ lệ báo cáo năm {y} có từng khoản mục. Doanh thu có ở {a}–{b}% báo cáo năm {y0}–{y1}, vay ngắn hạn {c}–{d}%, chi phí lãi vay {e}–{f}%. Không có báo cáo trước {y0}.",
      c2: "Trong 2020–2022, nhóm {g} khớp với kết quả rõ nhất (IC {ic}); {k} trên {n} nhóm khác 0 rõ ràng.",
      c3: "{n} trên {m} phần bù khác 0 rõ ràng trong 2020–2022. Đổi dấu so với trước trong năm 2022: {f}.",
      c3n: "{n} trên {m} phần bù khác 0 rõ ràng trong 2020–2022; không phần bù nào đổi dấu năm 2022.",
      c4: "{s} ngày {d}: ước lượng thô tầm quý {mu} so với thị trường, {mc} sau hiệu chỉnh (×{b}, như hình mở đầu); nhóm cơ bản góp {f} điểm{k}.", ledby: ", lớn nhất là {k}",
      c5: "Phần chênh lệch đã thành hiện thực: {b} lần chênh lệch ước lượng; hình mở đầu nhân ước lượng với hệ số này.",
      c6: "{v}: nhóm đỉnh − nhóm đáy {q} mỗi kỳ sau phí, {n} kỳ độc lập. IC theo năm: 2020 {a}, 2021 {b}, 2022 {c}.",
      g_trend: "đà giá", g_liquidity: "thanh khoản, rủi ro", g_flows: "dòng tiền", g_fundamentals: "cơ bản", g_A: "giá trị (A)", g_B: "ngắn hạn (B)",
      base: "nền", missing: "thiếu dữ liệu", total: "ước lượng thô", calv: "đã hiệu chỉnh", rev: "doanh thu", std: "vay ngắn hạn", intx: "lãi vay",
      eq: "Cách tính",
      e1: "y(i,t) = lợi suất mã i − lợi suất thị trường, tính từ giá mở cửa phiên sau ngày t, trong tầm (21, 63 hoặc 252 phiên). Báo cáo được tính từ known_date = ngày muộn nhất trong ngày công bố, ngày tạo, ngày cập nhật + 1 phiên.",
      e2: "z(i,k,t): tín hiệu k của mã i, xếp hạng giữa các mã trong ngày t, quy về [−0,5; 0,5]. Khác 0 rõ ràng: |t| ≥ 2. Nhóm: đà giá (MOM, REV, MAX, LIMIT), thanh khoản và rủi ro (ILLIQ, SIZE, BETA), dòng tiền (FFLOW, ROOM, ROOMFULL, PROP), cơ bản (BM, EP, ROE, INV, ACC).",
      e3: "λ(k,t) từ hồi quy y lên z giữa các mã, từng kỳ một (Fama–MacBeth). Phần bù dùng ở ngày T: λ̂(k,T) = w · EWMA_h của λ(k,s) qua các kỳ s đã kết thúc trước T + (1 − w) · tiên nghiệm có dấu định trước. Chỉ kỳ đã kết thúc được dùng.",
      e4: "μ̂(i,T) = Σ_k λ̂(k,T) · z(i,k,T). Đóng góp của một nhóm = tổng các tín hiệu trong nhóm. Thanh cuối: ước lượng hiệu chỉnh b_within · μ̂ (thẻ 5).",
      e5: "y(i,t) − ȳ(t) = b_within · (μ̂(i,t) − μ̄(t)) + e(i,t), sai số chuẩn kiểu Driscoll–Kraay (độ trễ Newey–West trên tổng theo ngày) {se}; ước lượng hiệu chỉnh = b_within · μ̂. Nhóm mười phần trăm: xếp mã theo μ̂ trong từng ngày.",
      e6: "Q5 − Q1 = y trung bình nhóm đỉnh − y trung bình nhóm đáy − 0,4% × tỷ lệ mã mới. Khoảng 90%: bootstrap khối trượt, 2.000 lần, khối dài bằng tầm.",
      pseudo: "2015–19: giả ngoài mẫu"
    }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "–" : o[k]; }); };
  var pp = function (x, d) { return x == null ? "–" : VQ.pct(x, d == null ? 1 : d, true); };
  var num = function (x, d) { return x == null ? "–" : VQ.num(x, d); };
  var sgn = function (v, d) { var s = VQ.num(v, d); return v > 0 && s.replace(/[0.,]/g, "") ? "+" + s : s; };
  var GC = function (g) { return VQ.C.groups[g] || (g === "A" ? "#2a6fc0" : g === "B" ? "#d9632e" : VQ.C.muted); };
  var SB = null, DG = null, H = "month";
  var model = function () { return VQ.model ? VQ.model() : (VQ.st.m || "fm-0.9"); };
  function el(tag, cls, txt, parent) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; if (parent) parent.appendChild(e); return e; }

  /* ---------------------------------------------------------------- "Tin được đến đâu?" */
  var fSB = document.querySelector('[data-vq="sb"]');
  function drawSB() {
    if (!fSB || !SB) return;
    var m = SB.rows[model()] ? model() : "fm-0.9", R = SB.rows[m] || {}, box = fSB.querySelector(".vq-sb-t");
    box.textContent = "";
    var tb = el("table", "vq-table vq-sb"), hd = tb.createTHead().insertRow();
    [t("hz"), t("ic"), t("wins"), t("sp"), t("ind"), t("inf"), t("ver")].forEach(function (h) { el("th", null, h, hd).scope = "col"; });
    var body = tb.createTBody(), ns = 0;
    SB.horizons.forEach(function (hz) {
      var r = R[hz]; if (!r) return;
      if (r.verdict === "signal") ns++;
      var tr = body.insertRow();
      var th = el("th", null, t(hz), tr); th.scope = "row";
      [[num(r.ic, 3), 1], [fill(t("wins_v"), { w: r.wins, n: r.n }), 1], [pp(r.q5q1) + (r.n_ind < 5 ? " · " + t("na") : " (" + pp(r.lo90) + " … " + pp(r.hi90) + ")"), 1],
       [num(r.n_ind, 0), 1], [r.b_within > 0 ? fill(t(r.inflation < 1 ? "inf_n" : "inf_v"), { x: num(r.inflation, 1) }) : "–", 1], [t("v_" + r.verdict), 0]].forEach(function (c) {
        var td = tr.insertCell(); td.textContent = c[0]; if (c[1]) td.className = "num";
        if (!c[1]) { td.className = "vq-v vq-v-" + r.verdict; }
      });
    });
    var w = el("div", "vq-scroll", null, box); w.appendChild(tb);
    w.tabIndex = 0; w.setAttribute("role", "region"); w.setAttribute("aria-label", t("ver"));
    fSB.querySelector(".hs-take").textContent = fill(t("sbtake"), { m: VQ.modelName ? VQ.modelName(m) : m, s: fill(t("sbsum"), { n: ns }) });
    fSB.querySelector(".hs-note").textContent = t("sbnote");
  }

  /* ---------------------------------------------------------------- small figures */
  function svgIn(box, W, Hh) { return d3.select(box).append("svg").attr("width", W).attr("height", Hh).attr("aria-hidden", "true"); }
  function zeroLine(g, x1, x2, y) { g.append("line").attr("x1", x1).attr("x2", x2).attr("y1", y).attr("y2", y).attr("stroke", VQ.C.ink).attr("stroke-width", 1); }
  /* horizontal bars: rows [[label, value, colour, hollow]] */
  function hbars(box, rows, W, fmt) {
    var rh = 20, lw = Math.min(118, W * 0.42), Hh = rows.length * rh + 6, s = svgIn(box, W, Hh);
    var e = d3.max(rows, function (r) { return Math.abs(r[1] || 0); }) || 1, x = d3.scaleLinear().domain([-e, e]).range([lw, W - 44]);
    rows.forEach(function (r, i) {
      var y = 3 + i * rh, v = r[1] || 0;
      s.append("text").attr("x", lw - 6).attr("y", y + rh / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", 11).attr("fill", VQ.C.ink).text(r[0]);
      s.append("rect").attr("x", Math.min(x(0), x(v))).attr("y", y + 4).attr("width", Math.max(1, Math.abs(x(v) - x(0)))).attr("height", rh - 8)
        .attr("fill", r[3] ? "none" : r[2]).attr("stroke", r[2]).attr("stroke-width", r[3] ? 1.5 : 0);
      s.append("text").attr("x", v >= 0 ? Math.max(x(v), x(0)) + 4 : x(0) + 4).attr("y", y + rh / 2).attr("dominant-baseline", "middle").attr("font-size", 10).attr("fill", VQ.C.muted).text(fmt(r[1]));
    });
    s.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 2).attr("y2", Hh - 2).attr("stroke", VQ.C.ink);
  }
  /* columns by year: rows [[year, value]], pseudo years lighter */
  function vbars(box, rows, W, until) {
    var Hh = 120, m = { l: 34, r: 4, t: 8, b: 18 }, s = svgIn(box, W, Hh);
    var e = Math.max(0.05, d3.max(rows, function (r) { return Math.abs(r[1] || 0); })), y = d3.scaleLinear().domain([-e, e]).range([Hh - m.b, m.t]);
    var x = d3.scaleBand().domain(rows.map(function (r) { return r[0]; })).range([m.l, W - m.r]).padding(0.2);
    rows.forEach(function (r) {
      if (r[1] == null) return;
      var c = r[1] >= 0 ? VQ.C.up : VQ.C.down;
      s.append("rect").attr("x", x(r[0])).attr("width", x.bandwidth()).attr("y", Math.min(y(0), y(r[1]))).attr("height", Math.max(1, Math.abs(y(r[1]) - y(0))))
        .attr("fill", c).attr("opacity", r[0] <= until ? 0.45 : 1);
      s.append("text").attr("x", x(r[0]) + x.bandwidth() / 2).attr("y", Hh - 4).attr("text-anchor", "middle").attr("font-size", 10).attr("fill", VQ.C.muted).text("’" + String(r[0]).slice(2));
    });
    zeroLine(s, m.l, W - m.r, y(0));
    [e, -e].forEach(function (v) { s.append("text").attr("x", m.l - 4).attr("y", y(v) + 4).attr("text-anchor", "end").attr("font-size", 10).attr("fill", VQ.C.muted).text(num(v, 2)); });
  }
  /* waterfall of contributions (shares) ending in the estimate */
  function waterfall(box, w, W) {
    var parts = w.parts.filter(function (p) { return p[1] != null; }), acc = 0, steps = [];
    parts.forEach(function (p) { steps.push([p[0], acc, acc + p[1]]); acc += p[1]; });
    steps.push(["total", 0, w.mu]);
    if (w.mu_cal != null) steps.push(["calv", 0, w.mu_cal]);
    var rh = 20, lw = Math.min(118, W * 0.42), Hh = steps.length * rh + 6, s = svgIn(box, W, Hh);
    var lo = d3.min(steps, function (d) { return Math.min(d[1], d[2]); }), hi = d3.max(steps, function (d) { return Math.max(d[1], d[2]); });
    var x = d3.scaleLinear().domain([Math.min(0, lo), Math.max(0, hi)]).nice().range([lw, W - 48]);
    steps.forEach(function (d, i) {
      var y = 3 + i * rh, g = d[0], c = g === "total" ? VQ.C.ink : g === "calv" ? VQ.C.up : (VQ.C.groups[g] || VQ.C.muted);
      s.append("text").attr("x", lw - 6).attr("y", y + rh / 2).attr("text-anchor", "end").attr("dominant-baseline", "middle").attr("font-size", 11).attr("fill", VQ.C.ink)
        .text(g === "total" || g === "calv" || g === "base" || g === "missing" ? t(g) : t("g_" + g));
      s.append("rect").attr("x", x(Math.min(d[1], d[2]))).attr("y", y + 4).attr("width", Math.max(1, Math.abs(x(d[2]) - x(d[1])))).attr("height", rh - 8).attr("fill", c);
      s.append("text").attr("x", x(Math.max(d[1], d[2])) + 4).attr("y", y + rh / 2).attr("dominant-baseline", "middle").attr("font-size", 10).attr("fill", VQ.C.muted)
        .text(g === "total" || g === "calv" ? pp(d[2], 1) : sgn((d[2] - d[1]) * 100, 1));
    });
    s.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 2).attr("y2", Hh - 2).attr("stroke", VQ.C.ink);
  }
  /* tenths: estimate (grey) and outcome with 90% range, both relative to the mean of the ten groups */
  VQ.dec10 = function (box, rows, W, Hh, opt) {
    opt = opt || {};
    var mp = d3.mean(rows, function (r) { return r[1]; }), my = d3.mean(rows, function (r) { return r[2]; });
    var P = rows.map(function (r) { return { d: r[0], p: r[1] - mp, y: r[2] - my, lo: r[3] - my, hi: r[4] - my, b: r[5] }; });
    var ext = d3.max(P, function (r) { return Math.max(Math.abs(r.p), Math.abs(r.lo), Math.abs(r.hi)); }), e = ext <= 0.05 ? 0.05 : Math.ceil(ext * 20) / 20;
    var m = { l: 40, r: 8, t: 8, b: opt.mini ? 18 : 30 }, s = svgIn(box, W, Hh);
    var x = d3.scalePoint().domain(d3.range(1, 11)).range([m.l + 8, W - m.r - 8]), y = d3.scaleLinear().domain([-e, e]).range([Hh - m.b, m.t]);
    y.ticks(opt.mini ? 2 : 4).forEach(function (v) {
      s.append("line").attr("x1", m.l).attr("x2", W - m.r).attr("y1", y(v)).attr("y2", y(v)).attr("stroke", v === 0 ? VQ.C.ink : VQ.C.rule);
      s.append("text").attr("x", m.l - 4).attr("y", y(v) + 4).attr("text-anchor", "end").attr("font-size", 10).attr("fill", VQ.C.muted).text(VQ.pct(v, 0, true));
    });
    P.forEach(function (r) {
      s.append("line").attr("x1", x(r.d)).attr("x2", x(r.d)).attr("y1", y(r.lo)).attr("y2", y(r.hi)).attr("stroke", r.y >= 0 ? VQ.C.up : VQ.C.down).attr("stroke-width", 2).attr("opacity", 0.5);
      s.append("circle").attr("cx", x(r.d)).attr("cy", y(r.y)).attr("r", opt.mini ? 3 : 4.5).attr("fill", r.y >= 0 ? VQ.C.up : VQ.C.down);
      s.append("rect").attr("x", x(r.d) - 4).attr("y", y(r.p) - 1).attr("width", 8).attr("height", 2).attr("fill", VQ.C.ink);
      s.append("text").attr("x", x(r.d)).attr("y", Hh - m.b + 13).attr("text-anchor", "middle").attr("font-size", 10).attr("fill", VQ.C.muted).text(r.d);
    });
    return { e: e, P: P };
  };

  /* ---------------------------------------------------------------- cards */
  var fST = document.querySelector('[data-vq="steps"]');
  function card(ol, k, verdict, eq, drawFig) {
    var li = el("li", "vq-card", null, ol);
    el("h3", "vq-card-h", (k) + ". " + t("s" + k), li);
    el("p", "vq-card-d", t("d" + k), li);
    var fig = el("div", "vq-card-f", null, li);
    el("p", "vq-card-v", verdict, li);
    var det = el("details", "vq-methods vq-card-e", null, li);
    el("summary", null, t("eq"), det);
    el("p", "vq-eq", eq, det);
    return { fig: fig, draw: drawFig };
  }
  function drawST() {
    if (!fST || !SB || !DG) return;
    var ol = fST.querySelector(".vq-steps"); ol.textContent = "";
    var m = "fm-0.9", r = (SB.rows[m] || {})[H] || {}, cards = [];
    var cv = DG.coverage || [], mm = function (i) { var v = cv.map(function (c) { return c[i]; }); return [Math.round(d3.min(v) * 100), Math.round(d3.max(v) * 100)]; };
    var a = mm(2), b = mm(3), c = mm(4);
    cards.push(card(ol, 1, fill(t("c1"), { y: (cv[cv.length - 1] || [""])[0], y0: (cv[0] || [""])[0], y1: (cv[cv.length - 1] || [""])[0], a: a[0], b: a[1], c: b[0], d: b[1], e: c[0], f: c[1] }), t("e1"), function (box, W) {
      var last = cv[cv.length - 1] || [0, 0, 0, 0, 0];
      hbars(box, [[t("rev"), last[2], VQ.C.ink], [t("std"), last[3], VQ.C.ink], [t("intx"), last[4], VQ.C.ink]], W, function (v) { return VQ.num(v * 100, 0) + "%"; });
    }));
    var gv = ((DG.group_valid || {})[m] || {})[H] || [], best = gv.slice().sort(function (p, q) { return q[1] - p[1]; })[0] || [];
    cards.push(card(ol, 2, fill(t("c2"), { g: best[0] ? t("g_" + best[0]) : "–", ic: num(best[1], 3), n: gv.length, k: gv.filter(function (g) { return Math.abs(g[2]) >= 2; }).length }), t("e2"), function (box, W) {
      hbars(box, gv.map(function (g) { return [t("g_" + g[0]), g[1], GC(g[0])]; }), W, function (v) { return num(v, 3); });
    }));
    var sg = (DG.signals || {})[H] || [], fl = sg.filter(function (s) { return s.flip22; }).map(function (s) { return s.k; });
    var n2 = sg.filter(function (s) { return Math.abs(s.t_va || 0) >= 2; }).length;
    cards.push(card(ol, 3, fill(t(fl.length ? "c3" : "c3n"), { n: n2, m: sg.length, f: fl.join(", ") }), t("e3"), function (box, W) {
      hbars(box, sg.map(function (s) { return [s.k, s.t_va, GC(s.g), s.flip22]; }), W, function (v) { return "t " + num(v, 1); });
    }));
    var w = DG.waterfall;
    if (w) {
      var fu = (w.parts.filter(function (p) { return p[0] === "fundamentals"; })[0] || [])[1];
      var fs = sg.filter(function (x) { return x.g === "fundamentals"; }).map(function (x) { return x.k; }), kf = (w.k || []).filter(function (x) { return fs.indexOf(x[0]) >= 0; })[0];
      cards.push(card(ol, 4, fill(t("c4"), { s: w.s, d: VQ.date(w.date), mu: pp(w.mu, 1), mc: w.mu_cal == null ? "–" : pp(w.mu_cal, 1), b: num(w.b_within, 2),
        f: fu == null ? "–" : sgn(fu * 100, 1), k: kf ? fill(t("ledby"), { k: kf[0] }) : "" }), t("e4"), function (box, W) { waterfall(box, w, W); }));
    }
    var dc = (((DG.deciles || {})[m] || {})[H]) || [];
    cards.push(card(ol, 5, fill(t("c5"), { b: num(r.b_within, 2) }), fill(t("e5"), { se: num(r.b_se, 2) }), function (box, W) { if (dc.length) VQ.dec10(box, dc, W, 130, { mini: true }); }));
    var fm = ((DG.failmap || {})[m] || {})[H] || { rows: [] }, iy = function (y) { var q = fm.rows.filter(function (x) { return x[0] === y; })[0]; return q ? num(q[1], 3) : "–"; };
    cards.push(card(ol, 6, fill(t("c6"), { v: t("v_" + r.verdict), q: pp(r.q5q1, 1), n: r.n_ind, a: iy(2020), b: iy(2021), c: iy(2022) }), t("e6"), function (box, W) {
      vbars(box, fm.rows.map(function (x) { return [x[0], x[1]]; }), W, DG.pseudo_until);
      el("p", "small vq-card-n", t("pseudo"), box);
    }));
    cards.forEach(function (cd) { var W = Math.max(220, Math.floor(cd.fig.getBoundingClientRect().width)); cd.draw(cd.fig, W); });
  }
  function drawAll() {
    drawSB();
    if (fST) {
      var bar = fST.querySelector(".vq-st-hz");
      if (bar && VQ.pills) VQ.pills(bar, H, function (h) { H = h; VQ.set({ h: h }); drawST(); }, VQ.HZ);
      drawST();
    }
  }
  function init() {
    Promise.all([VQ.load("data/scoreboard.json"), VQ.load("data/diag.json")]).then(function (r) {
      SB = r[0]; DG = r[1]; H = VQ.HZ.indexOf(VQ.st.h) >= 0 ? VQ.st.h : "month";
      VQ.dg = DG; VQ.sb = SB;
      var go = function () { drawAll(); };
      if (fST) VQ.lazy(fST, go); else go();
      if (fSB) VQ.lazy(fSB, drawSB);
      VQ.onLang(drawAll);
      VQ.on("state", function (e) {
        if (e.changed.indexOf("m") >= 0) drawSB();
        if (e.changed.indexOf("h") >= 0 && VQ.HZ.indexOf(VQ.st.h) >= 0 && VQ.st.h !== H) { H = VQ.st.h; drawAll(); }
      });
      var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(drawAll, 150); });
    }).catch(function (e) { [fSB, fST].forEach(function (f) { if (f) VQ.fail(f, e); }); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
