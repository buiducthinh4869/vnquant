"""Giai đoạn 1 (PLAN_v5): bản đồ thất bại của fm-0.9 và struct-1.0.

Chạy: python -m vnq.v5.diag [--hz month,quarter,year] [--skip-ablation] [--no-log]; python -m vnq.v5.diag --post-only
(tính lại bảng điểm, lát cắt, kiểm tra từ results/v5/diag_ev_*.parquet, không chạy lại walk-forward).
Đầu ra: results/v5/diag_*.csv, results/v5/diag_scoreboard.json.

Mẫu: ngày lập 2015–2022 có lợi suất đã thực hiện với end_date <= 2022-12-31 (lock.check(False)).
2020–2022 là đoạn kiểm định; 2015–2019 là giả ngoài mẫu (λ và hậu nghiệm chỉ dùng kỳ đã kết thúc trước ngày lập,
nhưng cấu hình fm-0.9 (h, w) được chọn trên 2020–2022, tập tương tác chọn bằng t trên λ̂ 2010–2019 (nên 2015–2019
không hoàn toàn trước), và mẫu trước 2022 có thiên lệch sống sót).

Dự báo đánh giá ("pred"): fm-0.9 dùng mu (μ̂ thô, thứ tự xếp hạng), struct-1.0 dùng trung bình hậu nghiệm.
compare_v3 tính IC trên mu nhưng Q5−Q1 và dốc hiệu chỉnh trên mu_cal = b_gộp,cuộn · mu. Tầm tháng, b gộp cuộn âm ở
10 kỳ lập 01–10/2020 nên mu_cal đảo ngược thứ hạng ở các kỳ đó. replication() tái tạo đúng số của compare_v3 để đối chiếu.
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np
import pandas as pd
from scipy import stats as st

from ..config import PARQUET, RESULTS
from ..features import FEATURES
from ..model import lock
from ..model.bayes import CHAINS, COST_RT, LAGS
from ..model.calib import Calibrator
from ..model.fm import LambdaConfig, fama_macbeth, walk_forward
from ..model.stats import nw_tstat, rank_ic

OUT = RESULTS / "v5"
V3 = RESULTS / "v3"
HZS = ("month", "quarter", "year")
H_SESS = {"month": 21, "quarter": 63, "year": 252}
START = pd.Timestamp("2015-01-01")
GROUPS = {
    "trend": ["MOM", "REV", "MAX", "LIMIT"],
    "liquidity": ["ILLIQ", "SIZE", "BETA"],
    "flows": ["FFLOW", "ROOM", "ROOMFULL", "PROP"],
    "fundamentals": ["BM", "EP", "ROE", "INV", "ACC"],
}
N_BOOT = 2000
OVERLAP_TOL = 0.10
SEED = 20261215


# ------------------------------------------------------------------ dữ liệu
def sectors() -> pd.Series:
    ins = pd.read_parquet(PARQUET / "instruments.parquet", columns=["symbol", "icbCode2"])
    return ins.drop_duplicates("symbol").set_index("symbol")["icbCode2"].astype(str)


def fm_config(hz: str) -> LambdaConfig:
    from ..model.cli import best_lambda_config
    b = best_lambda_config(hz)
    return LambdaConfig(h=b["h"], w=b["w"], interact=b["interact"], min_periods=24)


def fm_walk(hz: str, features=FEATURES, lam: pd.DataFrame | None = None, panel: pd.DataFrame | None = None) -> pd.DataFrame:
    """Dự báo ngoài mẫu của fm-0.9 mọi ngày lập (đóng góp c_k theo đặc trưng), như bayes.old_model."""
    from ..model.cli import load_panel
    panel = load_panel(hz) if panel is None else panel
    panel = panel[panel["date"] >= pd.Timestamp("2010-01-01")]
    lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet") if lam is None else lam
    states = pd.read_parquet(PARQUET / "state.parquet")
    cfg = fm_config(hz)
    if features is not FEATURES:
        cfg.interact = {k: v for k, v in cfg.interact.items() if k in features}
    wf = walk_forward(panel, lam, cfg, list(features), states)
    return wf.merge(panel[["date", "symbol", "exc_fwd", "end_date"]], on=["date", "symbol"], how="left")


def calibrate_rolling(wf: pd.DataFrame, start=START) -> pd.DataFrame:
    out = []
    for t, g in wf[(wf["date"] >= start) & (wf["date"] <= lock.VALID_END)].groupby("date"):
        hist = wf[wf["end_date"] <= t]
        if hist["exc_fwd"].notna().sum() < 2000:
            continue
        out.append(Calibrator(hist).apply(g))
    return pd.concat(out, ignore_index=True)


def eval_frame(model: str, hz: str, wf: pd.DataFrame | None, sec: pd.Series, size: pd.DataFrame) -> pd.DataFrame:
    """Khung chung: date, symbol, pred, exc_fwd, end_date, chain, sector, size_q, comp_<nhóm>."""
    last_ok = lock.check(False)
    if model == "fm-0.9":
        ev = calibrate_rolling(wf)
        ev = ev.assign(pred=ev["mu"])          # xếp hạng theo mu (xem replication: mu_cal đảo hạng 01–10/2020)
        for g, ks in GROUPS.items():
            ev[f"comp_{g}"] = sum(ev.get(f"c_{k}", 0.0) for k in ks)
    else:
        ev = pd.read_parquet(V3 / f"bayes_oos_{hz}.parquet")
        ev = ev[(ev["date"] >= START) & (ev["date"] <= lock.VALID_END)].assign(pred=lambda x: x["mu"])
        pp = pd.read_csv(V3 / "posterior_path.csv", parse_dates=["date"])
        pp = pp[(pp["horizon"] == hz) & (pp["run"] == "validation")].set_index("date")
        k, dm, b = (ev["date"].map(pp[c]) for c in ("kappa_mean", "d_miss_mean", "beta_mean"))
        ev["comp_A"] = k * ev["z_icc"] + dm * ev["miss"]
        ev["comp_B"] = b * ev["z_B"]
    ev = ev[ev["end_date"] <= last_ok].dropna(subset=["exc_fwd", "pred"])
    kk = CHAINS[hz]
    ev["chain"] = ((ev["date"].dt.year * 12 + ev["date"].dt.month) % kk) if kk > 1 else 0
    ev["sector"] = ev["symbol"].map(sec).fillna("other")
    ev = ev.merge(size, on=["date", "symbol"], how="left")
    ev["year"] = ev["date"].dt.year
    ev["segment"] = np.where(ev["date"] >= lock.VALID_START, "valid", "pseudo")
    return ev.reset_index(drop=True)


def size_quintiles(hz: str) -> pd.DataFrame:
    from ..model.cli import load_panel
    p = load_panel(hz)[["date", "symbol", "raw_SIZE"]]
    r = p.groupby("date")["raw_SIZE"].rank(pct=True)
    return p.assign(size_q=np.minimum((r * 5).fillna(-1).astype(int), 4).where(r.notna()))[["date", "symbol", "size_q"]]


# ------------------------------------------------------------------ chỉ số
def ic_series(ev: pd.DataFrame, col="pred", y="exc_fwd", min_n=8) -> pd.Series:
    out = {}
    for t, g in ev.groupby("date"):
        if len(g) >= min_n and g[col].std() > 0:
            out[t] = rank_ic(g[col], g[y])
    return pd.Series(out, dtype=float).dropna()


def spread_frame(ev: pd.DataFrame, hz: str, col="pred") -> pd.DataFrame:
    """Q5−Q1 theo ngày lập, gộp và sau phí (phí vòng mua bán × tỷ lệ mã mới so với kỳ trước cùng chuỗi)."""
    ev = ev.assign(q=ev.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)))
    dates = sorted(ev["date"].unique())
    mem = {(t, q): set(g["symbol"]) for (t, q), g in ev[ev["q"].isin([0, 4])].groupby(["date", "q"])}
    k = CHAINS[hz]
    rows = []
    for i, t in enumerate(dates):
        g = ev[ev["date"] == t]
        sp = g.loc[g["q"] == 4, "exc_fwd"].mean() - g.loc[g["q"] == 0, "exc_fwd"].mean()
        cost = 0.0
        for q in (0, 4):
            cur = mem.get((t, q), set())
            prev = mem.get((dates[i - k], q)) if i >= k else None
            cost += COST_RT * (1.0 if prev is None else len(cur - prev) / max(len(cur), 1))
        rows.append({"date": t, "gross": sp, "net": sp - cost})
    return pd.DataFrame(rows).set_index("date")


def summ(x: pd.Series, hz: str) -> dict:
    """Trung bình và t Newey–West; t để trống khi chuỗi ngắn hơn 2·(trễ + 1) kỳ (t vô nghĩa, reviewer M3)."""
    m, t, n = nw_tstat(x, LAGS[hz])
    if n < 2 * (LAGS[hz] + 1):
        t = float("nan")
    return {"mean": m, "t": t, "n": n}


def nonoverlap_sets(dates: list, hz: str, sessions: pd.DatetimeIndex) -> list[list]:
    """Mỗi điểm xuất phát (chuỗi lệch pha) cho một dãy ngày lập không chồng lấn: ngày kế tiếp bắt đầu sau khi
    cửa sổ H phiên của ngày trước đã kết thúc, cho phép chồng tối đa 10% của H (tháng 2 phiên, quý 6, năm 25) vì ngày lập
    là cuối tháng còn tầm tính theo phiên (một tháng có 19–23 phiên)."""
    H = round(H_SESS[hz] * (1 - OVERLAP_TOL))
    pos = {d: sessions.searchsorted(d) for d in dates}
    out = []
    step = max(1, round(H_SESS[hz] / 21))
    for s0 in range(min(step, len(dates))):
        chosen, last_end = [], -1
        for d in dates[s0:]:
            if pos[d] >= last_end:
                chosen.append(d)
                last_end = pos[d] + H
        out.append(chosen)
    return out


def block_boot(x: np.ndarray, L: int, n_boot=N_BOOT, seed=SEED) -> np.ndarray:
    """Bootstrap khối chồng (moving block), khối dài L kỳ lập (L = H phiên / 21 phiên mỗi kỳ)."""
    rng = np.random.default_rng(seed)
    n = len(x)
    L = max(1, min(L, n))
    nb = math.ceil(n / L)
    starts = np.arange(n - L + 1)
    means = np.empty(n_boot)
    for b in range(n_boot):
        s = rng.choice(starts, nb)
        idx = (s[:, None] + np.arange(L)[None, :]).ravel()[:n]
        means[b] = x[idx].mean()
    return means


def within_slope(ev: pd.DataFrame, col="pred", lags: int = 0) -> dict:
    """b_within: hồi quy y lên dự báo có hiệu ứng cố định theo ngày (khử trung bình theo ngày). Sai số chuẩn
    Driscoll–Kraay: Newey–West với `lags` trễ trên tổng điểm theo ngày (các ngày lập có cửa sổ kết quả chồng nhau;
    lags = 0 là phân cụm theo ngày). b gộp: hồi quy không có hiệu ứng cố định."""
    x = (ev[col] - ev.groupby("date")[col].transform("mean")).to_numpy(float)
    y = (ev["exc_fwd"] - ev.groupby("date")["exc_fwd"].transform("mean")).to_numpy(float)
    sxx = x @ x
    b = float(x @ y / sxx)
    e = y - b * x
    sc = pd.Series(x * e).groupby(ev["date"].to_numpy()).sum().sort_index().to_numpy()
    G = len(sc)
    S = float(sc @ sc)
    for l in range(1, min(lags, G - 1) + 1):
        S += 2 * (1 - l / (lags + 1)) * float(sc[l:] @ sc[:-l])
    se = float(math.sqrt(max(S, 0.0)) / sxx * math.sqrt(G / max(G - 1, 1)))
    xp, yp = ev[col].to_numpy(float), ev["exc_fwd"].to_numpy(float)
    xc = xp - xp.mean()
    bp = float(xc @ (yp - yp.mean()) / (xc @ xc))
    return {"b_within": b, "b_within_se": se, "b_pooled": bp, "n_obs": len(ev), "n_dates": G}


def deciles(ev: pd.DataFrame, hz: str, col="pred") -> pd.DataFrame:
    """Mỗi ngày: thập phân vị dự báo; trung bình dự báo, trung bình y, tỷ lệ y > 0 theo nhóm; rồi trung bình theo ngày,
    khoảng tin cậy 90% từ t Newey–West trên chuỗi theo ngày."""
    r = ev.groupby("date")[col].rank(pct=True, method="first")
    d = ev.assign(dec=np.minimum((r * 10).astype(int), 9), beat=(ev["exc_fwd"] > 0).astype(float))
    per = d.groupby(["date", "dec"]).agg(pred=(col, "mean"), y=("exc_fwd", "mean"), beat=("beat", "mean")).reset_index()
    rows = []
    for k, g in per.groupby("dec"):
        my, ty, n = nw_tstat(g.set_index("date")["y"], LAGS[hz])
        se = abs(my / ty) if ty and np.isfinite(ty) and ty != 0 else float("nan")
        rows.append({"decile": int(k) + 1, "pred": g["pred"].mean(), "y": my, "y_lo90": my - 1.645 * se,
                     "y_hi90": my + 1.645 * se, "beat": g["beat"].mean(), "n_dates": n})
    return pd.DataFrame(rows)


def rank_groups(ev: pd.DataFrame, col="pred") -> pd.DataFrame:
    """Tỷ lệ vượt thị trường thực tế của 5 mã đầu, 5 mã cuối mỗi ngày lập, và trung bình lợi suất vượt."""
    rk = ev.groupby("date")[col].rank(ascending=False, method="first")
    n = ev.groupby("date")[col].transform("count")
    out = []
    for name, m in (("top5", rk <= 5), ("bottom5", rk > n - 5)):
        g = ev[m]
        out.append({"group": name, "beat": float((g["exc_fwd"] > 0).mean()), "y": float(g["exc_fwd"].mean()),
                    "n": int(len(g)), "n_dates": int(g["date"].nunique())})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ phân rã sai số
def event_excess(hz: str, syms: list, window: int = 3) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """Tổng lũy kế lợi suất vượt thị trường của các phiên trong ±window phiên quanh ngày công bố BCTC quý
    (publicDate_is: ngày công bố lần đầu, gần thời điểm thông tin ra hơn known_date). Ma trận ngày × mã."""
    p = pd.read_parquet(PARQUET / "prices_daily.parquet", columns=["date", "symbol", "ret"])
    p = p[p["symbol"].isin(syms)]
    R = p.pivot(index="date", columns="symbol", values="ret").sort_index()
    rm = pd.read_parquet(PARQUET / "market.parquet")
    rm = rm.set_index(rm.columns[-1])["r_m"] if "__index_level_0__" in rm.columns else rm["r_m"]
    rm.index = pd.to_datetime(rm.index)
    X = R.sub(rm.reindex(R.index), axis=0).fillna(0.0)
    sess = R.index
    fs = pd.read_parquet(PARQUET / "fs_quarterly_pit.parquet", columns=["symbol", "publicDate_is"])
    fs = fs[fs["symbol"].isin(syms)].dropna()
    fs["d"] = pd.to_datetime(fs["publicDate_is"]).dt.normalize()
    mask = np.zeros(X.shape, dtype=bool)
    col = {s: j for j, s in enumerate(X.columns)}
    for s, d in zip(fs["symbol"], fs["d"]):
        i = sess.searchsorted(d)
        if s in col and i < len(sess):
            mask[max(0, i - window): i + window + 1, col[s]] = True
    E = pd.DataFrame(np.where(mask, X.to_numpy(), 0.0), index=sess, columns=X.columns).cumsum()
    return E, sess


def decompose(ev: pd.DataFrame, hz: str, E: pd.DataFrame, sess: pd.DatetimeIndex) -> pd.DataFrame:
    """e = y − pred = chung (trung bình theo ngày) + ngành (trung bình theo ngày × ngành) + riêng.
    Riêng = sự kiện (phần lợi suất vượt rơi vào ±3 phiên quanh ngày công bố trong cửa sổ, trừ trung bình ngày × ngành)
    + phần còn lại. Báo tỷ trọng tổng bình phương; ba phần đầu trực giao, phần sự kiện và còn lại có hiệp phương sai nhỏ."""
    H = H_SESS[hz]
    e = ev["exc_fwd"] - ev["pred"]
    common = e.groupby(ev["date"]).transform("mean")
    sector = (e - common).groupby([ev["date"], ev["sector"]]).transform("mean")
    idio = e - common - sector
    i0 = sess.searchsorted(ev["date"].to_numpy())          # phiên lập t; cửa sổ t+1..t+H
    i1 = np.minimum(i0 + H, len(sess) - 1)
    cols = E.columns.get_indexer(ev["symbol"])
    Ev = E.to_numpy()
    ok = cols >= 0
    evx = np.zeros(len(ev))
    evx[ok] = Ev[i1[ok], cols[ok]] - Ev[i0[ok], cols[ok]]
    evx = pd.Series(evx, index=ev.index)
    evx = evx - evx.groupby([ev["date"], ev["sector"]]).transform("mean")
    rest = idio - evx
    d = pd.DataFrame({"year": ev["year"], "e": e, "common": common, "sector": sector, "event": evx, "rest": rest})
    rows = []
    for y, g in list(d.groupby("year")) + [("2020-2022", d[d["year"] >= 2020]), ("2015-2019", d[d["year"] < 2020])]:
        tot = (g["e"] ** 2).sum()
        rows.append({"year": str(y), **{c: float((g[c] ** 2).sum() / tot) for c in ("common", "sector", "event", "rest")},
                     "cross_event_rest": float(2 * (g["event"] * g["rest"]).sum() / tot),
                     # phần ròng (reviewer S1): event + nửa hiệp phương sai = Σ event·riêng / Σ e²; cộng với rest_net bằng phần riêng
                     "event_net": float(((g["event"] ** 2).sum() + (g["event"] * g["rest"]).sum()) / tot),
                     "rest_net": float(((g["rest"] ** 2).sum() + (g["event"] * g["rest"]).sum()) / tot),
                     "rms_e": float(np.sqrt((g["e"] ** 2).mean())),
                     "n": len(g)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ λ từng tín hiệu
def signal_table(hz: str) -> pd.DataFrame:
    from ..features import SPEC
    lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
    lam = lam[lam["end_date"] <= lock.VALID_END]
    rows = []
    for k in FEATURES:
        c = f"z_{k}"
        if c not in lam:
            continue
        x = lam[c].dropna()
        tr, va = x[x.index <= lock.TRAIN_END], x[x.index >= lock.VALID_START]
        mt, tt, nt = nw_tstat(tr, LAGS[hz])
        mv, tv, nv = nw_tstat(va, LAGS[hz])
        by = x[x.index >= START].groupby(x[x.index >= START].index.year).mean()
        sgn = SPEC[k][1]
        grp = next(g for g, ks in GROUPS.items() if k in ks)
        r = {"horizon": hz, "feature": k, "group": grp, "prior_sign": sgn, "lam_train": mt, "t_train": tt, "n_train": nt,
             "lam_valid": mv, "t_valid": tv, "n_valid": nv,
             "sign_ok_train": bool(np.sign(mt) == sgn) if sgn else None, "sign_ok_valid": bool(np.sign(mv) == sgn) if sgn else None}
        for y, v in by.items():
            r[f"lam_{y}"] = v
        ref = np.sign(mt)
        r["flip_2022"] = bool(ref != 0 and 2022 in by.index and np.sign(by[2022]) == -ref
                              and all(np.sign(by.get(y, ref)) == ref for y in (2020, 2021)))
        rows.append(r)
    return pd.DataFrame(rows)


def signal_ic_by_year(ev_panel: pd.DataFrame, hz: str) -> pd.DataFrame:
    """IC đơn biến của từng z_k (nhân dấu tiên nghiệm khi có) theo năm, 2015–2022."""
    from ..features import SPEC
    rows = []
    for k in FEATURES:
        c, m = f"z_{k}", f"miss_{k}"
        d = ev_panel if m not in ev_panel else ev_panel[ev_panel[m] < 0.5]
        ic = ic_series(d, c)
        s = SPEC[k][1] or 1
        for y, v in ic.groupby(ic.index.year):
            rows.append({"horizon": hz, "feature": k, "year": y, "ic_signed": s * v.mean(), "n": len(v)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ chạy
def log_trial(rec: dict):
    with (RESULTS / "experiments.jsonl").open("a", encoding="utf-8") as f:
        from ..config import now_vn
        f.write(json.dumps({"at": now_vn().isoformat(timespec="seconds"), **rec}, ensure_ascii=False, default=float) + "\n")


def by_slices(ev: pd.DataFrame, hz: str, model: str, states: pd.DataFrame, sig_med: float) -> pd.DataFrame:
    rows = []

    def add(kind, key, sub, col="pred", y="exc_fwd", spread=True):
        if sub.empty:
            return
        ic = ic_series(sub, col, y)
        s = summ(ic, hz)
        r = {"model": model, "horizon": hz, "slice": kind, "key": str(key), "ic": s["mean"], "ic_t": s["t"], "n_dates": s["n"]}
        if spread and sub.groupby("date").size().min() >= 10:
            sp = spread_frame(sub, hz, col)
            ss = summ(sp["net"], hz)
            r.update({"q5q1_net": ss["mean"], "q5q1_t": ss["t"], "win_share": float((sp["net"] > 0).mean())})
        rows.append(r)

    for seg in ("valid", "pseudo"):
        add("segment", seg, ev[ev["segment"] == seg])
    for y, g in ev.groupby("year"):
        add("year", y, g)
    v = ev[ev["segment"] == "valid"]
    comps = [c for c in ev.columns if c.startswith("comp_")]
    for seg, sub in (("valid", v), ("2022", v[v["year"] == 2022]), ("2020-2021", v[v["year"] < 2022]), ("pseudo", ev[ev["segment"] == "pseudo"])):
        for c in comps:
            add(f"group:{seg}", c[5:], sub, col=c, spread=False)
    for seg, sub in (("valid", v), ("2022", v[v["year"] == 2022])):
        for s, g in sub.groupby("sector"):
            if g.groupby("date").size().median() >= 8:
                add(f"sector:{seg}", s, g, spread=False)
        for q, g in sub.groupby("size_q"):
            add(f"size:{seg}", int(q) + 1, g, spread=False)
        dm = sub.assign(y_dm=sub["exc_fwd"] - sub.groupby(["date", "sector"])["exc_fwd"].transform("mean"))
        add(f"y_sector_demeaned:{seg}", "demeaned", dm, y="y_dm", spread=False)
        add(f"y_sector_demeaned:{seg}", "raw", sub, spread=False)
    stt = states.reindex(ev["date"].unique())
    for seg, sub in (("valid", v), ("all", ev)):
        hi = sub["date"].map(stt["sigma_z"] >= sig_med)
        add(f"state_sigma:{seg}", "high", sub[hi == True])   # noqa: E712
        add(f"state_sigma:{seg}", "low", sub[hi == False])   # noqa: E712
        tr = sub["date"].map(stt["trend"])
        add(f"state_trend:{seg}", "+1", sub[tr > 0])
        add(f"state_trend:{seg}", "-1", sub[tr < 0])
    return pd.DataFrame(rows)


def scoreboard_row(ev: pd.DataFrame, hz: str, model: str, sessions: pd.DatetimeIndex) -> dict:
    v = ev[ev["segment"] == "valid"]
    ic = ic_series(v)
    m_ic, t_ic, n_ic = nw_tstat(ic, LAGS[hz])
    ic_raw = None
    sp = spread_frame(v, hz)
    m_sp, t_sp, n_sp = nw_tstat(sp["net"], LAGS[hz])
    L = max(1, round(H_SESS[hz] / 21))
    bm = block_boot(sp["net"].to_numpy(), L)
    se_b = float(bm.std(ddof=1))
    sets = nonoverlap_sets(list(sp.index), hz, sessions)
    no_means = [float(sp.loc[s, "net"].mean()) for s in sets]
    n_ind = [len(s) for s in sets]
    ws = within_slope(v, lags=LAGS[hz])
    return {"model": model, "horizon": hz, "ic": m_ic, "ic_t": t_ic, "n_periods": n_ic,
            "q5q1_net": m_sp, "q5q1_net_t_nw": t_sp, "q5q1_net_lo90": float(np.quantile(bm, 0.05)),
            "q5q1_net_hi90": float(np.quantile(bm, 0.95)), "q5q1_net_se_boot": se_b,
            "q5q1_net_t_boot": m_sp / se_b if se_b > 0 else float("nan"), "block_len_periods": L,
            "n_wins": int((sp["net"] > 0).sum()), "n_spread_periods": int(len(sp)),
            "n_independent": int(min(n_ind)), "n_independent_max": int(max(n_ind)),
            "q5q1_net_nonoverlap": float(np.mean(no_means)), "q5q1_net_nonoverlap_by_start": no_means,
            **ws, "inflation": 1 / ws["b_within"] if ws["b_within"] > 0 else float("nan"),
            "ic_2020": ic[ic.index.year == 2020].mean(), "ic_2021": ic[ic.index.year == 2021].mean(),
            "ic_2022": ic[ic.index.year == 2022].mean()}


def replication(ev: pd.DataFrame, hz: str, model: str) -> dict:
    """Số của compare_v3 theo đúng định nghĩa cũ: IC trên mu, Q5−Q1 sau phí và dốc trên mu_cal (fm-0.9)."""
    v = ev[ev["segment"] == "valid"]
    col = "mu_cal" if model == "fm-0.9" else "pred"
    ic = summ(ic_series(v, "pred"), hz)
    sp = summ(spread_frame(v, hz, col)["net"], hz)
    ws = within_slope(v, col)
    rev = 0
    if model == "fm-0.9":
        rev = int(v.groupby("date").apply(lambda g: np.corrcoef(g["mu"], g["mu_cal"])[0, 1] < 0 if g["mu"].std() > 0 else False,
                                          include_groups=False).sum())
    return {"model": model, "horizon": hz, "ic": ic["mean"], "ic_t": ic["t"], "q5q1_net": sp["mean"], "q5q1_net_t": sp["t"],
            "b_pooled": ws["b_pooled"], "b_within": ws["b_within"], "n_dates_rank_reversed": rev}


def rule_t(t_nw: float, t_boot: float) -> float:
    """t dùng cho quy tắc: t Newey–West hay t bootstrap khối, lấy số có trị tuyệt đối nhỏ hơn (thận trọng; QUESTIONS_v5 Q1)."""
    ts = [x for x in (t_nw, t_boot) if x is not None and np.isfinite(x)]
    return min(ts, key=abs) if ts else float("nan")


def verdict(t: float, n_ind: int) -> str:
    """Quy tắc ghi trước (PLAN_v5 giai đoạn 2). t ≥ 2 nhưng dưới 10 kỳ độc lập: xếp Tín hiệu yếu.
    t ≤ −1 với đủ kỳ độc lập: "reverse" (ngược chiều); PLAN_v5 chưa nói, ghi QUESTIONS_v5 Q1."""
    if not np.isfinite(t) or abs(t) < 1 or n_ind < 5:
        return "none"
    if t <= -1:
        return "reverse"
    if t >= 2 and n_ind >= 10:
        return "signal"
    return "weak"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hz", default=",".join(HZS))
    ap.add_argument("--skip-ablation", action="store_true")
    ap.add_argument("--no-log", action="store_true", help="không ghi experiments.jsonl (các lần bỏ nhóm đã ghi ở lần chạy đầu)")
    a = ap.parse_args(argv)
    hzs = [h for h in a.hz.split(",") if h]
    OUT.mkdir(parents=True, exist_ok=True)
    sec = sectors()
    states = pd.read_parquet(PARQUET / "state.parquet")
    states.index = pd.to_datetime(states.index)
    sig_med = float(states.loc[states.index <= lock.TRAIN_END, "sigma_z"].median())
    sessions = pd.DatetimeIndex(pd.read_parquet(PARQUET / "calendar.parquet")["date"]).sort_values()
    from ..model.cli import load_panel
    slices, sb, decs, rgs, decomp, sigs, sic, corr, abl, chk, rep = [], [], [], [], [], [], [], [], [], [], []
    for hz in hzs:
        print(f"== {hz}", flush=True)
        panel = load_panel(hz)
        size = size_quintiles(hz)
        wf = fm_walk(hz, panel=panel)
        old = pd.read_parquet(V3 / f"fm09_oos_{hz}.parquet")
        mm = old.merge(wf[["date", "symbol", "mu"]], on=["date", "symbol"], suffixes=("", "_v5"))
        chk.append({"horizon": hz, "max_abs_diff_mu": float((mm["mu"] - mm["mu_v5"]).abs().max()), "n": len(mm), "n_old": len(old)})
        evs = {"fm-0.9": eval_frame("fm-0.9", hz, wf, sec, size), "struct-1.0": eval_frame("struct-1.0", hz, None, sec, size)}
        syms = sorted(set(evs["fm-0.9"]["symbol"]) | set(evs["struct-1.0"]["symbol"]))
        E, sess = event_excess(hz, syms)
        for model, ev in evs.items():
            ev.to_parquet(OUT / f"diag_ev_{model}_{hz}.parquet", index=False)
            slices.append(by_slices(ev, hz, model, states, sig_med))
            rep.append(replication(ev, hz, model))
            row = scoreboard_row(ev, hz, model, sessions)
            row["t_rule"] = rule_t(row["q5q1_net_t_nw"], row["q5q1_net_t_boot"])
            row["verdict"] = verdict(row["t_rule"], row["n_independent"])
            sb.append(row)
            for seg, sub in (("valid", ev[ev["segment"] == "valid"]), ("pseudo", ev[ev["segment"] == "pseudo"])):
                decs.append(deciles(sub, hz).assign(model=model, horizon=hz, segment=seg))
                rgs.append(rank_groups(sub).assign(model=model, horizon=hz, segment=seg))
                ws = within_slope(sub, lags=LAGS[hz])
                sb_ws = {"model": model, "horizon": hz, "segment": seg, **ws}
                chk.append(sb_ws)
            decomp.append(decompose(ev, hz, E, sess).assign(model=model, horizon=hz))
        sigs.append(signal_table(hz))
        pv = panel[(panel["date"] >= START) & (panel["end_date"] <= lock.VALID_END)].dropna(subset=["exc_fwd"])
        sic.append(signal_ic_by_year(pv, hz))
        m = evs["fm-0.9"][["date", "symbol", "pred"]].merge(evs["struct-1.0"][["date", "symbol", "pred"]], on=["date", "symbol"], suffixes=("_fm", "_st"))
        rc = m.groupby("date").apply(lambda g: rank_ic(g["pred_fm"], g["pred_st"]), include_groups=False)
        for y, v in rc.groupby(rc.index.year):
            corr.append({"horizon": hz, "year": y, "rank_corr": v.mean(), "n_dates": len(v)})
        corr.append({"horizon": hz, "year": "2020-2022", "rank_corr": rc[rc.index.year >= 2020].mean(), "n_dates": int((rc.index.year >= 2020).sum())})
        # ablation: fm-0.9 bỏ từng nhóm (ước lượng lại λ̂ không có nhóm đó, cùng cấu hình), struct-1.0 bỏ từng khối
        base = evs["fm-0.9"]
        bv = base[base["segment"] == "valid"]
        b_ic = summ(ic_series(bv), hz)
        abl.append({"model": "fm-0.9", "horizon": hz, "dropped": "none", "ic_valid": b_ic["mean"], "t": b_ic["t"],
                    **{f"ic_{y}": ic_series(bv[bv["year"] == y]).mean() for y in (2020, 2021, 2022)}})
        if not a.skip_ablation:
            for g, ks in GROUPS.items():
                feats = [k for k in FEATURES if k not in ks]
                lam = fama_macbeth(panel.dropna(subset=["exc_fwd"]), feats)
                w2 = fm_walk(hz, features=feats, lam=lam, panel=panel)
                w2 = w2[(w2["date"] >= lock.VALID_START) & (w2["end_date"] <= lock.VALID_END)].dropna(subset=["exc_fwd"])
                w2 = w2.assign(pred=w2["mu"], year=w2["date"].dt.year)
                s2 = summ(ic_series(w2), hz)
                r = {"model": "fm-0.9", "horizon": hz, "dropped": g, "ic_valid": s2["mean"], "t": s2["t"],
                     **{f"ic_{y}": ic_series(w2[w2["year"] == y]).mean() for y in (2020, 2021, 2022)}}
                abl.append(r)
                cfg = fm_config(hz)
                if not a.no_log: log_trial({"horizon": hz, "stage": "diag_v5_ablation", "dropped_group": g, "h": cfg.h, "w": cfg.w,
                           "interact": cfg.interact, "N": None, "M": None, "ic_mean": s2["mean"], "ic_t": s2["t"],
                           "note": "chẩn đoán, không phải ứng viên chọn cấu hình"})
                print(f"  bỏ {g}: IC {s2['mean']:.4f}", flush=True)
        st_ev = evs["struct-1.0"]
        sv = st_ev[st_ev["segment"] == "valid"]
        for name, col in (("none", "pred"), ("B (chỉ còn A)", "comp_A"), ("A (chỉ còn B)", "comp_B")):
            s2 = summ(ic_series(sv, col), hz)
            abl.append({"model": "struct-1.0", "horizon": hz, "dropped": name.split(" ")[0], "ic_valid": s2["mean"], "t": s2["t"],
                        **{f"ic_{y}": ic_series(sv[sv["year"] == y], col).mean() for y in (2020, 2021, 2022)}})
    pd.concat(slices).to_csv(OUT / "diag_slices.csv", index=False)
    sbd = pd.DataFrame(sb)
    sbd.drop(columns=["q5q1_net_nonoverlap_by_start"]).to_csv(OUT / "diag_scoreboard.csv", index=False)
    pd.concat(decs).to_csv(OUT / "diag_deciles.csv", index=False)
    pd.concat(rgs).to_csv(OUT / "diag_rankgroups.csv", index=False)
    pd.concat(decomp).to_csv(OUT / "diag_decomp.csv", index=False)
    pd.concat(sigs).to_csv(OUT / "diag_signals.csv", index=False)
    pd.concat(sic).to_csv(OUT / "diag_signal_ic_year.csv", index=False)
    pd.DataFrame(corr).to_csv(OUT / "diag_model_corr.csv", index=False)
    pd.DataFrame(abl).to_csv(OUT / "diag_ablation.csv", index=False)
    pd.DataFrame(chk).to_csv(OUT / "diag_checks.csv", index=False)
    pd.DataFrame(rep).to_csv(OUT / "diag_replication.csv", index=False)
    print(pd.DataFrame(rep).round(4).to_string())
    write_scoreboard_json(sb)
    if not a.no_log and not a.skip_ablation:
        log_struct_ablation()
    print(sbd[["model", "horizon", "ic", "ic_t", "q5q1_net", "q5q1_net_t_nw", "q5q1_net_t_boot", "n_independent", "b_within", "b_pooled", "verdict"]].round(4).to_string())




def group_year():
    """IC theo năm của phần đóng góp từng nhóm tín hiệu (fm-0.9) và từng khối (struct-1.0), từ diag_ev_*.parquet."""
    rows = []
    for model in ("fm-0.9", "struct-1.0"):
        for hz in HZS:
            f = OUT / f"diag_ev_{model}_{hz}.parquet"
            if not f.exists():
                continue
            ev = pd.read_parquet(f)
            for c in [c for c in ev.columns if c.startswith("comp_")]:
                for y, g in ev.groupby("year"):
                    ic = ic_series(g, c)
                    if len(ic):
                        rows.append({"model": model, "horizon": hz, "group": c[5:], "year": y, "ic": ic.mean(), "n": len(ic)})
    pd.DataFrame(rows).to_csv(OUT / "diag_group_year.csv", index=False)




def rerun_port(hzs=("month", "quarter", "year"), force=False):
    """Chạy lại backtest danh mục (N, M) đã chọn cho tháng, quý và năm trên đoạn kiểm định 2020-01-01..2022-12-31 (cùng
    cách tính như vnq.model.report.validation_report), ghi experiments.jsonl với stage valid_port_rerun, "trial": false
    (cấu hình đã được tính một lần ở stage valid; dòng này chỉ bổ sung Sharpe danh mục, không phải lần thử mới)."""
    from vnq.features import Panel
    from vnq.model.backtest import BTConfig
    from vnq.model.cli import evaluate, load_inputs, load_panel
    from vnq.model.report import _cfg, _experiments, chosen
    done = {e["horizon"] for e in _experiments() if e.get("stage") == "valid_port_rerun"}
    p, prop = load_inputs()
    pn = Panel(p, prop)
    st = pd.read_parquet(PARQUET / "state.parquet")
    ch = chosen()
    out = {}
    for hz in hzs:
        if hz in done and not force:
            print(f"{hz}: đã có valid_port_rerun, bỏ qua", flush=True)
            continue
        panel = load_panel(hz)
        known = panel.dropna(subset=["exc_fwd"])
        assert known["end_date"].max() < lock.HOLDOUT_START, "HOLDOUT: end_date >= 2023-01-01 trong panel"
        res, oos = evaluate(hz, _cfg(hz, ch[hz]), BTConfig(ch["N"], ch["M"]), panel, None, pn, st,
                            eval_from=lock.VALID_START, eval_to=lock.VALID_END)
        ev = oos[(oos["date"] >= lock.VALID_START) & (oos["date"] <= lock.VALID_END)].dropna(subset=["exc_fwd"])
        assert ev["end_date"].max() < lock.HOLDOUT_START and ev["date"].max() <= lock.VALID_END, "HOLDOUT"
        c = ch[hz]
        rec = {"horizon": hz, "h": c["h"], "w": c["w"], "interact": c["interact"], "N": ch["N"], "M": ch["M"],
               "stage": "valid_port_rerun", "trial": False, "basis": "post_q4", **res,
               "note": "chạy lại danh mục N,M đã chọn trên 2020-01-01..2022-12-31 sau sửa Q4 point-in-time để có DSR; không phải lần thử mới (PLAN_v6 Q2)"}
        log_trial(rec)
        out[hz] = res
        print(f"{hz}: sr_period {res['sr_period']:.4f}, Sharpe năm hóa {res['port_sharpe']:.3f}, n_port {res['n_port']}", flush=True)
    return out


def dsr_table():
    """DSR (Bailey–López de Prado) của danh mục cấu hình đã chọn (vnq.model.report.chosen: N, M, h, w theo tầm),
    tính lại với tổng số lần thử (PLAN_v5, PLAN_v6 Q2). Cả ba tầm: dòng
    valid_port_rerun (rerun_port, basis post_q4); nếu chưa có thì dùng dòng stage valid. Dòng có "trial": false không tính vào số lần thử và không vào phương sai Sharpe.
    Phương sai Sharpe giữa các lần thử: các lần thử có Sharpe danh mục, như vnq/model/report.py.
    Dòng N cuối của mỗi tầm = tổng số dòng là lần thử."""
    from vnq.model.report import chosen
    from vnq.model.stats import deflated_sharpe
    allx = [json.loads(l) for l in (RESULTS / "experiments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ex = [e for e in allx if e.get("trial") is not False]
    tr = [e["sr_period"] for e in ex if "sr_period" in e and e["sr_period"] == e["sr_period"]]
    n_cfg = sum(e.get("stage") == "valid" for e in ex)
    n_tot = len(ex)
    n_rule = n_tot - n_cfg
    ch = chosen()
    rows = []
    for hz in HZS:
        c = ch[hz]
        b = [e for e in allx if e.get("stage") == "valid" and e.get("horizon") == hz and e.get("h") == c["h"] and e.get("w") == c["w"]
             and e.get("interact") == c["interact"] and e.get("N") == ch["N"] and e.get("M") == ch["M"] and "sr_period" in e]
        b += [e for e in allx if e.get("stage") == "valid_port_rerun" and e.get("horizon") == hz and e.get("N") == ch["N"]
              and e.get("M") == ch["M"]]
        if not b:
            continue
        b = b[-1]
        src = "valid_port_rerun" if b["stage"] == "valid_port_rerun" else "valid"
        for N, note in ((len(tr), "trials with a portfolio Sharpe (as validation_report.md)"), (n_cfg, "all stage-valid fm-0.9 configurations"),
                        (n_tot, f"all {n_tot} trial lines of experiments.jsonl ({n_cfg} stage-valid configurations, {n_rule} others: v3 block B grid, "
                                f"rule tests, v5 ablations, tier 1); {len(allx) - n_tot} rerun lines with trial=false excluded")):
            d = deflated_sharpe(b["sr_period"], b["n_port"], b["skew"], b["kurt"], tr)
            g, v = 0.5772156649, float(np.var(tr, ddof=1))   # cùng phương sai giữa các lần thử, chỉ đổi N
            sr0 = math.sqrt(v) * ((1 - g) * st.norm.ppf(1 - 1 / N) + g * st.norm.ppf(1 - 1 / (N * math.e)))
            den = math.sqrt(max(1 - b["skew"] * b["sr_period"] + (b["kurt"] - 1) / 4 * b["sr_period"] ** 2, 1e-12))
            dsr = float(st.norm.cdf((b["sr_period"] - sr0) * math.sqrt(b["n_port"] - 1) / den))
            if N == len(tr):
                assert abs(dsr - d["dsr"]) < 1e-9
            rows.append({"horizon": hz, "N_port": ch["N"], "M_port": ch["M"], "sr_period": round(b["sr_period"], 4),
                         "sharpe_ann": round(b["port_sharpe"], 3), "n_port": b["n_port"], "source": src,
                         "n_trials": N, "dsr": round(dsr, 3), "sr0": round(sr0, 3), "note": note})
    pd.DataFrame(rows).to_csv(OUT / "diag_dsr.csv", index=False)
    print(pd.DataFrame(rows).drop(columns="note").to_string())


def _clean(o):
    if isinstance(o, (float, np.floating)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    return o


def write_scoreboard_json(sb: list):
    (OUT / "diag_scoreboard.json").write_text(json.dumps(_clean(sb), indent=1, allow_nan=False), encoding="utf-8")


def log_struct_ablation():
    """struct-1.0: IC của từng khối riêng trên đoạn kiểm định (diag_ablation.csv) là 6 biến thể thử; ghi một lần."""
    ex = (RESULTS / "experiments.jsonl").read_text(encoding="utf-8")
    if '"model": "struct-1.0", "stage": "diag_v5_ablation"' in ex:
        return
    ab = pd.read_csv(OUT / "diag_ablation.csv")
    for r in ab[(ab.model == "struct-1.0") & (ab.dropped != "none")].itertuples():
        log_trial({"model": "struct-1.0", "stage": "diag_v5_ablation", "horizon": r.horizon, "dropped_group": r.dropped,
                   "ic_mean": r.ic_valid, "ic_t": r.t, "note": "chẩn đoán: IC của một khối riêng, không phải ứng viên chọn cấu hình"})


def post():
    """Tính lại bảng điểm, lát cắt, dốc trong ngày (Driscoll–Kraay), phân rã ròng và trạng thái thị trường từ các file
    diag_ev_*.parquet đã lưu (sửa theo reviewer giai đoạn 1), không chạy lại walk-forward hay bỏ nhóm."""
    states = pd.read_parquet(PARQUET / "state.parquet")
    states.index = pd.to_datetime(states.index)
    sig_med = float(states.loc[states.index <= lock.TRAIN_END, "sigma_z"].median())
    sessions = pd.DatetimeIndex(pd.read_parquet(PARQUET / "calendar.parquet")["date"]).sort_values()
    old_chk = pd.read_csv(OUT / "diag_checks.csv")
    sb, slices, chk = [], [], [old_chk[old_chk["max_abs_diff_mu"].notna()]]
    for hz in HZS:
        for model in ("fm-0.9", "struct-1.0"):
            ev = pd.read_parquet(OUT / f"diag_ev_{model}_{hz}.parquet")
            slices.append(by_slices(ev, hz, model, states, sig_med))
            row = scoreboard_row(ev, hz, model, sessions)
            row["t_rule"] = rule_t(row["q5q1_net_t_nw"], row["q5q1_net_t_boot"])
            row["verdict"] = verdict(row["t_rule"], row["n_independent"])
            sb.append(row)
            for seg in ("valid", "pseudo"):
                chk.append(pd.DataFrame([{"model": model, "horizon": hz, "segment": seg, **within_slope(ev[ev["segment"] == seg], lags=LAGS[hz])}]))
    pd.concat(slices).to_csv(OUT / "diag_slices.csv", index=False)
    sbd = pd.DataFrame(sb)
    sbd.drop(columns=["q5q1_net_nonoverlap_by_start"]).to_csv(OUT / "diag_scoreboard.csv", index=False)
    write_scoreboard_json(sb)
    pd.concat(chk).to_csv(OUT / "diag_checks.csv", index=False)
    de = pd.read_csv(OUT / "diag_decomp.csv", dtype={"year": str})
    de["event_net"] = de["event"] + de["cross_event_rest"] / 2
    de["rest_net"] = de["rest"] + de["cross_event_rest"] / 2
    de.to_csv(OUT / "diag_decomp.csv", index=False)
    s = states.loc["2015":"2022"]
    s.groupby(s.index.year)[["sigma_m", "sigma_z", "trend"]].mean().round(4).rename_axis("year").to_csv(OUT / "diag_states.csv")
    log_struct_ablation()
    print(sbd[["model", "horizon", "ic", "q5q1_net", "q5q1_net_t_nw", "q5q1_net_t_boot", "t_rule", "n_independent", "b_within", "b_within_se", "verdict"]].round(3).to_string())


if __name__ == "__main__":
    import sys
    if "--rerun-port" in sys.argv:
        rerun_port()
        dsr_table()
        sys.exit(0)
    if "--dsr-only" in sys.argv:
        dsr_table()
        sys.exit(0)
    if "--post-only" in sys.argv:
        post()
    else:
        main()
        post()
    group_year()
    dsr_table()
