/* vnquant v3: opening screen (three numbers + small error chart) and section 1, the dot chart of the highest and lowest
   ranked stocks per horizon and model (forecasts_v3.json). Colour follows the horizon's layer-2 gate; grey when not passed. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { scored: "periods scored", spread: "top minus bottom basket so far", nodue: "no period due yet", pk: "chance the value signal pays at the month horizon",
          pkn: "P(κ month > 0), model v1.0", launch: "first official basket planned for {d}",
          m_fm: "fm-0.9 (benchmark)", m_st: "struct-1.0 (new)", model: "Model",
          take: "At the {h} horizon, {m} ranks {a} highest ({x}) and {b} lowest ({y}).",
          zero: "The 80% range of every stock shown contains zero: a single stock's outcome varies far more than the estimates differ.",
          pnote: "P(beat) can be below 50% for a positive estimate: the estimate is a mean, and returns over the market are skewed, with a few large gains, so the typical outcome is below the mean.",
          pkno: "below the 90% threshold: not yet clear",
          some: "{n} of the {k} stocks shown have an 80% range that excludes zero.",
          grey: "Grey: at this horizon the model has not passed its test yet.",
          why: "The page opens on {m}: in 2020–2022 the new model v1.0 ranked stocks less well than the benchmark at every horizon (validation table in section 6).",
          top: "Highest", bot: "Lowest", p: "P(beat)", est: "Estimate", rng: "80% range", rank: "Rank {r} of {n}",
          week: "Week", month: "Month", quarter: "Quarter", year: "Year", cost: "A weekly round trip costs about 0.4%; most weekly estimates are smaller than that." },
    vi: { scored: "kỳ đã chấm", spread: "rổ đỉnh trừ rổ đáy đến nay", nodue: "chưa có kỳ đến hạn", pk: "xác suất tín hiệu giá trị có phần bù ở tầm tháng",
          pkn: "P(κ tháng > 0), mô hình v1.0", launch: "rổ chính thức đầu tiên dự kiến ngày {d}",
          m_fm: "fm-0.9 (đối chứng)", m_st: "struct-1.0 (mới)", model: "Mô hình",
          take: "Ở tầm {h}, {m} xếp {a} cao nhất ({x}) và {b} thấp nhất ({y}).",
          zero: "Khoảng 80% của mọi mã trong hình đều chứa 0: kết quả của từng mã dao động lớn hơn nhiều so với chênh lệch giữa các ước lượng.",
          pnote: "P(vượt) có thể dưới 50% dù ước lượng dương: ước lượng là trung bình, còn lợi suất vượt thị trường bị lệch, có một số mức tăng lớn, nên kết quả điển hình thấp hơn trung bình.",
          pkno: "dưới ngưỡng 90%: chưa rõ",
          some: "{n} trong {k} mã trong hình có khoảng 80% không chứa 0.",
          grey: "Màu xám: ở tầm này mô hình chưa qua phép thử.",
          why: "Trang mở với {m}: trên 2020–2022, mô hình mới v1.0 xếp thứ tự kém hơn mô hình đối chứng ở mọi tầm (bảng kiểm định ở mục 6).",
          top: "Cao nhất", bot: "Thấp nhất", p: "P(vượt)", est: "Ước lượng", rng: "Khoảng 80%", rank: "Hạng {r} trên {n}",
          week: "Tuần", month: "Tháng", quarter: "Quý", year: "Năm", cost: "Một vòng mua bán trong tuần tốn khoảng 0,4%; phần lớn ước lượng tầm tuần nhỏ hơn mức đó." }
  };
  var t = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var K = 12;               /* rows per side */
  var D = {}, cur = { h: "month" };

  VQ.model = function () { return VQ.st.m || (D.fc && D.fc.default_model) || "fm-0.9"; };
  VQ.modelName = function (m) { return t(m === "fm-0.9" ? "m_fm" : "m_st"); };
  VQ.modelPills = function (box, onPick) {
    box.textContent = "";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", t("model"));
    VQ.MODELS.forEach(function (m) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "hs-pill"; b.setAttribute("aria-pressed", String(m === VQ.model()));
      b.textContent = VQ.modelName(m);
      b.addEventListener("click", function () { onPick(m); });
      box.appendChild(b);
    });
  };

  /* ---------------------------------------------------------------- opening screen */
  function hero() {
    var box = document.querySelector(".vq-hero-nums");
    if (!box) return;
    var L = D.ledger || {}, mo = (L.models || {})[VQ.model()] || {}, off = mo.official || {};
    var due = 0;
    (L.compare || []).forEach(function (r) { if (r.group === "official" && r.horizon === "month" && r.model_id === VQ.model()) due += r.due || 0; });
    var cum = off.cumulative || [], sp = cum.length ? cum[cum.length - 1][3] / 100 - 1 : null;
    var pk = D.post && D.post.v1 && D.post.v1.month && D.post.v1.month.kappa ? D.post.v1.month.kappa[2] : null;
    var items = [
      [VQ.num(due, 0), t("scored"), due ? "" : (L.launch_planned ? fill(t("launch"), { d: VQ.date(L.launch_planned) }) : "")],
      [sp == null || !due ? "–" : VQ.pct(sp, 1), t("spread"), sp == null || !due ? t("nodue") : ""],
      [pk == null ? "–" : VQ.num(pk * 100, 0) + "%", t("pk"), t("pkn") + (pk != null && pk < 0.9 ? "; " + t("pkno") : "")]];
    box.textContent = "";
    items.forEach(function (it) {
      var d = document.createElement("div"); d.className = "vq-big";
      var n = document.createElement("span"); n.className = "vq-big-n"; n.textContent = it[0];
      var l = document.createElement("span"); l.className = "vq-big-l"; l.textContent = it[1];
      d.appendChild(n); d.appendChild(l);
      if (it[2]) { var s = document.createElement("span"); s.className = "vq-big-s"; s.textContent = it[2]; d.appendChild(s); }
      box.appendChild(d);
    });
  }

  /* ---------------------------------------------------------------- section 1 */
  var fig = document.querySelector('[data-vq="dots"]');
  function draw(ms) {
    if (!fig || !D.fc) return;
    var m = VQ.model(), hz = cur.h, F = (D.fc.models[m] || {})[hz];
    var plot = fig.querySelector(".hs-plot"), take = fig.querySelector(".hs-take"), note = fig.querySelector(".hs-note");
    VQ.pills(fig.querySelector(".vq-hz4"), hz, function (h) { cur.h = h; if (h !== "week") VQ.set({ h: h }); draw(500); }, VQ.HZ4);
    VQ.modelPills(fig.querySelector(".vq-mp"), function (mm) { VQ.set({ m: mm }); });
    if (!F) { plot.textContent = ""; take.textContent = ""; return; }
    var rows = F.rows, n = rows.length, sel = rows.slice(0, K).concat(rows.slice(Math.max(K, n - K)));
    var W = VQ.width(plot), narrow = W < 560, lw = 64, pw = 70, rh = VQ.rowH(narrow ? 30 : 22), gap = 26, top = 44;
    var H = sel.length * rh + gap + top + 12;
    var lo = d3.min(sel, function (r) { return r[3]; }), hi = d3.max(sel, function (r) { return r[4]; });
    var x = d3.scaleLinear().domain([Math.min(lo, -0.01), Math.max(hi, 0.01)]).nice().range([lw, W - pw - 8]);
    var y = function (i) { return top + i * rh + (i >= K ? gap : 0) + rh / 2; };
    var col = function (r) { return F.gate ? (r[2] >= 0 ? VQ.C.up : VQ.C.down) : VQ.C.none; };
    var svg = d3.select(plot).selectAll("svg").data([0]).join("svg").attr("width", W).attr("height", H)
      .attr("role", "img");
    var tk = VQ.pctTicks(x, narrow ? 4 : 6);
    var ax = svg.selectAll("g.ax").data([0]).join("g").attr("class", "ax");
    ax.selectAll("line").data(tk.ticks).join("line").attr("x1", x).attr("x2", x).attr("y1", 18).attr("y2", H - 8)
      .attr("stroke", function (v) { return v === 0 ? VQ.C.muted : VQ.C.rule; });
    ax.selectAll("text").data(tk.ticks).join("text").attr("x", x).attr("y", 12).attr("text-anchor", "middle")
      .attr("class", "hs-tick").text(tk.fmt);
    var hd = svg.selectAll("text.vq-side").data([[t("top"), top - 8], [t("bot"), y(K) - rh / 2 - 8]]).join("text")
      .attr("class", "vq-side hs-tick").attr("x", 0).attr("y", function (d) { return d[1]; }).text(function (d) { return d[0]; });
    hd.raise();
    var dur = VQ.reduced() ? 0 : (ms || 0);
    var g = svg.selectAll("g.row").data(sel.map(function (r, i) { return { r: r, i: i }; }), function (d) { return d.r[0]; })
      .join(function (en) {
        var e = en.append("g").attr("class", "row").attr("tabindex", 0).style("cursor", "pointer")
          .attr("transform", function (d) { return "translate(0," + y(d.i) + ")"; }).style("opacity", 0);
        e.append("rect").attr("class", "hit").attr("x", 0).attr("y", -rh / 2).attr("height", rh).attr("fill", "transparent");
        e.append("line").attr("class", "rng").attr("stroke-width", 2);
        e.append("circle").attr("r", 4.5);
        e.append("text").attr("class", "sym hs-tick").attr("x", 0).attr("dy", "0.32em");
        e.append("text").attr("class", "pb hs-tick").attr("text-anchor", "end").attr("dy", "0.32em");
        return e;
      }, function (u) { return u; }, function (ex) { ex.transition().duration(dur / 2).style("opacity", 0).remove(); });
    g.select("rect.hit").attr("width", W - 4);
    g.select("text.sym").text(function (d) { return d.r[0]; });
    g.transition().duration(dur).style("opacity", 1).attr("transform", function (d) { return "translate(0," + y(d.i) + ")"; });
    g.select("line.rng").transition().duration(dur).attr("x1", function (d) { return x(d.r[3]); }).attr("x2", function (d) { return x(d.r[4]); })
      .attr("stroke", function (d) { return col(d.r); }).attr("stroke-opacity", 0.45);
    g.select("circle").transition().duration(dur).attr("cx", function (d) { return x(d.r[2]); }).attr("fill", function (d) { return col(d.r); });
    g.select("text.pb").attr("x", W - 4).text(function (d) { return d.r[5] == null ? "–" : VQ.num(d.r[5] * 100, 0) + "%"; });
    g.on("mouseenter focus", function (ev, d) {
      VQ.hoverStock(d.r[0]);
      VQ.tip(ev, d.r[0], [[t("est"), VQ.pct(d.r[2], 1)], [t("rng"), VQ.pct(d.r[3], 1) + " … " + VQ.pct(d.r[4], 1)],
                          [t("p"), d.r[5] == null ? "–" : VQ.num(d.r[5] * 100, 0) + "%"], ["", fill(t("rank"), { r: d.r[1], n: n })]]);
    }).on("mouseleave blur", function () { VQ.hoverStock(""); VQ.untip(); })
      .on("click", function (ev, d) { VQ.goStock(d.r[0]); })
      .on("keydown", function (ev, d) { if (ev.key === "Enter") VQ.goStock(d.r[0]); });
    svg.selectAll("text.phead").data([t("p")]).join("text").attr("class", "phead hs-tick").attr("x", W - 4).attr("y", top - 8)
      .attr("text-anchor", "end").text(function (d) { return d; });
    var a = sel[0], b = sel[sel.length - 1];
    var excl = sel.filter(function (r) { return r[3] > 0 || r[4] < 0; }).length;
    take.textContent = fill(t("take"), { h: t(hz).toLowerCase(), m: VQ.modelName(m), a: a[0], x: VQ.pct(a[2], 1), b: b[0], y: VQ.pct(b[2], 1) }) + " " +
      (excl ? fill(t("some"), { n: excl, k: sel.length }) : t("zero"));
    svg.attr("aria-label", take.textContent);
    var notes = [];
    if (!F.gate) notes.push(t("grey"));
    if (hz === "week") notes.push(t("cost"));
    notes.push(t("pnote"));
    if (!VQ.st.m && D.fc.default_model === "fm-0.9") notes.push(fill(t("why"), { m: VQ.modelName("fm-0.9") }));
    note.textContent = notes.join(" ");
  }
  VQ.on("hover-stock", function (d) {
    d3.selectAll('[data-vq="dots"] g.row').classed("vq-hl", function (e) { return e.r[0] === d.s; });
  });

  function init() {
    Promise.all([VQ.load("data/forecasts_v3.json"), VQ.load("data/ledger.json").catch(function () { return {}; }),
                 VQ.load("data/posterior.json").catch(function () { return null; })]).then(function (r) {
      D.fc = r[0]; D.ledger = r[1]; D.post = r[2];
      hero(); draw(0);
      cur.h = VQ.st.h;
      VQ.on("state", function (e) {
        if (e.changed.indexOf("h") >= 0 && cur.h !== VQ.st.h) { cur.h = VQ.st.h; draw(500); }
        if (e.changed.indexOf("m") >= 0) { hero(); draw(500); }
      });
      VQ.onLang(function () { hero(); draw(0); });
      var rt; window.addEventListener("resize", function () { clearTimeout(rt); rt = setTimeout(function () { draw(0); }, 150); });
    }).catch(function (e) { if (fig) VQ.fail(fig, e); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
