"""Giai đoạn 3 (PLAN_v5): tải phần NOTE (thuyết minh) của BCTC từ Vietcap cho các mã phi tài chính của universe.

Cùng nguồn và cùng giới hạn 1 request/giây với vnq/vci.py. Bản thô: data/raw/v5/vci_note/{SYM}.json.gz (không commit).
Chạy: python -m vnq.v5.fetch_note [--limit N]; có resume (bỏ qua mã đã có tệp).
Sau đó: python -m vnq.v5.fetch_note --coverage -> results/v5/note_coverage_{year,sector,quarter}.csv
"""
from __future__ import annotations

import argparse
import gzip
import json

import pandas as pd

from ..config import PARQUET, RESULTS, ROOT
from .inventory import FIN, sectors

RAW = ROOT / "data" / "raw" / "v5" / "vci_note"


def symbols() -> list[str]:
    p = pd.read_parquet(PARQUET / "panel_month.parquet", columns=["date", "symbol"])
    p = p[p["date"] >= "2018-01-01"]
    sec = sectors()
    s = sorted(set(p["symbol"]))
    return [x for x in s if sec.get(x, "") not in FIN]


def fetch(limit: int | None = None):
    from ..vci import IQ, VciClient
    RAW.mkdir(parents=True, exist_ok=True)
    c = VciClient()
    todo = [s for s in symbols() if not (RAW / f"{s}.json.gz").exists()][:limit]
    for i, s in enumerate(todo):
        try:
            r = c.get(f"{IQ}/company/{s}/financial-statement", section="NOTE")
            body = r.body if hasattr(r, "body") else None
            with gzip.open(RAW / f"{s}.json.gz", "wt", encoding="utf-8") as f:
                json.dump({"symbol": s, "body": body}, f, ensure_ascii=False, default=str)
        except Exception as e:  # noqa: BLE001
            print(s, "lỗi", repr(e)[:200], flush=True)
        if i % 50 == 0:
            print(f"{i}/{len(todo)}", flush=True)


def coverage() -> pd.DataFrame:
    """Tỷ lệ mã có chi phí theo yếu tố (noc140 > 0 và noc141 > 0) trong báo cáo năm, theo năm và ngành ICB2."""
    sec = sectors()
    rows = []
    for f in sorted(RAW.glob("*.json.gz")):
        d = json.load(gzip.open(f, "rt", encoding="utf-8"))
        data = ((d.get("body") or {}).get("data") or {}) if isinstance(d.get("body"), dict) else {}
        s = d.get("symbol") or f.name.split(".")[0]
        for kind in ("years", "quarters"):
            for x in data.get(kind) or []:
                tot, mat = x.get("noc140") or 0, x.get("noc141") or 0
                rows.append({"symbol": s, "icb2": sec.get(s, ""), "kind": kind, "year": x.get("yearReport"),
                             "q": x.get("lengthReport"), "has_cost": bool(tot and tot > 0 and mat and mat > 0),
                             "mat_share": mat / tot if tot else None,
                             "labor_share": (x.get("noc142") or 0) / tot if tot else None,
                             "dep_share": (x.get("noc143") or 0) / tot if tot else None,
                             "svc_share": (x.get("noc144") or 0) / tot if tot else None})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    if a.coverage:
        cv = coverage()
        (RESULTS / "v5").mkdir(parents=True, exist_ok=True)
        y = cv[cv["kind"] == "years"]
        n_sym = len(list(RAW.glob("*.json.gz")))
        byy = y.groupby("year").agg(n_reports=("symbol", "size"), share_with_cost=("has_cost", "mean"))
        bys = y[(y["year"] >= 2018) & (y["year"] <= 2022)].groupby("icb2").agg(n_symbols=("symbol", "nunique"),
                                                                              share_with_cost=("has_cost", "mean"),
                                                                              mat_share_median=("mat_share", "median"))
        byy.to_csv(RESULTS / "v5" / "note_coverage_year.csv")
        cv[cv["kind"] == "quarters"].groupby("year").agg(n_reports=("symbol", "size"), share_with_cost=("has_cost", "mean")).to_csv(
            RESULTS / "v5" / "note_coverage_quarter.csv")
        bys.to_csv(RESULTS / "v5" / "note_coverage_sector.csv")
        print(f"{n_sym} mã đã tải"); print(byy.round(3)); print(bys.round(3))
        return
    fetch(a.limit)


if __name__ == "__main__":
    main()
