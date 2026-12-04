"""Hồ sơ mã trên dữ liệu giả có đáp án biết trước."""
import numpy as np
import pandas as pd
import pytest

from vnq.profile import events_at, fundamentals_at, market_at


def _fs(sym, quarters, known):
    rows = []
    for (y, q), kd in zip(quarters, known):
        rows.append({"symbol": sym, "yearReport": y, "lengthReport": q, "known_date": pd.Timestamp(kd),
                     "isa22_is": 10.0, "isa20_is": 10.0, "isa3_is": 100.0 if y == 2025 else 80.0,
                     "bsa78_bs": 400.0, "bsa53_bs": 1000.0})
    return pd.DataFrame(rows)


Q = [(2024, 1), (2024, 2), (2024, 3), (2024, 4), (2025, 1), (2025, 2), (2025, 3), (2025, 4)]
K = ["2024-05-01", "2024-08-01", "2024-11-01", "2025-02-01", "2025-05-01", "2025-08-01", "2025-11-01", "2026-02-01"]


def test_fundamentals_ttm_and_ratios():
    fs = _fs("A", Q, K)
    out = fundamentals_at(fs, pd.Series({"A": 800.0}), pd.Timestamp("2026-03-01")).loc["A"]
    assert out["pe"] == pytest.approx(800 / 40)          # LNST 4 quý = 40
    assert out["pb"] == pytest.approx(2.0)
    assert out["roe"] == pytest.approx(40 / 400)
    assert out["roa"] == pytest.approx(40 / 1000)
    assert out["margin"] == pytest.approx(40 / 400)       # doanh thu 4 quý 2025 = 400
    assert out["rev_g"] == pytest.approx(400 / 320 - 1)
    assert out["ni_g"] == pytest.approx(0.0)
    assert out["fs_quarter"] == "Q4/2025"


def test_fundamentals_use_only_known_quarters():
    fs = _fs("A", Q, K)
    out = fundamentals_at(fs, pd.Series({"A": 800.0}), pd.Timestamp("2026-01-15")).loc["A"]
    assert out["fs_quarter"] == "Q3/2025"                 # Q4/2025 chưa biết (known 01/02/2026)
    assert np.isnan(out["rev_g"])                         # cùng kỳ năm trước cần Q4/2023, không có


def test_loss_gives_no_pe():
    fs = _fs("A", Q, K).assign(isa22_is=-5.0, isa20_is=-5.0)
    out = fundamentals_at(fs, pd.Series({"A": 800.0}), pd.Timestamp("2026-03-01")).loc["A"]
    assert np.isnan(out["pe"]) and out["roe"] < 0 and np.isnan(out["ni_g"])


def test_market_window_sums_and_untraded_days_count_as_zero():
    d = pd.bdate_range("2026-01-01", periods=25)
    p = pd.DataFrame({"symbol": "A", "date": d, "market_cap": 1e12, "match_val": [0.0] * 5 + [2e9] * 20,
                      "match_vol": 1.0, "f_net_val": 1e8, "f_avail_pct": 0.3, "f_owned_pct": 0.19})
    p.loc[p.index[-1], "match_val"] = 0.0
    prop = pd.DataFrame({"symbol": "A", "tradingDate": d, "totalTradeNetValue": 5e7})
    m = market_at(p, prop, d[-1]).loc["A"]
    assert m["adv20"] == pytest.approx(2e9 * 19 / 20)
    assert m["fnet20"] == pytest.approx(20 * 1e8)
    assert m["pnet20"] == pytest.approx(20 * 5e7)
    assert m["room_left"] == pytest.approx(0.3)
    m2 = market_at(p, prop, d[10]).loc["A"]                # không dùng phiên sau T
    assert m2["fnet20"] == pytest.approx(11 * 1e8)


def test_events_only_after_known_date():
    ev = pd.DataFrame({"symbol": ["A", "A", "A"], "event_code": ["DIV", "ISS", "DIV"], "is_rights": [False, True, False],
                       "exright_date": pd.to_datetime(["2026-03-10", "2026-02-01", "2025-01-01"]),
                       "known_date": pd.to_datetime(["2026-02-20", "2026-01-10", "2024-12-01"]),
                       "eventTitleVi": ["Cổ tức", "Quyền mua", "Cũ"], "eventTitleEn": [None, None, None]})
    out = events_at(ev, pd.Timestamp("2026-02-15"))["A"]
    assert [e["kind"] for e in out] == ["RIGHTS"]          # cổ tức 10/03 chưa công bố; sự kiện 2025 quá cũ
    out = events_at(ev, pd.Timestamp("2026-02-25"))["A"]
    assert [(e["kind"], e["upcoming"]) for e in out] == [("RIGHTS", False), ("DIV", True)]


def test_risk_at_known_values():
    import types
    from vnq.profile import risk_at
    d = pd.bdate_range("2020-01-01", periods=300)
    rng = np.random.default_rng(0)
    m = pd.Series(rng.normal(0, 0.01, 300), index=d)
    ret = pd.DataFrame({"A": 2 * m, "B": rng.normal(0, 0.02, 300)}, index=d)
    ret.iloc[100, 1] = -0.5  # B: sụt 50% một phiên
    pn = types.SimpleNamespace(dates=d, ret=ret, r_m=m, no_trade=pd.DataFrame(False, index=d, columns=ret.columns),
                               present=pd.DataFrame(True, index=d, columns=ret.columns))
    out = risk_at(pn, d[-1])
    assert out.at["A", "beta"] == pytest.approx(2.0)
    assert out.at["A", "vol"] == pytest.approx(ret["A"].iloc[-252:].std() * np.sqrt(252))
    assert out.at["B", "mdd3"] <= -0.5
