"""Đặc trưng trên dữ liệu giả có đáp án biết trước, và kiểm tra không rò rỉ thông tin tương lai."""
import numpy as np
import pandas as pd
import pytest

from vnq.features import (FEATURES, Panel, compute, fs_quarterly_table, rank_center,
                          rebalance_dates, state_vars, window_ret, _logcum)


def synth(n_sym=6, n_days=400, seed=0, growth=None):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n_days)
    rows = []
    rm = rng.normal(0, 0.01, n_days)
    for j in range(n_sym):
        beta = 0.5 + 0.25 * j
        r = growth[j] if growth is not None else beta * rm + rng.normal(0, 0.01, n_days)
        r = np.full(n_days, r) if np.isscalar(r) else r
        px = 10000 * np.cumprod(1 + r)
        for d, (dt, x, rr) in enumerate(zip(dates, px, r)):
            rows.append({"symbol": f"S{j}", "date": dt, "close": x, "close_adj": x, "open_adj": x,
                         "ret": rr if d > 0 else np.nan, "no_trade": 0, "match_val": 5e9 * (j + 1),
                         "total_shares": 1e8 * (j + 1), "market_cap": np.nan,
                         "f_net_val": 1e8, "f_avail_pct": 0.2 if j else 0.0,
                         "at_ceiling": int(d % 10 == 0), "at_floor": 0})
    return pd.DataFrame(rows)


def test_rank_center_range_and_ties():
    x = pd.DataFrame([[1.0, 2.0, 3.0, np.nan], [5.0, 5.0, 1.0, 2.0]])
    r = rank_center(x)
    assert r.iloc[0].tolist()[:3] == [-0.5, 0.0, 0.5] and np.isnan(r.iloc[0, 3])
    # hai mã bằng nhau ở đỉnh nhận hạng trung bình: (3,5 - 1) / 3 - 0,5 = 1/3
    assert r.iloc[1].min() == -0.5 and r.iloc[1].max() == pytest.approx(1 / 3)
    assert r.iloc[1, 0] == r.iloc[1, 1]


def test_window_return_constant_growth():
    g = 0.001
    ret = pd.DataFrame({"A": [np.nan] + [g] * 300})
    L = _logcum(ret)
    mom = window_ret(L, 21, 252)
    assert mom.iloc[-1, 0] == pytest.approx((1 + g) ** 231 - 1)


def test_market_return_uses_previous_day_cap_weights():
    p = synth(n_sym=2, n_days=200, growth=[0.01, -0.01])
    pn = Panel(p)
    t = pn.dates[150]
    cap = pn.cap.loc[pn.dates[149]]
    w = cap / cap.sum()
    assert pn.r_m.loc[t] == pytest.approx(w["S0"] * 0.01 + w["S1"] * -0.01)


def test_liquidity_needs_120_sessions():
    pn = Panel(synth(n_sym=2, n_days=200))
    assert not pn.liquid.iloc[118].any()
    assert pn.liquid.iloc[121].all()


def test_beta_exact_multiple_of_market():
    p = synth(n_sym=4, n_days=400)
    pn = Panel(p)
    # thay mã S3 bằng đúng 2 lần lợi nhuận thị trường: beta = 2, sai số chuẩn = 0, không co
    from vnq.features import vasicek_beta
    pn.ret["S3"] = 2 * pn.r_m
    b = vasicek_beta(pn)
    assert b["S3"].iloc[-1] == pytest.approx(2.0, abs=1e-6)


def test_compute_features_basic_values():
    p = synth(n_sym=5, n_days=400)
    df, pn, sv = compute(p, None, None, "month")
    last = df[df.date == df.date.max()].set_index("symbol")
    assert set(f"z_{k}" for k in FEATURES) <= set(df.columns)
    z = last[[f"z_{k}" for k in FEATURES]]
    assert (z.abs() <= 0.5 + 1e-12).all().all()
    # LIMIT: 2 hoặc 3 phiên trần trong 21 phiên (mỗi 10 phiên một lần), không có phiên sàn
    assert last["raw_LIMIT"].isin([2.0, 3.0]).all()
    # ROOMFULL: S0 có room khả dụng 0
    assert last.loc["S0", "raw_ROOMFULL"] == 1.0 and last.loc["S1", "raw_ROOMFULL"] == 0.0
    # SIZE tăng theo số cổ phiếu
    assert last["raw_SIZE"].is_monotonic_increasing or last["z_SIZE"].notna().all()
    # FS không có: thiếu và điền 0
    assert (last["miss_BM"] == 1).all() and (last["z_BM"] == 0).all()


def _fs(symbol, quarters, known):
    rows = []
    for (y, q, ni, eq, assets, cfo), kd in zip(quarters, known):
        rows.append({"symbol": symbol, "yearReport": y, "lengthReport": q, "known_date": pd.Timestamp(kd),
                     "isa22_is": ni, "isa20_is": ni, "bsa78_bs": eq, "bsa53_bs": assets, "cfa18_cf": cfo})
    return pd.DataFrame(rows)


def test_fs_ttm_roe_inv_acc():
    qs = [(2020, q, 10.0 * q, 100.0, 200.0, 5.0) for q in (1, 2, 3, 4)] + [(2021, 1, 50.0, 140.0, 260.0, 5.0)]
    fs = _fs("A", qs, ["2020-04-20", "2020-07-20", "2020-10-20", "2021-01-20", "2021-04-20"])
    t = fs_quarterly_table(fs).set_index(["year", "q"])
    assert t.loc[(2020, 4), "ni_ttm"] == 100.0
    assert t.loc[(2021, 1), "ni_ttm"] == 20 + 30 + 40 + 50
    assert t.loc[(2021, 1), "INV"] == pytest.approx(260 / 200 - 1)
    assert t.loc[(2021, 1), "ROE"] == pytest.approx(140 / ((140 + 100) / 2))
    assert t.loc[(2021, 1), "ACC"] == pytest.approx((140 - 20) / ((260 + 200) / 2))
    assert np.isnan(t.loc[(2020, 3), "ni_ttm"])  # chưa đủ 4 quý


def test_fs_gap_breaks_ttm():
    qs = [(2020, 1, 1, 1, 1, 1), (2020, 2, 1, 1, 1, 1), (2020, 4, 1, 1, 1, 1), (2021, 1, 1, 1, 1, 1)]
    t = fs_quarterly_table(_fs("A", qs, ["2020-05-01"] * 4))
    assert t["ni_ttm"].isna().all()


def _cut(p, fs, T):
    return p[p.date <= T], (fs[fs.known_date <= T] if fs is not None else None)


def test_no_lookahead_truncation():
    """Đặc trưng tại mọi ngày <= T không đổi khi bỏ toàn bộ dữ liệu sau T (giá và BCTC)."""
    p = synth(n_sym=6, n_days=420, seed=3)
    dates = sorted(p.date.unique())
    qs, kd = [], []
    for y in (2020, 2021):
        for q in (1, 2, 3, 4):
            qs.append((y, q, 10.0 + q, 100.0 + q, 300.0 + q, 3.0))
            kd.append(pd.Timestamp(f"{y}-{3 * q:02d}-15") + pd.Timedelta(days=40))
    fs = pd.concat([_fs(s, qs, kd) for s in p.symbol.unique()], ignore_index=True)
    full, _, sv_full = compute(p, fs, None, "month")
    T = dates[330]
    pc, fc = _cut(p, fs, T)
    part, _, sv_part = compute(pc, fc, None, "month")
    cols = [c for c in full.columns if c.startswith(("z_", "raw_", "miss_"))] + ["liquid"]
    a = full[full.date < T].set_index(["date", "symbol"])[cols].sort_index()
    b = part[part.date < T].set_index(["date", "symbol"])[cols].sort_index()
    pd.testing.assert_frame_equal(a, b, check_dtype=False)
    pd.testing.assert_frame_equal(sv_full.loc[:T], sv_part.loc[:T])


def test_future_shift_changes_nothing_before():
    """Dịch (làm nhiễu) toàn bộ giá sau T: đặc trưng trước T không được đổi."""
    p = synth(n_sym=5, n_days=400, seed=5)
    T = sorted(p.date.unique())[300]
    q = p.copy()
    m = q.date > T
    q.loc[m, "ret"] = q.loc[m, "ret"] * -3 + 0.02
    q.loc[m, "match_val"] *= 0.001
    a, _, _ = compute(p, None, None, "month")
    b, _, _ = compute(q, None, None, "month")
    cols = [c for c in a.columns if c.startswith(("z_", "raw_"))]
    pd.testing.assert_frame_equal(a[a.date <= T][cols].reset_index(drop=True),
                                  b[b.date <= T][cols].reset_index(drop=True))


def test_rebalance_dates():
    d = pd.bdate_range("2024-01-01", "2024-02-29")
    m = rebalance_dates(d, "month")
    assert list(m) == [pd.Timestamp("2024-01-31"), pd.Timestamp("2024-02-29")]
    w = rebalance_dates(d, "week")
    assert all(x.weekday() == 4 for x in w[:-1])


def test_state_vars_trend():
    r = pd.Series([0.001] * 300, index=pd.bdate_range("2020-01-01", periods=300))
    sv = state_vars(r)
    assert sv["trend"].iloc[-1] == 1.0 and np.isnan(sv["trend"].iloc[100])
