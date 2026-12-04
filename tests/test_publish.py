"""Đóng băng dự báo: ghi một lần, không ghi đè, SHA-256 khớp nội dung."""
import hashlib
import json

import pandas as pd

import vnq.publish as pub


def test_freeze_writes_once_and_hash_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(pub, "RESULTS", tmp_path)
    T = pd.Timestamp("2026-12-31")
    cur = pd.DataFrame({"symbol": ["AAA", "BBB"], "mu_cal": [0.01, -0.02], "lo80": [-0.05, -0.08],
                        "hi80": [0.07, 0.03], "p_beat": [0.55, 0.40]})
    h1 = pub.freeze("month", T, cur)
    p = tmp_path / "frozen" / "month" / "2026-12-31.json"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == h1
    cur2 = cur.assign(mu_cal=[0.5, 0.5])
    h2 = pub.freeze("month", T, cur2)          # lần hai: không ghi đè
    assert h2 == h1
    assert json.loads(p.read_text(encoding="utf-8"))["rows"][0]["mu"] == 0.01
    man = (tmp_path / "frozen" / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(man) == 1 and json.loads(man[0])["sha256"] == h1


def test_segment_boundaries():
    assert pub.segment(pd.Timestamp("2019-12-31")) == "train"
    assert pub.segment(pd.Timestamp("2022-12-31")) == "valid"
    assert pub.segment(pd.Timestamp("2023-01-01")) == "holdout"
    assert pub.segment(pd.Timestamp("2026-12-01")) == "live"


def test_groups_add_up_to_forecast_and_split_missing():
    import pandas as pd
    from vnq.features import FEATURES
    from vnq.model.fm import predict
    from vnq.publish import GROUPS, groups_of
    assert sorted(k for _, ks in GROUPS.values() for k in ks) == sorted(FEATURES)
    df = pd.DataFrame({"date": [pd.Timestamp("2020-01-31")] * 2, "symbol": ["A", "B"]})
    lam = {"const": 0.01}
    for i, k in enumerate(FEATURES):
        df[f"z_{k}"] = [0.3, -0.2]; lam[f"z_{k}"] = 0.001 * (i + 1)
    k0 = FEATURES[-1]
    df[f"miss_{k0}"] = [1.0, 0.0]; lam[f"miss_{k0}"] = -0.02
    out = predict(df, lam)
    for _, r in out.iterrows():
        g = groups_of(r, 0.5)
        assert abs(sum(g.values()) - 0.5 * r["mu"]) < 1e-3
    gA = groups_of(out.iloc[0], 1.0)
    assert gA["missing"] == -0.02 and gA["base"] == 0.01
    assert groups_of(out.iloc[1], 1.0)["missing"] == 0.0
