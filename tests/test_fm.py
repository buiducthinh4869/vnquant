"""Fama–MacBeth trên dữ liệu giả: tìm lại hệ số đã gài, và không dùng kỳ chưa thực hiện."""
import numpy as np
import pandas as pd
import pytest

from vnq.model.fm import LambdaConfig, fama_macbeth, lambdas_at, predict, prior_lambdas, walk_forward

FEATS = ["MOM", "REV", "BETA"]


def panel(T=120, N=200, lam=(0.02, -0.01, 0.0), seed=0, H_months=1):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2010-01-31", periods=T, freq="ME")
    rows = []
    for i, t in enumerate(dates):
        Z = rng.uniform(-0.5, 0.5, size=(N, 3))
        y = 0.001 + Z @ np.array(lam) + rng.normal(0, 0.05, N)
        end = dates[i + H_months] if i + H_months < T else pd.NaT
        for j in range(N):
            rows.append({"date": t, "end_date": end, "symbol": f"S{j}", "exc_fwd": y[j],
                         **{f"z_{k}": Z[j, n] for n, k in enumerate(FEATS)},
                         **{f"miss_{k}": 0 for k in FEATS}})
    return pd.DataFrame(rows)


def test_fm_recovers_lambdas():
    lam = fama_macbeth(panel(), FEATS)
    assert lam["z_MOM"].mean() == pytest.approx(0.02, abs=0.002)
    assert lam["z_REV"].mean() == pytest.approx(-0.01, abs=0.002)
    assert lam["z_BETA"].mean() == pytest.approx(0.0, abs=0.002)
    assert (lam["n"] == 200).all()


def test_lambdas_only_use_realized_periods():
    p = panel(T=60, H_months=12)
    lam = fama_macbeth(p.dropna(subset=["end_date"]), FEATS)
    t = lam.index[40]
    cfg = LambdaConfig(h=12, w=1.0, min_periods=5)
    got = lambdas_at(t, lam, cfg, FEATS)
    # chỉ các kỳ có end_date <= t: kỳ thứ 0..28 (end = kỳ + 12)
    used = lam[lam["end_date"] <= t]
    assert len(used) == 29
    assert got["z_MOM"] == pytest.approx(used["z_MOM"].ewm(halflife=12).mean().iloc[-1])
    # thay λ̂ của các kỳ chưa thực hiện bằng số rác: kết quả không đổi
    lam2 = lam.copy()
    lam2.loc[lam2["end_date"] > t, "z_MOM"] = 99.0
    assert lambdas_at(t, lam2, cfg, FEATS)["z_MOM"] == pytest.approx(got["z_MOM"])


def test_prior_uses_sign_and_median_magnitude():
    lam = pd.DataFrame({"z_MOM": [0.02, 0.04], "z_REV": [-0.01, -0.03], "z_BETA": [0.5, 0.5]})
    pr = prior_lambdas(lam, FEATS)
    assert pr["MOM"] == pytest.approx(0.03) and pr["REV"] == pytest.approx(-0.02) and pr["BETA"] == 0.0


def test_w_blends_prior():
    p = panel(T=80)
    lam = fama_macbeth(p.dropna(subset=["end_date"]), FEATS)
    t = lam.index[-1]
    a = lambdas_at(t, lam, LambdaConfig(h=36, w=1.0), FEATS)
    b = lambdas_at(t, lam, LambdaConfig(h=36, w=0.0), FEATS)
    c = lambdas_at(t, lam, LambdaConfig(h=36, w=0.5), FEATS)
    assert c["z_MOM"] == pytest.approx(0.5 * a["z_MOM"] + 0.5 * b["z_MOM"])
    assert b["z_BETA"] == 0.0


def test_predict_contributions_sum_to_mu():
    df = pd.DataFrame({"date": [1, 1], "symbol": ["A", "B"], "z_MOM": [0.5, -0.5], "z_REV": [0.1, 0.2],
                       "miss_MOM": [0, 1]})
    out = predict(df, {"const": 0.01, "z_MOM": 0.02, "z_REV": -0.01, "miss_MOM": 0.003})
    c = out[[x for x in out if x.startswith("c_")]].sum(axis=1) + out["const"]
    assert np.allclose(out["mu"], c)
    assert out.loc[1, "c_MOM"] == pytest.approx(-0.01 + 0.003)


def test_walk_forward_is_out_of_sample():
    p = panel(T=60)
    lam = fama_macbeth(p.dropna(subset=["end_date"]), FEATS)
    wf = walk_forward(p, lam, LambdaConfig(h=12, min_periods=12), FEATS)
    first = wf["date"].min()
    assert (lam["end_date"] <= first).sum() >= 12
    # IC dương vì hệ số thật ổn định
    from vnq.model.stats import rank_ic
    m = wf.merge(p, on=["date", "symbol"])
    ic = m.groupby("date").apply(lambda g: rank_ic(g["mu"], g["exc_fwd"]), include_groups=False)
    assert ic.mean() > 0.05


def test_signal_missing_for_all_stocks_gives_nan_not_zero():
    import numpy as np
    import pandas as pd
    from vnq.model.fm import fama_macbeth
    rng = np.random.default_rng(3)
    rows = []
    for t in pd.date_range("2015-01-31", periods=3, freq="ME"):
        for i in range(60):
            a = rng.normal()
            rows.append({"date": t, "end_date": t, "symbol": i, "z_A": a, "miss_A": 0.0,
                         "z_B": 0.0, "miss_B": 1.0, "exc_fwd": 0.01 * a + rng.normal(0, 0.001)})
    lam = fama_macbeth(pd.DataFrame(rows), ["A", "B"])
    assert lam["z_A"].round(2).eq(0.01).all()
    assert "z_B" not in lam or lam["z_B"].isna().all()
