"""v5 (docs/PLAN_v5.md giai đoạn 2): scoreboard.json, diag.json khớp results/v5 và quy tắc nhận định ghi trước."""
import json
import math
from pathlib import Path

import pandas as pd
import pytest

from vnq.v5.diag import rule_t, verdict

ROOT = Path(__file__).resolve().parents[1]
DATA, V5 = ROOT / "site" / "data", ROOT / "results" / "v5"
need = pytest.mark.skipif(not (DATA / "scoreboard.json").exists() or not (V5 / "diag_scoreboard.csv").exists(),
                          reason="chưa có scoreboard.json / diag_scoreboard.csv")


def test_verdict_rule():
    assert verdict(0.9, 33) == "none"
    assert verdict(2.5, 4) == "none"          # dưới 5 kỳ độc lập
    assert verdict(1.5, 33) == "weak"
    assert verdict(2.5, 7) == "weak"           # t ≥ 2 nhưng dưới 10 kỳ độc lập
    assert verdict(2.5, 10) == "signal"
    assert verdict(-1.5, 33) == "reverse"
    assert rule_t(1.97, 2.17) == 1.97 and rule_t(float("nan"), 2.1) == 2.1


@need
def test_scoreboard_matches_results():
    sb = json.loads((DATA / "scoreboard.json").read_text(encoding="utf-8"))
    csv = pd.read_csv(V5 / "diag_scoreboard.csv")
    assert sb["horizons"] == ["month", "quarter", "year"]
    for r in csv.itertuples():
        j = sb["rows"][r.model][r.horizon]
        assert j["verdict"] == r.verdict == verdict(r.t_rule, r.n_independent)
        assert abs(j["q5q1"] - r.q5q1_net) < 1e-4 and abs(j["ic"] - r.ic) < 1e-4
        assert j["n_ind"] == r.n_independent and j["wins"] == r.n_wins
        assert abs(j["b_within"] - r.b_within) < 1e-3
        assert abs(j["t_rule"] - r.t_rule) < 1e-2
        b = sb["beat"][r.model][r.horizon]
        assert len(b["dec"]) == 10 and 0 <= b["top5"] <= 1


@need
def test_v5_json_has_no_nan_week_or_prices():
    for name in ("scoreboard.json", "diag.json", "top_bottom.json"):
        txt = (DATA / name).read_text(encoding="utf-8")
        assert "NaN" not in txt and "Infinity" not in txt, name
        json.loads(txt)
        for bad in ('"close"', '"open"', '"volume"', '"price"', '"target_price"', '"week"'):
            assert bad not in txt, (name, bad)
    js = json.loads((V5 / "diag_scoreboard.json").read_text(encoding="utf-8"))   # allow_nan=False khi ghi
    assert all(isinstance(r, dict) for r in js)


@need
def test_diag_json_failmap_matches_slices():
    dg = json.loads((DATA / "diag.json").read_text(encoding="utf-8"))
    sl = pd.read_csv(V5 / "diag_slices.csv", dtype={"key": str})
    yr = sl[(sl.model == "fm-0.9") & (sl.horizon == "quarter") & (sl.slice == "year")].set_index("key")
    for y, ic, _, _ in dg["failmap"]["fm-0.9"]["quarter"]["rows"]:
        assert math.isclose(ic, yr.loc[str(y), "ic"], abs_tol=1e-4)
    assert max(dg["years"]) <= 2022   # không chạm holdout


@need
def test_waterfall_raw_then_calibrated():
    dg = json.loads((DATA / "diag.json").read_text(encoding="utf-8"))
    sb = json.loads((DATA / "scoreboard.json").read_text(encoding="utf-8"))
    w = dg["waterfall"]
    assert abs(sum(p[1] for p in w["parts"] if p[1] is not None) - w["mu"]) < 1e-3   # các nhóm cộng lại thành μ̂ thô
    assert abs(w["mu_cal"] - w["b_within"] * w["mu"]) < 1e-4
    assert abs(w["b_within"] - sb["rows"]["fm-0.9"]["quarter"]["b_within"]) < 1e-3
