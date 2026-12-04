"""Danh mục thử nghiệm trên dữ liệu giả: chi phí, vùng giữ, luật trần/sàn."""
import numpy as np
import pandas as pd
import pytest

from vnq.features import Panel
from vnq.model.backtest import FEE, SELL_TAX, BTConfig, open_to_open, run


def prices(n_sym=6, n_days=200, growth=None, open_ceiling=None, open_floor=None):
    dates = pd.bdate_range("2020-01-01", periods=n_days)
    rows = []
    for j in range(n_sym):
        g = growth[j] if growth else 0.0
        px = 10000 * (1 + g) ** np.arange(n_days)
        for d, (dt, x) in enumerate(zip(dates, px)):
            ce, fl = x * 1.07, x * 0.93
            o = x
            if open_ceiling and (f"S{j}", d) in open_ceiling:
                o = ce
            if open_floor and (f"S{j}", d) in open_floor:
                o = fl
            rows.append({"symbol": f"S{j}", "date": dt, "close": x, "close_adj": x, "open_adj": x, "open": o,
                         "ceiling": ce, "floor": fl, "ret": g if d else np.nan, "no_trade": 0,
                         "match_val": 5e9, "total_shares": 1e8, "market_cap": np.nan, "f_net_val": 0,
                         "f_avail_pct": 0.3, "at_ceiling": 0, "at_floor": 0})
    return pd.DataFrame(rows)


def fc_from(pn, dates, scores):
    return pd.DataFrame([{"date": t, "symbol": s, "mu": v} for t in dates for s, v in scores.items()])


def test_open_to_open_constant_growth():
    pn = Panel(prices(n_sym=1, growth=[0.01]))
    d = pn.dates[[130, 140]]
    R = open_to_open(pn, d)
    assert R.iloc[0, 0] == pytest.approx(1.01 ** 10 - 1)


def test_costs_on_first_buy_and_no_trade_when_ranking_stable():
    pn = Panel(prices(n_sym=4, growth=[0.0, 0.0, 0.0, 0.0]))
    d = pn.dates[[130, 135, 140]]
    fc = fc_from(pn, d, {"S0": 4, "S1": 3, "S2": 2, "S3": 1})
    out = run(pn, fc, BTConfig(N=2, M=3))
    assert out["cost"].iloc[0] == pytest.approx(FEE)          # mua 100% danh mục
    assert out["turnover"].iloc[1] == pytest.approx(0.0, abs=1e-12)
    assert out["ret_gross"].iloc[0] == pytest.approx(0.0)


def test_hold_zone_keeps_name_until_rank_exceeds_M():
    pn = Panel(prices(n_sym=5))
    d = pn.dates[[130, 135, 140]]
    s1 = {"S0": 5, "S1": 4, "S2": 3, "S3": 2, "S4": 1}
    s2 = {"S2": 5, "S3": 4, "S0": 3, "S1": 2, "S4": 1}   # S0 hạng 3, S1 hạng 4
    fc = pd.concat([fc_from(pn, d[:1], s1), fc_from(pn, d[1:2], s2), fc_from(pn, d[2:], s2)])
    out = run(pn, fc, BTConfig(N=2, M=3))
    # kỳ 2: S0 (hạng 3 <= M) giữ lại, S1 (hạng 4) bán, mua S2
    assert out["n_new"].iloc[1] == 1
    sell_cost = 0.5 * (FEE + SELL_TAX)
    assert out["cost"].iloc[1] == pytest.approx(0.5 * FEE + sell_cost)


def test_cannot_buy_at_ceiling_or_sell_at_floor():
    pn0 = prices(n_sym=3, open_ceiling={("S0", 131)}, open_floor={("S1", 136)})
    pn = Panel(pn0)
    d = pn.dates[[130, 135, 140]]
    fc = pd.concat([fc_from(pn, d[:1], {"S0": 3, "S1": 2, "S2": 1}),
                    fc_from(pn, d[1:], {"S2": 3, "S0": 2, "S1": 1})])
    out = run(pn, fc, BTConfig(N=1, M=1))
    assert out["blocked_buys"].iloc[0] == 1      # S0 mở cửa ở giá trần: mua S1 thay
    assert out["n_new"].iloc[1] == 0             # S1 mở cửa ở giá sàn: không bán được, giữ
    assert out["n_hold"].iloc[1] == 1


def test_excess_vs_market():
    pn = Panel(prices(n_sym=2, growth=[0.01, 0.0]))
    d = pn.dates[[130, 140]]
    out = run(pn, fc_from(pn, d, {"S0": 2, "S1": 1}), BTConfig(N=1, M=1))
    r0 = 1.01 ** 10 - 1
    w0 = pn.cap.loc[d[0], "S0"] / pn.cap.loc[d[0]].sum()
    assert out["mkt"].iloc[0] == pytest.approx(w0 * r0)
    assert out["exc"].iloc[0] == pytest.approx((1 - FEE) * (1 + r0) - 1 - w0 * r0)
