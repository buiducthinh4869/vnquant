"""Khối B (prompt v3, Bước 2): Fama–MacBeth chỉ trên tín hiệu không dùng BCTC.

Ba nhóm: đà và đảo chiều (MOM, REV, MAX, LIMIT), thanh khoản–quy mô–rủi ro (ILLIQ, SIZE, BETA),
dòng tiền (FFLOW, ROOM, ROOMFULL, PROP). Giữ nguyên cách làm của 0.9: λ̂ theo kỳ, λ dùng tại t chỉ từ kỳ
có end_date <= t, λ = w·EWMA_h + (1 - w)·prior theo dấu tiên nghiệm, tương tác trạng thái chỉ cho đặc trưng
có |t| > 2 trên đoạn huấn luyện (2010–2019). Cấu hình chọn theo IC trung bình trên 2020–2022, như 0.9.

python -m vnq model blockB --hz month  ->  results/v3/blockB_grid_{hz}.csv, blockB_oos_{hz}.parquet
python -m vnq model blockB-report      ->  results/v3/blockB_ic.csv
"""
from __future__ import annotations

import itertools
import json

import pandas as pd

from ..config import PARQUET, RESULTS
from ..features import Panel
from . import lock
from .backtest import BTConfig
from .cli import HCFG, PERIOD_H, evaluate, load_inputs, load_panel
from .fm import LambdaConfig, fama_macbeth, interaction_tests, walk_forward

OUT = RESULTS / "v3"
FEATURES_B = ["MOM", "REV", "MAX", "LIMIT", "ILLIQ", "SIZE", "BETA", "FFLOW", "ROOM", "ROOMFULL", "PROP"]
TRAIN_START = pd.Timestamp("2010-01-01")


def lambdas(hz: str, panel: pd.DataFrame) -> pd.DataFrame:
    lam = fama_macbeth(panel.dropna(subset=["exc_fwd"]), FEATURES_B)
    return lam


def interact_set(lam: pd.DataFrame, st: pd.DataFrame, lags: int) -> dict:
    tr = lam[(lam.index >= TRAIN_START) & (lam.index <= lock.TRAIN_END)]
    it = interaction_tests(tr, st, FEATURES_B, lags)
    sel = it[it["t"].abs() > 2] if len(it) else it
    return {k: g["state"].tolist() for k, g in sel.groupby("feature")} if len(sel) else {}


def run(hz: str, with_port: bool = False):
    OUT.mkdir(parents=True, exist_ok=True)
    _, lags, _ = HCFG[hz]
    st = pd.read_parquet(PARQUET / "state.parquet")
    panel = load_panel(hz)
    panel = panel[panel["date"] >= TRAIN_START - pd.DateOffset(years=3)]
    lam = lambdas(hz, panel)
    lam.to_parquet(OUT / f"blockB_lambdas_{hz}.parquet")
    inter = interact_set(lam, st, lags)
    pn = None
    if with_port:
        p, prop = load_inputs()
        pn = Panel(p, prop)
    rows = []
    for hmult, w, use_int in itertools.product((1 / 3, 1, 5 / 3), (0.25, 0.5, 0.75), (False, True)):
        if use_int and not inter:
            continue
        cfg = LambdaConfig(h=round(PERIOD_H[hz] * hmult), w=w, interact=inter if use_int else {},
                           min_periods=24 if hz != "week" else 104)
        res, _ = evaluate(hz, cfg, BTConfig(20, 40), panel, lam, pn, st)
        res.pop("ic_by_year", None)
        rows.append({"horizon": hz, "h": cfg.h, "w": w, "interact": json.dumps(cfg.interact), **res})
        print(f"{hz} h={cfg.h} w={w} int={bool(cfg.interact)}: IC {res['ic_mean']:.4f} (t {res['ic_t']:.2f})", flush=True)
    grid = pd.DataFrame(rows)
    grid.to_csv(OUT / f"blockB_grid_{hz}.csv", index=False)
    best = grid.loc[grid["ic_mean"].fillna(-9).idxmax()]
    cfg = LambdaConfig(h=int(best["h"]), w=float(best["w"]), interact=json.loads(best["interact"]),
                       min_periods=24 if hz != "week" else 104)
    wf = walk_forward(panel, lam, cfg, FEATURES_B, st)
    wf[["date", "symbol", "mu"]].rename(columns={"mu": "mu_B"}).to_parquet(OUT / f"blockB_oos_{hz}.parquet", index=False)
    print(f"{hz}: chọn h={cfg.h} w={cfg.w} tương tác={cfg.interact}", flush=True)


def live(hz: str):
    """Dự báo Khối B cho mọi ngày với cấu hình đã chọn (blockB_ic.csv), λ̂ tính lại từ kỳ đã có kết quả."""
    b = pd.read_csv(OUT / "blockB_ic.csv").set_index("horizon").loc[hz]
    st = pd.read_parquet(PARQUET / "state.parquet")
    panel = load_panel(hz)
    panel = panel[panel["date"] >= TRAIN_START - pd.DateOffset(years=3)]
    lam = lambdas(hz, panel)
    cfg = LambdaConfig(h=int(b["h"]), w=float(b["w"]), interact=json.loads(b["interact"]),
                       min_periods=24 if hz != "week" else 104)
    wf = walk_forward(panel, lam, cfg, FEATURES_B, st)
    wf[["date", "symbol", "mu"]].rename(columns={"mu": "mu_B"}).to_parquet(OUT / f"blockB_oos_{hz}.parquet", index=False)


def report():
    rows = []
    for hz in ("week", "month", "quarter", "year"):
        p = OUT / f"blockB_grid_{hz}.csv"
        if not p.exists():
            continue
        g = pd.read_csv(p)
        b = g.loc[g["ic_mean"].fillna(-9).idxmax()]
        rows.append({"horizon": hz, "h": int(b["h"]), "w": b["w"], "interact": b["interact"], "ic_mean": b["ic_mean"],
                     "ic_t": b["ic_t"], "n_periods": int(b["n_periods"]), "q5_q1": b["q5_q1"], "q5_q1_t": b["q5_q1_t"],
                     "calib_slope": b["calib_slope"], "configs_tried": len(g),
                     "sample": "valid 2020-2022; lambdas from periods ending before each date; survivorship bias before 2022"})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "blockB_ic.csv", index=False)
    print(out.round(4).to_string(index=False))
    return out
