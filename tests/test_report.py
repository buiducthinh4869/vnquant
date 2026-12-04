"""Phân rã sai số: các thành phần cộng lại đúng bằng thực tế trừ dự báo."""
import numpy as np
import pandas as pd

from vnq.features import FEATURES
from vnq.model.fm import LambdaConfig, predict
from vnq.model.report import decompose


def fake(T=4, N=200, seed=0, noise=0.0):
    rng = np.random.default_rng(seed)
    lam_true = {f"z_{k}": rng.normal(0, 0.01) for k in FEATURES}
    rows = []
    for t in pd.date_range("2023-01-31", periods=T, freq="ME"):
        for i in range(N):
            r = {"date": t, "symbol": f"S{i}", "end_date": t + pd.Timedelta(days=30)}
            for k in FEATURES:
                r[f"z_{k}"] = rng.normal()
                r[f"miss_{k}"] = 0.0
            r["exc_fwd"] = 0.002 + sum(lam_true[c] * r[c] for c in lam_true) + noise * rng.normal()
            rows.append(r)
    return pd.DataFrame(rows), lam_true


def test_decomposition_adds_up_and_is_zero_when_lambdas_are_right():
    panel, lam_true = fake(noise=0.0)
    lt = {"const": 0.002, **lam_true}
    oos = pd.concat([predict(g, lt) for _, g in panel.groupby("date")], ignore_index=True)
    port = pd.DataFrame({"cost": 0.001}, index=sorted(panel.date.unique()))
    flags = pd.Series(0.0, index=pd.MultiIndex.from_frame(panel[["date", "symbol"]]))
    dc = decompose(panel, oos, port, 20, flags)
    assert dc["check"].abs().max() < 1e-10
    assert dc[FEATURES].abs().max().max() < 1e-10
    assert (dc["cost"] == -0.001).all()


def test_decomposition_with_wrong_lambdas_and_noise_still_adds_up():
    panel, lam_true = fake(noise=0.05, seed=1)
    lt = {"const": 0.0, **{c: 0.0 for c in lam_true}}
    lt["z_MOM"] = 0.02
    oos = pd.concat([predict(g, lt) for _, g in panel.groupby("date")], ignore_index=True)
    port = pd.DataFrame({"cost": 0.0}, index=sorted(panel.date.unique()))
    flags = pd.Series(0.0, index=pd.MultiIndex.from_frame(panel[["date", "symbol"]]))
    flags.iloc[::7] = 1.0
    dc = decompose(panel, oos, port, 20, flags)
    assert dc["check"].abs().max() < 1e-10
    assert (dc["event"] != 0).any()


def test_proposals_fire_on_known_symptoms_and_stay_quiet_otherwise():
    from vnq.model.report import proposals
    rng = np.random.default_rng(0)
    lam = pd.DataFrame({"z_MOM": -0.02 + rng.normal(0, 0.003, 12), "z_INV": 0.0 + rng.normal(0, 0.003, 12)})
    dc = pd.DataFrame({"const": [0.0] * 4, "MOM": [0.001] * 4, "event": [0.0] * 4, "idio": [0.05, -0.05, 0.04, -0.04]})
    res = {"calib_slope": 0.4, "ic_t": 2.5, "port_sharpe": -0.1, "blocked_buys": 3.0}
    rows = proposals(res, lam, dc, 20, gbm_diff_t=2.5)
    s = " ".join(r["triệu chứng"] for r in rows)
    for key in ("Dốc hiệu chỉnh", "λ thực của MOM", "IC tốt", "giá trần", "LightGBM", "riêng lẻ"):
        assert key in s, key
    assert "INV" not in s
    quiet = proposals({"calib_slope": 1.1, "ic_t": 1.0, "port_sharpe": 0.5, "blocked_buys": 0.0},
                      lam[["z_INV"]], dc.assign(idio=0.0), 20, gbm_diff_t=0.5)
    assert quiet == []
