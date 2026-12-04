"""publish (prompt v2): chỉ số lợi nhuận tương đối và dòng tiền theo ngành, dữ liệu giả có đáp án tính tay."""
import types

import numpy as np
import pandas as pd
import pytest

from vnq.publish import flows_by_sector, relative_index


def pn_fake():
    d = pd.bdate_range("2026-01-01", periods=40)
    ret = pd.DataFrame({"A": 0.01, "B": 0.0}, index=d)
    ret.loc[d[:10], "B"] = np.nan                    # B niêm yết từ phiên 10
    pres = ret.notna()
    rm = pd.Series(0.005, index=d)
    fn = pd.DataFrame({"A": 1e9, "B": -2e9}, index=d)
    return types.SimpleNamespace(dates=d, ret=ret, r_m=rm, present=pres, syms=ret.columns, f_net=fn, prop=None)


def test_relative_index():
    pn = pn_fake()
    ri = relative_index(pn, sessions=40, step=5)
    assert list(ri.index) == list(pn.dates[[0, 5, 10, 15, 20, 25, 30, 35, 39]])
    assert ri["A"].iloc[-1] == pytest.approx(100 * (1.01 / 1.005) ** 40)
    assert np.isnan(ri["B"].iloc[0]) and ri["B"].iloc[-1] == pytest.approx(100 / 1.005 ** 30)


def test_flows_by_sector_sums_in_billions():
    pn = pn_fake()
    f = flows_by_sector(pn, pd.Series({"A": "8300", "B": "8300"}), months=12)
    assert f["sectors"] == ["8300"] and f["prop"] is None
    jan = f["months"].index("2026-01")
    n = f["sessions"][jan]
    assert f["foreign"][0][jan] == pytest.approx(-1.0 * n)
