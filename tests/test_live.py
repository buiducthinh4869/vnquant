"""fm-1.0 (results/live_config.json): ba đặc trưng bị bỏ, siêu tham số giữ nguyên từ final_config, cửa sổ hiệu chỉnh."""
import json

import pandas as pd

from vnq.config import RESULTS
from vnq.features import FEATURES
from vnq.model import live


def test_features_drop_h1():
    assert live.model_id() == "fm-1.0"
    f = live.features()
    assert not {"ILLIQ", "SIZE", "BETA"} & set(f)
    assert set(FEATURES) - set(f) == {"ILLIQ", "SIZE", "BETA"}


def test_hyper_from_frozen_config():
    fc = json.loads((RESULTS / "final_config.json").read_text(encoding="utf-8"))
    for hz in ("month", "quarter", "year"):
        lc = live.lambda_config(hz, fc)
        assert (lc.h, lc.w) == (fc[hz]["h"], fc[hz]["w"])
        assert set(lc.interact) <= set(live.features())


def test_calib_window():
    t = pd.Timestamp("2026-12-25")
    h = pd.DataFrame({"end_date": pd.to_datetime(["2023-12-01", "2023-12-26", "2026-11-30"])})
    w = live.calib_window(h, t)
    assert list(w["end_date"].dt.strftime("%Y-%m-%d")) == ["2023-12-26", "2026-11-30"]
