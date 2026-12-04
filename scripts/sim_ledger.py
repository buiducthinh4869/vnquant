"""Mô phỏng sổ ghi 12 tháng trên đoạn kiểm định (Bước 2, chỉ để kiểm thử; không đăng, xóa kết quả sau khi xem).

Dựng rổ đỉnh và rổ đáy cuối mỗi tháng từ dự báo ngoài mẫu (walk-forward, cùng cách publish.horizon tính), đóng băng vào
một thư mục tạm, rồi chạy ledger.score trên giá cắt ở VALID_END: không dùng dữ liệu nào của đoạn holdout.

    python scripts/sim_ledger.py --out <thư mục tạm> --start 2021-07 --months 12
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vnq import ledger as L, publish as P  # noqa: E402
from vnq.config import PARQUET, RESULTS  # noqa: E402
from vnq.features import FEATURES, Panel  # noqa: E402
from vnq.model import lock  # noqa: E402
from vnq.model.calib import Calibrator  # noqa: E402
from vnq.model.fm import LambdaConfig, lambdas_at, walk_forward  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", default="2021-07")
    ap.add_argument("--months", type=int, default=12)
    a = ap.parse_args()
    root = Path(a.out)
    assert not (root / "manifest.jsonl").exists(), "thư mục mô phỏng phải trống"
    assert root.resolve() != L.LEDGER.resolve() and L.LEDGER.resolve() not in root.resolve().parents, "không ghi mô phỏng vào sổ thật"
    end_valid = pd.Timestamp(lock.VALID_END)
    _, cfg = P.status()
    st = pd.read_parquet(PARQUET / "state.parquet")
    per = {}
    for hz in L.HZ_SESSIONS:
        panel = pd.read_parquet(PARQUET / f"panel_{hz}.parquet")
        lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
        c = cfg[hz]
        lc = LambdaConfig(h=c["h"], w=c["w"], interact=c["interact"], min_periods=24)
        months = pd.period_range(a.start, periods=a.months, freq="M")
        dates = sorted(d for d in panel["date"].unique() if pd.Timestamp(d).to_period("M") in months)
        oos = walk_forward(panel, lam, lc, FEATURES, st, dates=set(dates))
        hist_all = walk_forward(panel[panel["date"] < pd.Timestamp(dates[0])], lam, lc, FEATURES, st)
        hist_all = hist_all.merge(panel[["date", "symbol", "exc_fwd", "end_date"]], on=["date", "symbol"])
        per[hz] = (panel, lam, lc, oos, hist_all, dates)
    mdates = per["month"][5]
    prev = None
    for d in mdates:
        d = pd.Timestamp(d)
        hzs = {}
        for hz, (panel, lam, lc, oos, hist_all, dates) in per.items():
            dd = max((x for x in dates if pd.Timestamp(x) <= d), default=None)
            if dd is None:
                continue
            hist = hist_all[hist_all["end_date"] <= dd].dropna(subset=["exc_fwd"])
            cal = Calibrator(hist)
            cur = cal.apply(oos[oos["date"] == dd]).sort_values("mu_cal", ascending=False).reset_index(drop=True)
            cur["rank"] = range(1, len(cur) + 1)
            extra = [x for x in lam.columns if x.startswith("miss_")]
            lu = lambdas_at(dd, lam, lc, FEATURES, st, extra) or {}
            h = {"cur": cur, "panel": panel, "T": dd}
            hzs[hz] = {"forecast_date": f"{dd:%Y-%m-%d}", "slope": L._r(cal.slope, 4), "grade": None, "config": cfg[hz],
                       "lambda_used": {k: L._r(v, 8) for k, v in lu.items()}, "rows": L.estimate_rows(h, cal.slope, lu)}
        est = {"version": "sim", "horizons": hzs}
        bid = f"{d:%Y-%m}"
        body = L.build_basket(est, d, d, prev, bid)
        body["status"] = "trial"
        L.freeze(root / "frozen" / "baskets" / f"{bid}.json", body, root / "manifest.jsonl")
        prev = body
        print(bid, "đỉnh", body["top"][:5], "đáy", body["bottom"][:5], flush=True)
    p = pd.read_parquet(PARQUET / "prices_daily.parquet")
    p = p[p["date"] <= end_valid]
    prop = pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None
    out = L.score(root=root, pn=Panel(p, prop))
    g = out["trial"]
    print(json.dumps({"counts": g["counts"], "criteria": g["criteria"], "last": g["cumulative"][-1] if g["cumulative"] else None},
                     ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
