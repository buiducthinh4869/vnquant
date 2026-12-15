"""v5 (docs/PLAN_v5.md, giai đoạn 2): scoreboard.json (Tin được đến đâu?) và diag.json (bản đồ thất bại, các bước của mô hình).

Đọc results/v5/diag_*.csv (python -m vnq.v5.diag) và các file site/data vừa ghi (forecasts_*.json, posterior.json).
Gọi cuối `python -m vnq publish`; chạy riêng: `python -m vnq publish --v5-only` (ghi lại top_bottom.json và hai file này).
Chỉ số suy ra (IC, chênh lệch, tỷ lệ, hệ số); không có giá hay khối lượng.

Hiệu chỉnh hiển thị (Spec, mục Hiển thị): μ̂ đã hiệu chỉnh = b_within · μ̂, b_within từ hồi quy y lên μ̂ thô có hiệu ứng cố định
theo ngày trên 2020–2022 (diag_scoreboard.csv). Trang đang hiện fm-0.9 dưới dạng mu_cal = b_gộp · μ̂ (b_gộp trong
forecasts_{hz}.json → calib.slope), nên hệ số nhân cho giá trị trên trang là b_within / b_gộp; struct-1.0 hiện μ̂ thô nên hệ số là b_within.
"""
from __future__ import annotations

import json
import math

import pandas as pd

from .config import RESULTS, SITE_DATA, now_vn

V5 = RESULTS / "v5"
HZS = ("month", "quarter", "year")
MODELS = ("fm-0.9", "struct-1.0")
GROUP_ORDER = {"fm-0.9": ["trend", "liquidity", "flows", "fundamentals"], "struct-1.0": ["A", "B"]}
RULE = {"none": "|t| < 1 or fewer than 5 independent periods", "weak": "1 ≤ t < 2 (or t ≥ 2 with fewer than 10 independent periods)", "reverse": "t ≤ −1 with at least 5 independent periods",
        "signal": "t ≥ 2 and at least 10 independent periods", "t": "Q5−Q1 after costs / standard error (Newey–West or block bootstrap, the smaller |t|)"}


def _f(x, d=4):
    if x is None:
        return None
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, d)


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(V5 / name, dtype={"key": str})


def _json(name: str) -> dict:
    p = SITE_DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def scoreboard() -> dict:
    sb = _read("diag_scoreboard.csv")
    rg = _read("diag_rankgroups.csv")
    dc = _read("diag_deciles.csv")
    rows, calib, raw, beat = {}, {}, {}, {}
    for m in MODELS:
        rows[m], calib[m], raw[m], beat[m] = {}, {}, {}, {}
        for hz in HZS:
            r = sb[(sb.model == m) & (sb.horizon == hz)]
            if r.empty:
                continue
            r = r.iloc[0]
            rows[m][hz] = {"ic": _f(r.ic), "ic_t": _f(r.ic_t, 2), "wins": int(r.n_wins), "n": int(r.n_spread_periods),
                           "q5q1": _f(r.q5q1_net), "lo90": _f(r.q5q1_net_lo90), "hi90": _f(r.q5q1_net_hi90),
                           "t": _f(r.q5q1_net_t_boot, 2), "t_nw": _f(r.q5q1_net_t_nw, 2), "t_rule": _f(r.t_rule, 2), "n_ind": int(r.n_independent),
                           "b_within": _f(r.b_within, 3), "b_se": _f(r.b_within_se, 3), "b_pooled": _f(r.b_pooled, 3),
                           "inflation": _f(r.inflation, 2), "verdict": r.verdict,
                           "ic_y": [_f(r.ic_2020), _f(r.ic_2021), _f(r.ic_2022)]}
            bw = float(r.b_within)
            if m == "fm-0.9":
                slope = (_json(f"forecasts_{hz}.json").get("calib") or {}).get("slope")
                ok = slope is not None and slope > 0   # hệ số gộp không dương: không hiệu chỉnh, trang ẩn nút
                calib[m][hz] = _f(bw / slope, 4) if ok else None
                raw[m][hz] = _f(1 / slope, 4) if ok else None   # trang hiện b_gộp·μ̂; thô = chia lại
            else:
                calib[m][hz] = _f(bw, 4)
                raw[m][hz] = 1.0
            g = rg[(rg.model == m) & (rg.horizon == hz) & (rg.segment == "valid")].set_index("group")
            d = dc[(dc.model == m) & (dc.horizon == hz) & (dc.segment == "valid")].sort_values("decile")
            beat[m][hz] = {"top5": _f(g.loc["top5", "beat"], 3) if "top5" in g.index else None,
                           "bottom5": _f(g.loc["bottom5", "beat"], 3) if "bottom5" in g.index else None,
                           "dec": [_f(v, 3) for v in d["beat"]],
                           "n_dates": int(g["n_dates"].max()) if len(g) else 0}
    return {"generated_at": now_vn().isoformat(timespec="seconds"), "segment": ["2020-01-01", "2022-12-31"],
            "horizons": list(HZS), "models": list(MODELS), "rule": RULE, "rows": rows, "calib": calib, "raw": raw, "beat": beat,
            "note": "Rank by raw estimate; Q5−Q1 after a 0.4% round-trip cost times the share of new names; 90% range from a "
                    "moving-block bootstrap (2,000 draws, block = horizon); independent periods allow 10% overlap."}


def _sector_names() -> dict:
    sc = _json("screener.json")
    return {k: [v.get("en", k), v.get("vi", k)] for k, v in (sc.get("sectors") or {}).items()}


def waterfall() -> dict | None:
    """Ví dụ xuyên suốt: mã hạng 1 của fm-0.9 tầm quý; đóng góp theo nhóm tín hiệu từ λ·z đến μ̂ thô, rồi μ̂ đã hiệu chỉnh
    b_within · μ̂ (cùng con số mặc định của hình mở đầu). forecasts_quarter.json lưu số đã nhân hệ số gộp: chia lại."""
    fq = _json("forecasts_quarter.json")
    slope = (fq.get("calib") or {}).get("slope")
    if not fq.get("all") or not slope or slope <= 0:
        return None
    sb = _read("diag_scoreboard.csv")
    bw = sb[(sb.model == "fm-0.9") & (sb.horizon == "quarter")]["b_within"]
    bw = float(bw.iloc[0]) if len(bw) else None
    r = max(fq["all"], key=lambda x: x["mu"])
    top = (fq.get("top") or [{}])[0]
    raw = lambda v: None if v is None else _f(v / slope, 5)
    mu = r["mu"] / slope
    return {"model": "fm-0.9", "hz": "quarter", "date": fq.get("forecast_date"), "s": r["s"],
            "n_vi": top.get("name_vi") if top.get("symbol") == r["s"] else None,
            "n_en": top.get("name_en") if top.get("symbol") == r["s"] else None,
            "parts": [[k, raw(r["g"].get(k))] for k in ("base", "trend", "liquidity", "flows", "fundamentals", "missing")],
            "mu": _f(mu, 5), "b_within": _f(bw, 3), "mu_cal": _f(bw * mu, 5) if bw is not None else None,
            "k": [[a, raw(b)] for a, b in r.get("k", [])]}


def posterior_steps() -> dict:
    """Prior → hậu nghiệm cuối 2022 của κ và β (struct-1.0, bản kiểm định), mỗi tầm."""
    pv = RESULTS / "v3" / "posterior_v1.json"
    pp = RESULTS / "v3" / "posterior_path.csv"
    if not pv.exists() or not pp.exists():
        return {}
    pj = json.loads(pv.read_text(encoding="utf-8"))
    path = pd.read_csv(pp, parse_dates=["date"])
    out = {}
    for hz in HZS:
        p = pj.get(hz)
        if not p:
            continue
        nm = p["names"]
        v = path[(path.horizon == hz) & (path.run == "validation") & (path.date <= "2022-12-31")].sort_values("date")
        last = v.iloc[-1]
        o = {"as_of": str(last.date.date()), "v1_prior": {}}
        for par in ("kappa", "beta"):
            if par not in nm:
                continue
            j = nm.index(par)
            o[par] = {"prior": [_f(p["validation_prior_mean"][j], 5), _f(p["validation_prior_sd"][j], 5)],
                      "post": [_f(last[f"{par}_mean"], 5), _f(last[f"{par}_sd"], 5)],
                      "p_pos": _f(last[f"p_{par}_pos"], 3)}
            o["v1_prior"][par] = [_f(p["prior_mean"][j], 5), _f(p["prior_sd"][j], 5)]
        out[hz] = o
    return out


def coverage() -> list:
    """Tỷ lệ báo cáo năm có doanh thu, vay ngắn hạn, chi phí lãi vay (results/v5/inventory_coverage.csv, giai đoạn 0)."""
    p = V5 / "inventory_coverage.csv"
    if not p.exists():
        return []
    c = pd.read_csv(p)
    c = c[(c.kind == "annual") & (c.year <= 2025)]
    return [[int(r.year), int(r.n_reports), _f(r.rev, 3), _f(r.st_debt, 3), _f(r.int_exp, 3)] for r in c.itertuples()]


def diag() -> dict:
    sl = _read("diag_slices.csv")
    names = _sector_names()
    years = list(range(2015, 2023))
    fail, sectors, states, gval = {}, {}, {}, {}
    for m in MODELS:
        fail[m], sectors[m], states[m], gval[m] = {}, {}, {}, {}
        for hz in HZS:
            s = sl[(sl.model == m) & (sl.horizon == hz)]
            yr = s[s.slice == "year"].set_index("key")
            rows = []
            for y in years:
                ky = str(y)
                if ky not in yr.index:
                    continue
                rows.append([y, _f(yr.loc[ky, "ic"]), _f(yr.loc[ky, "q5q1_net"]), _f(yr.loc[ky, "win_share"], 3)])
            gy = _read("diag_group_year.csv")
            gy = gy[(gy.model == m) & (gy.horizon == hz)]
            gm = {(int(a), b): _f(c) for a, b, c in zip(gy.year, gy.group, gy.ic)}
            fail[m][hz] = {"groups": GROUP_ORDER[m], "rows": rows,
                           "group_ic": [[y] + [gm.get((y, g)) for g in GROUP_ORDER[m]] for y in years if any((y, g) in gm for g in GROUP_ORDER[m])]}
            sec = []
            sv, s22 = s[s.slice == "sector:valid"].set_index("key"), s[s.slice == "sector:2022"].set_index("key")
            for k in sv.index:
                nn = names.get(k, [k, k])
                sec.append([k, nn[0], nn[1], _f(sv.loc[k, "ic"]), _f(s22.loc[k, "ic"]) if k in s22.index else None, int(sv.loc[k, "n_dates"])])
            sectors[m][hz] = sorted(sec, key=lambda x: -(x[3] if x[3] is not None else -9))
            st = {}
            for kind in ("state_sigma:valid", "state_trend:valid", "size:valid", "y_sector_demeaned:valid", "y_sector_demeaned:2022", "size:2022"):
                q = s[s.slice == kind]
                st[kind] = [[k, _f(a), _f(b, 2), int(n)] for k, a, b, n in zip(q.key, q.ic, q.ic_t, q.n_dates)]
            states[m][hz] = st
            q = s[s.slice == "group:valid"].set_index("key")
            gval[m][hz] = [[g, _f(q.loc[g, "ic"]), _f(q.loc[g, "ic_t"], 2)] for g in GROUP_ORDER[m] if g in q.index]
    dc = _read("diag_deciles.csv")
    deciles = {m: {hz: [[int(r.decile), _f(r.pred, 5), _f(r.y, 5), _f(r.y_lo90, 5), _f(r.y_hi90, 5), _f(r.beat, 3)]
                        for r in dc[(dc.model == m) & (dc.horizon == hz) & (dc.segment == "valid")].sort_values("decile").itertuples()]
                   for hz in HZS} for m in MODELS}
    sg = _read("diag_signals.csv")
    yc = [c for c in sg.columns if c.startswith("lam_20")]
    signals = {hz: [{"k": r["feature"], "g": r["group"], "sign": int(r["prior_sign"]), "lam_tr": _f(r["lam_train"], 5),
                     "t_tr": _f(r["t_train"], 2), "lam_va": _f(r["lam_valid"], 5), "t_va": _f(r["t_valid"], 2),
                     "flip22": bool(r["flip_2022"]), "by_year": {c[4:]: _f(r[c], 5) for c in yc}}
                    for _, r in sg[sg.horizon == hz].iterrows()] for hz in HZS}
    ab = _read("diag_ablation.csv")
    ablation = {hz: [[r.model, r.dropped, _f(r.ic_valid), _f(r.t, 2), _f(r.ic_2020), _f(r.ic_2021), _f(r.ic_2022)]
                     for r in ab[ab.horizon == hz].itertuples()] for hz in HZS}
    de = _read("diag_decomp.csv")
    decomp = {m: {hz: [[r.year, _f(r.common, 3), _f(r.sector, 3), _f(r.event, 3), _f(r.rest, 3)]
                       for r in de[(de.model == m) & (de.horizon == hz)].itertuples()] for hz in HZS} for m in MODELS}
    co = pd.read_csv(V5 / "diag_model_corr.csv", dtype={"year": str})
    corr = {hz: [[r.year, _f(r.rank_corr, 3)] for r in co[co.horizon == hz].itertuples()] for hz in HZS}
    return {"generated_at": now_vn().isoformat(timespec="seconds"), "years": years, "pseudo_until": 2019,
            "failmap": fail, "group_valid": gval, "coverage": coverage(), "sectors": sectors, "states": states, "deciles": deciles, "signals": signals,
            "ablation": ablation, "decomp": decomp, "corr": corr, "posterior": posterior_steps(), "waterfall": waterfall()}


def publish_v5(data_dir=SITE_DATA) -> dict:
    if not (V5 / "diag_scoreboard.csv").exists():
        print("publish v5: chưa có results/v5/diag_scoreboard.csv (chạy python -m vnq.v5.diag)")
        return {}
    sb, dg = scoreboard(), diag()
    for name, obj in (("scoreboard.json", sb), ("diag.json", dg)):
        (data_dir / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    print("publish v5: scoreboard.json, diag.json")
    return {"scoreboard": True}
