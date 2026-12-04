"""Thống kê trên dữ liệu giả có đáp án."""
import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from vnq.model.stats import deflated_sharpe, max_drawdown, monotonic_test, nw_tstat, rank_ic, sharpe


def test_nw_matches_statsmodels():
    rng = np.random.default_rng(1)
    e = rng.normal(size=600)
    x = 0.1 + np.convolve(e, [1, 0.6, 0.3], mode="same")
    m, t, n = nw_tstat(x, 4)
    res = sm.OLS(x, np.ones_like(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": False})
    assert m == pytest.approx(res.params[0])
    assert t == pytest.approx(res.tvalues[0], rel=1e-6)
    assert n == 600


def test_nw_zero_lags_is_plain_t():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    m, t, _ = nw_tstat(x, 0)
    assert t == pytest.approx(m / (x.std(ddof=0) / np.sqrt(5)))


def test_rank_ic_perfect():
    a = pd.Series(range(10), dtype=float)
    assert rank_ic(a, a ** 3) == pytest.approx(1.0)
    assert rank_ic(a, -a) == pytest.approx(-1.0)


def test_monotonic_rejects_for_increasing_and_not_for_flat():
    rng = np.random.default_rng(0)
    T = 240
    inc = pd.DataFrame({i: 0.004 * i + rng.normal(0, 0.01, T) for i in range(5)})
    flat = pd.DataFrame({i: rng.normal(0, 0.01, T) for i in range(5)})
    vshape = pd.DataFrame({i: 0.004 * abs(i - 2) + rng.normal(0, 0.01, T) for i in range(5)})
    assert monotonic_test(inc, n_boot=500)["p"] < 0.05
    assert monotonic_test(flat, n_boot=500)["p"] > 0.10
    assert monotonic_test(vshape, n_boot=500)["p"] > 0.10


def test_sharpe_and_drawdown():
    r = pd.Series([0.1, -0.5, 0.2])
    assert max_drawdown(r) == pytest.approx(-0.5)
    assert sharpe(pd.Series([0.01, 0.02, 0.03]), 12) == pytest.approx(0.02 / 0.01 * np.sqrt(12))


def test_deflated_sharpe_one_trial_equals_psr_and_more_trials_lower():
    d1 = deflated_sharpe(0.2, 120, 0.0, 3.0, [0.2])
    # một cấu hình: DSR = PSR với ngưỡng 0 = Phi(0,2 * sqrt(119) / sqrt(1 + 0,5 * 0,04))
    from scipy.stats import norm
    assert d1["dsr"] == pytest.approx(norm.cdf(0.2 * np.sqrt(119) / np.sqrt(1 + 0.5 * 0.04)))
    d50 = deflated_sharpe(0.2, 120, 0.0, 3.0, list(np.linspace(-0.1, 0.2, 50)))
    assert d50["dsr"] < d1["dsr"] and d50["sr0"] > 0
