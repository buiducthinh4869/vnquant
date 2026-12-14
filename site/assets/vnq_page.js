/* vnquant one-page atlas: the sticky bar (.at-bar) and the page-wide pieces.
   Bar: horizon pills, forecast date, stock search with suggestions (.at-combo, as the storm atlas), sector select.
   It writes VQ.st through VQ.set (hash #h=month&s=HPG&sec=Banks) and redraws on the "state" event.
   Also: facts line, the old pages' redirect target (#go=stock | mech | track | about), the About details. */
(function () {
  "use strict";
  var VQ = window.VQ;
  var TX = {
    en: { hz: "Horizon", fdate: "Forecast of {d}", data: "data to {d}", q: "Stock", qph: "Find a stock: code or name",
          sec: "Sector", all: "All sectors", none: "No listed stock matches.", unranked: "not ranked",
          facts: "{n} stocks ranked · {m} listed stocks with a profile · data to {d}",
          status: "Model version {v} · data to {d} · grade: {g} · failure criteria: {h}", hok: "none violated", hwarn: "warning on {l}",
          hbad: "violated: {l}", hnone: "not enough data yet", trialv: "{v} (trial before launch)",
          runfail: "The data of {d} are not fully updated: step {l} failed." },
    vi: { hz: "Tầm dự báo", fdate: "Dự báo ngày {d}", data: "dữ liệu đến {d}", q: "Mã", qph: "Tìm mã: mã hoặc tên",
          sec: "Ngành", all: "Mọi ngành", none: "Không có mã niêm yết nào khớp.", unranked: "chưa xếp hạng",
          facts: "{n} mã được xếp hạng · {m} mã niêm yết có hồ sơ · dữ liệu đến {d}",
          status: "Phiên bản mô hình {v} · dữ liệu đến {d} · mức tin cậy: {g} · tiêu chí thất bại: {h}", hok: "không tiêu chí nào vi phạm", hwarn: "cảnh báo ở {l}",
          hbad: "vi phạm: {l}", hnone: "chưa đủ dữ liệu", trialv: "{v} (bản thử trước ra mắt)",
          runfail: "Dữ liệu ngày {d} chưa cập nhật đủ vì bước {l} bị lỗi." }
  };
  var tx = function (k) { return VQ.tx(TX, k); };
  var fill = function (s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k] == null ? "" : o[k]; }); };
  var bar = document.querySelector(".vq-bar");
  if (!bar) return;
  var pills = bar.querySelector(".vq-hz"), fdate = bar.querySelector(".vq-fdate"), q = bar.querySelector("#vq-q"),
    sugg = bar.querySelector("#vq-sugg"), sel = bar.querySelector("#vq-sec");
  var D = { fc: {}, scr: null, meta: null, list: [] };

  function drawBar() {
    VQ.pills(pills, VQ.st.h, function (h) { VQ.set({ h: h }); });
    pills.setAttribute("aria-label", tx("hz"));
    var f = D.fc[VQ.st.h];
    fdate.textContent = f ? fill(tx("fdate"), { d: VQ.date(f.forecast_date) }) + " · " + fill(tx("data"), { d: VQ.date(f.data_date) }) : "";
    q.placeholder = tx("qph");
    if (document.activeElement !== q) q.value = VQ.st.s || "";
    bar.querySelector('label[for="vq-q"]').textContent = tx("q");
    bar.querySelector('label[for="vq-sec"]').textContent = tx("sec");
    sel.textContent = "";
    var o = document.createElement("option"); o.value = ""; o.textContent = tx("all"); sel.appendChild(o);
    Object.keys(VQ.SECTORS).map(function (c) { return [c, VQ.secName(c)]; })
      .sort(function (a, b) { return a[1].localeCompare(b[1], VQ.lang()); })
      .forEach(function (p) { var e = document.createElement("option"); e.value = p[0]; e.textContent = p[1]; sel.appendChild(e); });
    sel.value = VQ.st.sec || "";
    var fx = document.querySelector(".hs-facts");
    var stl = document.querySelector(".vq-status");
    if (stl && D.meta) {
      var cr = (D.led && D.led.official && D.led.official.criteria) || [];
      var bad = cr.filter(function (c) { return c.status === "violation"; }).map(function (c) { return "H" + c.id; });
      var warn = cr.filter(function (c) { return c.status === "warning"; }).map(function (c) { return "H" + c.id; });
      var known = cr.some(function (c) { return c.status !== "insufficient"; });
      var hs = bad.length ? fill(tx("hbad"), { l: bad.join(", ") }) : warn.length ? fill(tx("hwarn"), { l: warn.join(", ") }) : known ? tx("hok") : tx("hnone");
      var v = D.meta.model_version || "–";
      stl.textContent = fill(tx("status"), { v: /dev|-/.test(v) ? fill(tx("trialv"), { v: v }) : v, d: VQ.date(D.meta.data_date),
        g: VQ.HZ.map(function (h) { return VQ.t(h) + " " + ((D.fc[h] && D.fc[h].grade && D.fc[h].grade.grade) || "–"); }).join(", "), h: hs });
      var rf = D.run && D.run.failed && D.run.failed.length ? " " + fill(tx("runfail"), { d: VQ.date(D.run.date), l: D.run.failed.join(", ") }) : "";
      stl.textContent += rf;
      stl.classList.toggle("is-bad", bad.length > 0 || !!rf);
    }
    if (fx && D.meta) fx.textContent = fill(tx("facts"), { n: VQ.num(D.meta.universe_month), m: VQ.num(D.meta.n_screener), d: VQ.date(D.meta.data_date) });
  }
  sel.addEventListener("change", function () { VQ.set({ sec: sel.value }); });

  /* ---- stock search: code prefix first, then word starts of the name (both languages), at most 8 suggestions */
  var cur = -1, items = [];
  var fold = function (s) { return String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase(); };
  function match(v) {
    v = fold(v).trim();
    if (!v) return [];
    var a = [], b = [];
    D.list.forEach(function (r) {
      if (fold(r.s).indexOf(v) === 0) a.push(r);
      else if ((" " + r.k).indexOf(" " + v) >= 0) b.push(r);
    });
    a.sort(function (x, y) { return (x.rk == null) - (y.rk == null) || x.s.localeCompare(y.s); });
    return a.concat(b).slice(0, 8);
  }
  function close() { sugg.hidden = true; q.setAttribute("aria-expanded", "false"); q.removeAttribute("aria-activedescendant"); cur = -1; }
  function render() {
    sugg.textContent = "";
    items = match(q.value);
    if (!q.value.trim()) { close(); return; }
    if (!items.length) { var n = document.createElement("li"); n.className = "at-sugg-none"; n.textContent = tx("none"); sugg.appendChild(n); }
    items.forEach(function (r, i) {
      var li = document.createElement("li"), a = document.createElement("span"), k = document.createElement("span");
      li.id = "vq-sg" + i; li.setAttribute("role", "option"); li.setAttribute("aria-selected", String(i === cur));
      a.textContent = r.s + " · " + (VQ.lang() === "vi" ? r.nv || r.ne : r.ne || r.nv || "");
      k.className = "at-sugg-k"; k.textContent = r.rk ? "#" + r.rk : tx("unranked");
      li.appendChild(a); li.appendChild(k);
      li.addEventListener("pointerdown", function (e) { e.preventDefault(); pick(r.s); });
      sugg.appendChild(li);
    });
    sugg.hidden = false; q.setAttribute("aria-expanded", "true");
    if (cur >= 0) q.setAttribute("aria-activedescendant", "vq-sg" + cur);
  }
  function pick(s) { close(); q.value = s; q.blur(); VQ.goStock(s); }
  q.addEventListener("input", function () { cur = -1; render(); });
  q.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      if (!items.length) return;
      e.preventDefault(); cur = (cur + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length; render();
    } else if (e.key === "Enter") {
      e.preventDefault();
      var r = items[cur >= 0 ? cur : 0];
      if (r) pick(r.s);
    } else if (e.key === "Escape") { close(); }
  });
  q.addEventListener("blur", function () { setTimeout(close, 150); });

  /* ---- old pages land here with #go=<section>; About opens its details */
  function go() {
    var g = VQ.hash().go;
    if (!g) return;
    VQ.setHash({ go: "" });
    var id = { stock: "stock", mech: "mech", track: "track", about: "about", rank: "rank" }[g];
    var el = id && document.getElementById(id);
    if (g === "stock" && !el) { location.replace("stock.html" + (VQ.st.s ? "?s=" + encodeURIComponent(VQ.st.s) : "")); return; }
    if (!el) return;
    var fd = el.closest && el.closest("details"); if (fd) fd.open = true;
    if (id === "about") { var d = el.querySelector("details"); if (d) d.open = true; }
    setTimeout(function () { el.scrollIntoView({ block: "start" }); }, 60);
  }

  VQ.on("state", drawBar);
  VQ.onLang(drawBar);
  drawBar();
  go();
  Promise.all([VQ.load("data/meta.json"), VQ.load("data/screener.json")].concat(VQ.HZ.map(function (h) { return VQ.load("data/forecasts_" + h + ".json"); })))
    .then(function (r) {
      D.meta = r[0]; D.scr = r[1];
      VQ.load("data/ledger.json").then(function (l) { D.led = l; drawBar(); }).catch(function () {});
      VQ.load("data/run_status.json").then(function (x) { D.run = x; drawBar(); }).catch(function () {});
      VQ.HZ.forEach(function (h, i) { D.fc[h] = r[i + 2]; });
      var C = D.scr.columns, iS = C.indexOf("symbol"), iV = C.indexOf("name_vi"), iE = C.indexOf("name_en"), iR = C.indexOf("rank_month");
      D.list = D.scr.rows.map(function (x) { return { s: x[iS], nv: x[iV], ne: x[iE], rk: x[iR], k: fold((x[iV] || "") + " " + (x[iE] || "")) }; });
      if (!VQ.st.s) { var top = D.fc.month.all && D.fc.month.all[0]; if (top) VQ.set({ s: top.s }); }
      drawBar();
    }).catch(function (e) { if (window.console) console.warn(e); });
})();
