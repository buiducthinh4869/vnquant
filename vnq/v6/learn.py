"""v6: học từ holdout (2023-01 đến 2026-11), chạy SAU khi holdout đã mở một lần.

Đây là phân tích mô tả sau khi thấy kết quả (không phải lần thử mới, không đổi cấu hình). Đầu vào:
results/holdout_oos_{tầm}.parquet (fm-0.9, walk-forward, dự báo ngoài mẫu mọi ngày lập),
results/lambdas_{tầm}_all.parquet (λ thực hiện mỗi kỳ), results/v3/bayes_live_{tầm}.parquet (struct-1.0),
data/parquet/panel_{tầm}.parquet (z, mkt_fwd), instruments.parquet (ngành ICB2).
Kết quả: results/v6/learn_*.csv và results/v6/learn.json.

python -m vnq.v6.learn
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ..config import PARQUET, RESULTS
from ..features import FEATURES, SPEC
from ..model import lock
from ..model.calib import ic_series
from ..model.cli import HCFG
from ..model.stats import nw_tstat, rank_ic
from ..v5.diag import GROUPS

OUT = RESULTS / "v6"
HZS = ("month", "quarter", "year")
PERIODS = {"train": (pd.Timestamp("2009-01-01"), lock.TRAIN_END), "valid": (lock.VALID_START, lock.VALID_END),
           "holdout": (lock.HOLDOUT_START, lock.HOLDOUT_END)}
MIN_SEC = 8   # số mã tối thiểu mỗi ngành mỗi kỳ để tính IC trong ngành


def _win(df, k, col="date"):
    a, b = PERIODS[k]
    return df[(df[col] >= a) & (df[col] <= b)]


def _f(x, d=4):
    return None if x is None or not np.isfinite(x) else round(float(x), d)


def _nw(s, lags):
    m, t, n = nw_tstat(s.dropna(), lags)
    return {"mean": _f(m), "t": _f(t, 2), "n": int(n)}


def load_fm(hz):
    o = pd.read_parquet(RESULTS / f"holdout_oos_{hz}.parquet")
    pn = pd.read_parquet(PARQUET / f"panel_{hz}.parquet", columns=["date", "symbol", "mkt_fwd", "exc_fwd"]
                         + [f"z_{f}" for f in FEATURES])
    o = o.drop(columns=[c for c in ("exc_fwd",) if c in o]).merge(pn, on=["date", "symbol"], how="left")
    return o.dropna(subset=["exc_fwd", "mu"])


def load_struct(hz):
    p = RESULTS / "v3" / f"bayes_live_{hz}.parquet"
    if not p.exists():
        return None
    o = pd.read_parquet(p)
    pn = pd.read_parquet(PARQUET / f"panel_{hz}.parquet", columns=["date", "symbol", "exc_fwd", "mkt_fwd"])
    o = o.drop(columns=[c for c in ("exc_fwd", "mkt_fwd") if c in o]).merge(pn, on=["date", "symbol"], how="left")
    return o.dropna(subset=["exc_fwd", "mu"])


def summary(o, hz):
    lags = HCFG[hz][1]
    rows = {}
    for k in ("valid", "holdout"):
        e = _win(o, k)
        if e.empty:
            continue
        ic = ic_series(e)
        q = e.assign(q=e.groupby("date")["mu"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)))
        qp = q.groupby(["date", "q"])["exc_fwd"].mean().unstack()
        top5 = e.sort_values("mu").groupby("date").tail(5)
        bot5 = e.sort_values("mu").groupby("date").head(5)
        x, y = e["mu"].to_numpy(), e["exc_fwd"].to_numpy()
        rows[k] = {"ic": _nw(ic, lags), "ic_pos_share": _f((ic > 0).mean(), 3), "q5_q1": _nw(qp[4] - qp[0], lags),
                   "quintiles": [_f(v) for v in qp.mean().tolist()],
                   "calib_slope": _f(np.polyfit(x, y, 1)[0], 3) if len(e) > 30 else None,
                   "top5_beat": _f((top5["exc_fwd"] > 0).mean(), 3), "bot5_trail": _f((bot5["exc_fwd"] < 0).mean(), 3),
                   "n_dates": int(e["date"].nunique())}
    return rows


def by_year(o):
    ic = ic_series(o)
    return pd.DataFrame({"ic": ic.groupby(ic.index.year).mean(), "pos": (ic > 0).groupby(ic.index.year).mean(),
                         "n": ic.groupby(ic.index.year).size()}).round(4)


def by_sector(o, icb):
    o = o.assign(sec=o["symbol"].map(icb))
    out = []
    for k in ("valid", "holdout"):
        e = _win(o, k)
        g = e.groupby(["date", "sec"]).filter(lambda d: len(d) >= MIN_SEC)
        s = g.groupby(["sec", "date"]).apply(lambda d: rank_ic(d["mu"], d["exc_fwd"]), include_groups=False)
        r = s.groupby(level=0).agg(["mean", "size"]).rename(columns={"mean": f"ic_{k}", "size": f"n_{k}"})
        out.append(r)
    return pd.concat(out, axis=1).round(4)


def by_regime(o, hz):
    lags = HCFG[hz][1]
    e = _win(o, "holdout")
    ic = ic_series(e)
    mk = e.groupby("date")["mkt_fwd"].first()
    up, dn = ic[mk.reindex(ic.index) > 0], ic[mk.reindex(ic.index) <= 0]
    return {"market_up": _nw(up, lags), "market_down": _nw(dn, lags)}


def signals(o, hz):
    """IC đơn biến của từng đặc trưng (đã nhân dấu tiên nghiệm) theo đoạn, và λ thực hiện so với dấu tiên nghiệm."""
    lags = HCFG[hz][1]
    lam = pd.read_parquet(RESULTS / f"lambdas_{hz}_all.parquet")
    rows = []
    for f in FEATURES:
        sg = SPEC[f][1] or 1
        r = {"feature": f, "group": next((g for g, fs in GROUPS.items() if f in fs), ""), "prior_sign": SPEC[f][1]}
        for k in ("valid", "holdout"):
            e = _win(o, k).dropna(subset=[f"z_{f}"])
            ic = e.groupby("date").apply(lambda d: rank_ic(sg * d[f"z_{f}"], d["exc_fwd"]), include_groups=False)
            r[f"ic_{k}"], r[f"t_{k}"] = _nw(ic, lags)["mean"], _nw(ic, lags)["t"]
            lk = _win(lam.reset_index(), k)[f"z_{f}"] if f"z_{f}" in lam else pd.Series(dtype=float)
            r[f"lam_{k}"] = _f(lk.mean(), 5)
        rows.append(r)
    df = pd.DataFrame(rows)
    df["flipped"] = (df["ic_valid"] > 0) & (df["ic_holdout"] < 0)
    return df


def group_ic(o, hz):
    """IC của điểm từng nhóm tín hiệu (trung bình z × dấu tiên nghiệm trong nhóm)."""
    lags = HCFG[hz][1]
    out = {}
    for g, fs in GROUPS.items():
        sc = sum((SPEC[f][1] or 1) * o[f"z_{f}"].fillna(0) for f in fs) / len(fs)
        e = o.assign(sg=sc)
        r = {}
        for k in ("valid", "holdout"):
            w = _win(e, k)
            r[k] = _nw(w.groupby("date").apply(lambda d: rank_ic(d["sg"], d["exc_fwd"]), include_groups=False), lags)
        out[g] = r
    return out


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    if not lock.holdout_opened():
        raise lock.HoldoutLocked("Holdout chưa mở: chạy `python -m vnq model holdout --open-holdout` (một lần).")
    ins = pd.read_parquet(PARQUET / "instruments.parquet", columns=["symbol", "icbCode2"]).drop_duplicates("symbol")
    icb = dict(zip(ins["symbol"], ins["icbCode2"].astype(str)))
    res = {"note": "Phân tích sau khi mở holdout; mô tả, không đổi cấu hình.", "models": {}}
    for mid, loader in (("fm-0.9", load_fm), ("struct-1.0", load_struct)):
        res["models"][mid] = {}
        for hz in HZS:
            o = loader(hz)
            if o is None or o.empty:
                continue
            tag = f"{mid.replace('.', '')}_{hz}"
            by_year(o).to_csv(OUT / f"learn_year_{tag}.csv")
            r = {"summary": summary(o, hz), "regime": by_regime(o, hz)}
            if mid == "fm-0.9":
                by_sector(o, icb).to_csv(OUT / f"learn_sector_{tag}.csv")
                signals(o, hz).to_csv(OUT / f"learn_signals_{tag}.csv", index=False)
                r["groups"] = group_ic(o, hz)
            res["models"][mid][hz] = r
            print(mid, hz, json.dumps(r["summary"].get("holdout", {}).get("ic")), flush=True)
    h1 = RESULTS / "holdout_h1.json"
    if h1.exists():
        res["h1"] = json.loads(h1.read_text(encoding="utf-8"))
    (OUT / "learn.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=float) + "\n", encoding="utf-8")
    print("DONE")


if __name__ == "__main__":
    run()
