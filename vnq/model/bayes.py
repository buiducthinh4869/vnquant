"""Khối C (prompt v3, Bước 3): ghép ICC (Khối A) và điểm ngắn hạn (Khối B), cập nhật Bayes bằng bộ lọc Kalman.

Phương trình theo tầm h:  r_{i,h} - r_{m,h} = a_h + κ_h z(ICC_i) + d_h miss_i + β_h z(B_{i,h}) + e.
z là thứ hạng chéo về [-0,5; 0,5]; ICC thiếu thì z = 0 và miss = 1. Tầm tuần chỉ có (a, β).

Quan sát mỗi kỳ s: hệ số OLS chéo c_s và ma trận hiệp phương sai mẫu V_s (White HC0). Phương sai quan sát
R_s = V_s + Σ_b, trong đó Σ_b (đường chéo) là phần biến động theo thời gian của hệ số chéo không do lấy mẫu:
Var_t(c) - trung bình V, ước lượng trên cùng đoạn với prior, sàn 10% Var_t(c). Thêm Σ_b vì hệ số chéo
dao động giữa các kỳ nhiều hơn sai số lấy mẫu; bỏ đi thì hậu nghiệm quá hẹp (ghi trong QUESTIONS_v3 Q6).

Trạng thái θ_t = θ_{t-1} + η, η ~ N(0, Q), Q chéo. Nửa đời thông tin 3 năm: trong mô hình mức cục bộ với
R không đổi, gain dừng K làm trọng số của một quan sát giảm theo (1 - K) mỗi kỳ. Nửa đời n kỳ <=> K = 1 - 0,5^(1/n)
và Q/R = K²/(1 - K). n = 3 năm × số kỳ không chồng lấn mỗi năm (tuần 156, tháng 36, quý 12, năm 3).
Q_j = K²/(1 - K) × trung bình R_jj trên đoạn prior. Q cộng vào P trước mỗi lần cập nhật của một chuỗi.

Tầm chồng lấn: quý (63 phiên, lập hằng tháng) chạy 3 chuỗi lệch pha theo tháng mod 3; năm (252 phiên)
chạy 12 chuỗi theo tháng mod 12. Mỗi chuỗi chỉ cập nhật bằng các kỳ không chồng lấn của nó. Hậu nghiệm dùng
tại ngày t = trung bình (của trung bình và của P) các chuỗi, mỗi chuỗi lấy trạng thái sau kỳ có end_date <= t.
Lấy trung bình P (không chia cho số chuỗi) vì các chuỗi dùng chung thông tin.

Prior (power prior δ = 0,25): trung bình = trung bình FM của hệ số chéo; phương sai = (sai số chuẩn NW)² / δ.
- Bản v1.0 (dùng từ 2023): a, β từ các kỳ 2010–2022, κ, d từ 2019–2022 (end_date <= 2022-12-31).
- Bản kiểm định (giả ngoài mẫu 2020–2022): a, β từ các kỳ có end_date < 2015-01-01 (từ 2010); κ, d chưa có
  dữ liệu trước 2019 nên prior N(0, phương sai prior của β). Bộ lọc cập nhật từ các kỳ lập từ 2015.

Dự báo mã i: μ_i = x_i'θ̄, phương sai hệ số v_i = x_i' P̄ x_i. Sai số riêng theo nhóm biến động 60 phiên (ngũ phân vị
chéo): phân vị 10/50/90% của phần dư (thực tế - μ) của các dự báo giả ngoài mẫu có end_date <= t (bản v1.0: <= 2022-12-31).
Khoảng 80%: [μ + q50 - √((q50-q10)² + 1,2816² v), μ + q50 + √((q90-q50)² + 1,2816² v)].
P(vượt thị trường) = trung bình trên 99 phân vị e_k của phần dư: Φ((μ + e_k)/√v).
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from ..config import PARQUET, RESULTS
from ..features import FEATURES
from . import lock
from .fm import LambdaConfig, walk_forward
from .stats import nw_tstat, rank_ic

OUT = RESULTS / "v3"
DELTA = 0.25
HALF_LIFE_YEARS = 3
Z80 = 1.2815516
COST_RT = 0.0015 * 2 + 0.001          # một vòng mua bán: phí 0,15% mỗi chiều + thuế bán 0,1%
LAGS = {"week": 4, "month": 4, "quarter": 6, "year": 12}
CHAINS = {"week": 1, "month": 1, "quarter": 3, "year": 12}
PER_YEAR = {"week": 52, "month": 12, "quarter": 4, "year": 1}
VAL_FILTER_START = pd.Timestamp("2015-01-01")
PRIOR_START = pd.Timestamp("2010-01-01")
ICC_START = pd.Timestamp("2019-01-01")
EVAL = (lock.VALID_START, lock.VALID_END)


def names(hz):
    return ["a", "beta"] if hz == "week" else ["a", "kappa", "d_miss", "beta"]


# ------------------------------------------------------------------ dữ liệu
def rank_c(s: pd.Series, by: pd.Series) -> pd.Series:
    r = s.groupby(by).rank(method="average")
    n = s.groupby(by).transform("count")
    return (r - 1) / (n - 1).where(n > 1) - 0.5


def vol60() -> pd.DataFrame:
    p = pd.read_parquet(PARQUET / "prices_daily.parquet", columns=["date", "symbol", "ret"])
    w = p.pivot(index="date", columns="symbol", values="ret").sort_index()
    v = w.rolling(60, min_periods=40).std()
    return v.stack().rename("vol60").reset_index()


def load(hz: str, vol: pd.DataFrame | None = None) -> pd.DataFrame:
    pnl = pd.read_parquet(PARQUET / f"panel_{hz}.parquet", columns=["date", "symbol", "exc_fwd", "end_date"])
    b = pd.read_parquet(OUT / f"blockB_oos_{hz}.parquet")
    d = pnl.merge(b, on=["date", "symbol"], how="inner")
    d["z_B"] = rank_c(d["mu_B"], d["date"])
    if hz != "week":
        icc = pd.read_parquet(OUT / "icc_panel.parquet", columns=["date", "symbol", "z_icc"])
        d = d.merge(icc, on=["date", "symbol"], how="left")
        d["miss"] = d["z_icc"].isna().astype(float)
        d["z_icc"] = d["z_icc"].fillna(0.0)
    if vol is not None:
        d = d.merge(vol, on=["date", "symbol"], how="left")
        r = d.groupby("date")["vol60"].rank(pct=True)
        d["vgrp"] = np.minimum((r.fillna(0.5) * 5).astype(int), 4)
    # chuỗi: tháng của ngày lập (tầm chồng lấn)
    k = CHAINS[hz]
    d["chain"] = ((d["date"].dt.year * 12 + d["date"].dt.month) % k) if k > 1 else 0
    return d.sort_values(["date", "symbol"]).reset_index(drop=True)


def X_of(d: pd.DataFrame, hz: str) -> np.ndarray:
    if hz == "week":
        return np.column_stack([np.ones(len(d)), d["z_B"].to_numpy(float)])
    return np.column_stack([np.ones(len(d)), d["z_icc"].to_numpy(float), d["miss"].to_numpy(float), d["z_B"].to_numpy(float)])


# ------------------------------------------------------------------ quan sát chéo
def cross_sections(d: pd.DataFrame, hz: str) -> pd.DataFrame:
    """Mỗi ngày lập có kết quả: c (hệ số), V (HC0), cột nào ước lượng được."""
    rows = []
    for t, g in d.dropna(subset=["exc_fwd"]).groupby("date"):
        if len(g) < 30:
            continue
        X, y = X_of(g, hz), g["exc_fwd"].to_numpy(float)
        k = X.shape[1]
        use = [0, k - 1]
        if hz != "week":
            have = (g["miss"] < 0.5).sum()
            if have >= 30:
                use.insert(1, 1)
                if 0.02 < g["miss"].mean() < 0.98:
                    use.insert(2, 2)
        use = sorted(use)
        Xs = X[:, use]
        XtX_inv = np.linalg.pinv(Xs.T @ Xs)
        b = XtX_inv @ Xs.T @ y
        e = y - Xs @ b
        V = XtX_inv @ (Xs.T * e**2) @ Xs @ XtX_inv
        c = np.full(k, np.nan); c[use] = b
        VV = np.full((k, k), np.nan); VV[np.ix_(use, use)] = V
        rows.append({"date": t, "end_date": g["end_date"].max(), "chain": int(g["chain"].iloc[0]), "c": c, "V": VV, "n": len(g)})
    return pd.DataFrame(rows)


def prior_from(cs: pd.DataFrame, hz: str, windows: dict) -> dict:
    """windows: tên -> (từ ngày lập, end_date tối đa). Trả mean, var, Σ_b, R̄ theo thành phần."""
    nm = names(hz)
    out = {"mean": np.zeros(len(nm)), "var": np.zeros(len(nm)), "sb": np.zeros(len(nm)), "rbar": np.zeros(len(nm)), "n": [0] * len(nm)}
    for j, n in enumerate(nm):
        if n not in windows:
            continue
        lo, hi = windows[n]
        s = cs[(cs["date"] >= lo) & (cs["end_date"] <= hi)]
        c = np.array([r[j] for r in s["c"]]); v = np.array([r[j, j] for r in s["V"]])
        ok = np.isfinite(c)
        c, v = c[ok], v[ok]
        if len(c) < 6:
            continue
        m, t, nn = nw_tstat(c, LAGS[hz])
        se2 = (m / t) ** 2 if t and np.isfinite(t) and t != 0 else c.var(ddof=1) / len(c)
        vt = c.var(ddof=1)
        out["mean"][j], out["var"][j] = m, se2 / DELTA
        out["sb"][j] = max(vt - v.mean(), 0.1 * vt)
        out["rbar"][j] = v.mean() + out["sb"][j]
        out["n"][j] = int(len(c))
    return out


def fill_missing_prior(pr: dict, hz: str, ref: str = "beta"):
    """Thành phần chưa có dữ liệu prior: trung bình 0, phương sai, Σ_b, R̄ lấy theo β (ghi trong docstring)."""
    nm = names(hz); jr = nm.index(ref)
    for j in range(len(nm)):
        if pr["n"][j] == 0:
            pr["mean"][j], pr["var"][j], pr["sb"][j], pr["rbar"][j] = 0.0, pr["var"][jr], pr["sb"][jr], pr["rbar"][jr]
    return pr


def q_of(pr: dict, hz: str) -> np.ndarray:
    n = HALF_LIFE_YEARS * PER_YEAR[hz]
    K = 1 - 0.5 ** (1 / n)
    return np.diag(K**2 / (1 - K) * pr["rbar"])


# ------------------------------------------------------------------ Kalman
def kalman_chain(obs: pd.DataFrame, m0, P0, Q, sb) -> list[tuple]:
    """obs: một chuỗi, sắp theo end_date. Trả [(end_date, date, m, P)] sau mỗi cập nhật."""
    m, P = m0.copy(), P0.copy()
    rec = []
    for _, o in obs.sort_values("end_date").iterrows():
        P = P + Q
        idx = np.where(np.isfinite(o["c"]))[0]
        R = o["V"][np.ix_(idx, idx)] + np.diag(sb[idx])
        S = P[np.ix_(idx, idx)] + R
        K = P[:, idx] @ np.linalg.inv(S)
        m = m + K @ (o["c"][idx] - m[idx])
        P = P - K @ P[idx, :]
        P = (P + P.T) / 2
        rec.append((o["end_date"], o["date"], m.copy(), P.copy()))
    return rec


PERIOD_DAYS = {"week": 7.0, "month": 365.25 / 12, "quarter": 365.25 / 4, "year": 365.25}


def posterior_path(cs: pd.DataFrame, hz: str, pr: dict, dates, after=None) -> dict:
    """Hậu nghiệm trung bình các chuỗi tại mỗi ngày trong `dates`. Trả {date: (m, P)}.
    after: prior tính đến ngày này; bộ lọc chỉ dùng các kỳ có end_date > after (không bỏ kỳ nào vắt qua mốc).
    Giữa hai lần cập nhật, P tăng Q mỗi kỳ không chồng lấn đã trôi qua (bước ngẫu nhiên vẫn chạy khi chưa có kết quả).
    Trung bình các chuỗi: m̄ = trung bình m_c; P̄ = trung bình P_c + hiệp phương sai của m_c giữa các chuỗi."""
    Q = q_of(pr, hz)
    m0, P0 = pr["mean"].copy(), np.diag(pr["var"])
    obs = cs.copy()
    if after is not None:
        obs = obs[obs["end_date"] > after]
    t0 = np.datetime64(pd.Timestamp(after) if after is not None else pd.Timestamp(cs["end_date"].min()), "ns")
    recs = {ch: kalman_chain(obs[obs["chain"] == ch], m0, P0, Q, pr["sb"]) for ch in range(CHAINS[hz])}
    ends = {ch: np.array([r[0] for r in recs[ch]], dtype="datetime64[ns]") for ch in recs}
    out = {}
    pdays = PERIOD_DAYS[hz]
    for t in dates:
        tt = np.datetime64(t, "ns")
        ms, Ps = [], []
        for ch in recs:
            i = np.searchsorted(ends[ch], tt, side="right") - 1
            m, P, since = (recs[ch][i][2], recs[ch][i][3], ends[ch][i]) if i >= 0 else (m0, P0, t0)
            k = max(0, int((tt - since) / np.timedelta64(1, "D") // pdays))
            ms.append(m); Ps.append(P + k * Q)
        M = np.array(ms)
        spread = np.cov(M.T, bias=True) if len(ms) > 1 else np.zeros_like(Ps[0])
        out[t] = (M.mean(axis=0), np.mean(Ps, axis=0) + spread)
    return out


# ------------------------------------------------------------------ dự báo và hiệu chỉnh
def predict(d: pd.DataFrame, hz: str, post: dict) -> pd.DataFrame:
    parts = []
    for t, g in d.groupby("date"):
        if t not in post:
            continue
        m, P = post[t]
        X = X_of(g, hz)
        parts.append(g.assign(mu=X @ m, v=np.einsum("ij,jk,ik->i", X, P, X)))
    return pd.concat(parts, ignore_index=True)


def _qs(e: np.ndarray) -> dict:
    return {"q10": np.quantile(e, 0.1), "q50": np.quantile(e, 0.5), "q90": np.quantile(e, 0.9),
            "grid": np.quantile(e, np.linspace(0.01, 0.99, 99))}


def calibrate(pred: pd.DataFrame, pool: pd.DataFrame, rolling: bool, min_pool: int = 500) -> pd.DataFrame:
    """Thêm lo80, hi80, p_beat. pool: dự báo có kết quả (date, end_date, mu, exc_fwd, vgrp).
    rolling: tại ngày t chỉ dùng phần dư có end_date <= t; không rolling: dùng cả pool (đã cắt <= 2022)."""
    pool = pool.dropna(subset=["exc_fwd"]).assign(e=lambda x: x["exc_fwd"] - x["mu"]).sort_values("end_date")
    pe, pend, pg = pool["e"].to_numpy(), pool["end_date"].to_numpy(), pool["vgrp"].to_numpy()
    out = []
    cache_key, cache = None, None
    for t, g in pred.groupby("date"):
        n = np.searchsorted(pend, np.datetime64(t, "ns"), side="right") if rolling else len(pe)
        if n < min_pool:
            out.append(g.assign(lo80=np.nan, hi80=np.nan, p_beat=np.nan, q50=np.nan))
            continue
        if cache_key != n:
            e_all, g_all = pe[:n], pg[:n]
            cache = {k: _qs(e_all[g_all == k]) if (g_all == k).sum() >= min_pool // 5 else _qs(e_all) for k in range(5)}
            cache_key = n
        gg = g.copy()
        lo, hi, pb, q5 = (np.empty(len(gg)) for _ in range(4))
        sd = np.sqrt(np.maximum(gg["v"].to_numpy(), 1e-12))
        mu = gg["mu"].to_numpy()
        vg = gg["vgrp"].fillna(2).astype(int).to_numpy()
        for k in range(5):
            s = vg == k
            if not s.any():
                continue
            q = cache[k]
            dl = np.sqrt((q["q50"] - q["q10"]) ** 2 + Z80**2 * sd[s] ** 2)
            du = np.sqrt((q["q90"] - q["q50"]) ** 2 + Z80**2 * sd[s] ** 2)
            lo[s], hi[s], q5[s] = mu[s] + q["q50"] - dl, mu[s] + q["q50"] + du, q["q50"]
            pb[s] = norm.cdf((mu[s][:, None] + q["grid"][None, :]) / sd[s][:, None]).mean(axis=1)
        out.append(gg.assign(lo80=lo, hi80=hi, p_beat=pb, q50=q5))
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------ chỉ số so sánh
def metrics(ev: pd.DataFrame, hz: str, col="mu") -> dict:
    """ev: date, symbol, chain, pred (col), lo80, hi80, p_beat, exc_fwd. Trên 2020–2022 đã thực hiện."""
    ev = ev.dropna(subset=["exc_fwd", col])
    ic = ev.groupby("date").apply(lambda g: rank_ic(g[col], g["exc_fwd"]), include_groups=False).dropna()
    m_ic, t_ic, n = nw_tstat(ic, LAGS[hz])
    # Q5 - Q1 sau phí: phí vòng mua bán × tỷ lệ mã mới so với kỳ trước cùng chuỗi
    ev = ev.assign(q=ev.groupby("date")[col].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)))
    dates = sorted(ev["date"].unique())
    k = CHAINS[hz]
    mem = {(t, q): set(g["symbol"]) for (t, q), g in ev[ev["q"].isin([0, 4])].groupby(["date", "q"])}
    rows = []
    for i, t in enumerate(dates):
        g = ev[ev["date"] == t]
        sp = g.loc[g["q"] == 4, "exc_fwd"].mean() - g.loc[g["q"] == 0, "exc_fwd"].mean()
        cost = 0.0
        for q in (0, 4):
            cur = mem.get((t, q), set())
            prev = mem.get((dates[i - k], q), None) if i >= k else None
            tau = 1.0 if prev is None else len(cur - prev) / max(len(cur), 1)
            cost += COST_RT * tau
        rows.append((t, sp, sp - cost))
    sp = pd.DataFrame(rows, columns=["date", "gross", "net"]).set_index("date")
    m_sp, t_sp, _ = nw_tstat(sp["net"], LAGS[hz])
    x, y = ev[col].to_numpy(float), ev["exc_fwd"].to_numpy(float)
    xc = x - x.mean()
    slope = float(xc @ (y - y.mean()) / (xc @ xc))
    xw = (ev[col] - ev.groupby("date")[col].transform("mean")).to_numpy(float)     # trong ngày: bỏ phần chung của kỳ
    yw = (ev["exc_fwd"] - ev.groupby("date")["exc_fwd"].transform("mean")).to_numpy(float)
    slope_w = float(xw @ yw / (xw @ xw)) if xw @ xw > 0 else float("nan")
    per = ev.groupby("date").apply(lambda g: np.polyfit(g[col], g["exc_fwd"], 1)[0] if g[col].std() > 0 else np.nan,
                                   include_groups=False).dropna()
    ms, ts, _ = nw_tstat(per, LAGS[hz])
    cov = ((ev["exc_fwd"] >= ev["lo80"]) & (ev["exc_fwd"] <= ev["hi80"])).where(ev["lo80"].notna()).mean()
    brier = ((ev["p_beat"] - (ev["exc_fwd"] > 0)) ** 2).where(ev["p_beat"].notna()).mean()
    return {"ic_mean": m_ic, "ic_t": t_ic, "n_periods": n, "q5_q1_net": m_sp, "q5_q1_net_t": t_sp,
            "q5_q1_gross": float(sp["gross"].mean()), "calib_slope": slope, "slope_within": slope_w,
            "p_slope_pos": float(norm.cdf(ts)) if np.isfinite(ts) else np.nan,
            "cover80": float(cov), "brier": float(brier), "n_obs": len(ev)}


def old_model(hz: str, vol: pd.DataFrame) -> pd.DataFrame:
    """0.9: cấu hình đã chọn trên 2020–2022 (IC cao nhất, N=20, M=40), hiệu chỉnh cuộn như publish."""
    from .calib import Calibrator
    from .cli import best_lambda_config, load_panel
    b = best_lambda_config(hz)
    cfg = LambdaConfig(h=b["h"], w=b["w"], interact=b["interact"], min_periods=24 if hz != "week" else 104)
    panel = load_panel(hz)
    panel = panel[panel["date"] >= PRIOR_START]
    lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
    st = pd.read_parquet(PARQUET / "state.parquet")
    wf = walk_forward(panel, lam, cfg, FEATURES, st)
    oos = wf[["date", "symbol", "mu"]].merge(panel[["date", "symbol", "exc_fwd", "end_date"]], on=["date", "symbol"])
    out = []
    for t, g in oos[(oos["date"] >= EVAL[0]) & (oos["date"] <= EVAL[1])].groupby("date"):
        hist = oos[oos["end_date"] <= t]
        out.append(Calibrator(hist).apply(g))
    ev = pd.concat(out, ignore_index=True)
    k = CHAINS[hz]
    ev["chain"] = ((ev["date"].dt.year * 12 + ev["date"].dt.month) % k) if k > 1 else 0
    return ev


# ------------------------------------------------------------------ chạy
def run(horizons=None, live: bool = False):
    """live: chỉ tính lại dự báo bản v1.0 (prior đến 2022 + kỳ trực tiếp đã đến hạn) cho các ngày từ 2023, dùng phần dư
    kiểm định đã lưu (bayes_oos) để hiệu chỉnh; không chạy lại bản kiểm định và phần so với 0.9."""
    OUT.mkdir(parents=True, exist_ok=True)
    vol = vol60()
    summary, post_rows, prod = [], [], {}
    for hz in (horizons or ("week", "month", "quarter", "year")):
        d = load(hz, vol)
        cs = cross_sections(d, hz)
        nm = names(hz)
        if live:
            pred = pd.read_parquet(OUT / f"bayes_oos_{hz}.parquet")
        # --- bản kiểm định (giả ngoài mẫu)
        pv = prior_from(cs, hz, {"a": (PRIOR_START, VAL_FILTER_START - pd.Timedelta(days=1)),
                                 "beta": (PRIOR_START, VAL_FILTER_START - pd.Timedelta(days=1))})
        pv = fill_missing_prior(pv, hz)
        dates = sorted(d.loc[d["date"] >= VAL_FILTER_START, "date"].unique())
        post_v = posterior_path(cs, hz, pv, dates, after=VAL_FILTER_START - pd.Timedelta(days=1))
        if not live:
            pred = predict(d[d["date"] >= VAL_FILTER_START], hz, post_v)
            pred = calibrate(pred, pred, rolling=True)
            pred.to_parquet(OUT / f"bayes_oos_{hz}.parquet", index=False)
        for t in dates:
            m, P = post_v[t]
            sd = np.sqrt(np.diag(P))
            post_rows.append({"horizon": hz, "date": t, "run": "validation",
                              **{f"{n}_mean": m[j] for j, n in enumerate(nm)}, **{f"{n}_sd": sd[j] for j, n in enumerate(nm)},
                              **{f"p_{n}_pos": float(norm.cdf(m[j] / sd[j])) for j, n in enumerate(nm)}})
        # --- bản v1.0 (prior đến 2022, cập nhật bằng kỳ từ 2023 khi có kết quả)
        win = {"a": (PRIOR_START, lock.VALID_END), "beta": (PRIOR_START, lock.VALID_END)}
        if hz != "week":
            win.update({"kappa": (ICC_START, lock.VALID_END), "d_miss": (ICC_START, lock.VALID_END)})
        pp = fill_missing_prior(prior_from(cs, hz, win), hz)
        live_dates = sorted(d.loc[d["date"] >= lock.HOLDOUT_START, "date"].unique())
        post_p = posterior_path(cs, hz, pp, live_dates, after=lock.VALID_END)
        pool = pred[(pred["end_date"] <= lock.VALID_END) & (pred["date"] >= VAL_FILTER_START)]
        lv = calibrate(predict(d[d["date"] >= lock.HOLDOUT_START], hz, post_p), pool, rolling=False)
        lv.to_parquet(OUT / f"bayes_live_{hz}.parquet", index=False)
        mL, PL = post_p[live_dates[-1]]
        prod[hz] = {"names": nm, "prior_mean": pp["mean"].tolist(), "prior_sd": np.sqrt(pp["var"]).tolist(),
                    "prior_n_periods": pp["n"], "sigma_b": pp["sb"].tolist(), "Q_diag": np.diag(q_of(pp, hz)).tolist(),
                    "chains": CHAINS[hz], "as_of": str(pd.Timestamp(live_dates[-1]).date()),
                    "mean": mL.tolist(), "cov": PL.tolist(),
                    "p_pos": {n: float(norm.cdf(mL[j] / math.sqrt(PL[j, j]))) for j, n in enumerate(nm)},
                    "validation_prior_mean": pv["mean"].tolist(), "validation_prior_sd": np.sqrt(pv["var"]).tolist(),
                    "validation_Q_diag": np.diag(q_of(pv, hz)).tolist()}
        for t in live_dates:
            m, P = post_p[t]; sd = np.sqrt(np.diag(P))
            post_rows.append({"horizon": hz, "date": t, "run": "v1.0",
                              **{f"{n}_mean": m[j] for j, n in enumerate(nm)}, **{f"{n}_sd": sd[j] for j, n in enumerate(nm)},
                              **{f"p_{n}_pos": float(norm.cdf(m[j] / sd[j])) for j, n in enumerate(nm)}})
        if live:
            continue
        # --- so với 0.9 trên 2020–2022
        ev1 = pred[(pred["date"] >= EVAL[0]) & (pred["date"] <= EVAL[1])]
        r1 = metrics(ev1, hz, "mu")
        ev0 = old_model(hz, vol)
        ev0.to_parquet(OUT / f"fm09_oos_{hz}.parquet", index=False)
        r0 = metrics(ev0.rename(columns={"mu_cal": "pred"}), hz, "pred")
        r0["ic_mean"], r0["ic_t"] = metrics(ev0, hz, "mu")["ic_mean"], metrics(ev0, hz, "mu")["ic_t"]
        summary += [{"horizon": hz, "model": "struct-1.0", **r1}, {"horizon": hz, "model": "fm-0.9", **r0}]
        print(f"{hz}: v1.0 IC {r1['ic_mean']:.4f} (t {r1['ic_t']:.2f}) | 0.9 IC {r0['ic_mean']:.4f} (t {r0['ic_t']:.2f})", flush=True)
    if live:
        pj = OUT / "posterior_v1.json"
        allp = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else {}
        allp.update(prod)
        pj.write_text(json.dumps(allp, indent=1), encoding="utf-8")
        return
    sm = pd.DataFrame(summary)
    prev = OUT / "compare_v3.csv"
    if horizons and prev.exists():
        old = pd.read_csv(prev)
        sm = pd.concat([old[~old["horizon"].isin(sm["horizon"])], sm], ignore_index=True)
    sm.to_csv(prev, index=False)
    pth = pd.DataFrame(post_rows)
    pp_ = OUT / "posterior_path.csv"
    if horizons and pp_.exists():
        old = pd.read_csv(pp_, parse_dates=["date"])
        pth = pd.concat([old[~old["horizon"].isin(pth["horizon"])], pth], ignore_index=True)
    pth.to_csv(pp_, index=False)
    pj = OUT / "posterior_v1.json"
    allp = json.loads(pj.read_text(encoding="utf-8")) if (horizons and pj.exists()) else {}
    allp.update(prod)
    pj.write_text(json.dumps(allp, indent=1), encoding="utf-8")
    write_report()


def write_report():
    sm = pd.read_csv(OUT / "compare_v3.csv")
    prod = json.loads((OUT / "posterior_v1.json").read_text(encoding="utf-8"))
    pth = pd.read_csv(OUT / "posterior_path.csv", parse_dates=["date"])
    a = pd.read_csv(OUT / "blockA_ic.csv"); b = pd.read_csv(OUT / "blockB_ic.csv") if (OUT / "blockB_ic.csv").exists() else None
    om = pd.read_csv(OUT / "omega.csv"); hy = json.loads((OUT / "omega_hyper.json").read_text(encoding="utf-8"))
    ev = pd.read_csv(OUT / "roe_forecast_eval.csv")
    f = lambda x, d=4: "" if pd.isna(x) else f"{x:.{d}f}"
    L = ["# Kiểm định v3: struct-1.0 so với fm-0.9 (2020–2022)", "",
         "Sinh bởi `python -m vnq model bayes`. Đoạn 2020–2022 là đoạn kiểm định; holdout 2023–2026 chưa mở.",
         "Trước 2022 mẫu có thiên lệch sống sót (docs/survivorship.md). Mọi số dưới đây đều chịu thiên lệch này.", "",
         "## So sánh theo tầm", "",
         "IC: rank IC trung bình theo kỳ, t Newey–West (trễ 4/4/6/12). Q5−Q1 sau phí: chênh lệch lợi suất vượt thị trường "
         "trung bình nhóm cao nhất trừ nhóm thấp nhất mỗi kỳ, trừ phí 0,4% một vòng mua bán nhân tỷ lệ mã mới so với kỳ trước "
         "cùng chuỗi, tính theo đơn vị của tầm. Dốc gộp: hệ số hồi quy của thực tế lên dự báo trên mọi dòng, gồm cả "
         "biến động theo thời gian của mức chung. Dốc trong kỳ: cùng hồi quy sau khi trừ trung bình theo ngày lập (chỉ so "
         "các mã với nhau); P(dốc trong kỳ > 0) từ chuỗi dốc theo kỳ, t Newey–West. Dự báo: 0.9 dùng mu_cal, 1.0 dùng trung "
         "bình hậu nghiệm. Phủ 80%: tỷ lệ thực tế nằm trong khoảng 80%; mục tiêu 0,80, cả hai mô hình đều thấp hơn mục tiêu "
         "(khoảng hẹp hơn mức cần).", "",
         "| Tầm | Mô hình | IC | t | Q5−Q1 sau phí | t | Dốc gộp | Dốc trong kỳ | P(dốc trong kỳ > 0) | Phủ 80% | Brier | Số kỳ |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in sm.iterrows():
        L.append(f"| {r['horizon']} | {r['model']} | {f(r['ic_mean'])} | {f(r['ic_t'],2)} | {f(r['q5_q1_net'])} | {f(r['q5_q1_net_t'],2)} | "
                 f"{f(r['calib_slope'],3)} | {f(r['slope_within'],3)} | {f(r['p_slope_pos'],3)} | {f(r['cover80'],3)} | {f(r['brier'],4)} | {int(r['n_periods'])} |")
    L += ["", "### Tầm v1.0 thua", ""]
    for hz, g in sm.groupby("horizon", sort=False):
        n, o = g[g.model == "struct-1.0"].iloc[0], g[g.model == "fm-0.9"].iloc[0]
        lose = [k for k, lab in (("ic_mean", "IC"), ("q5_q1_net", "Q5−Q1 sau phí")) if n[k] < o[k]]
        cov_worse = abs(n["cover80"] - 0.8) > abs(o["cover80"] - 0.8)
        sl_worse = abs(n["slope_within"] - 1) > abs(o["slope_within"] - 1)
        items = ([{"ic_mean": "IC", "q5_q1_net": "Q5−Q1 sau phí"}[k] for k in lose] + (["phủ 80% xa 0,80 hơn"] if cov_worse else [])
                 + (["dốc trong kỳ xa 1 hơn"] if sl_worse else []))
        L.append(f"- {hz}: " + ("v1.0 thua ở " + ", ".join(items) + "." if items else "v1.0 không thua ở chỉ số nào."))
    L += ["", "## Hệ số hậu nghiệm bản v1.0 (prior đến 2022, chưa có kỳ trực tiếp đến hạn)", "",
          "| Tầm | κ (TB) | κ (sd) | P(κ > 0) | β (TB) | β (sd) | P(β > 0) | Q chéo (κ, β) |", "|---|---|---|---|---|---|---|---|"]
    for hz, p in prod.items():
        nm = p["names"]; sd = [math.sqrt(p["cov"][j][j]) for j in range(len(nm))]
        jk = nm.index("kappa") if "kappa" in nm else None; jb = nm.index("beta")
        L.append(f"| {hz} | {f(p['mean'][jk]) if jk is not None else ''} | {f(sd[jk]) if jk is not None else ''} | "
                 f"{f(p['p_pos'].get('kappa', float('nan')),3)} | {f(p['mean'][jb])} | {f(sd[jb])} | {f(p['p_pos']['beta'],3)} | "
                 f"{', '.join(f'{p['Q_diag'][j]:.2e}' for j in ([jk] if jk is not None else []) + [jb])} |")
    L += ["", "### Kiểm định ghi trước: κ tăng theo tầm", ""]
    def pk(h):
        p = prod.get(h); j = p["names"].index("kappa"); return p["mean"][j], p["cov"][j][j]
    if all(h in prod for h in ("month", "quarter", "year")):
        for lo, hi in (("month", "quarter"), ("quarter", "year"), ("month", "year")):
            (m1, v1), (m2, v2) = pk(lo), pk(hi)
            L.append(f"- P(κ_{hi} > κ_{lo}) = {norm.cdf((m2 - m1) / math.sqrt(v1 + v2)):.3f} (κ_{lo} {m1:.4f}, κ_{hi} {m2:.4f}; hậu nghiệm xem như độc lập giữa các tầm).")
        mo = {"month": 1, "quarter": 3, "year": 12}
        L.append("- Lưu ý: κ đo bằng lợi suất của cả tầm, nên tầm dài tự có κ lớn hơn. Quy về mỗi tháng: "
                 + ", ".join(f"{h} {pk(h)[0] / mo[h]:.4f}" for h in ("month", "quarter", "year"))
                 + ". Theo đơn vị mỗi tháng, chưa thấy κ tăng theo tầm.")
    L += ["", "Cuối đoạn kiểm định (bản giả ngoài mẫu, hậu nghiệm tại kỳ lập cuối năm 2022):", ""]
    last = pth[(pth["run"] == "validation") & (pth["date"] <= lock.VALID_END)].sort_values("date").groupby("horizon").tail(1)
    for _, r in last.iterrows():
        k = f"κ {r['kappa_mean']:.4f} (P>0 {r['p_kappa_pos']:.3f}), " if "kappa_mean" in r and pd.notna(r.get("kappa_mean")) else ""
        L.append(f"- {r['horizon']}: {k}β {r['beta_mean']:.4f} (P>0 {r['p_beta_pos']:.3f})")
    L += ["", "## Ghi chú phương pháp", "",
          "- Bộ lọc chỉ dùng các kỳ có end_date sau mốc prior (bản kiểm định: sau 2014-12-31; bản v1.0: sau 2022-12-31), nên không kỳ nào vắt qua mốc bị bỏ. Giữa hai lần cập nhật, phương sai hậu nghiệm tăng Q mỗi kỳ đã trôi qua.",
          "- Hậu nghiệm của tầm chồng lấn là trung bình các chuỗi lệch pha; phương sai = trung bình phương sai các chuỗi cộng hiệp phương sai giữa trung bình các chuỗi. Trong một chuỗi, kỳ liền sau có thể chồng lên kỳ trước tối đa khoảng 3 tuần, vì tầm tính theo phiên còn ngày lập tính theo tháng.",
          "- Khoảng 80% của bản v1.0 hiệu chỉnh bằng phần dư của bản kiểm định (≤ 2022), không phải của chính bản v1.0 (bản v1.0 chưa có kỳ ngoài mẫu đến hạn).",
          "- Khối B: cấu hình chọn theo IC 2020–2022 trong 18 cấu hình rồi báo chính IC đó, nên IC của Khối B ở đây lạc quan (giống 0.9).",
          "- ω cho các ngày 2019–2020 bằng prior (chưa có cặp quý nào trước 2020), nên ICC đầu kỳ dùng ω chưa học từ dữ liệu.",
          ""]
    L += ["", "## Khối A", "", f"ω chung {hy['omega']:.3f} (90%: {hy['omega_lo90']:.3f}–{hy['omega_hi90']:.3f}), τ {hy['tau']:.3f}, "
          f"{hy['n_pairs']} cặp quý đến {hy['cutoff']}. Gibbs viết tay trên xấp xỉ chuẩn (không có PyMC).", "",
          "| Ngành ICB2 | ω | 90% | Số cặp |", "|---|---|---|---|"]
    for _, r in om.iterrows():
        L.append(f"| {r['sector']} | {r['omega_mean']:.3f} | {r['omega_lo90']:.3f}–{r['omega_hi90']:.3f} | {'' if pd.isna(r['n_pairs']) else int(r['n_pairs'])} |")
    L += ["", f"Dự báo ROE: dùng {ev['chosen'].iloc[0]} theo quy tắc ghi trước (results/v3/roe_forecast_eval.csv).", "",
          "| Tầm | Tín hiệu | IC | t | Số kỳ | Độ phủ |", "|---|---|---|---|---|---|"]
    for _, r in a.iterrows():
        L.append(f"| {r['horizon']} | {r['signal']} | {f(r['ic_mean'])} | {f(r['t_nw'],2)} | {int(r['n_periods'])} | {f(r['coverage'],3)} |")
    L.append(f"\nĐộ phủ ICC trên universe tháng 2020–2022: {a['coverage_universe_2020_2022'].iloc[0]:.3f}. Mẫu IC: 2019–2022.")
    if b is not None:
        L += ["", "## Khối B", "", "| Tầm | h | w | IC | t | Q5−Q1 (gộp) | Số cấu hình |", "|---|---|---|---|---|---|---|"]
        for _, r in b.iterrows():
            L.append(f"| {r['horizon']} | {int(r['h'])} | {r['w']} | {f(r['ic_mean'])} | {f(r['ic_t'],2)} | {f(r['q5_q1'])} | {int(r['configs_tried'])} |")
    (OUT / "validation_v3.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ holdout (không chạy trong phiên v3)
def holdout_v3(open_holdout: bool = False):
    """Đánh giá struct-1.0 và fm-0.9 trên 2023-01 đến 2026-11 (MỘT lần, sau khi Thịnh xác nhận).
    Điều kiện: results/v3/final_config_v3.json có confirmed = true và đã commit; holdout đã mở bằng
    `python -m vnq model holdout --open-holdout` (panel có lợi suất 2023–2026). Kết quả: results/v3/holdout_v3.md.
    Nếu holdout đã mở cho 0.9 trước khi final_config_v3.json được commit, kết quả v1.0 gắn nhãn đã xem trước."""
    from ..ledger import struct_version
    if not open_holdout:
        raise SystemExit("Cần --open-holdout.")
    if struct_version() != "1.0":
        raise lock.HoldoutLocked("final_config_v3.json chưa có confirmed = true hoặc chưa commit.")
    if not lock.holdout_opened():
        raise lock.HoldoutLocked("Panel chưa có lợi suất holdout: chạy `python -m vnq model holdout --open-holdout` trước.")
    run(live=False)        # bản v1.0 cập nhật bằng các kỳ 2023–2026 đã đến hạn trước mỗi ngày lập
    rows = []
    for hz in ("week", "month", "quarter", "year"):
        lv = pd.read_parquet(OUT / f"bayes_live_{hz}.parquet")
        ev = lv[(lv["date"] >= lock.HOLDOUT_START) & (lv["date"] <= lock.HOLDOUT_END)]
        rows.append({"horizon": hz, "model": "struct-1.0", **metrics(ev, hz, "mu")})
    opened = [json.loads(l) for l in (RESULTS / "holdout_opened.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    from ..ledger import _git
    v3_commit_time = _git("log", "-1", "--format=%cI", "--", "results/v3/final_config_v3.json")
    seen = any(o.get("kind", "open") == "open" and o["at"] < v3_commit_time for o in opened)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "holdout_v3.csv", index=False)
    note = ("Đã xem trước: holdout đã mở cho fm-0.9 trước khi cấu hình v1.0 được chốt. Chỉ sổ ghi trực tiếp là phép thử sạch."
            if seen else "Holdout mở sau khi cấu hình v1.0 được chốt.")
    (OUT / "holdout_v3.md").write_text("# Holdout 2023–2026: struct-1.0\n\n" + note + "\n\n" + df.round(4).to_markdown(index=False) + "\n",
                                       encoding="utf-8")
