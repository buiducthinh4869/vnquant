"""Làm sạch giá trên dữ liệu giả có đáp án biết trước."""
import numpy as np
import pandas as pd
import pytest

from vnq.clean import (add_limit_flags, add_returns, cut_delisted, fs_known_date,
                       next_session, trading_calendar)

D = pd.bdate_range("2024-01-01", periods=10)


def frame(sym, closes, vols, ref=None, ceil=None, floor=None):
    n = len(closes)
    df = pd.DataFrame({"symbol": sym, "date": D[:n], "close_adj": closes, "close": closes,
                       "match_vol": vols})
    df["ref"] = ref if ref is not None else df["close"].shift(1).fillna(df["close"].iloc[0])
    df["ceiling"] = ceil if ceil is not None else df["ref"] * 1.07
    df["floor"] = floor if floor is not None else df["ref"] * 0.93
    return df


def test_cut_delisted_drops_rows_after_last_match():
    a = frame("DL", [10, 11, 12, 12, 12], [100, 100, 100, 0, 0])
    b = frame("OK", [10, 10, 10, 10, 10], [100, 0, 0, 0, 0])
    out = cut_delisted(pd.concat([a, b]), {"DL"})
    assert out[out.symbol == "DL"]["date"].max() == D[2]
    assert len(out[out.symbol == "OK"]) == 5  # mã đang niêm yết giữ nguyên


def test_cut_delisted_never_traded_removed():
    a = frame("DL", [10, 10], [0, 0])
    assert cut_delisted(a, {"DL"}).empty


def test_no_trade_return_zero_and_next_return_vs_last_traded():
    df = frame("A", [100, 100, 110, 121], [5, 0, 5, 5])
    df.loc[1, "close_adj"] = 999  # giá ngày không khớp không được dùng làm gốc
    out = add_returns(df)
    assert np.isnan(out["ret"].iloc[0])
    assert out["no_trade"].tolist() == [0, 1, 0, 0]
    assert out["ret"].iloc[1] == 0.0
    assert out["ret"].iloc[2] == pytest.approx(0.10)  # 110 / 100, bỏ qua 999
    assert out["ret"].iloc[3] == pytest.approx(0.10)
    # tích lũy khớp giá đầu cuối
    assert (1 + out["ret"].fillna(0)).prod() == pytest.approx(121 / 100)


def test_calendar_excludes_weekend_and_needs_two_symbols():
    sat = pd.Timestamp("2024-01-06")
    p = pd.DataFrame({"symbol": ["A", "B", "A", "A", "B"],
                      "date": [D[0], D[0], D[1], sat, sat], "match_vol": [1, 1, 1, 1, 1]})
    ix = pd.DataFrame({"index": ["VNINDEX", "VNINDEX"], "date": [D[2], sat]})
    cal = trading_calendar(p, ix)
    assert list(cal) == [D[0], D[2]]  # D[1] chỉ 1 mã; thứ Bảy bị loại


def test_limit_flag_without_event_and_suppressed_near_event():
    # ngày 3: +20% trên HOSE (biên độ 7%) -> cờ; mã B có sự kiện cách 2 phiên -> không cờ
    closes = [100, 100, 100, 120, 120, 120]
    a = frame("A", closes, [1] * 6)
    b = frame("B", closes, [1] * 6)
    p = add_returns(pd.concat([a, b], ignore_index=True))
    ev = pd.DataFrame({"symbol": ["B"], "exright_date": [D[5]], "is_rights": [False]})
    out = add_limit_flags(p, pd.Series({"A": "HSX", "B": "HSX"}), ev, D)
    fa = out[out.symbol == "A"]["flag_limit_breach"].tolist()
    fb = out[out.symbol == "B"]["flag_limit_breach"].tolist()
    assert fa == [0, 0, 0, 1, 0, 0]
    assert fb == [0] * 6
    assert out["limit"].iloc[3] == pytest.approx(0.07)


def test_limit_fallback_when_ceiling_missing_and_rights_flag():
    a = frame("U", [100, 100, 112, 112], [1] * 4)
    a["ceiling"] = np.nan
    a["floor"] = np.nan
    p = add_returns(a)
    ev = pd.DataFrame({"symbol": ["U"], "exright_date": [D[3]], "is_rights": [True]})
    out = add_limit_flags(p, pd.Series({"U": "UPCOM"}), ev, D)
    assert (out["limit"] == 0.15).all() and (out["limit_src"] == "current").all()
    assert out["flag_limit_breach"].sum() == 0  # +12% < 15%
    assert out["flag_rights"].tolist() == [0, 0, 0, 1]


def test_limit_changes_mid_month_followed_daily():
    # sàn đổi biên độ 2% -> 3% ở ngày thứ 3: ngày +2,9% sau đó không bị gắn cờ
    ref = [100.0, 100, 100, 100]
    a = frame("F", [100, 100, 100, 102.9], [1] * 4, ref=ref,
              ceil=[102, 102, 103, 103], floor=[98, 98, 97, 97])
    out = add_limit_flags(add_returns(a), pd.Series({"F": "HSX"}), None, D)
    assert out["limit"].tolist() == [0.02, 0.02, 0.03, 0.03]
    assert out["flag_limit_breach"].sum() == 0


def test_at_ceiling_floor():
    a = frame("A", [100, 107, 99.51], [1, 1, 1])
    out = add_limit_flags(add_returns(a), pd.Series({"A": "HSX"}), None, D)
    assert out["at_ceiling"].tolist() == [0, 1, 0]
    assert out["at_floor"].tolist() == [0, 0, 1]


def test_next_session_and_fs_known_date():
    cal = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-05"])
    s = next_session(pd.Series([pd.Timestamp("2024-01-03 17:25"), pd.Timestamp("2024-01-04")]), cal)
    assert list(s) == [pd.Timestamp("2024-01-05"), pd.Timestamp("2024-01-05")]
    fs = pd.DataFrame({"publicDate_is": pd.to_datetime(["2024-01-02"]),
                       "createDate_is": pd.to_datetime(["2024-01-01"]),
                       "updateDate_bs": pd.to_datetime(["2024-01-03 09:00"])})
    assert fs_known_date(fs, cal, ("is", "bs")).iloc[0] == pd.Timestamp("2024-01-05")


def test_limit_uses_wider_side_rounded_and_monthly_mode():
    # FPT 26/03/2008: tham chiếu 99.000, trần 103.000 (4,04%), sàn 94.500 (4,55%) -> biên độ 5%
    a = frame("F", [99000, 99000, 94500], [1, 1, 1],
              ref=[99000, 99000, 99000], ceil=[103000, 103000, 103000], floor=[94500, 94500, 94500])
    out = add_limit_flags(add_returns(a), pd.Series({"F": "HSX"}), None, D)
    assert out["limit"].tolist() == [0.05, 0.05, 0.05]
    assert out["flag_limit_breach"].sum() == 0  # -4,5% nằm trong 5%


def test_one_bad_ceiling_day_is_outvoted():
    ref = [100.0] * 5
    ceil = [107, 107, 100.5, 107, 107]  # ngày 3 mã B nhập sai giá trần và giá sàn
    a = frame("B", [100, 100, 103, 103, 103], [1] * 5, ref=ref, ceil=ceil, floor=[93, 93, 99.5, 93, 93])
    others = [frame(f"O{i}", [100] * 5, [1] * 5) for i in range(3)]
    p = add_returns(pd.concat([a] + others, ignore_index=True))
    out = add_limit_flags(p, pd.Series({"B": "HSX", "O0": "HSX", "O1": "HSX", "O2": "HSX"}), None, D)
    out = out[out.symbol == "B"]
    assert (out["limit"] == 0.07).all()
    assert out["flag_limit_breach"].sum() == 0


def test_missing_adjusted_falls_back_to_reference_price():
    # ngày 2 nguồn trả giá điều chỉnh 0 -> dùng close/ref; ref đã hạ sau chia cổ tức 1:1
    df = frame("A", [100, 50, 55], [1, 1, 1], ref=[100, 49, 50])
    df["close_adj"] = [0.0, 0.0, 55.0]
    df.loc[df.close_adj <= 0, "close_adj"] = np.nan
    out = add_returns(df)
    assert out["ret"].iloc[1] == pytest.approx(50 / 49 - 1)
    assert out["ret_src"].tolist() == ["", "ref", "ref"]  # ngày 3: phiên trước thiếu giá điều chỉnh
    assert out["ret"].iloc[2] == pytest.approx(55 / 50 - 1)


def test_long_gap_breaks_return():
    df = pd.DataFrame({"symbol": "R", "date": [pd.Timestamp("2010-01-04"), pd.Timestamp("2018-05-17")],
                       "close_adj": [10.0, 100.0], "close": [10.0, 100.0], "ref": [10.0, 30.0], "match_vol": [1, 1]})
    out = add_returns(df)
    assert np.isnan(out["ret"].iloc[1]) and out["flag_gap"].iloc[1] == 1


def test_rounding_in_adjusted_price_alone_does_not_flag_breach():
    # thô +7% (đúng biên độ), điều chỉnh +9% do làm tròn -> không cờ; thô +20% -> cờ
    a = frame("A", [100, 107, 107], [1] * 3)
    a["close_adj"] = [10.0, 10.9, 10.9]
    b = frame("B", [100, 120, 120], [1] * 3)
    p = add_returns(pd.concat([a, b], ignore_index=True))
    out = add_limit_flags(p, pd.Series({"A": "HSX", "B": "HSX"}), None, D)
    assert out[out.symbol == "A"]["flag_limit_breach"].sum() == 0
    assert out[out.symbol == "B"]["flag_limit_breach"].tolist() == [0, 1, 0]


def _raw(tmp_path, monkeypatch):
    import vnq.rawstore as rs
    monkeypatch.setattr(rs, "RAW", tmp_path)
    return rs


def test_fs_dates_in_mixed_formats_all_parsed(tmp_path, monkeypatch):
    """Ngày muộn nhất ở định dạng khác dòng đầu: phải đọc được, nếu không known_date bị sớm."""
    import vnq.normalize as nz
    rs = _raw(tmp_path, monkeypatch)
    rows = [{"yearReport": 2020, "lengthReport": 2, "publicDate": "2020-08-01T00:00:00",
             "createDate": "2018-05-02T16:49:06.513", "updateDate": "2025-02-13T10:00:00"},
            {"yearReport": 2020, "lengthReport": 3, "publicDate": "2020-11-01T00:00:00.5",
             "createDate": "2020-10-30T09:00:00.12", "updateDate": "2020-10-31T09:00:00"}]
    body = {"status": 200, "code": 0, "data": {"quarters": rows, "years": []}}
    for ds in ("fs_income", "fs_balance", "fs_cashflow"):
        rs.write(ds, "backfill_20261204", "AAA", [{"fetched_at": 1.0, "path": "x", "body": body}])
    fs = nz.normalize_fs("quarters")
    assert fs[["updateDate_is", "createDate_is", "publicDate_is"]].notna().all().all()
    assert fs.loc[fs.lengthReport == 2, "updateDate_is"].iloc[0] == pd.Timestamp("2025-02-13 10:00")


def test_pick_files_uses_write_order_not_run_name(tmp_path, monkeypatch):
    """pilot_ ghi trước daily_ phải thua daily_, dù 'pilot' > 'daily' theo chữ cái."""
    import os
    import vnq.normalize as nz
    rs = _raw(tmp_path, monkeypatch)
    for i, run in enumerate(["pilot_20261204", "backfill_20261204", "daily_20261211"]):
        rs.write("prices", run, "AAA", [{"fetched_at": float(i), "body": {}}])
        os.utime(rs.raw_path("prices", run, "AAA"), (1000 + i, 1000 + i))
    rs.write("prices", "daily_20261211", "NEW", [{"fetched_at": 5.0, "body": {}}])
    got = nz._pick_files("prices")
    assert [p.parent.name for p in got["AAA"]] == ["backfill_20261204", "daily_20261211"]
    assert [p.parent.name for p in got["NEW"]] == ["daily_20261211"]   # mã mới niêm yết


def test_event_known_date_is_next_session():
    cal = pd.DatetimeIndex(D)
    kd = next_session(pd.Series([D[2], pd.Timestamp("2024-01-06")]), cal)   # thứ Bảy -> thứ Hai
    assert kd.tolist() == [D[3], pd.Timestamp("2024-01-08")]
