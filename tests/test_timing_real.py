"""Q4 (PLAN_v6): mỗi tín hiệu tại ngày t chỉ dùng dữ liệu đến hết ngày t, kiểm trên dữ liệu thật.

Hai phép thử cho từng tín hiệu trong FEATURES (MOM, REV, BETA, ROOM, ... và nhóm cơ bản):
1. Cắt: bỏ mọi dòng giá sau T và mọi BCTC có known_date > T, tính lại; giá trị tại mọi ngày <= T
   phải giống hệt bản tính trên toàn bộ dữ liệu.
2. Nhiễu: thay mọi cột đầu vào sau T (lợi suất, giá, giá trị khớp, số cổ phiếu, room ngoại,
   mua bán ròng, trần sàn, BCTC công bố sau T) bằng số khác; giá trị tại mọi ngày <= T không đổi.

Dùng một tập con cố định 150 mã (cùng tập ở cả hai bản tính) để chạy nhanh. Bỏ qua khi không có
data/parquet (máy khác).
"""
import numpy as np
import pandas as pd
import pytest

from vnq.config import PARQUET
from vnq.features import FEATURES, compute

PX = PARQUET / "prices_daily.parquet"
FS = PARQUET / "fs_quarterly_pit.parquet"
pytestmark = pytest.mark.skipif(not PX.exists(), reason="no local parquet data")

COLS = ["date", "symbol", "close", "close_adj", "open_adj", "open", "ceiling", "floor", "ret", "no_trade",
        "match_val", "total_shares", "market_cap", "f_net_val", "f_avail_pct", "at_ceiling", "at_floor"]
CUTS = ["2015-06-30", "2021-06-30"]


@pytest.fixture(scope="module")
def data():
    p = pd.read_parquet(PX, columns=COLS)
    p = p[(p.date >= "2012-01-01") & (p.date <= "2022-12-31")]
    # 150 mã có nhiều phiên nhất trong 2014-2021 (cố định, không phụ thuộc T)
    keep = (p[(p.date >= "2014-01-01") & (p.date <= "2021-12-31")]
            .groupby("symbol")["match_val"].median().sort_values(ascending=False).index[:150])
    p = p[p.symbol.isin(keep)].reset_index(drop=True)
    fs = pd.read_parquet(FS) if FS.exists() else None
    if fs is not None:
        fs = fs[fs.symbol.isin(keep)].reset_index(drop=True)
        fs["known_date"] = pd.to_datetime(fs["known_date"])
    prop = None
    pp = PARQUET / "prop.parquet"
    if pp.exists():
        prop = pd.read_parquet(pp)
        prop = prop[prop.symbol.isin(keep)].reset_index(drop=True)
        prop["tradingDate"] = pd.to_datetime(prop["tradingDate"])
    full, _, _ = compute(p, fs, prop, "month")
    return p, fs, prop, full


def _frame(df, T):
    cols = [c for c in df.columns if c.startswith(("z_", "raw_", "miss_"))]
    return df[df.date <= T].set_index(["date", "symbol"])[cols].sort_index()


def _compare(a, b, T, how):
    bad = []
    for k in FEATURES:
        for pre in ("raw_", "z_"):
            c = pre + k
            x, y = a[c], b[c].reindex(a.index)
            same = np.isclose(x.values, y.values, rtol=1e-9, atol=1e-12, equal_nan=True)
            if not same.all():
                bad.append(f"{c}: {int((~same).sum())} dòng khác (vd {a.index[~same][0]})")
    assert not bad, f"{how} tại {T}: tín hiệu dùng dữ liệu sau T: " + "; ".join(bad)


@pytest.mark.parametrize("T", CUTS)
def test_signals_truncation(data, T):
    p, fs, prop, full = data
    T = pd.Timestamp(T)
    pc = p[p.date <= T]
    fc = fs[fs.known_date <= T] if fs is not None else None
    prc = prop[prop.tradingDate <= T] if prop is not None else None
    part, _, _ = compute(pc, fc, prc, "month")
    a, b = _frame(full, T), _frame(part, T)
    assert len(a) == len(b) and len(a) > 1000
    _compare(a, b, T, "Cắt")


@pytest.mark.parametrize("T", CUTS)
def test_signals_future_noise(data, T):
    p, fs, prop, full = data
    T = pd.Timestamp(T)
    rng = np.random.default_rng(7)
    q = p.copy()
    m = q.date > T
    n = int(m.sum())
    q.loc[m, "ret"] = rng.normal(0, 0.05, n)
    for c in ("close", "close_adj", "open_adj", "open", "ceiling", "floor"):
        q.loc[m, c] = q.loc[m, c] * rng.uniform(0.5, 1.5, n)
    q.loc[m, "match_val"] = q.loc[m, "match_val"] * rng.uniform(0, 3, n)
    q.loc[m, "total_shares"] = q.loc[m, "total_shares"] * 3
    q.loc[m, "f_net_val"] = rng.normal(0, 1e10, n)
    q.loc[m, "f_avail_pct"] = rng.uniform(0, 0.5, n)
    q["at_ceiling"] = q["at_ceiling"].astype(float); q["at_floor"] = q["at_floor"].astype(float)
    q.loc[m, "at_ceiling"] = rng.integers(0, 2, n)
    q.loc[m, "at_floor"] = rng.integers(0, 2, n)
    f2 = None
    if fs is not None:
        f2 = fs.copy()
        mf = f2.known_date > T
        for c in ("isa22_is", "isa20_is", "bsa78_bs", "bsa53_bs", "cfa18_cf"):
            if c in f2:
                f2.loc[mf, c] = pd.to_numeric(f2.loc[mf, c], errors="coerce") * -2 + 1e9
    pr2 = None
    if prop is not None:
        pr2 = prop.copy()
        pr2.loc[pr2.tradingDate > T, "totalTradeNetValue"] = 7e9
    noisy, _, _ = compute(q, f2, pr2, "month")
    _compare(_frame(full, T), _frame(noisy, T), T, "Nhiễu")
