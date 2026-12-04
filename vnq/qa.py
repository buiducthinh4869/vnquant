"""python -m vnq qa -> data/logs/qa_YYYYMMDD.md

Nội dung (mục 1.4):
1. Độ phủ: mã có file theo từng dataset; lỗi tải; dòng máy chủ không trả được.
2. Ngày thiếu so với lịch giao dịch (giữa phiên đầu và phiên cuối của mỗi mã).
3. Giá <= 0, high < low, close ngoài [low, high] (giá gốc và giá điều chỉnh).
4. Ngày vượt biên độ không có sự kiện trong ±3 phiên; ngày quyền mua.
5. Khối ngoại bằng 0: tỷ lệ, đặt cạnh tỷ lệ ngày room gần đầy (foreignAvailablePercentage < 1%).
6. Số mã có dữ liệu theo năm, tách đang niêm yết và DELISTED.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import rawstore
from .config import LOGS, PARQUET, now_vn


def _read(name):
    p = PARQUET / f"{name}.parquet"
    return pd.read_parquet(p) if p.exists() else pd.DataFrame()


def _md(df: pd.DataFrame, max_rows: int = 30) -> str:
    if df is None or len(df) == 0:
        return "_(không có)_\n"
    df = df.head(max_rows)
    cols = [str(c) for c in df.columns]
    out = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for row in df.itertuples(index=False):
        out += "| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else
                                 (f"{v:.4g}" if isinstance(v, float) else str(v)[:40]) for v in row) + " |\n"
    return out


def coverage(instr: pd.DataFrame) -> pd.DataFrame:
    """Mỗi dataset: số mã trong universe có file (run đầy đủ bất kỳ), số dòng lỗi."""
    uni = set(instr.loc[(instr["type"] == "STOCK") &
                        instr["board"].isin(["HSX", "HNX", "UPCOM", "DELISTED"]), "symbol"])
    errs = pd.DataFrame([json.loads(l) for l in (LOGS / "fetch_errors.jsonl").read_text(encoding="utf-8").splitlines()]
                        ) if (LOGS / "fetch_errors.jsonl").exists() else pd.DataFrame(columns=["dataset", "symbol"])
    rows = []
    for ds in ["prices", "events", "fs_income", "fs_balance", "fs_cashflow", "ratios", "prop", "insider", "company"]:
        have = {p.name.replace(".jsonl.gz", "") for p in rawstore.files(ds)}
        e = errs[errs["dataset"] == ds] if len(errs) else errs
        err_syms = set(e["symbol"]) - have if len(e) else set()
        rows.append({"dataset": ds, "có file": len(have & uni), "lỗi có lý do": len(err_syms & uni),
                     "chưa có gì": len(uni - have - err_syms)})
    out = pd.DataFrame(rows)
    # file giá không có dòng nào (nguồn trả totalElements = 0): có file nhưng không vào prices_daily
    nonempty, seen = set(), set()
    for p in rawstore.files("prices"):
        sym = p.name.replace(".jsonl.gz", "")
        if sym not in uni or sym in nonempty:
            continue
        seen.add(sym)
        if any(((r["body"].get("data") or {}).get("content") if isinstance(r["body"], dict) else None)
               for r in rawstore.read(p)):
            nonempty.add(sym)
    empty = sorted(seen - nonempty)
    out.attrs["empty_prices"] = empty
    out["file rỗng"] = [len(empty) if ds == "prices" else None for ds in out["dataset"]]
    return out


def missing_days(p: pd.DataFrame, cal: pd.DatetimeIndex) -> pd.DataFrame:
    cal = pd.DatetimeIndex(cal)
    rows = []
    for sym, g in p.groupby("symbol"):
        d0, d1 = g["date"].min(), g["date"].max()
        exp = cal[(cal >= d0) & (cal <= d1)]
        miss = exp.difference(pd.DatetimeIndex(g["date"]))
        if len(miss):
            rows.append({"symbol": sym, "thiếu": len(miss), "trên": len(exp),
                         "ví dụ": ", ".join(str(d.date()) for d in miss[:3])})
    return pd.DataFrame(rows).sort_values("thiếu", ascending=False) if rows else pd.DataFrame()


def price_sanity(raw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for suf in ("", "_adj"):
        o, h, l, c = (raw.get(f"{k}{suf}") for k in ("open", "high", "low", "close"))
        if c is None:
            continue
        traded = raw["match_vol"].fillna(0) > 0
        checks = {
            f"close{suf} <= 0": (c <= 0),
            f"high{suf} < low{suf}": traded & (h < l),
            f"close{suf} ngoài [low, high]": traded & ((c < l * (1 - 1e-6)) | (c > h * (1 + 1e-6))),
            f"open{suf} ngoài [low, high]": traded & ((o < l * (1 - 1e-6)) | (o > h * (1 + 1e-6))),
        }
        for name, m in checks.items():
            m = m.fillna(False)
            ex = raw.loc[m, ["symbol", "date"]].head(3)
            rows.append({"kiểm tra": name, "số dòng": int(m.sum()),
                         "ví dụ": "; ".join(f"{r.symbol} {r.date.date()}" for r in ex.itertuples())})
    return pd.DataFrame(rows)


def foreign_zero(p: pd.DataFrame) -> pd.DataFrame:
    t = p[(p["no_trade"] == 0)].copy()
    t["year"] = t["date"].dt.year
    t["zero"] = (t["f_buy_val"].fillna(0) == 0) & (t["f_sell_val"].fillna(0) == 0)
    t["null"] = t["f_buy_val"].isna() & t["f_sell_val"].isna()
    t["room_full"] = t["f_avail_pct"] < 0.01
    g = t.groupby("year").agg(phien=("zero", "size"), ty_le_bang_0=("zero", "mean"),
                              ty_le_null=("null", "mean"), ty_le_room_day=("room_full", "mean"),
                              bang_0_khi_room_day=("zero", lambda s: (s & t.loc[s.index, "room_full"]).sum() / max(1, s.sum())))
    return g.round(3).reset_index()


def coverage_by_year(p: pd.DataFrame) -> pd.DataFrame:
    t = p[p["no_trade"] == 0]
    t = t.assign(year=t["date"].dt.year, grp=np.where(t["board_now"] == "DELISTED", "DELISTED", "đang niêm yết"))
    return t.groupby(["year", "grp"])["symbol"].nunique().unstack(fill_value=0).reset_index()


def run_qa(symbols: list[str] | None = None) -> str:
    instr, raw, p, cal = _read("instruments"), _read("prices"), _read("prices_daily"), _read("calendar")
    if symbols:
        raw, p = raw[raw.symbol.isin(symbols)], p[p.symbol.isin(symbols)]
    cal = pd.DatetimeIndex(cal["date"]) if len(cal) else pd.DatetimeIndex([])
    skipped = [json.loads(l) for l in (LOGS / "skipped_rows.jsonl").read_text(encoding="utf-8").splitlines()] \
        if (LOGS / "skipped_rows.jsonl").exists() else []
    md = [f"# QA dữ liệu {now_vn():%d/%m/%Y %H:%M}\n",
          f"{p['symbol'].nunique()} mã, {len(p):,} dòng giá sạch, {len(cal)} phiên "
          f"({cal.min().date() if len(cal) else '-'} đến {cal.max().date() if len(cal) else '-'}).\n",
          "## 1. Độ phủ theo dataset\n", _md(cov := coverage(instr)),
          "\nMã có file giá nhưng nguồn trả 0 dòng (không vào prices_daily): "
          + (", ".join(cov.attrs["empty_prices"]) or "không có") + ".\n",
          f"\nDòng máy chủ trả lỗi 500 và đã bỏ qua: {len(skipped)}.\n"]
    if skipped:
        sk = pd.DataFrame(skipped).groupby(["dataset", "symbol"]).size().rename("số dòng").reset_index()
        md.append(_md(sk))
    md += ["\n## 2. Ngày thiếu so với lịch giao dịch\n",
           "Lịch = ngày thường có ít nhất 2 mã khớp lệnh, hợp với ngày có nến VNINDEX.\n\n",
           _md(missing_days(p, cal), 25),
           "\n## 3. Giá bất thường (dữ liệu trước làm sạch)\n", _md(price_sanity(raw)),
           "\n## 4. Vượt biên độ không có sự kiện trong ±3 phiên\n"]
    br = p[p["flag_limit_breach"] == 1]
    md.append(f"{len(br)} ngày trên {br['symbol'].nunique()} mã. Ngày quyền mua: {int(p['flag_rights'].sum())}.\n\n")
    md.append(_md(br.groupby("symbol").size().sort_values(ascending=False).rename("số ngày").reset_index(), 20))
    md.append("\n" + _md(br.assign(ret=br["ret"].round(4))[["symbol", "date", "ret", "limit", "limit_src"]]
                         .sort_values("ret", key=abs, ascending=False), 20))
    md += ["\n## 5. Khối ngoại bằng 0 và room\n",
           "Room gần đầy (khả dụng < 1%) thì số 0 có thể là thật.\n\n", _md(foreign_zero(p), 40),
           "\n## 6. Số mã có phiên khớp lệnh theo năm\n", _md(coverage_by_year(p), 40)]
    out = LOGS / f"qa_{now_vn():%Y%m%d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(md), encoding="utf-8")
    return str(out)
