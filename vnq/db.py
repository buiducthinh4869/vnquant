"""Bảng sạch + view DuckDB.

build_tables(): đọc data/parquet/*.parquet (đã chuẩn hóa), áp dụng clean.py, ghi:
  prices_daily.parquet  (giá + khối ngoại + cờ làm sạch, mỗi dòng một mã một phiên)
  calendar.parquet      (ngày giao dịch)
  fs_quarterly_pit.parquet, fs_annual_pit.parquet (BCTC kèm known_date)
build_views(): tạo data/vnquant.duckdb với view trên các file parquet.
"""
from __future__ import annotations

import duckdb
import pandas as pd

from .clean import clean_prices, fs_known_date, next_session
from .config import DB_PATH, PARQUET

FOREIGN_COLS = ["symbol", "date", "f_buy_val", "f_sell_val", "f_net_val", "f_net_vol",
                "f_buy_val_match", "f_sell_val_match", "f_room_pct", "f_owned_pct", "f_avail_pct",
                "f_current_room", "f_total_room", "fetched_at"]


def _read(name: str) -> pd.DataFrame:
    p = PARQUET / f"{name}.parquet"
    return pd.read_parquet(p) if p.exists() else pd.DataFrame()


def build_tables():
    ins, prices, index, events = _read("instruments"), _read("prices"), _read("index"), _read("events")
    clean, cal = clean_prices(prices, ins, events if len(events) else None, index)
    clean.to_parquet(PARQUET / "prices_daily.parquet", index=False)
    pd.DataFrame({"date": cal}).to_parquet(PARQUET / "calendar.parquet", index=False)
    print(f"  prices_daily: {len(clean):,} dòng, {clean['symbol'].nunique()} mã; lịch: {len(cal)} phiên", flush=True)
    for src, dst in (("fs_quarterly", "fs_quarterly_pit"), ("fs_annual", "fs_annual_pit")):
        fs = _read(src)
        if fs.empty:
            continue
        fs["known_date"] = fs_known_date(fs, cal)
        fs.to_parquet(PARQUET / f"{dst}.parquet", index=False)
        print(f"  {dst}: {len(fs):,} dòng, thiếu known_date: {int(fs['known_date'].isna().sum())}", flush=True)
    # bảng sự kiện theo thời điểm: thị trường biết từ phiên SAU ngày công bố (tin có thể ra sau giờ đóng cửa)
    for src, dst, col in (("events", "events_pit", "public_date"), ("insider", "insider_pit", "publicDate")):
        t = _read(src)
        if t.empty or col not in t:
            continue
        t["known_date"] = next_session(t[col], cal)
        t.to_parquet(PARQUET / f"{dst}.parquet", index=False)
        print(f"  {dst}: {len(t):,} dòng, thiếu known_date: {int(t['known_date'].isna().sum())}", flush=True)
    pr = _read("prop")
    if len(pr) and "tradingDate" in pr:
        pr["known_date"] = pd.to_datetime(pr["tradingDate"])  # công bố khoảng 17:23 cùng ngày: dùng từ cuối phiên đó
        pr.to_parquet(PARQUET / "prop_pit.parquet", index=False)


VIEWS = {
    "instruments": "instruments", "prices_daily": "prices_daily", "index_daily": "index",
    "prop_daily": "prop_pit", "insider": "insider_pit", "events": "events_pit",
    "fs_quarterly": "fs_quarterly_pit", "fs_annual": "fs_annual_pit",
    "ratios": "ratios", "company": "company", "calendar": "calendar",
}


def build_views(path=DB_PATH) -> list[str]:
    build_tables()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    made = []
    for view, f in VIEWS.items():
        p = PARQUET / f"{f}.parquet"
        if p.exists():
            con.execute(f"CREATE OR REPLACE VIEW {view} AS SELECT * FROM read_parquet('{p.as_posix()}')")
            made.append(view)
    if "prices_daily" in made:
        cols = ", ".join(FOREIGN_COLS)
        con.execute(f"CREATE OR REPLACE VIEW foreign_daily AS SELECT {cols} FROM prices_daily")
        made.append("foreign_daily")
    con.close()
    print(f"  DuckDB {path}: {', '.join(made)}", flush=True)
    return made


def connect(read_only: bool = True):
    return duckdb.connect(str(DB_PATH), read_only=read_only)
