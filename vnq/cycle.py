"""python -m vnq cycle: việc hằng ngày cho Task Scheduler (chạy sau giờ giao dịch, T2–T6).

1. `vnq daily` (chụp dữ liệu, 1 request/giây), normalize, db, qa.
2. Phiên cuối tuần (thứ Sáu, hoặc phiên cuối trước nghỉ): đặc trưng, ghép target, publish (dự báo tuần).
3. Phiên cuối tháng: thêm cập nhật λ̂ (model fm), publish ba tầm.
Ghi data/logs/cycle.jsonl. Mã thoát 0 khi xong; scripts/vnq_cycle.ps1 commit và push site/data, results/frozen.

Phiên cuối tuần / tháng xác định theo ngày giao dịch cuối trong dữ liệu (data_date) và ngày làm việc kế tiếp
(không biết trước ngày nghỉ lễ). Nếu phiên cuối tháng rơi vào ngày nghỉ, lần chạy đầu tháng sau bù lại
(tháng của dự báo tháng gần nhất khác tháng của data_date trước đó).

Nguồn có thể đăng phiên trong ngày muộn (đến 22:00 ngày 04/12/2026 vẫn chưa có), nên lịch có thể chạy
sáng hôm sau: dữ liệu coi là mới khi data_date là hôm nay hoặc ngày làm việc liền trước. Một phiên chỉ
lập dự báo một lần (so với forecast_date của dự báo tuần/tháng đã đăng).
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from .config import LOGS, PARQUET, SITE_DATA, now_vn


def flags(data_date: pd.Timestamp, last_month_fc: str | None, today: pd.Timestamp,
          last_week_fc: str | None = None) -> dict:
    d, t = data_date.normalize(), today.normalize()
    nxt = d + pd.offsets.BDay(1)
    fresh = (t - pd.offsets.BDay(1)).normalize() <= d <= t
    week_end = fresh and (d.weekday() == 4 or nxt.isocalendar().week != d.isocalendar().week)
    month_end = fresh and nxt.month != d.month
    missed = last_month_fc is not None and pd.Timestamp(last_month_fc).to_period("M") < (d.to_period("M") - 1)
    done_w = last_week_fc is not None and pd.Timestamp(last_week_fc).normalize() >= d
    done_m = last_month_fc is not None and pd.Timestamp(last_month_fc).normalize() >= d
    month = (month_end and not done_m) or missed
    week = (week_end and not done_w) or month
    return {"fresh": bool(fresh), "week": bool(week), "month": bool(month)}


def run(force: str | None = None, skip_fetch: bool = False) -> dict:
    from .daily import run_daily
    from .db import build_views
    from .normalize import normalize_all
    from .qa import run_qa
    rec = {"start": now_vn().isoformat(timespec="seconds")}
    if not skip_fetch:
        run_daily(with_fs=True)
    normalize_all(None)
    build_views()
    run_qa(None)
    p = pd.read_parquet(PARQUET / "prices_daily.parquet", columns=["date"])
    data_date = p["date"].max()
    last = {}
    for hz in ("week", "month"):
        fp = SITE_DATA / f"forecasts_{hz}.json"
        js = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else {}
        last[hz] = js.get("forecast_date") if js.get("status") == "live" else None   # bản dev không tính là đã lập
    f = flags(data_date, last["month"], pd.Timestamp(now_vn().date()), last["week"])
    if force:
        f[force] = True
        if force == "month":
            f["week"] = True
    rec.update({"data_date": f"{data_date:%Y-%m-%d}", **f})
    if f["week"]:
        from .features import cli as feat_cli
        from .model import lock
        from .model.cli import fm_all, prep
        from .publish import publish
        feat_cli(["--freq", "month,week"])
        prep(open_holdout=lock.holdout_opened())
        if f["month"]:
            fm_all()
        publish()
    rec["end"] = now_vn().isoformat(timespec="seconds")
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS / "cycle.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps(rec, ensure_ascii=False))
    return rec


def cli(argv):
    ap = argparse.ArgumentParser(prog="vnq cycle")
    ap.add_argument("--force", choices=["week", "month"], help="chạy dự báo dù không phải phiên cuối tuần/tháng")
    ap.add_argument("--skip-fetch", action="store_true", help="không tải mới (dùng dữ liệu đã có)")
    a = ap.parse_args(argv)
    run(a.force, a.skip_fetch)
