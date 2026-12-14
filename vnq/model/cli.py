"""python -m vnq model <lệnh>

prep        Ghép đặc trưng + lợi nhuận vượt tương lai cho ba tầm -> data/parquet/panel_{tầm}.parquet
            (target bị che nếu cửa sổ kết thúc từ 01/01/2023, trừ khi --open-holdout).
fm          λ̂ Fama–MacBeth, kiểm định tương tác trên đoạn huấn luyện -> results/
grid        Chạy lưới cấu hình trên đoạn kiểm định, ghi từng cấu hình vào results/experiments.jsonl
report      Báo cáo đoạn kiểm định cho cấu hình đã chọn -> results/validation_report.md
survivorship So λ̂ toàn bộ mã với mã còn niêm yết -> docs/survivorship.md
final       Ghi results/final_config.json theo quy tắc chọn (commit trước khi mở holdout)
holdout     --open-holdout: mở holdout MỘT lần -> results/holdout_report.md
gbm         Tầng 3: LightGBM đối chứng -> results/gbm_ic.csv, docs/diagnostics.md
"""
from __future__ import annotations

import argparse
import itertools
import json

import numpy as np
import pandas as pd

from ..config import PARQUET, RESULTS, now_vn
from ..features import FEATURES, SPEC, Panel
from . import lock
from .backtest import BTConfig, run as bt_run
from .calib import Calibrator, grade, ic_series, rolling_calibrated
from .fm import LambdaConfig, fama_macbeth, interaction_tests, summarize, walk_forward
from .stats import deflated_sharpe, max_drawdown, monotonic_test, nw_tstat, sharpe
from .targets import HORIZONS, excess_targets

# tầm -> (tần suất đặc trưng, số trễ Newey–West, số kỳ mỗi năm)
HCFG = {"week": ("week", 4, 52), "month": ("month", 4, 12), "quarter": ("month", 6, 12), "year": ("month", 12, 12)}
PERIOD_H = {"week": 156, "month": 36, "quarter": 36, "year": 36}   # h mặc định theo số kỳ


def load_inputs():
    p = pd.read_parquet(PARQUET / "prices_daily.parquet")
    prop = pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None
    return p, prop


def prep(open_holdout: bool = False, horizons=None):
    p, prop = load_inputs()
    pn = Panel(p, prop)
    for hz, (freq, _, _) in HCFG.items():
        if horizons and hz not in horizons:
            continue
        feats = pd.read_parquet(PARQUET / f"features_{freq}.parquet")
        dates = pd.DatetimeIndex(sorted(feats["date"].unique()))
        tg = excess_targets(pn, dates, HORIZONS[hz])
        tg = lock.mask_targets(tg, "end_date", ["ret_fwd", "mkt_fwd", "exc_fwd"], open_holdout)
        panel = feats.merge(tg, on=["date", "symbol"], how="left")
        panel.to_parquet(PARQUET / f"panel_{hz}.parquet", index=False)
        n_ok = panel["exc_fwd"].notna().sum()
        print(f"panel_{hz}: {len(panel):,} dòng, {n_ok:,} có lợi nhuận tương lai, đến {panel.loc[panel.exc_fwd.notna(), 'date'].max()}")


def load_panel(hz):
    return pd.read_parquet(PARQUET / f"panel_{hz}.parquet")


def fm_all(horizons=None):
    RESULTS.mkdir(exist_ok=True)
    st = pd.read_parquet(PARQUET / "state.parquet")
    out = {}
    for hz, (_, lags, _) in HCFG.items():
        if horizons and hz not in horizons:
            continue
        panel = load_panel(hz).dropna(subset=["exc_fwd"])
        lam = fama_macbeth(panel, FEATURES)
        lam.to_parquet(RESULTS / f"lambdas_{hz}.parquet")
        tr = lam[lam.index <= lock.TRAIN_END]
        va = lam[(lam.index >= lock.VALID_START)]
        s_tr, s_va = summarize(tr, lags, FEATURES), summarize(va, lags, FEATURES)
        it = interaction_tests(tr, st, FEATURES, lags)
        out[hz] = {"train": s_tr, "valid": s_va, "interact": it}
        s_tr.to_csv(RESULTS / f"fm_train_{hz}.csv", index=False)
        s_va.to_csv(RESULTS / f"fm_valid_{hz}.csv", index=False)
        it.to_csv(RESULTS / f"interact_train_{hz}.csv", index=False)
        print(f"\n== {hz}: huấn luyện {len(tr)} kỳ ({tr.index.min():%Y-%m} đến {tr.index.max():%Y-%m}), kiểm định {len(va)} kỳ")
        print(s_tr[["feature", "prior_sign", "lambda_mean", "t_nw", "n"]].round(4).to_string(index=False))
    return out


def interact_set(hz: str) -> dict:
    p = RESULTS / f"interact_train_{hz}.csv"
    if not p.exists():
        return {}
    it = pd.read_csv(p)
    sel = it[it["t"].abs() > 2]
    return {k: g["state"].tolist() for k, g in sel.groupby("feature")}


def evaluate(hz: str, cfg: LambdaConfig, bt: BTConfig, panel=None, lam=None, pn=None, states=None,
             eval_from=lock.VALID_START, eval_to=lock.VALID_END) -> dict:
    """Chỉ số trên các ngày lập dự báo trong [eval_from, eval_to] có lợi nhuận đã thực hiện."""
    _, lags, ppy = HCFG[hz]
    panel = load_panel(hz) if panel is None else panel
    lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet") if lam is None else lam
    wf = walk_forward(panel, lam, cfg, FEATURES, states)
    oos = wf.merge(panel[["date", "symbol", "exc_fwd", "end_date"]], on=["date", "symbol"], how="left")
    ev = oos[(oos["date"] >= eval_from) & (oos["date"] <= eval_to)].dropna(subset=["exc_fwd"])
    ic = ic_series(ev)
    m_ic, t_ic, n_ic = nw_tstat(ic, lags)
    # nhóm ngũ phân vị
    ev = ev.assign(q=ev.groupby("date")["mu"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False)))
    qp = ev.groupby(["date", "q"])["exc_fwd"].mean().unstack()
    spread = (qp[4] - qp[0])
    m_sp, t_sp, _ = nw_tstat(spread, lags)
    pt = monotonic_test(qp, n_boot=1000)
    # hiệu chỉnh: hồi quy thực tế lên μ̂ (gộp, đoạn đánh giá)
    x, y = ev["mu"].to_numpy(), ev["exc_fwd"].to_numpy()
    slope = float(np.polyfit(x, y, 1)[0]) if len(ev) > 30 else float("nan")
    res = {"ic_mean": m_ic, "ic_t": t_ic, "n_periods": n_ic, "q5_q1": m_sp, "q5_q1_t": t_sp,
           "pt_p": pt["p"], "calib_slope": slope, "ic_by_year": ic.groupby(ic.index.year).mean().round(4).to_dict()}
    if pn is not None:
        fc = oos[(oos["date"] >= eval_from) & (oos["date"] <= eval_to)][["date", "symbol", "mu"]]
        port = bt_run(pn, fc, bt)
        port = port[port.index <= eval_to]
        ex = port["exc"]
        r = ex.dropna()
        res.update({"port_exc_mean": float(r.mean()), "port_exc_ann": float((1 + r).prod() ** (ppy / max(len(r), 1)) - 1),
                    "port_sharpe": sharpe(r, ppy), "port_maxdd": max_drawdown(r), "turnover": float(port["turnover"].mean()),
                    "blocked_buys": float(port["blocked_buys"].mean()), "n_port": len(r),
                    "sr_period": float(r.mean() / r.std(ddof=1)) if len(r) > 2 else float("nan"),
                    "skew": float(r.skew()), "kurt": float(r.kurt() + 3)})
    return res, oos


def log_experiment(rec: dict):
    RESULTS.mkdir(exist_ok=True)
    with (RESULTS / "experiments.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now_vn().isoformat(timespec="seconds"), **rec}, ensure_ascii=False, default=float) + "\n")


def grid(horizons=("month", "week", "quarter", "year"), with_port=True):
    p, prop = load_inputs()
    pn = Panel(p, prop) if with_port else None
    st = pd.read_parquet(PARQUET / "state.parquet")
    for hz in horizons:
        base_h = PERIOD_H[hz]
        panel, lam = load_panel(hz), pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
        inter = interact_set(hz)
        for hmult, w, use_int in itertools.product((1 / 3, 1, 5 / 3), (0.25, 0.5, 0.75), (False, True)):
            if use_int and not inter:
                continue
            cfg = LambdaConfig(h=round(base_h * hmult), w=w, interact=inter if use_int else {},
                               min_periods=24 if hz != "week" else 104)
            bt = BTConfig(20, 40)
            res, _ = evaluate(hz, cfg, bt, panel, lam, pn if hz == "month" else None, st)
            log_experiment({"horizon": hz, "h": cfg.h, "w": w, "interact": cfg.interact, "N": 20, "M": 40,
                            "stage": "valid", **res})
            print(f"{hz} h={cfg.h} w={w} int={bool(cfg.interact)}: IC {res['ic_mean']:.4f} (t {res['ic_t']:.2f})"
                  + (f", Sharpe {res.get('port_sharpe', float('nan')):.2f}" if 'port_sharpe' in res else ""), flush=True)


def best_lambda_config(hz: str) -> dict:
    ex = [json.loads(l) for l in (RESULTS / "experiments.jsonl").read_text(encoding="utf-8").splitlines()]
    ex = [e for e in ex if e["horizon"] == hz and e.get("stage") == "valid" and e["N"] == 20 and e["M"] == 40]
    return max(ex, key=lambda e: e["ic_mean"] if e["ic_mean"] == e["ic_mean"] else -9)


def grid_nm():
    """Lưới (N, M) cho tầm tháng với cấu hình λ tốt nhất."""
    p, prop = load_inputs()
    pn = Panel(p, prop)
    st = pd.read_parquet(PARQUET / "state.parquet")
    b = best_lambda_config("month")
    cfg = LambdaConfig(h=b["h"], w=b["w"], interact=b["interact"], min_periods=24)
    panel, lam = load_panel("month"), pd.read_parquet(RESULTS / "lambdas_month.parquet")
    for N, M in [(20, 20), (20, 60), (30, 60), (10, 20)]:
        res, _ = evaluate("month", cfg, BTConfig(N, M), panel, lam, pn, st)
        log_experiment({"horizon": "month", "h": cfg.h, "w": cfg.w, "interact": cfg.interact, "N": N, "M": M,
                        "stage": "valid", **res})
        print(f"N={N} M={M}: Sharpe {res['port_sharpe']:.2f}, vượt/năm {res['port_exc_ann']:.3f}, turnover {res['turnover']:.2f}")


RULES = {"weekly": ("wm", 20, 20), "monthly": ("month", 20, 20), "monthly_hold": ("month", 20, 40)}


def rules():
    """Mục C (prompt v2): so ba quy tắc thay rổ trên 2020–2022 với cấu hình λ tầm tháng đã chọn (IC cao nhất):
    hằng tuần (dự báo tầm tháng lập mỗi thứ Sáu, features_wm), hằng tháng, hằng tháng có vùng giữ 40.
    Mỗi quy tắc: rổ đỉnh (20 mã cao nhất), rổ đáy (20 mã thấp nhất, cùng quy tắc), chênh lệch; sau chi phí, trần/sàn.
    Ghi results/experiments.jsonl (stage valid_rules). Không đổi quy tắc ở đây: kết quả chỉ để báo Thịnh."""
    p, prop = load_inputs()
    pn = Panel(p, prop)
    st = pd.read_parquet(PARQUET / "state.parquet")
    b = best_lambda_config("month")
    cfg = LambdaConfig(h=b["h"], w=b["w"], interact=b["interact"], min_periods=24)
    lam = pd.read_parquet(RESULTS / "lambdas_month.parquet")
    out = {}
    for name, (freq, N, M) in RULES.items():
        feats = pd.read_parquet(PARQUET / f"features_{freq}.parquet")
        feats = feats[(feats["date"] >= lock.VALID_START) & (feats["date"] <= lock.VALID_END)]
        wf = walk_forward(feats, lam, cfg, FEATURES, st)
        fc = wf[["date", "symbol", "mu"]].assign(neg=lambda d: -d["mu"])
        top = bt_run(pn, fc, BTConfig(N, M), "mu")
        bot = bt_run(pn, fc, BTConfig(N, M), "neg")
        top, bot = top[top.index <= lock.VALID_END], bot[bot.index <= lock.VALID_END]
        ppy = 52 if freq == "wm" else 12
        yrs = len(top) / ppy
        ann = lambda r: float((1 + r.dropna()).prod() ** (1 / max(yrs, 1e-9)) - 1)
        spread = (top["ret_net"] - bot["ret_net"]).dropna()
        res = {"rule": name, "N": N, "M": M, "periods": len(top),
               "top_exc_ann": ann(top["exc"]), "bottom_exc_ann": ann(bot["exc"]), "spread_ann": ann(spread),
               "spread_sharpe": sharpe(spread, ppy), "top_turnover": float(top["turnover"].mean()),
               "bottom_turnover": float(bot["turnover"].mean()),
               "top_turnover_yr": float(top["turnover"].mean() * ppy), "bottom_turnover_yr": float(bot["turnover"].mean() * ppy),
               "blocked_buys": float(top["blocked_buys"].mean() + bot["blocked_buys"].mean())}
        log_experiment({"horizon": "month", "stage": "valid_rules", "h": cfg.h, "w": cfg.w, "interact": cfg.interact, **res})
        out[name] = res
        print(f"{name}: đỉnh vượt/năm {res['top_exc_ann']:+.3f}, đáy {res['bottom_exc_ann']:+.3f}, chênh lệch/năm {res['spread_ann']:+.3f}"
              f" (Sharpe {res['spread_sharpe']:.2f}), turnover/năm đỉnh {res['top_turnover_yr']:.1f}, đáy {res['bottom_turnover_yr']:.1f}", flush=True)
    return out


def cli(argv):
    ap = argparse.ArgumentParser(prog="vnq model")
    ap.add_argument("cmd", choices=["prep", "fm", "grid", "grid_nm", "rules", "report", "survivorship", "gbm", "final", "holdout",
                                    "blockA", "blockB", "blockB-report", "bayes", "v3-live", "holdout-v3"])
    ap.add_argument("--open-holdout", action="store_true")
    ap.add_argument("--hz", default="", help="chỉ các tầm này, cách nhau dấu phẩy (prep, fm, grid)")
    a = ap.parse_args(argv)
    hzs = tuple(h for h in a.hz.split(",") if h) or None
    if a.cmd == "prep":
        prep(a.open_holdout, hzs)
    elif a.cmd == "fm":
        fm_all(hzs)
    elif a.cmd == "grid":
        grid(hzs) if hzs else grid()
    elif a.cmd == "rules":
        rules()
    elif a.cmd == "grid_nm":
        grid_nm()
    elif a.cmd == "report":
        from .report import validation_report
        validation_report()
    elif a.cmd == "survivorship":
        from .report import survivorship
        survivorship()
    elif a.cmd == "final":
        from .report import write_final_config
        write_final_config()
    elif a.cmd == "gbm":
        from .report import gbm_report
        gbm_report()
    elif a.cmd == "blockA":
        from .value import run as runA
        runA()
    elif a.cmd == "blockB":
        from .blockB import run as runB
        for h in (hzs or ("week", "month", "quarter", "year")):
            runB(h)
    elif a.cmd == "blockB-report":
        from .blockB import report as repB
        repB()
    elif a.cmd == "bayes":
        from .bayes import run as runC
        runC(hzs)
    elif a.cmd == "holdout-v3":
        from .bayes import holdout_v3
        holdout_v3(a.open_holdout)
    elif a.cmd == "v3-live":
        # hằng tuần: ICC, Khối B và dự báo v1.0 cho ngày mới; không đổi bản kiểm định
        from .value import run as runA
        from .blockB import live as liveB
        from .bayes import run as runC
        runA()
        for h in (hzs or ("week", "month", "quarter", "year")):
            liveB(h)
        runC(hzs, live=True)
    elif a.cmd == "holdout":
        from .report import holdout
        holdout(a.open_holdout)
