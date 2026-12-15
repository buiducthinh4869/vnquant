"""Giai đoạn 0 (PLAN_v5): độ phủ theo năm của các khoản mục BCTC cần cho khối D.

Chạy: python -m vnq.v5.inventory  ->  results/v5/inventory_coverage.csv, inventory_lag.csv
Mẫu: mã phi tài chính (ICB2 khác 8300, 8500, 8700) có trong universe tháng (panel_month) ở năm đó.
Độ phủ = tỷ lệ báo cáo quý (hoặc năm) của các mã đó có giá trị khác rỗng và khác 0.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd

from ..config import PARQUET, RESULTS, ROOT

OUT = RESULTS / "v5"
FIN = {"8300", "8500", "8700"}

# khoản mục -> (mã trường, nhãn)
ITEMS = {
    "rev": ("isa3_is", "Doanh thu thuần"),
    "cogs": ("isa4_is", "Giá vốn hàng bán"),
    "gp": ("isa5_is", "Lợi nhuận gộp"),
    "fin_inc": ("isa6_is", "Doanh thu tài chính (gồm lãi tỷ giá)"),
    "fin_exp": ("isa7_is", "Chi phí tài chính (gồm lỗ tỷ giá)"),
    "int_exp": ("isa8_is", "Chi phí lãi vay"),
    "sell": ("isa9_is", "Chi phí bán hàng"),
    "ga": ("isa10_is", "Chi phí quản lý doanh nghiệp"),
    "ni": ("isa22_is", "LNST thuộc công ty mẹ"),
    "st_debt": ("bsa56_bs", "Vay và nợ ngắn hạn"),
    "lt_debt": ("bsa71_bs", "Vay và nợ dài hạn"),
    "fx_reserve": ("bsa85_bs", "Chênh lệch tỷ giá (vốn chủ)"),
    "int_exp_cf": ("cfa7_cf", "Chi phí lãi vay (dòng tiền)"),
    "int_paid": ("cfa14_cf", "Tiền lãi vay đã trả"),
    "fx_unreal": ("cfa4_cf", "Lãi/lỗ tỷ giá chưa thực hiện"),
    "dep": ("cfa2_cf", "Khấu hao"),
    "inventory": ("bsa15_bs", "Hàng tồn kho"),
}


def universe_years() -> pd.DataFrame:
    p = pd.read_parquet(PARQUET / "panel_month.parquet", columns=["date", "symbol"])
    p["year"] = p["date"].dt.year
    return p[["symbol", "year"]].drop_duplicates()


def sectors() -> pd.Series:
    ins = pd.read_parquet(PARQUET / "instruments.parquet", columns=["symbol", "icbCode2"])
    return ins.drop_duplicates("symbol").set_index("symbol")["icbCode2"].astype(str)


def note_fields() -> dict:
    """Trường NOTE trong từ điển chỉ tiêu Vietcap (data/raw/fs_metrics), nếu có."""
    lab = {}
    for f in (ROOT / "data" / "raw" / "fs_metrics").glob("*/*.jsonl.gz"):
        for line in gzip.open(f, "rt", encoding="utf-8"):
            d = (json.loads(line).get("body") or {}).get("data") or {}
            for it in d.get("NOTE") or []:
                lab.setdefault(it["field"], (it.get("titleVi"), it.get("titleEn"), it.get("parent")))
    return lab


def coverage(kind: str) -> pd.DataFrame:
    f = PARQUET / ("fs_quarterly_pit.parquet" if kind == "quarter" else "fs_annual_pit.parquet")
    cols = sorted({c for c, _ in ITEMS.values()})
    have = set(pd.read_parquet(f, columns=None).columns) if False else None
    import pyarrow.parquet as pq
    names = set(pq.read_schema(f).names)
    use = [c for c in cols if c in names]
    fs = pd.read_parquet(f, columns=["symbol", "yearReport", "lengthReport", "known_date"] + use)
    sec = sectors()
    fs["icb2"] = fs["symbol"].map(sec)
    uni = universe_years()
    fs = fs.merge(uni, left_on=["symbol", "yearReport"], right_on=["symbol", "year"], how="inner")
    fs = fs[~fs["icb2"].isin(FIN)]
    rows = []
    for y, g in fs.groupby("yearReport"):
        r = {"kind": kind, "year": int(y), "n_reports": len(g), "n_symbols": g["symbol"].nunique(),
             "known_date": float(g["known_date"].notna().mean())}
        for k, (c, _) in ITEMS.items():
            r[k] = float(((g[c].notna()) & (g[c] != 0)).mean()) if c in g else 0.0
        rows.append(r)
    # universe phi tài chính mỗi năm (mẫu số tham chiếu)
    u = uni.assign(icb2=uni["symbol"].map(sec))
    u = u[~u["icb2"].isin(FIN)].groupby("year")["symbol"].nunique()
    out = pd.DataFrame(rows)
    out["universe_nonfin"] = out["year"].map(u)
    return out


def lags() -> pd.DataFrame:
    """Độ trễ công bố (ngày từ cuối kỳ tới known_date) theo quý báo cáo, trung vị và phân vị 90%."""
    fs = pd.read_parquet(PARQUET / "fs_quarterly_pit.parquet", columns=["symbol", "yearReport", "lengthReport", "known_date"])
    end = pd.to_datetime(fs["yearReport"].astype(str) + "-" + (fs["lengthReport"] * 3).astype(str) + "-01") + pd.offsets.MonthEnd(0)
    fs["lag"] = (fs["known_date"] - end).dt.days
    g = fs.groupby(["yearReport", "lengthReport"])["lag"]
    return pd.DataFrame({"median": g.median(), "p90": g.quantile(0.9), "n": g.count()}).reset_index()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cov = pd.concat([coverage("quarter"), coverage("annual")], ignore_index=True)
    cov.to_csv(OUT / "inventory_coverage.csv", index=False)
    lg = lags()
    lg.to_csv(OUT / "inventory_lag.csv", index=False)
    notes = note_fields()
    cost = {k: v for k, v in notes.items() if k and k.startswith("noc") and v[2] in ("NOC140",)}
    pd.Series({"note_fields_in_dictionary": len(notes), "cost_by_factor_fields": ",".join(sorted(cost)),
               "note_fields_in_parquet": 0}).to_csv(OUT / "inventory_notes.csv", header=False)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(cov.round(2).to_string(index=False))
        print(lg.tail(12).to_string(index=False))
    print(cost)


if __name__ == "__main__":
    main()
