"""Khối A (prompt v3, Bước 1): giá trị nội tại và chi phí vốn ngầm định (ICC).

1. Bảng quý theo mã (as-of theo known_date): B = vốn chủ sở hữu thuộc công ty mẹ (bsa78),
   NI = lợi nhuận sau thuế thuộc công ty mẹ cộng 4 quý (isa22), ROE = NI / trung bình B đầu và cuối kỳ.
   Bỏ B <= 0 và mã có dưới 4 quý. Winsorize ROE 1% và 99% theo từng ngày (theo quý báo cáo khi ước lượng ω).
2. ROE thặng dư x = ROE - trung vị chéo; x_{t+4q} = ω_s x_t + ε (Ohlson 1995). ω_s theo ngành ICB cấp 2,
   phân cấp ω_s ~ N(ω, τ²), ω ~ N(0,7; 0,15²), τ ~ Half-Normal(0,2).
   Cách ước lượng: Gibbs viết tay (không có PyMC) trên xấp xỉ chuẩn của khả năng: ω̂_s ~ N(ω_s, se_s²), ω̂_s là
   hệ số OLS không hằng số trong ngành s, se_s phân cụm theo mã (các cặp quý của cùng một mã chồng lấn).
   τ lấy mẫu bằng Metropolis trên log τ.
3. Dự báo ROE 1 và 2 năm: baseline ROÊ_k = trung vị_t + ω_s^k x_t. Ứng viên LightGBM, huấn luyện lại đầu mỗi năm
   chỉ với cặp có known_date của năm đích trước ngày huấn luyện. Quy tắc chọn ghi trước: ML nếu sai số tuyệt
   đối trung vị (tầm 1 năm) thấp hơn baseline ở ít nhất 2 trong 3 năm 2020, 2021, 2022.
4. ICC: P = B [1 + Σ_{k=1,2} (ROÊ_k - r)/(1+r)^k + TV], TV = (ROÊ_2 - r)/(1+r)^2 · ω/(1+r-ω)
   (phần thặng dư năm 2 phai theo ω mỗi năm từ năm 3 đến vô hạn). Giải r bằng brentq trên [-0,05; 0,60].
   ω dùng trong TV cắt về [0; 0,94] để chuỗi hội tụ.
Mọi ước lượng chỉ dùng BCTC có known_date <= 2022-12-31; ω cho ngày t thuộc năm Y <= 2022 ước lượng lại
đầu năm Y với dữ liệu đã biết trước ngày đó; từ 2023 dùng bản ước lượng đến 2022-12-31 (bản v1.0).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from ..config import PARQUET, RESULTS
from ..features import fs_quarterly_table
from .stats import nw_tstat, rank_ic

OUT = RESULTS / "v3"
FS_CUTOFF = pd.Timestamp("2022-12-31")
PRIOR_W, PRIOR_W_SD, TAU_SD = 0.7, 0.15, 0.2
R_LO, R_HI = -0.05, 0.60
W_MAX = 0.94   # < 1 + R_LO để TV hữu hạn trên cả khoảng tìm nghiệm
FRESH_DAYS = 730


# ------------------------------------------------------------------ bảng quý
def quarterly(fs: pd.DataFrame, sectors: pd.Series) -> pd.DataFrame:
    """Một dòng mỗi (mã, quý) với B, NI 4 quý, ROE và các biến cho ML. known_date = ngày công bố quý đó."""
    t = fs_quarterly_table(fs).dropna(subset=["known_date"])
    t["known_date"] = pd.to_datetime(t["known_date"]).astype("datetime64[ns]")
    q = fs[fs["lengthReport"].between(1, 4)]
    rev = None
    for c in ("isa3_is", "isa1_is"):
        if c in q:
            v = pd.to_numeric(q[c], errors="coerce")
            rev = v if rev is None else rev.where(rev.notna() & (rev != 0), v)
    rv = pd.DataFrame({"symbol": q["symbol"], "qid": q["yearReport"].astype(int) * 4 + q["lengthReport"].astype(int) - 1,
                       "rev": rev}).drop_duplicates(["symbol", "qid"], keep="last")
    t = t.merge(rv, on=["symbol", "qid"], how="left").sort_values(["symbol", "qid"]).reset_index(drop=True)
    g = t.groupby("symbol")
    consec = (t["qid"] - g["qid"].shift(3)) == 3
    t["rev_ttm"] = g["rev"].transform(lambda s: s.rolling(4, min_periods=4).sum()).where(consec)
    lag = t[["symbol", "qid", "rev_ttm", "ni_ttm"]].assign(qid=lambda d: d["qid"] + 4)
    t = t.merge(lag, on=["symbol", "qid"], how="left", suffixes=("", "_l4"))
    # Q4 (v6): mọi số lấy từ quý khác chỉ dùng khi quý đó đã biết tại known_date của dòng này
    # (known_date là ngày cập nhật muộn nhất, quý cũ có thể biết muộn hơn quý mới). Thiếu thì NaN.
    kdn = t[["symbol", "qid", "known_date"]]
    def kd_max(lo: int, hi: int) -> pd.Series:
        """known_date muộn nhất của các quý q-hi..q-lo (NaT nếu thiếu quý nào)."""
        out = None
        for k in range(lo, hi + 1):
            v = t[["symbol", "qid"]].merge(kdn.assign(qid=kdn["qid"] + k), on=["symbol", "qid"], how="left")["known_date"]
            out = v if out is None else out.where(out >= v, v).where(v.notna() & out.notna())
        return out.set_axis(t.index)
    own = t["known_date"]
    late4 = ~(kd_max(0, 4) <= own)
    t.loc[late4, ["ROE", "ni_ttm", "INV", "ACC", "rev_ttm", "equity_l4", "assets_l4"]] = np.nan
    late8 = ~(kd_max(4, 7) <= own)
    t.loc[late8, ["rev_ttm_l4", "ni_ttm_l4"]] = np.nan
    t["_kde"] = kd_max(0, 4)
    t["B"] = t["equity"]
    t["nq"] = t.groupby("symbol").cumcount() + 1
    ok = (t["B"] > 0) & (t["equity_l4"] > 0) & t["ROE"].notna() & (t["nq"] >= 4)
    t = t[ok].copy()
    t["rev_g"] = t["rev_ttm"] / t["rev_ttm_l4"].where(t["rev_ttm_l4"] > 0) - 1
    t["ni_g"] = (t["ni_ttm"] - t["ni_ttm_l4"]) / ((t["equity"] + t["equity_l4"]) / 2)
    t["log_assets"] = np.log(t["assets"].where(t["assets"] > 0))
    t["sector"] = t["symbol"].map(sectors).fillna("other")
    # trễ ROE 1..7 quý (theo qid, không theo thứ tự dòng)
    base = t[["symbol", "qid", "ROE", "_kde"]]
    for k in range(1, 8):
        t = t.merge(base.assign(qid=base["qid"] + k).rename(columns={"ROE": f"roe_l{k}", "_kde": "_kl"}),
                    on=["symbol", "qid"], how="left")
        t.loc[~(t["_kl"] <= t["known_date"]), f"roe_l{k}"] = np.nan
        t = t.drop(columns="_kl")
    return t.drop(columns="_kde").reset_index(drop=True)


def winsor(s: pd.Series, by: pd.Series, lo=0.01, hi=0.99) -> pd.Series:
    q = s.groupby(by).transform(lambda x: x.quantile(lo)), s.groupby(by).transform(lambda x: x.quantile(hi))
    return s.clip(q[0], q[1])


def asof(tab: pd.DataFrame, grid: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Tại mỗi (date, symbol) của grid: dòng quý mới nhất (qid lớn nhất) đã có known_date <= date,
    và known_date không quá FRESH_DAYS ngày. Giống features.fundamental_features."""
    e = tab.sort_values(["symbol", "known_date", "qid"]).copy()
    e["qmax"] = e.groupby("symbol")["qid"].cummax()
    e = e[e["qid"] == e["qmax"]].drop_duplicates(["symbol", "known_date"], keep="last")
    e = e[["symbol", "known_date", "qid", *cols]].sort_values("known_date")
    e["known_date"] = e["known_date"].astype("datetime64[ns]")
    g = grid[["date", "symbol"]].sort_values("date").copy()
    g["date"] = g["date"].astype("datetime64[ns]")
    m = pd.merge_asof(g, e, left_on="date", right_on="known_date", by="symbol", direction="backward")
    stale = (m["date"] - m["known_date"]).dt.days > FRESH_DAYS
    m.loc[stale, ["qid", "known_date", *cols]] = np.nan
    return m


# ------------------------------------------------------------------ ω phân cấp
def omega_pairs(qt: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Cặp (x_t, x_{t+4q}) với known_date của quý đích <= cutoff. x lệch khỏi trung vị chéo theo quý báo cáo."""
    q = qt[qt["known_date"] <= cutoff][["symbol", "qid", "sector", "ROE", "known_date"]].copy()
    if q.empty:
        return q.assign(x=[], x4=[])
    q["roe_w"] = winsor(q["ROE"], q["qid"])
    q["x"] = q["roe_w"] - q.groupby("qid")["roe_w"].transform("median")
    nxt = q[["symbol", "qid", "x"]].assign(qid=lambda d: d["qid"] - 4).rename(columns={"x": "x4"})
    return q.merge(nxt, on=["symbol", "qid"], how="inner").dropna(subset=["x", "x4"])


def sector_ols(pairs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for s, g in pairs.groupby("sector"):
        x, y = g["x"].to_numpy(), g["x4"].to_numpy()
        sxx = x @ x
        if len(g) < 10 or sxx <= 0:
            continue
        b = (x @ y) / sxx
        e = y - b * x
        sc = pd.Series(x * e).groupby(g["symbol"].to_numpy()).sum().to_numpy()
        se = math.sqrt((sc @ sc) * len(sc) / max(len(sc) - 1, 1)) / sxx
        rows.append({"sector": s, "w_ols": b, "se": max(se, 1e-4), "n_pairs": len(g), "n_firms": len(sc)})
    return pd.DataFrame(rows, columns=["sector", "w_ols", "se", "n_pairs", "n_firms"])


def gibbs(est: pd.DataFrame, sectors: list[str], n_iter=20000, burn=5000, seed=0) -> tuple[pd.DataFrame, dict]:
    """Hậu nghiệm ω_s (mọi ngành trong `sectors`, ngành không có dữ liệu lấy từ phân phối chung)."""
    rng = np.random.default_rng(seed)
    e = est.set_index("sector").reindex(sectors)
    have = e["w_ols"].astype(float).notna().to_numpy()
    y = e["w_ols"].astype(float).fillna(0).to_numpy()
    v = e["se"].astype(float).fillna(1).to_numpy() ** 2
    S = len(sectors)
    w, tau = PRIOR_W, 0.1
    ws = np.full(S, PRIOR_W)
    draws_s, draws_w, draws_t = [], [], []
    for it in range(n_iter):
        # ω_s | ω, τ
        prec = 1 / tau**2 + np.where(have, 1 / v, 0)
        mean = (w / tau**2 + np.where(have, y / v, 0)) / prec
        ws = mean + rng.standard_normal(S) / np.sqrt(prec)
        # ω | ω_s, τ
        p = 1 / PRIOR_W_SD**2 + S / tau**2
        m = (PRIOR_W / PRIOR_W_SD**2 + ws.sum() / tau**2) / p
        w = m + rng.standard_normal() / math.sqrt(p)
        # τ | ω_s, ω  (Metropolis trên log τ; prior Half-Normal(0,2), Jacobian τ)
        def lp(t):
            return -S * math.log(t) - ((ws - w) ** 2).sum() / (2 * t * t) - t * t / (2 * TAU_SD**2) + math.log(t)
        prop = tau * math.exp(0.3 * rng.standard_normal())
        if math.log(rng.random()) < lp(prop) - lp(tau):
            tau = prop
        if it >= burn:
            draws_s.append(ws.copy()); draws_w.append(w); draws_t.append(tau)
    D = np.array(draws_s)
    post = pd.DataFrame({"sector": sectors, "omega_mean": D.mean(0), "omega_lo90": np.quantile(D, 0.05, 0),
                         "omega_hi90": np.quantile(D, 0.95, 0), "p_omega_in_01": ((D >= 0) & (D <= 1)).mean(0)})
    post = post.merge(est, on="sector", how="left")
    hyper = {"omega": float(np.mean(draws_w)), "omega_lo90": float(np.quantile(draws_w, 0.05)),
             "omega_hi90": float(np.quantile(draws_w, 0.95)), "tau": float(np.mean(draws_t)), "draws": len(D)}
    return post, hyper


def fit_omega(qt: pd.DataFrame, cutoff: pd.Timestamp, sectors: list[str]) -> tuple[pd.DataFrame, dict]:
    pr = omega_pairs(qt, cutoff)
    post, hyper = gibbs(sector_ols(pr), sectors)
    hyper.update({"cutoff": str(cutoff.date()), "n_pairs": int(len(pr))})
    return post, hyper


# ------------------------------------------------------------------ ICC
def icc_eq(r, pb, r1, r2, w):
    """Hàm có nghiệm tại ICC: vế phải chia B trừ P/B."""
    w = min(max(w, 0.0), W_MAX)
    tv = (r2 - r) / (1 + r) ** 2 * w / (1 + r - w)
    return 1 + (r1 - r) / (1 + r) + (r2 - r) / (1 + r) ** 2 + tv - pb


def solve_icc(pb, r1, r2, w) -> float:
    if not all(np.isfinite([pb, r1, r2, w])) or pb <= 0:
        return float("nan")
    a, b = icc_eq(R_LO, pb, r1, r2, w), icc_eq(R_HI, pb, r1, r2, w)
    if not (np.isfinite(a) and np.isfinite(b)) or a * b > 0:
        return float("nan")
    return float(brentq(icc_eq, R_LO, R_HI, args=(pb, r1, r2, w), xtol=1e-8))


def icc_closed_w0(pb, r1, r2):
    """Dạng đóng khi ω = 0. Với u = 1 + r: 1 + (r1 - r)/u + (r2 - r)/u² = pb  <=>  pb u² - r1 u - (r2 + 1) = 0.
    Lấy nghiệm dương."""
    u = (r1 + math.sqrt(r1 * r1 + 4 * pb * (r2 + 1))) / (2 * pb)
    return u - 1


# ------------------------------------------------------------------ dự báo ROE
ML_FEATS = ["ROE", *[f"roe_l{k}" for k in range(1, 8)], "rev_g", "ni_g", "ACC", "log_assets", "SIZE", "MOM", "sector_c"]


def _lgbm():
    import lightgbm as lgb
    return lgb.LGBMRegressor(objective="regression_l1", n_estimators=300, learning_rate=0.05, num_leaves=15,
                             min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                             random_state=0, verbose=-1)


def build_panel(qt: pd.DataFrame, grid: pd.DataFrame) -> pd.DataFrame:
    """Bảng tháng (date, symbol) as-of với ROE, B, đích ROE 1 và 2 năm (quý +4, +8) cùng known_date của đích."""
    cols = ["B", "ROE", "sector", *[f"roe_l{k}" for k in range(1, 8)], "rev_g", "ni_g", "ACC", "log_assets"]
    m = asof(qt, grid, cols)
    m = m.merge(grid, on=["date", "symbol"], how="left")
    tg = qt[["symbol", "qid", "ROE", "known_date"]]
    for k, lag in (("1", 4), ("2", 8)):
        t = tg.assign(qid=tg["qid"] - lag).rename(columns={"ROE": f"roe_t{k}", "known_date": f"kd_t{k}"})
        m = m.merge(t, on=["symbol", "qid"], how="left")
    m["roe_w"] = winsor(m["ROE"], m["date"])
    m["med"] = m.groupby("date")["roe_w"].transform("median")
    m["x"] = m["roe_w"] - m["med"]
    m["sector_c"] = m["sector"].astype("category").cat.codes
    return m.sort_values(["date", "symbol"]).reset_index(drop=True)


def omega_for_dates(qt, dates, sectors) -> tuple[pd.DataFrame, dict]:
    """ω_s cho mỗi ngày: năm Y <= 2023 dùng bản ước lượng đầu năm Y (dữ liệu trước 01/01/Y);
    từ 2023 dùng bản đến 2022-12-31."""
    fits, rows = {}, []
    for Y in sorted({min(d.year, 2023) for d in dates}):
        cut = pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=1)
        post, hyper = fit_omega(qt, cut, sectors)
        fits[Y] = (post, hyper)
        rows.append(post.assign(fit_year=Y)[["fit_year", "sector", "omega_mean"]])
    return pd.concat(rows, ignore_index=True), fits


def forecasts(m: pd.DataFrame, om: pd.DataFrame) -> pd.DataFrame:
    """Baseline ROÊ_1, ROÊ_2 và ML ROÊ_1, ROÊ_2 (huấn luyện đầu mỗi năm)."""
    m = m.copy()
    m["fit_year"] = m["date"].dt.year.clip(upper=2023)
    m = m.merge(om, on=["fit_year", "sector"], how="left")
    w = m["omega_mean"].clip(0, W_MAX)
    m["b_roe1"] = m["med"] + w * m["x"]
    m["b_roe2"] = m["med"] + w**2 * m["x"]
    for k in ("1", "2"):
        m[f"ml_roe{k}"] = np.nan
        for Y in sorted(m["date"].dt.year.unique()):
            cut = pd.Timestamp(f"{min(Y, 2023)}-01-01")
            tr = m[(m["date"] < cut) & (m[f"kd_t{k}"] < cut) & (m[f"kd_t{k}"] <= FS_CUTOFF)].dropna(subset=["ROE", f"roe_t{k}"])
            tr = tr.drop_duplicates(["symbol", "qid"], keep="last")   # một dòng mỗi quý báo cáo
            idx = (m["date"].dt.year == Y) & m["ROE"].notna()
            if len(tr) < 200 or not idx.any():
                continue
            y = tr[f"roe_t{k}"].clip(*tr[f"roe_t{k}"].quantile([0.01, 0.99]))
            mdl = _lgbm().fit(tr[ML_FEATS], y)
            m.loc[idx, f"ml_roe{k}"] = mdl.predict(m.loc[idx, ML_FEATS])
    return m


def forecast_eval(m: pd.DataFrame) -> tuple[pd.DataFrame, bool]:
    """MAE trung vị theo năm công bố của quý đích (2020, 2021, 2022), một dòng mỗi (mã, quý gốc, tầm).
    So ML với baseline trên cùng các dòng ML có dự báo. Năm ML có dự báo cho dưới một nửa số dòng
    (chưa đủ dữ liệu huấn luyện) tính là ML không thấp hơn."""
    rows = []
    for k in ("1", "2"):
        d = m.dropna(subset=["ROE", f"roe_t{k}"])
        d = d[d[f"kd_t{k}"] <= FS_CUTOFF].drop_duplicates(["symbol", "qid"], keep="first")  # dự báo lần đầu sau khi quý gốc công bố
        for Y in (2020, 2021, 2022):
            g = d[d[f"kd_t{k}"].dt.year == Y]
            mb = float((g[f"roe_t{k}"] - g[f"b_roe{k}"]).abs().median()) if len(g) else np.nan
            gm = g.dropna(subset=[f"ml_roe{k}"])
            mm = float((gm[f"roe_t{k}"] - gm[f"ml_roe{k}"]).abs().median()) if len(gm) else np.nan
            mb_same = float((gm[f"roe_t{k}"] - gm[f"b_roe{k}"]).abs().median()) if len(gm) else np.nan
            rows.append({"horizon_years": int(k), "year": Y, "n": len(g), "mae_baseline": mb, "n_ml": len(gm),
                         "mae_ml": mm, "mae_baseline_same_rows": mb_same,
                         "ml_lower": bool(len(gm) >= 0.5 * max(len(g), 1) and mm < mb_same)})
    ev = pd.DataFrame(rows)
    one = ev[ev["horizon_years"] == 1]
    use_ml = int(one["ml_lower"].sum()) >= 2
    return ev, use_ml


def add_icc(m: pd.DataFrame, use_ml: bool) -> pd.DataFrame:
    m = m.copy()
    src = "ml" if use_ml else "b"
    m["roe1"], m["roe2"] = m[f"{src}_roe1"], m[f"{src}_roe2"]
    m["pb"] = m["cap"] / m["B"]
    m["icc"] = [solve_icc(pb, a, b, w) for pb, a, b, w in
                zip(m["pb"].to_numpy(), m["roe1"].to_numpy(), m["roe2"].to_numpy(), m["omega_mean"].to_numpy())]
    has_in = m[["pb", "roe1", "roe2", "omega_mean"]].notna().all(axis=1) & (m["pb"] > 0)
    m["icc_flag"] = np.where(~has_in, "no_input", np.where(m["icc"].isna(), "no_root", ""))
    m["icc_rel"] = m["icc"] - m.groupby("date")["icc"].transform("median")
    r = m.groupby("date")["icc"].rank(method="average")
    n = m.groupby("date")["icc"].transform("count")
    m["z_icc"] = ((r - 1) / (n - 1).where(n > 1) - 0.5)
    return m


# ------------------------------------------------------------------ kiểm định ghi trước
def ic_test(m: pd.DataFrame, panels: dict, start="2019-01-01", end="2022-12-31") -> pd.DataFrame:
    LAGS = {"month": 4, "quarter": 6, "year": 12}
    rows = []
    for hz, pnl in panels.items():
        d = pnl[(pnl["date"] >= start) & (pnl["date"] <= end)].merge(
            m[["date", "symbol", "icc_rel"]], on=["date", "symbol"], how="left").dropna(subset=["exc_fwd"])
        for sig, col in (("ICC_rel", "icc_rel"), ("BM", "raw_BM"), ("EP", "raw_EP")):
            ic = d.groupby("date").apply(lambda g: rank_ic(g[col], g["exc_fwd"]), include_groups=False).dropna()
            mu, t, n = nw_tstat(ic, LAGS[hz])
            cov = float(d[col].notna().mean())
            rows.append({"horizon": hz, "signal": sig, "ic_mean": mu, "t_nw": t, "n_periods": n,
                         "coverage": cov, "first": str(ic.index.min().date()) if n else "", "last": str(ic.index.max().date()) if n else "",
                         "note": "survivorship bias before 2022 (docs/survivorship.md)"})
    return pd.DataFrame(rows)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    fs = pd.read_parquet(PARQUET / "fs_quarterly_pit.parquet")
    ins = pd.read_parquet(PARQUET / "instruments.parquet")
    sectors = ins.drop_duplicates("symbol").set_index("symbol")["icbCode2"].astype(str)
    qt = quarterly(fs, sectors)
    sec_list = sorted(set(sectors.dropna()) | {"other"})
    # ω bản v1.0: dữ liệu đến 2022-12-31
    post, hyper = fit_omega(qt, FS_CUTOFF, sec_list)
    post = post[post["n_pairs"].notna() | post["sector"].isin(qt["sector"].unique())]
    post.to_csv(OUT / "omega.csv", index=False)
    pd.Series(hyper).to_json(OUT / "omega_hyper.json", force_ascii=False, indent=1)
    print(f"ω chung {hyper['omega']:.3f} [{hyper['omega_lo90']:.3f}; {hyper['omega_hi90']:.3f}], τ {hyper['tau']:.3f}, cặp {hyper['n_pairs']}")
    # bảng tháng: universe đủ thanh khoản theo tháng (features_month), từ 2019
    fm = pd.read_parquet(PARQUET / "features_month.parquet", columns=["date", "symbol", "cap", "raw_SIZE", "raw_MOM", "raw_BM", "raw_EP"])
    fm = fm[fm["date"] >= "2019-01-01"].rename(columns={"raw_SIZE": "SIZE", "raw_MOM": "MOM"})
    om, fits = omega_for_dates(qt, pd.DatetimeIndex(fm["date"].unique()), sec_list)
    m = build_panel(qt, fm)
    m = forecasts(m, om)
    ev, use_ml = forecast_eval(m)
    ev["rule"] = "ML if median abs error (1y) lower in >= 2 of 2020-2022; else baseline"
    ev["chosen"] = "ml" if use_ml else "baseline"
    ev.to_csv(OUT / "roe_forecast_eval.csv", index=False)
    print(ev.round(4).to_string(index=False))
    m = add_icc(m, use_ml)
    keep = ["date", "symbol", "sector", "qid", "known_date", "ROE", "x", "med", "omega_mean", "roe1", "roe2", "pb",
            "icc", "icc_rel", "z_icc", "icc_flag"]
    m[keep].to_parquet(OUT / "icc_panel.parquet", index=False)
    panels = {hz: pd.read_parquet(PARQUET / f"panel_{hz}.parquet", columns=["date", "symbol", "exc_fwd", "end_date", "raw_BM", "raw_EP"])
              for hz in ("month", "quarter", "year")}
    ic = ic_test(m, panels)
    v = m[(m["date"] >= "2020-01-01") & (m["date"] <= "2022-12-31")]
    ic["coverage_universe_2020_2022"] = float(v["icc"].notna().mean())
    ic.to_csv(OUT / "blockA_ic.csv", index=False)
    print(ic.round(4).to_string(index=False))
    flags = m.loc[m["date"] >= "2020-01-01", "icc_flag"].value_counts().to_dict()
    print("cờ ICC từ 2020:", flags, "độ phủ 2020–2022:", round(float(v["icc"].notna().mean()), 3))
    return post, hyper, ev, ic
