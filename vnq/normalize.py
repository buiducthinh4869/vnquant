"""Thô (jsonl.gz) -> bảng parquet trong data/parquet/. Sinh lại được bất cứ lúc nào.

Quy tắc chọn bản:
- Lần chạy "đầy đủ" là run bắt đầu bằng backfill_, pilot_ hoặc refetch_.
- Thứ tự thời gian của file = thời điểm ghi file (mtime; file thô ghi một lần, không sửa).
- Với mỗi mã, lấy lần chạy đầy đủ ghi sau cùng, rồi thêm các lần chụp daily_ ghi sau nó.
  Mã chưa có lần chạy đầy đủ (mới niêm yết sau backfill): dùng mọi bản daily_.
  Trùng ngày thì giữ bản tải sau cùng (fetched_at lớn nhất).
- Mọi bảng giữ cột fetched_at (giây Unix, UTC) và run.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import rawstore
from .config import PARQUET, RAW, VN

FULL = re.compile(r"^(backfill|pilot|refetch)_")

PRICE_COLS = {
    "tradingDate": "date", "openPrice": "open", "highestPrice": "high", "lowestPrice": "low",
    "closePrice": "close", "referencePrice": "ref", "ceilingPrice": "ceiling", "floorPrice": "floor",
    "openPriceAdjusted": "open_adj", "highestPriceAdjusted": "high_adj", "lowestPriceAdjusted": "low_adj",
    "closePriceAdjusted": "close_adj", "referencePriceAdjusted": "ref_adj",
    "totalMatchVolume": "match_vol", "totalMatchValue": "match_val",
    "totalDealVolume": "deal_vol", "totalDealValue": "deal_val",
    "marketCap": "market_cap", "totalShares": "total_shares", "stockType": "stock_type",
    "foreignBuyValueTotal": "f_buy_val", "foreignSellValueTotal": "f_sell_val",
    "foreignNetValueTotal": "f_net_val", "foreignNetVolumeTotal": "f_net_vol",
    "foreignBuyValueMatched": "f_buy_val_match", "foreignSellValueMatched": "f_sell_val_match",
    "foreignRoomPercentage": "f_room_pct", "foreignOwnedPercentage": "f_owned_pct",
    "foreignAvailablePercentage": "f_avail_pct", "foreignCurrentRoom": "f_current_room",
    "foreignTotalRoom": "f_total_room",
}


def _date(s: pd.Series) -> pd.Series:
    """Chuỗi '2026-12-03T00:00:00' là ngày giao dịch theo lịch Việt Nam: lấy phần ngày, không đổi múi giờ."""
    return pd.to_datetime(s.astype(str).str[:10], errors="coerce")


SESSION_END_HOUR = 15  # trước 15:00 giờ VN, nến của chính ngày tải là phiên chưa xong


def drop_incomplete(df: pd.DataFrame) -> pd.DataFrame:
    """Bỏ dòng có ngày = ngày tải (giờ VN) nếu tải trước 15:00: phiên đó chưa đóng cửa."""
    if df.empty:
        return df
    ft = pd.to_datetime(df["fetched_at"], unit="s", utc=True).dt.tz_convert(VN)
    same_day = ft.dt.tz_localize(None).dt.normalize() == df["date"]
    return df[~(same_day & (ft.dt.hour < SESSION_END_HOUR))]


def _pick_files(dataset: str) -> dict[str, list[Path]]:
    """mã -> các file cần đọc (đầy đủ ghi sau cùng + daily ghi sau nó), theo thứ tự thời gian ghi."""
    by_sym: dict[str, list[tuple[float, str, Path]]] = {}
    for p in rawstore.files(dataset):
        by_sym.setdefault(p.name.replace(".jsonl.gz", ""), []).append((p.stat().st_mtime, p.parent.name, p))
    out = {}
    for sym, lst in by_sym.items():
        lst.sort()
        full = [t for t in lst if FULL.match(t[1])]
        if not full:
            out[sym] = [p for _, r, p in lst if r.startswith("daily_")]
            continue
        t0 = full[-1][0]
        out[sym] = [full[-1][2]] + [p for m, r, p in lst if r.startswith("daily_") and m > t0]
    return {k: v for k, v in out.items() if v}


def _content_rows(path: Path) -> list[tuple[float, str, dict]]:
    rows = []
    for rec in rawstore.read(path):
        body = rec["body"]
        data = body.get("data") if isinstance(body, dict) and "data" in body else body
        content = data.get("content") if isinstance(data, dict) else data
        for row in content or []:
            rows.append((rec["fetched_at"], path.parent.name, row))
    return rows


def _frame(rows, cols: dict | None = None) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame([r for _, _, r in rows])
    df["fetched_at"] = [f for f, _, _ in rows]
    df["run"] = [r for _, r, _ in rows]
    if cols:
        keep = [c for c in cols if c in df.columns]
        df = df[keep + ["fetched_at", "run"]].rename(columns=cols)
    return df


# ------------------------------------------------------------------ prices
CACHE = PARQUET.parent / "cache"   # bảng đọc sẵn của từng file thô (file thô không đổi): sinh lại được, xóa được


def _price_file(path: Path) -> pd.DataFrame:
    """Một file thô giá -> bảng cột chuẩn. Lưu sẵn theo (run, mã); file thô không bao giờ bị sửa."""
    c = CACHE / "prices" / path.parent.name / (path.name.replace(".jsonl.gz", "") + ".parquet")
    if c.exists() and c.stat().st_mtime >= path.stat().st_mtime:
        return pd.read_parquet(c)
    df = _frame(_content_rows(path), PRICE_COLS)
    c.parent.mkdir(parents=True, exist_ok=True)
    tmp = c.with_name(c.name + f".{os.getpid()}.tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, c)  # bộ nhớ đệm, không phải dữ liệu gốc: ghi đè được
    return df


def _price_symbol(item) -> pd.DataFrame:
    sym, paths = item
    fr = [f for f in (_price_file(p) for p in paths) if len(f)]
    if not fr:
        return pd.DataFrame()
    df = pd.concat(fr, ignore_index=True)
    df["symbol"] = sym
    df["date"] = _date(df["date"])
    return drop_incomplete(df.sort_values("fetched_at").drop_duplicates("date", keep="last"))


def normalize_prices(workers: int | None = None) -> pd.DataFrame:
    items = sorted(_pick_files("prices").items())
    workers = workers or max(1, min(4, (os.cpu_count() or 2) - 2))  # 4: máy 8 GB RAM
    if workers > 1 and len(items) > 50:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(workers) as ex:
            frames = list(ex.map(_price_symbol, items, chunksize=8))
    else:
        frames = [_price_symbol(it) for it in items]
    frames = [f for f in frames if len(f)]
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if len(out):
        num = [c for c in out.columns if c not in ("symbol", "date", "stock_type", "run")]
        out[num] = out[num].apply(pd.to_numeric, errors="coerce")
        out = out.sort_values(["symbol", "date"]).reset_index(drop=True)
    return out


def normalize_index() -> pd.DataFrame:
    frames = []
    for p in rawstore.files("index"):
        for rec in rawstore.read(p):
            for d in rec["body"] or []:
                df = pd.DataFrame({k: d.get(k, []) for k in "tohlcv"})
                if df.empty:
                    continue
                # t là 00:00 UTC của ngày giao dịch; đổi sang giờ Việt Nam vẫn cùng ngày
                df["date"] = (pd.to_datetime(df["t"].astype("int64"), unit="s", utc=True)
                              .dt.tz_convert(VN).dt.tz_localize(None).dt.normalize())
                df["index"] = d.get("symbol") or p.name.replace(".jsonl.gz", "")
                df["fetched_at"], df["run"] = rec["fetched_at"], p.parent.name
                frames.append(drop_incomplete(df.drop(columns="t")))
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    for k in "ohlcv":
        out[k] = pd.to_numeric(out[k], errors="coerce")
    out = (out.sort_values("fetched_at").drop_duplicates(["index", "date"], keep="last")
           .rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"}))
    return out.sort_values(["index", "date"]).reset_index(drop=True)


# ------------------------------------------------------------------ events
def normalize_events() -> pd.DataFrame:
    frames = []
    for sym, paths in _pick_files("events").items():
        df = _frame([r for p in paths for r in _content_rows(p)])
        if df.empty:
            continue
        df["symbol"] = sym
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for c in ("publicDate", "recordDate", "exrightDate", "listingDate", "displayDate1", "displayDate2"):
        if c in df:
            df[c] = _date(df[c])
    df = df.sort_values("fetched_at").drop_duplicates(["symbol", "id"], keep="last")
    txt = (df.get("eventTitleVi", "").fillna("") + " " + df.get("eventNameVi", "").fillna("")).str.lower()
    df["is_rights"] = (df["eventCode"] == "ISS") & txt.str.contains("quyền mua")
    df = df.rename(columns={"publicDate": "public_date", "recordDate": "record_date",
                            "exrightDate": "exright_date", "listingDate": "listing_date",
                            "eventCode": "event_code", "exerciseRatio": "ratio"})
    # known_date (= phiên sau ngày công bố) tính ở db.build_tables khi đã có lịch giao dịch
    return df.sort_values(["symbol", "exright_date"]).reset_index(drop=True)


# ------------------------------------------------------------------ simple paged tables
def normalize_paged(dataset: str, date_cols: tuple[str, ...]) -> pd.DataFrame:
    frames = []
    for sym, paths in _pick_files(dataset).items():
        df = _frame([r for p in paths for r in _content_rows(p)])
        if df.empty:
            continue
        df["symbol"] = sym
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    for c in date_cols:
        if c in df:
            df[c] = _date(df[c])
    key = ["symbol", "id"] if "id" in df else ["symbol", date_cols[0]]
    df = df.sort_values("fetched_at").drop_duplicates(key, keep="last")
    return df.reset_index(drop=True)


# ------------------------------------------------------------------ financial statements
def _fs_rows(path: Path, period: str):
    out = []
    for rec in rawstore.read(path):
        data = rec["body"].get("data") if isinstance(rec["body"], dict) else None
        for row in (data or {}).get(period) or []:
            out.append({**row, "fetched_at": rec["fetched_at"], "run": path.parent.name})
    return out


FS_SECTIONS = {"fs_income": "is", "fs_balance": "bs", "fs_cashflow": "cf"}
FS_KEYS = ["symbol", "yearReport", "lengthReport"]
FS_DATES = ["publicDate", "createDate", "updateDate"]


def normalize_fs(period: str) -> pd.DataFrame:
    """period = 'quarters' hoặc 'years'. Gộp ba phần theo (mã, năm, kỳ).
    Mỗi phần giữ ba ngày riêng với hậu tố _is/_bs/_cf; known_date tính ở clean.fs_known_date."""
    merged = None
    for ds, suf in FS_SECTIONS.items():
        frames = []
        for sym, paths in _pick_files(ds).items():
            rows = _fs_rows(paths[-1], period)  # bản chụp ghi sau cùng: mỗi lần chụp là toàn bộ BCTC
            if rows:
                df = pd.DataFrame(rows)
                df["symbol"] = sym
                frames.append(df)
        if not frames:
            continue
        df = pd.concat(frames, ignore_index=True)
        for c in FS_DATES:
            if c in df:
                # nguồn trả nhiều kiểu (không phần giây lẻ, 1–3 chữ số): ISO8601 đọc đúng cả bốn kiểu
                df[c] = pd.to_datetime(df[c], format="ISO8601", errors="coerce")
        drop = [c for c in ("organCode", "ticker", "id") if c in df]
        df = df.drop(columns=drop)
        ren = {c: f"{c}_{suf}" for c in df.columns if c not in FS_KEYS}
        df = df.rename(columns=ren)
        merged = df if merged is None else merged.merge(df, on=FS_KEYS, how="outer")
    return merged if merged is not None else pd.DataFrame()


def normalize_ratios() -> pd.DataFrame:
    frames = []
    for sym, paths in _pick_files("ratios").items():
        for rec in rawstore.read(paths[-1]):
            body = rec["body"]
            data = body.get("data") if isinstance(body, dict) else body
            if data:
                df = pd.DataFrame(data)
                df["symbol"], df["fetched_at"], df["run"] = sym, rec["fetched_at"], paths[-1].parent.name
                df["pit"] = False  # không có ngày công bố: không dùng làm đặc trưng
                frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def normalize_company() -> pd.DataFrame:
    rows = []
    for sym, paths in _pick_files("company").items():
        for rec in rawstore.read(paths[0]):
            d = rec["body"].get("data") if isinstance(rec["body"], dict) else None
            if isinstance(d, dict):
                rows.append({"symbol": sym, **{k: v for k, v in d.items() if not isinstance(v, (list, dict))},
                             "fetched_at": rec["fetched_at"], "run": paths[0].parent.name})
    return pd.DataFrame(rows)


def normalize_instruments() -> pd.DataFrame:
    """Bản getAll mới nhất, kèm cờ đã từng thấy (để giữ mã biến mất khỏi danh sách)."""
    frames = []
    for p in rawstore.files("symbols"):
        rec = next(rawstore.read(p))
        df = pd.DataFrame(rec["body"])
        df["fetched_at"], df["run"] = rec["fetched_at"], p.parent.name
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True).sort_values("fetched_at")
    return df.drop_duplicates("symbol", keep="last").reset_index(drop=True)


def _fix_types(df: pd.DataFrame) -> pd.DataFrame:
    """Parquet cần mỗi cột một kiểu: cột object lẫn kiểu thì đổi thành chuỗi."""
    for c in df.columns:
        if df[c].dtype == object:
            kinds = set(type(x) for x in df[c].dropna().head(2000))
            if len(kinds) > 1 or kinds & {list, dict}:
                df[c] = df[c].map(lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else str(x))
    return df


def save(name: str, df: pd.DataFrame):
    PARQUET.mkdir(parents=True, exist_ok=True)
    _fix_types(df).to_parquet(PARQUET / f"{name}.parquet", index=False)
    print(f"  {name}: {len(df):,} dòng -> {PARQUET / (name + '.parquet')}", flush=True)


def normalize_all(datasets: list[str] | None = None):
    jobs = {
        "instruments": normalize_instruments,
        "prices": normalize_prices,
        "index": normalize_index,
        "events": normalize_events,
        "prop": lambda: normalize_paged("prop", ("tradingDate",)),
        "insider": lambda: normalize_paged("insider", ("publicDate", "startDate", "endDate", "displayDate1", "displayDate2")),
        "fs_quarterly": lambda: normalize_fs("quarters"),
        "fs_annual": lambda: normalize_fs("years"),
        "ratios": normalize_ratios,
        "company": normalize_company,
    }
    for name, fn in jobs.items():
        if datasets and name not in datasets:
            continue
        save(name, fn())
