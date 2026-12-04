"""Chụp dữ liệu hằng ngày (mục 1.5). python -m vnq daily

Mỗi lần chạy (run = daily_YYYYMMDD, giờ Việt Nam):
1. getAll (danh sách mã) và getList (bảng giá trong ngày, 100 mã/lần) cho mọi mã đang niêm yết.
2. price-history 30 phiên gần nhất cho mọi mã đang niêm yết. So giá điều chỉnh của các ngày chồng
   lấn với bản đã lưu: lệch quá 0,5% nghĩa là nguồn đã điều chỉnh hồi tố (chia tách, cổ tức), nên
   tải lại toàn bộ lịch sử mã đó vào run refetch_YYYYMMDD và ghi data/logs/refetch.jsonl.
3. Ba chỉ số (gap-chart).
4. Báo cáo tài chính: mỗi ngày một phần năm số mã (xoay vòng theo thứ tự chữ cái), nên mỗi mã
   được chụp lại mỗi tuần. Thời điểm chụp (fetched_at) cho biết số liệu đã có từ khi nào.
Tất cả ở nhịp 1 request/giây. Bị chặn (401/403/429) thì dừng và ghi log.
"""
from __future__ import annotations

import json
import time
from datetime import datetime

import pandas as pd

from . import rawstore
from .config import LOGS, PARQUET, now_vn
from .fetch import fetch_indexes, fetch_one, fetch_symbols, log, universe
from .vci import Blocked, VciClient, VciError

DRIFT_TOL = 0.005


def _stored_adj() -> pd.DataFrame:
    p = PARQUET / "prices.parquet"
    return pd.read_parquet(p, columns=["symbol", "date", "close_adj"]) if p.exists() else pd.DataFrame()


def _drift(stored: pd.DataFrame, sym: str, rows: list[dict]) -> float:
    if stored.empty or not rows:
        return 0.0
    new = pd.DataFrame(rows)[["tradingDate", "closePriceAdjusted"]]
    new["date"] = pd.to_datetime(new["tradingDate"].str[:10])
    old = stored[stored["symbol"] == sym]
    m = old.merge(new, on="date")
    m = m[(m["close_adj"] > 0) & (m["closePriceAdjusted"] > 0)]
    return float((m["closePriceAdjusted"] / m["close_adj"] - 1).abs().max()) if len(m) else 0.0


def run_daily(with_fs: bool = True, client: VciClient | None = None):
    c = client or VciClient(min_interval=1.0)
    now = now_vn()
    tag = now.strftime("%Y%m%d")
    # chạy trước 15:00 là bản chụp phiên chưa xong: tên run riêng để lần chạy sau giờ đóng cửa không bị bỏ qua
    run = f"daily_{tag}" if now.hour >= 15 else f"daily_{tag}_pre15"
    try:
        sym = fetch_symbols(c, run)
        listed = universe(sym)
        listed = listed[listed["board"] != "DELISTED"]["symbol"].sort_values().tolist()
        log(f"{run}: {len(listed)} mã đang niêm yết", run)
        # 0. mã chưa có lịch sử đầy đủ (mới niêm yết sau backfill): tải toàn bộ lịch sử giá và sự kiện
        from .normalize import FULL
        have = {p.name.replace(".jsonl.gz", "") for p in rawstore.files("prices") if FULL.match(p.parent.name)}
        new = [x for x in listed if x not in have]
        for x in new:
            for ds in ("prices", "events"):
                fetch_one(c, ds, x, f"backfill_{tag}")
        if new:
            log(f"{run}: tải lịch sử đầy đủ {len(new)} mã mới: {new[:20]}", run)
        # 1. getList theo lô 100
        for i in range(0, len(listed), 100):
            key = f"chunk_{i // 100:03d}"
            if not rawstore.exists("getlist", run, key):
                try:
                    rawstore.write("getlist", run, key, [c.get_list(listed[i:i + 100]).record()])
                except VciError as e:
                    if isinstance(e, Blocked):
                        raise
                    rawstore.log_line("fetch_errors", {"run": run, "dataset": "getlist", "symbol": key, "kind": type(e).__name__, "error": str(e)[:300]})
        log(f"{run}: getList xong", run)
        # 2. 30 phiên gần nhất + phát hiện điều chỉnh hồi tố
        stored = _stored_adj()
        refetch = []
        for i, s in enumerate(listed, 1):
            if not rawstore.exists("prices", run, s):
                try:
                    r = c.price_history_page(s, size=30)
                    rawstore.write("prices", run, s, [r.record()])
                except VciError as e:
                    if isinstance(e, Blocked):
                        raise
                    rawstore.log_line("fetch_errors", {"run": run, "dataset": "prices", "symbol": s, "kind": type(e).__name__, "error": str(e)[:300]})
                    continue
            rec = next(rawstore.read(rawstore.raw_path("prices", run, s)))
            rows = (rec["body"].get("data") or {}).get("content") or []
            d = _drift(stored, s, rows)
            if d > DRIFT_TOL:
                refetch.append(s)
                rawstore.log_line("refetch", {"run": run, "symbol": s, "drift": round(d, 5)})
            if i % 200 == 0:
                log(f"{run}: price-history {i}/{len(listed)}, cần tải lại {len(refetch)}", run)
        for s in refetch:
            fetch_one(c, "prices", s, f"refetch_{tag}")
        log(f"{run}: tải lại toàn bộ lịch sử {len(refetch)} mã: {refetch[:20]}", run)
        # 3. chỉ số
        fetch_indexes(c, run)
        # 4. BCTC xoay vòng
        if with_fs:
            part = datetime.strptime(tag, "%Y%m%d").toordinal() % 5
            todo = [s for j, s in enumerate(listed) if j % 5 == part]
            for ds in ("fs_income", "fs_balance", "fs_cashflow"):
                for s in todo:
                    fetch_one(c, ds, s, run)
            log(f"{run}: BCTC {len(todo)} mã (phần {part + 1}/5)", run)
        log(f"{run}: xong, {c.n_requests} request", run)
    except Blocked as e:
        log(f"DỪNG {run}: bị chặn: {e}", run)
        raise


def probe_timing(symbols: list[str], client: VciClient | None = None) -> dict:
    """Ghi phiên mới nhất price-history và gap-chart trả về lúc này (data/logs/timing.jsonl)."""
    c = client or VciClient(min_interval=1.0)
    out = {"at": now_vn().isoformat(timespec="minutes")}
    for s in symbols:
        try:
            r = c.price_history_page(s, size=1)
            row = ((r.data or {}).get("content") or [{}])[0]
            g = c.gap_chart(s, int(time.time()), 2).data or [{}]
            t = (g[0].get("t") or [None])[-1] if g else None
            out[s] = {"price_history_latest": row.get("tradingDate"), "match_vol": row.get("totalMatchVolume"),
                      "close": row.get("closePrice"), "close_adj": row.get("closePriceAdjusted"),
                      "gap_chart_latest_t": t}
        except VciError as e:
            out[s] = {"error": str(e)[:200]}
    rawstore.log_line("timing", out)
    print(json.dumps(out, ensure_ascii=False))
    return out
