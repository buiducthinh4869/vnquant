"""Tải lịch sử (backfill) có resume, và danh sách mã.

python -m vnq backfill --run backfill_20261204 [--symbols A,B] [--pilot] [--datasets prices,events]

Mỗi (dataset, mã) cho ra đúng một trong hai: một file thô, hoặc một dòng trong
data/logs/fetch_errors.jsonl giải thích lý do. Blocked (401/403/429) dừng cả job.
"""
from __future__ import annotations

import time
from typing import Callable, Iterable

import pandas as pd

from . import rawstore
from .config import INDEXES, LOGS, now_vn
from .vci import Blocked, NotFound, VciClient, VciError

# dataset -> hàm trả danh sách Response cho một mã
DATASETS: dict[str, Callable[[VciClient, str], Iterable]] = {
    "prices": lambda c, s: c.price_history(s),
    "events": lambda c, s: c.events(s),
    "fs_income": lambda c, s: [c.financial_statement(s, "INCOME_STATEMENT")],
    "fs_balance": lambda c, s: [c.financial_statement(s, "BALANCE_SHEET")],
    "fs_cashflow": lambda c, s: [c.financial_statement(s, "CASH_FLOW")],
    "ratios": lambda c, s: [c.statistics_financial(s)],
    "prop": lambda c, s: c.proprietary(s),
    "insider": lambda c, s: c.insider(s),
    "company": lambda c, s: [c.company(s)],
}
ORDER = list(DATASETS)


def log(msg: str, run: str | None = None):
    line = f"[{now_vn():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    if run:
        LOGS.mkdir(parents=True, exist_ok=True)
        with (LOGS / f"{run}.log").open("a", encoding="utf-8") as f:
            f.write(line + "\n")


# ------------------------------------------------------------------ universe
def fetch_symbols(c: VciClient, run: str) -> pd.DataFrame:
    """Danh sách mã của lần chạy. Lưu thô một lần mỗi run."""
    if not rawstore.exists("symbols", run, "getAll"):
        rawstore.write("symbols", run, "getAll", [c.symbols().record()])
    rec = next(rawstore.read(rawstore.raw_path("symbols", run, "getAll")))
    df = pd.DataFrame(rec["body"])
    df["fetched_at"] = rec["fetched_at"]
    return df


def universe(df: pd.DataFrame) -> pd.DataFrame:
    """Cổ phiếu trên HSX, HNX, UPCOM và DELISTED."""
    return df[(df["type"] == "STOCK") & df["board"].isin(["HSX", "HNX", "UPCOM", "DELISTED"])].copy()


def pilot_symbols(c: VciClient, run: str, sym: pd.DataFrame) -> list[str]:
    """VN30 + 5 mã UPCOM thanh khoản thấp + 5 mã DELISTED (cố định theo random_state)."""
    if not rawstore.exists("groups", run, "VN30"):
        rawstore.write("groups", run, "VN30", [c.group("VN30").record()])
    rec = next(rawstore.read(rawstore.raw_path("groups", run, "VN30")))
    vn30 = [x["symbol"] if isinstance(x, dict) else x for x in rec["body"]]
    u = universe(sym)
    # thanh khoản thấp: mã UPCOM, chọn ngẫu nhiên có định; kiểm tra thanh khoản sau khi có giá
    upcom = u[u["board"] == "UPCOM"]["symbol"].sample(25, random_state=11).tolist()
    snap = c.get_list(upcom).data or []
    vals = []
    for x in snap:
        m, li = x.get("matchPrice") or {}, x.get("listingInfo") or {}
        vals.append((li.get("symbol"), m.get("accumulatedValue") or 0))
    low = [s for s, v in sorted(vals, key=lambda t: t[1]) if s][:5]
    dl = u[u["board"] == "DELISTED"]["symbol"].sample(5, random_state=3).tolist()
    for s in ("FLC", "ROS"):  # hai mã đã biết có dòng giả, để kiểm tra bước cắt
        if s not in dl:
            dl.append(s)
    return sorted(set(vn30)) + low + dl


# ------------------------------------------------------------------ backfill
def fetch_one(c: VciClient, dataset: str, sym: str, run: str) -> str:
    if rawstore.exists(dataset, run, sym):
        return "skip"
    c.skipped.clear()
    try:
        recs = [r.record() for r in DATASETS[dataset](c, sym)]
    except Blocked:
        raise
    except NotFound as e:
        rawstore.log_line("fetch_errors", {"run": run, "dataset": dataset, "symbol": sym, "kind": "404", "error": str(e)})
        return "404"
    except VciError as e:
        rawstore.log_line("fetch_errors", {"run": run, "dataset": dataset, "symbol": sym, "kind": type(e).__name__, "error": str(e)[:400]})
        return "error"
    for path, row in c.skipped:
        rawstore.log_line("skipped_rows", {"run": run, "dataset": dataset, "symbol": sym, "path": path,
                                           "row_index": row, "why": "máy chủ trả lỗi 500 cho đúng dòng này"})
    rawstore.write(dataset, run, sym, recs)
    return "ok"


def fetch_indexes(c: VciClient, run: str):
    to = int(time.time())
    for ix in INDEXES:
        if rawstore.exists("index", run, ix):
            continue
        try:
            r = c.gap_chart(ix, to)
            if not r.data:
                raise VciError("gap-chart trả rỗng")
            rawstore.write("index", run, ix, [r.record()])
        except NotFound as e:
            rawstore.log_line("fetch_errors", {"run": run, "dataset": "index", "symbol": ix, "kind": "404", "error": str(e)})
        except VciError as e:
            if isinstance(e, Blocked):
                raise
            rawstore.log_line("fetch_errors", {"run": run, "dataset": "index", "symbol": ix, "kind": type(e).__name__, "error": str(e)[:400]})


def backfill(run: str, symbols: list[str] | None = None, pilot: bool = False,
             datasets: list[str] | None = None, client: VciClient | None = None) -> dict:
    c = client or VciClient(min_interval=1.0)
    sym = fetch_symbols(c, run)
    if symbols:
        todo = symbols
    elif pilot:
        todo = pilot_symbols(c, run, sym)
    else:
        u = universe(sym)
        # mã đang niêm yết trước, DELISTED sau
        todo = u[u["board"] != "DELISTED"]["symbol"].tolist() + u[u["board"] == "DELISTED"]["symbol"].tolist()
    datasets = datasets or ORDER
    log(f"run {run}: {len(todo)} mã x {len(datasets)} dataset; nhịp {c.min_interval}s", run)
    fetch_indexes(c, run)
    stats: dict = {}
    t0, n0 = time.time(), c.n_requests
    for ds in datasets:
        st = {"ok": 0, "skip": 0, "404": 0, "error": 0}
        for i, s in enumerate(todo, 1):
            try:
                st[fetch_one(c, ds, s, run)] += 1
            except Blocked as e:
                log(f"DỪNG: máy chủ chặn ở {ds} {s}: {e}", run)
                rawstore.log_line("fetch_errors", {"run": run, "dataset": ds, "symbol": s, "kind": "Blocked", "error": str(e)[:400]})
                raise
            if i % 50 == 0 or i == len(todo):
                el = time.time() - t0
                rate = (c.n_requests - n0) / el if el > 0 else 0
                log(f"{ds} [{i}/{len(todo)}] {st} | {c.n_requests - n0} request, {rate:.2f}/s", run)
        stats[ds] = st
    log(f"xong run {run}: {stats}", run)
    return stats
