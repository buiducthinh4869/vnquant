import math

import numpy as np
import pandas as pd
import pytest

from vnq.model import value as V


def test_icc_equals_roe_when_price_equals_book():
    for r0 in (0.0, 0.08, 0.15, 0.3):
        for w in (0.0, 0.5, 0.9):
            assert V.solve_icc(1.0, r0, r0, w) == pytest.approx(r0, abs=1e-7)


def test_icc_w0_matches_closed_form():
    for pb, r1, r2 in [(1.5, 0.2, 0.18), (0.7, 0.05, 0.06), (1.2, 0.2, 0.18)]:
        assert V.solve_icc(pb, r1, r2, 0.0) == pytest.approx(V.icc_closed_w0(pb, r1, r2), abs=1e-7)
    # tính tay: pb = 1,1, r1 = r2 = 0,2: 1,1u² - 0,2u - 1,2 = 0 -> u = (0,2 + sqrt(0,04 + 5,28)) / 2,2
    u = (0.2 + math.sqrt(0.04 + 4 * 1.1 * 1.2)) / 2.2
    assert V.solve_icc(1.1, 0.2, 0.2, 0.0) == pytest.approx(u - 1, abs=1e-7)


def test_icc_terminal_value_geometric():
    # TV = (r2 - r)/(1+r)^2 * w/(1+r-w): kiểm bằng tổng chuỗi cắt
    r, r2, w = 0.1, 0.2, 0.6
    tv = sum((r2 - r) * w ** (k - 2) / (1 + r) ** k for k in range(3, 400))
    pb = 1 + (0.25 - r) / (1 + r) + (r2 - r) / (1 + r) ** 2 + tv
    assert V.solve_icc(pb, 0.25, r2, w) == pytest.approx(r, abs=1e-7)


def test_icc_no_root_is_nan():
    assert math.isnan(V.solve_icc(50.0, 0.0, 0.0, 0.5))
    assert math.isnan(V.solve_icc(-1.0, 0.1, 0.1, 0.5))


def test_gibbs_recovers_sector_omegas():
    est = pd.DataFrame({"sector": list("abcd"), "w_ols": [0.5, 0.6, 0.7, 0.8], "se": [0.01] * 4,
                        "n_pairs": [100] * 4, "n_firms": [20] * 4})
    post, hyper = V.gibbs(est, list("abcde"), n_iter=6000, burn=1000)
    p = post.set_index("sector")["omega_mean"]
    assert p["a"] == pytest.approx(0.5, abs=0.02) and p["d"] == pytest.approx(0.8, abs=0.02)
    assert 0.55 < p["e"] < 0.75          # ngành không có dữ liệu lấy theo trung bình chung
    assert 0.55 < hyper["omega"] < 0.75


def test_omega_pairs_respect_cutoff():
    rows = []
    for s in ("A", "B", "C"):
        for q in range(8):
            rows.append({"symbol": s, "qid": 8000 + q, "sector": "x", "ROE": 0.1 + 0.01 * q * (s == "A"),
                         "known_date": pd.Timestamp("2019-01-01") + pd.Timedelta(days=91 * q)})
    qt = pd.DataFrame(rows)
    pr = V.omega_pairs(qt, pd.Timestamp("2019-01-01") + pd.Timedelta(days=91 * 5))
    assert pr["qid"].max() == 8000 + 1        # đích qid+4 <= quý 5 đã biết
    assert len(V.omega_pairs(qt, pd.Timestamp("2018-01-01"))) == 0


def test_asof_uses_only_known_rows():
    tab = pd.DataFrame({"symbol": ["A", "A"], "qid": [1, 2], "known_date": pd.to_datetime(["2020-01-10", "2020-04-10"]),
                        "B": [1.0, 2.0]})
    grid = pd.DataFrame({"date": pd.to_datetime(["2020-01-05", "2020-02-01", "2020-05-01", "2023-01-01"]), "symbol": "A"})
    m = V.asof(tab, grid, ["B"]).set_index("date")["B"]
    assert np.isnan(m.iloc[0]) and m.iloc[1] == 1.0 and m.iloc[2] == 2.0 and np.isnan(m.iloc[3])


def test_forecast_rule_needs_two_of_three_years():
    rows = []
    for y, ml_err in ((2020, None), (2021, 0.01), (2022, 0.01)):
        for i in range(40):
            rows.append({"symbol": f"S{i}", "qid": y * 10 + i, "ROE": 0.1, "roe_t1": 0.1, "roe_t2": np.nan,
                         "kd_t1": pd.Timestamp(f"{y}-06-30"), "kd_t2": pd.NaT, "b_roe1": 0.1 + 0.02, "b_roe2": np.nan,
                         "ml_roe1": np.nan if ml_err is None else 0.1 + ml_err, "ml_roe2": np.nan})
    ev, use_ml = V.forecast_eval(pd.DataFrame(rows))
    assert use_ml                                    # ML thấp hơn ở 2021 và 2022
    rows2 = [dict(r, ml_roe1=np.nan) if r["kd_t1"].year == 2022 else r for r in rows]
    assert not V.forecast_eval(pd.DataFrame(rows2))[1]
