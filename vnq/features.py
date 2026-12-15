"""Đặc trưng và biến trạng thái (giai đoạn 2).

Mọi đặc trưng tại ngày t chỉ dùng dữ liệu của phiên t trở về trước, và BCTC có known_date <= t.
Tính trên ma trận rộng (ngày x mã) để nhanh. Kiểm tra rò rỉ: tests/test_features.py cắt dữ liệu ở
ngày T rồi so đặc trưng các ngày <= T với bản tính trên toàn bộ dữ liệu.

Chuẩn hóa: thứ hạng cắt ngang mỗi ngày trên universe đủ thanh khoản, đưa về [-0,5; 0,5].
Thiếu: điền 0 và có cột miss_<tên> = 1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PARQUET

# tên -> (cơ chế, dấu tiên nghiệm)
SPEC = {
    "MOM": ("Phản ứng chậm với thông tin", +1),
    "REV": ("Phần bù cung cấp thanh khoản", -1),
    "ILLIQ": ("Phần bù thanh khoản", +1),
    "SIZE": ("Rủi ro, thông tin", -1),
    "BETA": ("Rủi ro hệ thống", 0),
    "MAX": ("Cầu xổ số", -1),
    "LIMIT": ("Biên độ chặn áp lực cầu", 0),
    "FFLOW": ("Cầu từ nhà đầu tư có thông tin", +1),
    "ROOM": ("Ràng buộc cầu", 0),
    "ROOMFULL": ("Ràng buộc cầu", 0),
    "PROP": ("Tự doanh có thông tin", +1),
    "BM": ("q-factor: giá trị", +1),
    "EP": ("q-factor: lợi nhuận trên giá", +1),
    "ROE": ("q-factor: khả năng sinh lời", +1),
    "INV": ("q-factor: đầu tư", -1),
    "ACC": ("q-factor: dồn tích", -1),
}
FEATURES = list(SPEC)
MIN_VAL = 1e9      # trung vị giá trị khớp 20 phiên >= 1 tỷ đồng
MIN_HIST = 120     # ít nhất 120 phiên có dòng dữ liệu


# ------------------------------------------------------------------ helpers
def wide(p: pd.DataFrame, col: str) -> pd.DataFrame:
    return p.pivot(index="date", columns="symbol", values=col).sort_index()


def rank_center(x: pd.DataFrame, mask: pd.DataFrame | None = None) -> pd.DataFrame:
    """Thứ hạng cắt ngang mỗi hàng, đưa về [-0,5; 0,5]. Ngoài mask hoặc thiếu: NaN."""
    if mask is not None:
        x = x.where(mask)
    r = x.rank(axis=1, method="average")
    n = x.notna().sum(axis=1)
    out = (r.sub(1)).div((n - 1).where(n > 1), axis=0) - 0.5
    return out.where(n.gt(1).values[:, None] | out.isna(), 0.0)


def market_cap(p: pd.DataFrame) -> pd.Series:
    """Vốn hóa = giá gốc x số cổ phiếu lưu hành; thiếu thì dùng marketCap của nguồn."""
    cap = p["close"] * p["total_shares"]
    return cap.where(cap > 0, p.get("market_cap"))


class Panel:
    """Các ma trận rộng dùng chung."""

    def __init__(self, p: pd.DataFrame, prop: pd.DataFrame | None = None):
        p = p.copy()
        p["cap"] = market_cap(p)
        self.dates = pd.DatetimeIndex(sorted(p["date"].unique()))
        self.present = wide(p.assign(one=1.0), "one").reindex(self.dates).notna()
        self.syms = self.present.columns
        W = lambda c: wide(p, c).reindex(index=self.dates, columns=self.syms)
        self.ret = W("ret")
        self.no_trade = W("no_trade").fillna(1).astype(bool)
        self.val = W("match_val")
        self.cap = W("cap").ffill(limit=5)
        self.close_adj = W("close_adj")
        self.open_adj = W("open_adj")
        self.open = (W("open") if "open" in p else pd.DataFrame(np.nan, index=self.dates, columns=self.syms))
        self.ceiling = (W("ceiling") if "ceiling" in p else pd.DataFrame(np.nan, index=self.dates, columns=self.syms))
        self.floor = (W("floor") if "floor" in p else pd.DataFrame(np.nan, index=self.dates, columns=self.syms))
        self.f_net = W("f_net_val")
        self.f_avail = W("f_avail_pct")
        self.at_ceil = W("at_ceiling").fillna(0)
        self.at_floor = W("at_floor").fillna(0)
        self.prop = None
        if prop is not None and len(prop):
            pr = prop[["symbol", "tradingDate", "totalTradeNetValue"]].rename(columns={"tradingDate": "date"})
            pr = pr.dropna(subset=["date"]).drop_duplicates(["symbol", "date"], keep="last")
            self.prop = (pr.pivot(index="date", columns="symbol", values="totalTradeNetValue")
                         .reindex(index=self.dates, columns=self.syms))
        self.liquid = liquid_universe(self)
        self.r_m = market_returns(self)


def liquid_universe(pn: Panel) -> pd.DataFrame:
    """Trung vị giá trị khớp 20 phiên >= 1 tỷ đồng (ngày không khớp tính 0) và >= 120 phiên lịch sử."""
    v = pn.val.where(pn.present).fillna(0).where(pn.present.cumsum() > 0)
    med = v.rolling(20, min_periods=15).median()
    hist = pn.present.cumsum()
    alive = pn.present  # chỉ mã có dòng ngày đó (đã cắt DELISTED sau phiên cuối)
    return (med >= MIN_VAL) & (hist >= MIN_HIST) & alive


def market_returns(pn: Panel) -> pd.Series:
    """Lợi nhuận thị trường ngày t = tổng w_{t-1} r_t trên universe đủ thanh khoản ngày t-1,
    w tỷ lệ với vốn hóa cuối ngày t-1. Mã không có dòng ngày t (ngừng giao dịch) tính r = 0."""
    w = pn.cap.where(pn.liquid).shift(1)
    w = w.div(w.sum(axis=1), axis=0)
    r = pn.ret.fillna(0)
    rm = (w * r).sum(axis=1, min_count=1)
    return rm.where(w.notna().sum(axis=1) > 0)


def _logcum(ret: pd.DataFrame) -> pd.DataFrame:
    return np.log1p(ret.fillna(0).clip(lower=-0.99)).cumsum()


def window_ret(L: pd.DataFrame, end_lag: int, start_lag: int) -> pd.DataFrame:
    """Lợi nhuận từ cuối phiên t-start_lag tới cuối phiên t-end_lag."""
    return np.expm1(L.shift(end_lag) - L.shift(start_lag))


# ------------------------------------------------------------------ price-based features
def price_features(pn: Panel, rev_window: int = 21) -> dict[str, pd.DataFrame]:
    L = _logcum(pn.ret)
    cnt = pn.present.astype(float).cumsum()
    f = {}
    mom = window_ret(L, 21, 252)
    f["MOM"] = mom.where((cnt.shift(21) - cnt.shift(252)) >= 200)
    rev = window_ret(L, 0, rev_window)
    f["REV"] = rev.where((cnt - cnt.shift(rev_window)) >= 0.8 * rev_window)
    x = (pn.ret.abs() / pn.val).where(~pn.no_trade & (pn.val > 0))
    f["ILLIQ"] = x.rolling(63, min_periods=20).mean() * 1e9  # |r| trên mỗi tỷ đồng
    f["SIZE"] = np.log(pn.cap.where(pn.cap > 0))
    f["BETA"] = vasicek_beta(pn)
    f["MAX"] = pn.ret.where(~pn.no_trade).rolling(21, min_periods=15).max()
    f["LIMIT"] = (pn.at_ceil.rolling(21, min_periods=15).sum() - pn.at_floor.rolling(21, min_periods=15).sum()).where(pn.present)
    fn = pn.f_net.where(pn.present).fillna(0).rolling(20, min_periods=15).sum()
    f["FFLOW"] = (fn / pn.cap).where(pn.f_net.notna().rolling(20, min_periods=1).sum() > 0)
    f["ROOM"] = pn.f_avail.where(pn.present)
    f["ROOMFULL"] = (pn.f_avail < 0.01).astype(float).where(pn.f_avail.notna())
    if pn.prop is not None:
        has = pn.prop.notna().rolling(20, min_periods=1).sum() > 0
        pv = pn.prop.fillna(0).rolling(20, min_periods=15).sum()
        start = pd.Timestamp("2019-01-01")
        f["PROP"] = (pv / pn.cap).where(has & (pn.cap.index >= start)[:, None])
    else:
        f["PROP"] = pd.DataFrame(np.nan, index=pn.dates, columns=pn.syms)
    return f


def vasicek_beta(pn: Panel, window: int = 252, min_obs: int = 120) -> pd.DataFrame:
    """Beta OLS 252 phiên với lợi nhuận thị trường tự tính, bỏ ngày không khớp lệnh,
    co về 1: b* = (tau2 b + se2 * 1) / (tau2 + se2), tau2 = phương sai cắt ngang của b trên universe."""
    X = pn.ret.where(~pn.no_trade & pn.present)
    m = pd.DataFrame(np.repeat(pn.r_m.values[:, None], X.shape[1], axis=1), index=X.index, columns=X.columns)
    M = m.where(X.notna())
    X = X.where(M.notna())
    roll = lambda A: A.fillna(0).rolling(window, min_periods=1).sum()
    n = X.notna().astype(float).rolling(window, min_periods=1).sum()
    Sx, Sm, Sxm, Smm, Sxx = roll(X), roll(M), roll(X * M), roll(M * M), roll(X * X)
    sxm = Sxm - Sx * Sm / n
    smm = Smm - Sm * Sm / n
    sxx = Sxx - Sx * Sx / n
    b = sxm / smm.where(smm > 1e-12)
    resid = (sxx - b * sxm) / (n - 2)
    se2 = resid / smm
    b = b.where(n >= min_obs)
    tau2 = b.where(pn.liquid).var(axis=1)
    t2 = pd.DataFrame(np.repeat(tau2.values[:, None], b.shape[1], axis=1), index=b.index, columns=b.columns)
    return (t2 * b + se2) / (t2 + se2)


# ------------------------------------------------------------------ fundamentals
FS_FIELDS = {"equity": "bsa78_bs", "assets": "bsa53_bs", "ni": "isa22_is", "ni_all": "isa20_is", "cfo": "cfa18_cf"}


def fs_quarterly_table(fs: pd.DataFrame) -> pd.DataFrame:
    """Một dòng mỗi (mã, quý) với các khoản cần dùng, sắp theo thời gian.
    TTM = tổng 4 quý liên tiếp. Dòng tiền quý của nguồn là số riêng từng quý (kiểm tra trong
    tests/test_features.py::test_cfo_is_quarterly với dữ liệu thật khi có)."""
    q = fs[(fs["lengthReport"].between(1, 4))].copy()
    out = pd.DataFrame({"symbol": q["symbol"], "year": q["yearReport"].astype(int),
                        "q": q["lengthReport"].astype(int), "known_date": q["known_date"]})
    for k, c in FS_FIELDS.items():
        out[k] = pd.to_numeric(q[c], errors="coerce") if c in q else np.nan
    out["ni"] = out["ni"].where(out["ni"].notna() & (out["ni"] != 0), out["ni_all"])
    out["qid"] = out["year"] * 4 + out["q"] - 1
    out = out.sort_values(["symbol", "qid"]).reset_index(drop=True)
    g = out.groupby("symbol")
    consec = (out["qid"] - g["qid"].shift(3)) == 3
    for k in ("ni", "cfo"):
        out[f"{k}_ttm"] = g[k].transform(lambda s: s.rolling(4, min_periods=4).sum()).where(consec)
    lag4 = out[["symbol", "qid", "equity", "assets"]].assign(qid=lambda d: d["qid"] + 4)
    out = out.merge(lag4, on=["symbol", "qid"], how="left", suffixes=("", "_l4"))
    out["BM_book"] = out["equity"]
    out["ROE"] = out["ni_ttm"] / ((out["equity"] + out["equity_l4"]) / 2).where(lambda s: s > 0)
    out["INV"] = out["assets"] / out["assets_l4"].where(out["assets_l4"] > 0) - 1
    out["ACC"] = (out["ni_ttm"] - out["cfo_ttm"]) / ((out["assets"] + out["assets_l4"]) / 2).where(lambda s: s > 0)
    # known_date của dòng có số trễ 4 quý: dùng known_date muộn hơn của hai quý
    return out


def fs_pit_events(fs: pd.DataFrame) -> pd.DataFrame:
    """Giá trị cơ bản đúng thời điểm (Q4, v6). Một dòng mỗi (mã, ngày biết số e): quý q* lớn nhất
    có known_date <= e, và BM_book, ni_ttm, ROE, INV, ACC của q* tính chỉ từ các quý q*-4..q* đã
    biết tại e (quý chưa biết coi như thiếu). Trước v6 các số TTM và trễ 4 quý lấy cả quý cũ có
    known_date muộn hơn e (known_date là ngày cập nhật muộn nhất), tức dùng số chưa công bố.
    Kết quả bằng đúng bản tính trên dữ liệu cắt ở mọi T (tests/test_timing_real.py)."""
    q = fs[(fs["lengthReport"].between(1, 4))]
    t = pd.DataFrame({"symbol": q["symbol"].values,
                      "qid": (q["yearReport"].astype(int) * 4 + q["lengthReport"].astype(int) - 1).values,
                      "kd": pd.to_datetime(q["known_date"]).astype("datetime64[ns]").values})
    for k, c in FS_FIELDS.items():
        t[k] = pd.to_numeric(q[c], errors="coerce").values if c in q else np.nan
    t["ni"] = t["ni"].where(t["ni"].notna() & (t["ni"] != 0), t["ni_all"])
    t = t.dropna(subset=["kd"]).drop_duplicates(["symbol", "qid"], keep="last")
    t = t.sort_values(["symbol", "kd", "qid"]).reset_index(drop=True)
    t["qs"] = t.groupby("symbol")["qid"].cummax()
    ev = t.groupby(["symbol", "kd"], as_index=False)["qs"].max()
    base = t[["symbol", "qid", "kd", "equity", "assets", "ni", "cfo"]]
    lag = {}
    for k in range(5):
        m = ev.assign(qid=ev["qs"] - k).merge(base, on=["symbol", "qid"], how="left", suffixes=("", "_q"))
        known = m["kd_q"] <= m["kd"]
        lag[k] = m[["equity", "assets", "ni", "cfo"]].where(known, axis=0)
        if k == 0:
            ev["kd_star"] = m["kd_q"].values
    ni_ttm = sum(lag[k]["ni"] for k in range(4))
    cfo_ttm = sum(lag[k]["cfo"] for k in range(4))
    eq0, eq4, a0, a4 = lag[0]["equity"], lag[4]["equity"], lag[0]["assets"], lag[4]["assets"]
    ev["BM_book"] = eq0.values
    ev["ni_ttm"] = ni_ttm.values
    ev["ROE"] = (ni_ttm / ((eq0 + eq4) / 2).where(lambda s: s > 0)).values
    ev["INV"] = (a0 / a4.where(a4 > 0) - 1).values
    ev["ACC"] = ((ni_ttm - cfo_ttm) / ((a0 + a4) / 2).where(lambda s: s > 0)).values
    return ev.rename(columns={"kd": "known_date"})


def fundamental_features(pn: Panel, fs: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """As-of: tại ngày t lấy quý có known_date <= t mới nhất (theo quý báo cáo, không theo ngày);
    số TTM và trễ 4 quý chỉ từ các quý đã biết tại t (fs_pit_events)."""
    tab = fs_pit_events(fs)
    # ngày biết của quý q* (bỏ số quá cũ, > 2 năm), như trước
    kd_num = tab["kd_star"].values.astype("datetime64[D]").astype("int64").astype(float)
    stamp = tab.assign(kds=kd_num).pivot(index="known_date", columns="symbol", values="kds")
    stamp = stamp.reindex(columns=pn.syms)
    idx = pn.dates.union(stamp.index)
    stamp = stamp.reindex(idx).ffill().reindex(pn.dates)
    today = pn.dates.values.astype("datetime64[D]").astype("int64").astype(float)
    fresh = stamp.rsub(today, axis=0) <= 730
    out = {}
    for k in ("BM_book", "ni_ttm", "ROE", "INV", "ACC"):
        w = tab.pivot(index="known_date", columns="symbol", values=k).reindex(columns=pn.syms)
        w = w.reindex(idx).ffill().reindex(pn.dates)
        out[k] = w.where(fresh)
    cap = pn.cap
    feats = {"BM": out["BM_book"] / cap, "EP": out["ni_ttm"] / cap,
             "ROE": out["ROE"], "INV": out["INV"], "ACC": out["ACC"]}
    return {k: v.where(pn.present) for k, v in feats.items()}


# ------------------------------------------------------------------ state variables
def state_vars(r_m: pd.Series) -> pd.DataFrame:
    """sigma_m: độ lệch chuẩn 21 phiên của r_m (năm hóa), chuẩn hóa z-score trên cửa sổ mở rộng.
    trend: +1 nếu chỉ số tự tính trên MA200, -1 nếu dưới."""
    sig = r_m.rolling(21, min_periods=15).std() * np.sqrt(252)
    mu, sd = sig.expanding(min_periods=252).mean(), sig.expanding(min_periods=252).std()
    lvl = np.exp(np.log1p(r_m.fillna(0)).cumsum())
    ma = lvl.rolling(200, min_periods=200).mean()
    trend = np.where(ma.isna(), np.nan, np.where(lvl > ma, 1.0, -1.0))
    return pd.DataFrame({"sigma_m": sig, "sigma_z": (sig - mu) / sd, "trend": trend, "mkt_level": lvl}, index=r_m.index)


# ------------------------------------------------------------------ assembly
def rebalance_dates(dates: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """week, wm: phiên cuối mỗi tuần (thường là thứ Sáu); month: phiên cuối mỗi tháng.
    wm: ngày tuần nhưng đặc trưng định nghĩa như tầm tháng (đảo chiều 21 phiên), cho dự báo tầm tháng lập mỗi tuần."""
    s = pd.Series(dates, index=dates)
    key = dates.to_period("W-FRI") if freq in ("week", "wm") else dates.to_period("M")
    return pd.DatetimeIndex(s.groupby(key).max().values)


def compute(p: pd.DataFrame, fs: pd.DataFrame | None, prop: pd.DataFrame | None,
            freq: str = "month") -> tuple[pd.DataFrame, Panel, pd.DataFrame]:
    """Trả (bảng đặc trưng dài tại các ngày tái cân bằng, Panel, biến trạng thái)."""
    pn = Panel(p, prop)
    raw = price_features(pn, rev_window=5 if freq == "week" else 21)
    if fs is not None and len(fs):
        raw.update(fundamental_features(pn, fs))
    else:
        for k in ("BM", "EP", "ROE", "INV", "ACC"):
            raw[k] = pd.DataFrame(np.nan, index=pn.dates, columns=pn.syms)
    dates = rebalance_dates(pn.dates, freq)
    liq = pn.liquid.loc[dates]
    cols = {}
    for k in FEATURES:
        x = raw[k].loc[dates]
        z = rank_center(x, liq) if k != "ROOMFULL" else (x - 0.5).where(liq)
        cols[f"raw_{k}"] = x.stack(future_stack=True)
        cols[f"z_{k}"] = z.stack(future_stack=True)
    df = pd.DataFrame(cols)
    df.index.names = ["date", "symbol"]
    df["liquid"] = liq.stack(future_stack=True)
    df["cap"] = pn.cap.loc[dates].stack(future_stack=True)
    df = df[df["liquid"].fillna(False)].reset_index()
    for k in FEATURES:
        df[f"miss_{k}"] = df[f"z_{k}"].isna().astype("int8")
        df[f"z_{k}"] = df[f"z_{k}"].fillna(0.0)
    sv = state_vars(pn.r_m)
    return df, pn, sv


def coverage_report(df: pd.DataFrame) -> pd.DataFrame:
    """Tỷ lệ có dữ liệu (không thiếu) của từng đặc trưng theo năm, trên universe đủ thanh khoản."""
    y = df["date"].dt.year
    return (1 - df[[f"miss_{k}" for k in FEATURES]].groupby(y).mean()).rename(
        columns=lambda c: c.replace("miss_", "")).round(2)


def cli(argv):
    import argparse
    from .config import ROOT
    ap = argparse.ArgumentParser(prog="vnq features")
    ap.add_argument("--freq", default="month,week")
    a = ap.parse_args(argv)
    p = pd.read_parquet(PARQUET / "prices_daily.parquet")
    fs = pd.read_parquet(PARQUET / "fs_quarterly_pit.parquet") if (PARQUET / "fs_quarterly_pit.parquet").exists() else None
    prop = pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None
    for freq in a.freq.split(","):
        df, pn, sv = compute(p, fs, prop, freq)
        df.to_parquet(PARQUET / f"features_{freq}.parquet", index=False)
        cov = coverage_report(df)
        (ROOT / "docs").mkdir(exist_ok=True)
        print(f"features_{freq}: {len(df):,} dòng, {df['symbol'].nunique()} mã")
        print(cov.to_string())
        if freq == "month":
            sv.to_parquet(PARQUET / "state.parquet")
            pd.DataFrame({"r_m": pn.r_m}).to_parquet(PARQUET / "market.parquet")
            with open(ROOT / "docs" / "feature_coverage.md", "w", encoding="utf-8") as f:
                f.write("# Độ phủ đặc trưng theo năm (universe đủ thanh khoản, tần suất tháng)\n\n")
                f.write("Tỷ lệ mã có giá trị thật (không phải điền 0).\n\n")
                from .qa import _md
                f.write(_md(cov.reset_index(), 100))
