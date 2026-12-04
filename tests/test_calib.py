import numpy as np
import pandas as pd
import pytest

from vnq.model.calib import Calibrator, grade, rolling_calibrated


def oos(T=60, N=300, slope=0.5, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2015-01-31", periods=T, freq="ME")
    rows = []
    for i, t in enumerate(dates):
        mu = rng.normal(0, 0.02, N)
        y = slope * mu + rng.normal(0, 0.05, N)
        end = dates[i + 1] if i + 1 < T else pd.NaT
        rows += [{"date": t, "end_date": end, "symbol": j, "mu": mu[j], "exc_fwd": y[j]} for j in range(N)]
    return pd.DataFrame(rows)


def test_slope_recovered_and_interval_coverage():
    h = oos()
    c = Calibrator(h)
    assert c.slope == pytest.approx(0.5, abs=0.08)
    new = oos(T=10, seed=9)
    a = c.apply(new)
    cover = ((a["exc_fwd"] >= a["lo80"]) & (a["exc_fwd"] <= a["hi80"])).mean()
    assert cover == pytest.approx(0.8, abs=0.03)
    assert a["p_beat"].between(0, 1).all()
    # xác suất tăng theo μ̂ (isotonic)
    s = a.sort_values("mu")
    assert s["p_beat"].is_monotonic_increasing


def test_grade_rules():
    rng = np.random.default_rng(0)
    assert grade(pd.Series(0.07 + rng.normal(0, 0.02, 24)), 4)["grade"] == "A"
    assert grade(pd.Series(0.03 + rng.normal(0, 0.2, 24)), 4)["grade"] in ("B", "C")
    assert grade(pd.Series(rng.normal(0, 0.02, 24)), 4)["grade"] == "C"


def test_rolling_uses_only_realized_history():
    h = oos(T=30)
    out = rolling_calibrated(h, min_hist=1000)
    first = out["date"].min()
    assert (h["end_date"] <= first).sum() >= 1000
    # thay lợi nhuận tương lai bằng rác: kết quả tại ngày đầu không đổi
    h2 = h.copy()
    h2.loc[h2["end_date"] > first, "exc_fwd"] = 9.9
    out2 = rolling_calibrated(h2, min_hist=1000)
    a = out[out.date == first][["lo80", "hi80", "p_beat", "mu_cal"]].reset_index(drop=True)
    b = out2[out2.date == first][["lo80", "hi80", "p_beat", "mu_cal"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)
