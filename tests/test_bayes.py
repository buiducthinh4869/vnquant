import numpy as np
import pandas as pd
import pytest

from vnq.model import bayes as B


def _obs(n, theta, sd, start="2015-01-31", step="ME", chain=0, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=n, freq=step)
    rows = []
    for t in dates:
        c = theta + rng.normal(0, sd, len(theta))
        rows.append({"date": t, "end_date": t + pd.Timedelta(days=30), "chain": chain, "c": c,
                     "V": np.diag(np.full(len(theta), sd**2)), "n": 100})
    return pd.DataFrame(rows)


def test_kalman_converges_to_truth():
    th = np.array([0.01, 0.03])
    obs = _obs(400, th, 0.02)
    rec = B.kalman_chain(obs, np.zeros(2), np.eye(2), np.zeros((2, 2)), np.zeros(2))
    m, P = rec[-1][2], rec[-1][3]
    assert m == pytest.approx(th, abs=0.004)
    # không có nhiễu trạng thái: phương sai hậu nghiệm = 1 / (1 + n / sd²)
    assert P[0, 0] == pytest.approx(1 / (1 + 400 / 0.02**2), rel=1e-6)


def test_q_matches_half_life():
    pr = {"rbar": np.array([1.0, 2.0])}
    Q = B.q_of(pr, "month")
    K = 1 - 0.5 ** (1 / 36)
    assert Q[0, 0] == pytest.approx(K**2 / (1 - K)) and Q[1, 1] == pytest.approx(2 * K**2 / (1 - K))
    # gain dừng của mô hình mức cục bộ với Q/R này là K
    q = K**2 / (1 - K); P = 1.0
    for _ in range(5000):
        Pp = P + q; Kt = Pp / (Pp + 1); P = (1 - Kt) * Pp
    assert Kt == pytest.approx(K, rel=1e-6)


def test_partial_observation_updates_only_seen_rows():
    obs = _obs(1, np.array([0.5, 0.5]), 0.01)
    obs.at[0, "c"] = np.array([0.5, np.nan])
    rec = B.kalman_chain(obs, np.zeros(2), np.eye(2), np.zeros((2, 2)), np.zeros(2))
    m = rec[-1][2]
    assert m[0] > 0.4 and m[1] == 0.0


def test_posterior_path_uses_only_ended_periods():
    obs = pd.concat([_obs(12, np.array([0.1, 0.2]), 0.01, chain=0), _obs(12, np.array([0.3, 0.4]), 0.01, chain=1, seed=1)])
    pr = {"mean": np.zeros(2), "var": np.ones(2), "sb": np.zeros(2), "rbar": np.full(2, 1e-4)}
    first_end = obs["end_date"].min()
    t0 = first_end - pd.Timedelta(days=1)
    post = B.posterior_path(obs.assign(chain=obs["chain"]), "week", pr, [t0])   # week: 1 chuỗi -> chỉ chuỗi 0
    m, P = post[t0]
    assert np.allclose(m, 0) and np.allclose(P, np.eye(2))


def test_cross_section_recovers_coefficients():
    rng = np.random.default_rng(0)
    n = 4000
    d = pd.DataFrame({"date": pd.Timestamp("2020-01-31"), "end_date": pd.Timestamp("2020-02-28"), "chain": 0,
                      "z_icc": rng.uniform(-0.5, 0.5, n), "z_B": rng.uniform(-0.5, 0.5, n)})
    d["miss"] = (rng.random(n) < 0.3).astype(float)
    d.loc[d["miss"] == 1, "z_icc"] = 0.0
    d["exc_fwd"] = 0.01 + 0.05 * d["z_icc"] - 0.01 * d["miss"] + 0.02 * d["z_B"] + rng.normal(0, 0.01, n)
    cs = B.cross_sections(d, "month")
    assert cs["c"].iloc[0] == pytest.approx([0.01, 0.05, -0.01, 0.02], abs=0.002)


def test_calibrate_interval_contains_80pct_on_iid_noise():
    rng = np.random.default_rng(1)
    n = 20000
    dates = pd.date_range("2016-01-31", periods=40, freq="ME")
    d = pd.DataFrame({"date": np.repeat(dates, n // 40), "mu": 0.0, "v": 1e-8, "vgrp": rng.integers(0, 5, n)})
    d["end_date"] = d["date"] + pd.Timedelta(days=30)
    d["exc_fwd"] = rng.normal(0, 0.05, n)
    out = B.calibrate(d, d, rolling=False)
    inside = ((out["exc_fwd"] >= out["lo80"]) & (out["exc_fwd"] <= out["hi80"])).mean()
    assert inside == pytest.approx(0.8, abs=0.02)
    assert out["p_beat"].mean() == pytest.approx(0.5, abs=0.03)


def test_posterior_path_adds_q_for_elapsed_periods_and_chain_spread():
    obs = pd.concat([_obs(1, np.array([0.1, 0.2]), 0.01, chain=0), _obs(1, np.array([0.3, 0.4]), 0.01, chain=1, start="2015-02-28")])
    pr = {"mean": np.zeros(2), "var": np.ones(2), "sb": np.zeros(2), "rbar": np.full(2, 1e-4)}
    Q = B.q_of(pr, "quarter")
    t = pd.Timestamp("2016-06-30")
    m, P = B.posterior_path(obs, "quarter", pr, [t], after=pd.Timestamp("2014-12-31"))[t]
    # chuỗi 2 chưa có quan sát: prior + Q cho mỗi quý đã trôi qua kể từ mốc prior
    assert P[0, 0] > 1.0 / 3
    one = B.posterior_path(obs, "quarter", pr, [pd.Timestamp("2015-01-01")], after=pd.Timestamp("2014-12-31"))
    assert np.allclose(one[pd.Timestamp("2015-01-01")][1], np.eye(2))


def test_calibrate_rolling_uses_only_ended_residuals():
    d = pd.DataFrame({"date": pd.to_datetime(["2016-01-31"] * 600 + ["2016-03-31"] * 600), "mu": 0.0, "v": 1e-8, "vgrp": 2})
    d["end_date"] = d["date"] + pd.Timedelta(days=30)
    d["exc_fwd"] = np.r_[np.full(600, -0.1), np.full(600, 0.1)]
    out = B.calibrate(d, d, rolling=True, min_pool=500)
    late = out[out["date"] == pd.Timestamp("2016-03-31")]
    assert late["hi80"].max() == pytest.approx(-0.1, abs=1e-3)    # chỉ thấy phần dư của kỳ đầu
    assert out[out["date"] == pd.Timestamp("2016-01-31")]["lo80"].isna().all()
