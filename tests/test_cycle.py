"""Lịch: phiên cuối tuần, cuối tháng, bù khi lỡ."""
import pandas as pd

from vnq.cycle import flags

T = pd.Timestamp


def test_friday_is_week_end_not_month_end():
    f = flags(T("2026-12-04"), "2026-11-30", T("2026-12-04"))
    assert f == {"fresh": True, "week": True, "month": False}


def test_last_business_day_of_month():
    f = flags(T("2026-12-31"), "2026-11-30", T("2026-12-31"))   # thứ Năm, mai là tháng 1
    assert f["month"] and f["week"]


def test_midweek_nothing_and_stale_data_nothing():
    assert flags(T("2026-12-02"), "2026-11-30", T("2026-12-02")) == {"fresh": True, "week": False, "month": False}
    assert flags(T("2026-12-03"), "2026-11-30", T("2026-12-04"))["week"] is False   # dữ liệu chưa có phiên hôm nay


def test_missed_month_end_is_caught_up():
    f = flags(T("2027-01-05"), "2026-11-30", T("2027-01-05"))  # tháng 12 bị lỡ
    assert f["month"]


def test_next_morning_run_still_counts_and_runs_once():
    f = flags(T("2026-12-04"), "2026-11-30", T("2026-12-05"))               # thứ Bảy, dữ liệu thứ Sáu
    assert f["fresh"] and f["week"] and not f["month"]
    assert flags(T("2026-12-04"), "2026-11-30", T("2026-12-07"), "2026-12-04")["week"] is False   # đã lập
    assert flags(T("2026-12-04"), "2026-11-30", T("2026-12-08"))["fresh"] is False                # quá cũ


def test_month_end_next_morning_once():
    f = flags(T("2026-12-31"), "2026-11-30", T("2027-01-01"))
    assert f["month"] and f["week"]
    f = flags(T("2026-12-31"), "2026-12-31", T("2027-01-04"), "2026-12-31")
    assert not f["month"] and not f["week"]
