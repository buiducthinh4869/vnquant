"""Phần v3 của `python -m vnq publish` (docs/PLAN_v3.md, Bước 5). Chỉ số đã suy ra, không chuỗi giá, không giá bằng tiền.

forecasts_v3.json   hai mô hình × bốn tầm (tuần, tháng, quý, năm): mọi mã xếp hạng [mã, hạng, μ, lo80, hi80, P(vượt)],
                    cổng lớp 2 theo tầm, mô hình mặc định và lý do
model_compare.json  bảng so v1.0 với 0.9 trên 2020–2022 (results/v3/compare_v3.csv), chuỗi Q5−Q1 sau phí theo kỳ,
                    bảng so trong sổ ghi trực tiếp (ledger.json "compare")
posterior.json      đường hậu nghiệm κ_h, β_h (bản kiểm định), hậu nghiệm bản v1.0, ω_s theo ngành, kiểm định κ tăng theo tầm
icc.json            ICC tương đối (%) và lợi suất vượt thị trường 12 tháng sau (%, khi đã đến hạn), khung theo quý
miss.json           dự báo và thực tế tầm tháng 2020–2022 của hai mô hình, đường hồi quy cập nhật theo kỳ, phân rã sai lệch
calib_v3.json       hiệu chỉnh xác suất theo nhóm, tỷ lệ ngoài khoảng 80% theo kỳ
stock/{mã}.json     thêm khóa "v3": thứ hạng hai mô hình, ICC so với trung vị ngành, ROE và đường phai theo ω, đóng góp
                    khối A và B, dự báo trước đây so với thực tế
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from .config import PARQUET, RESULTS, SITE_DATA
from .model import lock

V3 = RESULTS / "v3"
HZS = ("week", "month", "quarter", "year")
GATE_P = 0.9


def _w(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def _f(x, d=4):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) or pd.isna(x) else round(float(x), d)


def _d(t):
    return f"{pd.Timestamp(t):%Y-%m-%d}"


def default_model(cmp: pd.DataFrame) -> tuple[str, dict]:
    """Điểm dừng của spec: nếu v1.0 có IC thấp hơn 0.9 ở mọi tầm thì mặc định 0.9."""
    lose = {}
    for hz, g in cmp.groupby("horizon"):
        n, o = g[g.model == "struct-1.0"], g[g.model == "fm-0.9"]
        if len(n) and len(o):
            lose[hz] = bool(n["ic_mean"].iloc[0] < o["ic_mean"].iloc[0])
    return ("fm-0.9" if lose and all(lose.values()) else "struct-1.0"), lose


def forecasts(H: dict, H_week: dict | None, post: dict, cmp: pd.DataFrame) -> dict:
    out = {}
    s1 = {}
    for hz in HZS:
        f = V3 / f"bayes_live_{hz}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f)
        T = d["date"].max()
        d = d[d["date"] == T].sort_values("mu", ascending=False, kind="mergesort")
        p = post.get(hz, {})
        pp = p.get("p_pos", {})
        c = cmp[(cmp.horizon == hz) & (cmp.model == "struct-1.0")]
        ps = float(c["p_slope_pos"].iloc[0]) if len(c) else float("nan")
        coef = max(pp.get("kappa", 0.0), pp.get("beta", 0.0))
        s1[hz] = {"date": _d(T), "n": len(d), "gate": bool(ps >= GATE_P and coef >= GATE_P),
                  "conf": {"p_kappa": _f(pp.get("kappa")), "p_beta": _f(pp.get("beta")), "p_slope": _f(ps)},
                  "rows": [[r.symbol, i, _f(r.mu), _f(r.lo80), _f(r.hi80), _f(r.p_beat, 3)] for i, r in enumerate(d.itertuples(), 1)]}
    out["struct-1.0"] = s1
    f0 = {}
    for hz, h in ({**({"week": H_week} if H_week else {}), **H}).items():
        cur = h["cur"]
        c = cmp[(cmp.horizon == hz) & (cmp.model == "fm-0.9")]
        f0[hz] = {"date": _d(h["T"]), "n": len(cur), "gate": h["grade"]["grade"] != "C",
                  "conf": {"grade": h["grade"]["grade"], "p_slope": _f(c["p_slope_pos"].iloc[0]) if len(c) else None},
                  "rows": [[r.symbol, int(r.rank), _f(r.mu_cal), _f(r.lo80), _f(r.hi80), _f(r.p_beat, 3)] for r in cur.itertuples()]}
    out["fm-0.9"] = f0
    return out


def spread_series(ev: pd.DataFrame, col: str, chains: int) -> list:
    """Q5−Q1 sau phí theo kỳ (như bayes.metrics)."""
    from .model.bayes import COST_RT
    ev = ev.dropna(subset=["exc_fwd", col])
    ev = ev.assign(q=ev.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)))
    dates = sorted(ev["date"].unique())
    mem = {(t, q): set(g["symbol"]) for (t, q), g in ev[ev["q"].isin([0, 4])].groupby(["date", "q"])}
    out = []
    for i, t in enumerate(dates):
        g = ev[ev["date"] == t]
        sp = g.loc[g["q"] == 4, "exc_fwd"].mean() - g.loc[g["q"] == 0, "exc_fwd"].mean()
        cost = sum(COST_RT * (1.0 if i < chains else len(mem.get((t, q), set()) - mem.get((dates[i - chains], q), set())) /
                              max(len(mem.get((t, q), set())), 1)) for q in (0, 4))
        out.append([_d(t), _f(sp - cost)])
    return out


def _ev(model: str, hz: str) -> pd.DataFrame | None:
    f = V3 / (f"bayes_oos_{hz}.parquet" if model == "struct-1.0" else f"fm09_oos_{hz}.parquet")
    if not f.exists():
        return None
    d = pd.read_parquet(f)
    d = d[(d["date"] >= lock.VALID_START) & (d["date"] <= lock.VALID_END)].dropna(subset=["exc_fwd"])
    d = d.assign(pred=d["mu"] if model == "struct-1.0" else d["mu_cal"])
    return d


def compare(cmp: pd.DataFrame, default: str, lose: dict, ledger: dict | None) -> dict:
    from .model.bayes import CHAINS
    rows = [{k: (_f(v) if isinstance(v, float) else v) for k, v in r.items()} for r in cmp.to_dict("records")]
    series = {}
    for m in ("struct-1.0", "fm-0.9"):
        series[m] = {}
        for hz in HZS:
            ev = _ev(m, hz)
            if ev is not None:
                series[m][hz] = spread_series(ev, "pred", CHAINS[hz])
    return {"default_model": default, "v1_loses_ic": lose, "rows": rows, "valid_spread": series,
            "ledger": (ledger or {}).get("compare", []),
            "note": "2020-2022 validation; survivorship bias before 2022; holdout 2023-2026 not opened"}


def posterior(post: dict) -> dict:
    pth = pd.read_csv(V3 / "posterior_path.csv", parse_dates=["date"])
    om = pd.read_csv(V3 / "omega.csv")
    hy = json.loads((V3 / "omega_hyper.json").read_text(encoding="utf-8"))
    path = {}
    for hz in HZS:
        g = pth[(pth.horizon == hz) & (pth.run == "validation")].sort_values("date")
        if hz == "week":
            g = g.groupby(g["date"].dt.to_period("M")).tail(1)
        path[hz] = [[_d(r.date), _f(getattr(r, "kappa_mean", np.nan), 5), _f(getattr(r, "kappa_sd", np.nan), 5),
                     _f(r.beta_mean, 5), _f(r.beta_sd, 5)] for r in g.itertuples()]
    v1 = {}
    for hz, p in post.items():
        nm = p["names"]
        v1[hz] = {n: [_f(p["mean"][j], 5), _f(math.sqrt(p["cov"][j][j]), 5), _f(p["p_pos"][n], 3)] for j, n in enumerate(nm)}
        v1[hz]["as_of"] = p.get("as_of")
    order = []
    for lo, hi in (("month", "quarter"), ("quarter", "year"), ("month", "year")):
        if lo in v1 and hi in v1 and "kappa" in v1[lo]:
            (m1, s1, _), (m2, s2, _) = v1[lo]["kappa"], v1[hi]["kappa"]
            order.append([lo, hi, _f(norm.cdf((m2 - m1) / math.sqrt(s1 ** 2 + s2 ** 2)), 3)])
    return {"path": path, "v1": v1, "kappa_order": order,
            "omega": [[str(r.sector).zfill(4), _f(r.omega_mean, 3), _f(r.omega_lo90, 3), _f(r.omega_hi90, 3),
                       None if pd.isna(r.n_pairs) else int(r.n_pairs)] for r in om.itertuples()],
            "omega_all": [_f(hy["omega"], 3), _f(hy["omega_lo90"], 3), _f(hy["omega_hi90"], 3)], "omega_cutoff": hy["cutoff"]}


def icc_frames(nm: pd.DataFrame) -> dict:
    m = pd.read_parquet(V3 / "icc_panel.parquet", columns=["date", "symbol", "sector", "icc_rel"]).dropna(subset=["icc_rel"])
    y = pd.read_parquet(PARQUET / "panel_year.parquet", columns=["date", "symbol", "exc_fwd"])
    m = m.merge(y, on=["date", "symbol"], how="left")
    dates = sorted(m["date"].unique())
    keep = [d for d in dates if pd.Timestamp(d).month in (3, 6, 9, 12)] + [dates[-1]]
    frames = []
    for d in sorted(set(keep)):
        g = m[m["date"] == d]
        frames.append({"date": _d(d), "rows": [[r.symbol, str(r.sector).zfill(4) if isinstance(r.sector, str) else None,
                                                _f(r.icc_rel * 100, 2), _f(r.exc_fwd * 100, 1)] for r in g.itertuples()]})
    ic = {}
    if (V3 / "blockA_ic.csv").exists():
        b = pd.read_csv(V3 / "blockA_ic.csv")
        for r in b[b["signal"] == "ICC_rel"].itertuples():
            ic[r.horizon] = [_f(r.ic_mean, 4), _f(r.t_nw, 2), int(r.n_periods), str(r.first)[:10], str(r.last)[:10]]
    return {"frames": frames, "ic": ic, "unit": "percent", "note": "y: excess return over 12 months after the date; null until due"}


def miss(sample_mod: int = 2) -> dict:
    """Tầm tháng, 2020–2022: chấm (kỳ, dự báo, thực tế) lấy mẫu 1/2 theo mã; hồi quy thực tế lên dự báo dùng mọi kỳ
    đến kỳ k, sai số chuẩn phân cụm theo kỳ; phân rã theo kỳ: (i) sai lệch chung của kỳ = (a_k + b_k·dự báo) − dự báo,
    (iii) riêng từng mã = thực tế − (a_k + b_k·dự báo); (ii) sự kiện và (iv) thực thi chỉ có ở sổ ghi trực tiếp."""
    out = {}
    for m in ("struct-1.0", "fm-0.9"):
        ev = _ev(m, "month")
        if ev is None:
            continue
        dates = sorted(ev["date"].unique())
        di = {d: i for i, d in enumerate(dates)}
        keep = ev[ev["symbol"].map(lambda s: sum(map(ord, s)) % sample_mod == 0)]
        pts = [[di[r.date], _f(r.pred * 100, 2), _f(r.exc_fwd * 100, 2)] for r in keep.itertuples()]
        fits, dec = [], []
        for k, d in enumerate(dates):
            h = ev[ev["date"] <= d]
            x, y = h["pred"].to_numpy(), h["exc_fwd"].to_numpy()
            X = np.column_stack([np.ones(len(x)), x])
            XtXi = np.linalg.pinv(X.T @ X)
            b = XtXi @ X.T @ y
            e = y - X @ b
            meat = np.zeros((2, 2))
            for _, gi in h.groupby("date").indices.items():
                s = X[gi].T @ e[gi]
                meat += np.outer(s, s)
            V = XtXi @ meat @ XtXi
            fits.append([_f(b[0] * 100, 3), _f(b[1], 3), _f(V[0, 0] * 1e4, 4), _f(V[0, 1] * 100, 4), _f(V[1, 1], 4)])
            g = ev[ev["date"] == d]
            bb = np.polyfit(g["pred"], g["exc_fwd"], 1) if g["pred"].std() > 0 else np.array([0.0, g["exc_fwd"].mean()])
            fit = bb[0] * g["pred"] + bb[1]
            dec.append([_d(d), _f(np.sqrt(((fit - g["pred"]) ** 2).mean()) * 100, 2), _f(np.sqrt(((g["exc_fwd"] - fit) ** 2).mean()) * 100, 2)])
        out[m] = {"dates": [_d(d) for d in dates], "points": pts, "fit": fits, "decomp": dec}
    return {"horizon": "month", "unit": "percent", "models": out,
            "note": "validation 2020-2022 (not frozen forecasts); live frozen forecasts are added as they come due"}


def calib() -> dict:
    out = {}
    for m in ("struct-1.0", "fm-0.9"):
        out[m] = {}
        for hz in HZS:
            ev = _ev(m, hz)
            if ev is None or "p_beat" not in ev:
                continue
            e = ev.dropna(subset=["p_beat", "lo80", "hi80"])
            b = np.minimum((e["p_beat"] * 10).astype(int), 9)
            rel = [[_f(g["p_beat"].mean(), 3), _f((g["exc_fwd"] > 0).mean(), 3), int(len(g))] for _, g in e.groupby(b)]
            outside = e.assign(o=(e["exc_fwd"] < e["lo80"]) | (e["exc_fwd"] > e["hi80"])).groupby("date")["o"].mean()
            out[m][hz] = {"reliability": rel, "outside80": [[_d(d), _f(v, 3)] for d, v in outside.items()],
                          "brier": _f(((e["p_beat"] - (e["exc_fwd"] > 0)) ** 2).mean(), 4)}
    return out


def stock_extra(nm: pd.DataFrame, fc: dict, post: dict) -> dict:
    """Khóa v3 cho từng mã."""
    out: dict[str, dict] = {}
    for mid, hzs in fc.items():
        for hz, f in hzs.items():
            for r in f["rows"]:
                out.setdefault(r[0], {"now": {}}).setdefault("now", {}).setdefault(mid, {})[hz] = [r[1], f["n"], *r[2:]]
    m = pd.read_parquet(V3 / "icc_panel.parquet")
    m = m[m["date"].dt.month.isin([3, 6, 9, 12]) | (m["date"] == m["date"].max())]
    secmed = m.groupby(["date", "sector"])["icc_rel"].median().rename("sec_med")
    m = m.join(secmed, on=["date", "sector"])
    for s, g in m.groupby("symbol"):
        o = out.setdefault(s, {})
        g = g.sort_values("date")
        o["icc"] = [[_d(r.date), _f(r.icc_rel * 100, 2), _f(r.sec_med * 100, 2)] for r in g.itertuples() if pd.notna(r.icc_rel)]
        last = g.dropna(subset=["ROE"]).tail(1)
        if len(last):
            r = last.iloc[0]
            w = min(max(float(r["omega_mean"]), 0.0), 0.94) if pd.notna(r["omega_mean"]) else None
            if w is not None and pd.notna(r["x"]):
                o["fade"] = {"date": _d(r["date"]), "omega": _f(r["omega_mean"], 3), "med": _f(r["med"] * 100, 2),
                             "path": [[k, _f((r["med"] + w ** k * r["x"]) * 100, 2)] for k in range(0, 6)]}
    q = pd.read_parquet(V3 / "icc_panel.parquet", columns=["symbol", "known_date", "ROE"]).dropna().drop_duplicates(["symbol", "known_date"])
    for s, g in q.groupby("symbol"):
        out.setdefault(s, {})["roe"] = [[_d(d), _f(v * 100, 2)] for d, v in zip(g["known_date"], g["ROE"])]
    # đóng góp A và B (tầm tháng): bản kiểm định đến 2022, bản v1.0 từ 2023
    pth = pd.read_csv(V3 / "posterior_path.csv", parse_dates=["date"])
    pth = pth[pth.horizon == "month"].set_index(["run", "date"])
    parts = []
    for f, run in ((V3 / "bayes_oos_month.parquet", "validation"), (V3 / "bayes_live_month.parquet", "v1.0")):
        if not f.exists():
            continue
        d = pd.read_parquet(f, columns=["date", "symbol", "mu", "z_icc", "miss", "z_B", "exc_fwd", "end_date"])
        if run == "validation":
            d = d[d["date"] < lock.HOLDOUT_START]
        th = pth.loc[run][["kappa_mean", "beta_mean", "d_miss_mean", "a_mean"]]
        d = d.join(th, on="date")
        d["A"], d["B"] = d["kappa_mean"] * d["z_icc"], d["beta_mean"] * d["z_B"]
        d["M"] = d["d_miss_mean"].fillna(0) * d["miss"]          # phần của biến chỉ báo thiếu ICC
        d["C"] = d["a_mean"]
        parts.append(d)
    if parts:
        d = pd.concat(parts)
        d = d[d["date"] >= "2019-01-01"]
        lim = lock.VALID_END
        for s, g in d.groupby("symbol"):
            o = out.setdefault(s, {})
            o["ab"] = [[_d(r.date), None if r.miss else _f(r.A * 100, 3), _f(r.B * 100, 3), _f(r.M * 100, 3), _f(r.C * 100, 3)] for r in g.itertuples()]
            o["past"] = [[_d(r.date), _f(r.mu * 100, 2), _f(r.exc_fwd * 100, 2) if (pd.notna(r.end_date) and r.end_date <= lim) else None]
                         for r in g.itertuples()]
    return out


def publish_v3(H: dict, nm: pd.DataFrame, cfg: dict, st: pd.DataFrame, data_date) -> dict:
    from . import publish as P
    if not (V3 / "compare_v3.csv").exists():
        print("v3: chưa có results/v3/compare_v3.csv; bỏ qua")
        return {}
    cmp = pd.read_csv(V3 / "compare_v3.csv")
    post = json.loads((V3 / "posterior_v1.json").read_text(encoding="utf-8"))
    default, lose = default_model(cmp)
    P.HZ["week"] = ("week", 4, 52)
    try:
        Hw = P.horizon("week", {**cfg, "week": cfg.get("week", P.DEFAULT["week"])}, nm, st)
    except Exception as e:  # tầm tuần của 0.9 không bắt buộc
        print("v3: tầm tuần của fm-0.9 lỗi:", e)
        Hw = None
    finally:
        P.HZ.pop("week", None)
    fc = forecasts(H, Hw, post, cmp)
    _w(SITE_DATA / "forecasts_v3.json", {"data_date": _d(data_date), "default_model": default, "v1_loses_ic": lose,
                                         "round_trip_cost": 0.004, "models": fc})
    lj = P.ROOT / "ledger" / "ledger.json"
    ledger = json.loads(lj.read_text(encoding="utf-8")) if lj.exists() else None
    _w(SITE_DATA / "model_compare.json", compare(cmp, default, lose, ledger))
    _w(SITE_DATA / "posterior.json", posterior(post))
    _w(SITE_DATA / "icc.json", icc_frames(nm))
    _w(SITE_DATA / "miss.json", miss())
    _w(SITE_DATA / "calib_v3.json", calib())
    extra = stock_extra(nm, fc, post)
    n = 0
    for f in (SITE_DATA / "stock").glob("*.json"):
        s = f.stem
        if s in extra:
            obj = json.loads(f.read_text(encoding="utf-8"))
            obj["v3"] = extra[s]
            _w(f, obj)
            n += 1
    print(f"publish v3: mặc định {default}; {n} trang mã có khóa v3")
    return {"default_model": default}
