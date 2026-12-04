"""Đường dẫn và hằng số dùng chung."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

VN = ZoneInfo("Asia/Ho_Chi_Minh")
ROOT = Path(os.getenv("VNQ_ROOT") or Path(__file__).resolve().parent.parent)  # VNQ_ROOT: bản chụp mã ghi vào repo thật
DATA = Path(os.getenv("VNQ_DATA", ROOT / "data"))
RAW = DATA / "raw"          # jsonl.gz, không bao giờ ghi đè
PARQUET = DATA / "parquet"  # bảng đã chuẩn hóa, sinh lại được từ RAW
LOGS = DATA / "logs"
DB_PATH = DATA / "vnquant.duckdb"
RESULTS = ROOT / "results"
SITE_DATA = ROOT / "site" / "data"

INDEXES = ["VNINDEX", "HNXIndex", "HNXUpcomIndex"]
BOARDS_LISTED = ["HSX", "HNX", "UPCOM"]


def now_vn() -> datetime:
    return datetime.now(VN)


def today_tag() -> str:
    return now_vn().strftime("%Y%m%d")
