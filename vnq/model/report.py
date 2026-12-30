"""Báo cáo giai đoạn 3: kiểm định, thiên lệch sống sót, LightGBM đối chứng, cấu hình cuối, holdout.

Quy tắc chọn cấu hình (ghi trong docs/PROGRESS.md trước khi chạy lưới):
- (h, w, λ¹): rank IC trung bình đoạn kiểm định, riêng từng tầm.
- (N, M): Sharpe lợi nhuận vượt sau chi phí, tầm tháng, áp dụng cho cả ba tầm.
"""
from __future__ import annotations

import json
import subprocess

import numpy as np
import pandas as pd

from ..config import DATA, PARQUET, RESULTS, ROOT, now_vn
from ..features import FEATURES, SPEC, Panel
from ..qa import _md
from . import lock
from .backtest import BTConfig, run as bt_run
from .calib import grade, ic_series
from .fm import LambdaConfig, fama_macbeth, regressors, summarize
from .stats import deflated_sharpe, nw_tstat

HZ = ("week", "month", "quarter", "year")


def _experiments() -> list[dict]:
    p = RESULTS / "experiments.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def chosen() -> dict:
    """Cấu hình theo quy tắc đã ghi trước."""
    ex = [e for e in _experiments() if e.get("stage") == "valid"]
    nm = [e for e in ex if e["horizon"] == "month" and "port_sharpe" in e]
    best_nm = max(nm, key=lambda e: e["port_sharpe"] if e["port_sharpe"] == e["port_sharpe"] else -9)
    out = {"N": best_nm["N"], "M": best_nm["M"]}
    for hz in HZ:
        c = [e for e in ex if e["horizon"] == hz and e["N"] == 20 and e["M"] == 40]
        b = max(c, key=lambda e: e["ic_mean"] if e["ic_mean"] == e["ic_mean"] else -9)
        out[hz] = {"h": b["h"], "w": b["w"], "interact": b["interact"]}
    return out


def dsr_for(res: dict) -> dict:
    trials = [e["sr_period"] for e in _experiments() if e.get("sr_period") == e.get("sr_period") and "sr_period" in e]
    return deflated_sharpe(res["sr_period"], res["n_port"], res["skew"], res["kurt"], trials) | {"n_trials": len(trials)}


def _fmt(x, d=3):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def _cfg(hz, c) -> LambdaConfig:
    return LambdaConfig(h=c["h"], w=c["w"], interact=c["interact"], min_periods=104 if hz == "week" else 24)


def validation_report():
    from .cli import HCFG, evaluate, load_inputs, load_panel
    p, prop = load_inputs()
    pn = Panel(p, prop)
    st = pd.read_parquet(PARQUET / "state.parquet")
    ch = chosen()
    lines = [f"# Báo cáo đoạn kiểm định 2020–2022 ({now_vn():%d/%m/%Y})", "",
             f"Cấu hình chọn theo quy tắc ghi trước. Danh mục N = {ch['N']}, vùng giữ M = {ch['M']}.",
             f"Số cấu hình đã thử (results/experiments.jsonl): {len(_experiments())}.", ""]
    rows = []
    for hz in HZ:
        res, oos = evaluate(hz, _cfg(hz, ch[hz]), BTConfig(ch["N"], ch["M"]), load_panel(hz), None, pn, st)
        d = dsr_for(res)
        g = grade(ic_series(oos[(oos.date >= lock.VALID_START) & (oos.date <= lock.VALID_END)].merge(
            load_panel(hz)[["date", "symbol"]], on=["date", "symbol"]).dropna(subset=["exc_fwd"])), HCFG[hz][1])
        rows.append({"tầm": hz, "h": ch[hz]["h"], "w": ch[hz]["w"], "λ¹": "có" if ch[hz]["interact"] else "không",
                     "rank IC": _fmt(res["ic_mean"], 4), "t IC": _fmt(res["ic_t"], 2), "kỳ": res["n_periods"],
                     "Q5−Q1": _fmt(res["q5_q1"], 4), "t Q5−Q1": _fmt(res["q5_q1_t"], 2), "p đơn điệu": _fmt(res["pt_p"], 3),
                     "dốc hiệu chỉnh": _fmt(res["calib_slope"], 2), "vượt/năm sau phí": _fmt(res.get("port_exc_ann")),
                     "Sharpe": _fmt(res.get("port_sharpe"), 2), "sụt giảm lớn nhất": _fmt(res.get("port_maxdd")),
                     "turnover": _fmt(res.get("turnover"), 2), "DSR": _fmt(d["dsr"], 2), "mức": g["grade"]})
        lines += [f"IC theo năm, tầm {hz}: {res['ic_by_year']}"]
    lines = lines[:5] + [_md(pd.DataFrame(rows)), ""] + lines[5:]
    lines += ["", "Ghi chú:",
              "- rank IC: tương quan hạng giữa dự báo và lợi nhuận vượt thực tế, trung bình theo kỳ, t Newey–West.",
              "- p đơn điệu: kiểm định Patton–Timmermann cho năm nhóm, giả thuyết không là không đơn điệu.",
              "- dốc hiệu chỉnh < 1: dự báo quá tự tin.",
              "- DSR: xác suất Sharpe thật > 0 sau khi tính số cấu hình đã thử."]
    (RESULTS / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def survivorship():
    """So λ̂ đoạn kiểm định giữa toàn bộ mã và chỉ các mã còn niêm yết hôm nay."""
    from .cli import HCFG, load_panel
    inst = pd.read_parquet(PARQUET / "instruments.parquet")
    alive = set(inst.loc[inst["board"].astype(str).str.upper() != "DELISTED", "symbol"])
    rows = []
    for hz in ("month", "year"):
        panel = load_panel(hz).dropna(subset=["exc_fwd"])
        panel = panel[(panel.date >= lock.VALID_START) & (panel.date <= lock.VALID_END)]
        lags = HCFG[hz][1]
        a = summarize(fama_macbeth(panel, FEATURES), lags, FEATURES).set_index("feature")
        b = summarize(fama_macbeth(panel[panel.symbol.isin(alive)], FEATURES), lags, FEATURES).set_index("feature")
        for k in a.index:
            rows.append({"tầm": hz, "đặc trưng": k, "λ̂ toàn bộ": _fmt(a.loc[k, "lambda_mean"], 4),
                         "λ̂ còn niêm yết": _fmt(b.loc[k, "lambda_mean"], 4) if k in b.index else "",
                         "chênh": _fmt(a.loc[k, "lambda_mean"] - b.loc[k, "lambda_mean"], 4) if k in b.index else ""})
        share = 1 - panel.symbol.isin(alive).mean()
        rows.append({"tầm": hz, "đặc trưng": "tỷ lệ dòng của mã đã hủy", "λ̂ toàn bộ": _fmt(share, 3)})
    txt = ["# Thiên lệch sống sót", "",
           "So λ̂ Fama–MacBeth trên đoạn kiểm định 2020–2022 giữa toàn bộ mã (gồm mã đã hủy niêm yết) và chỉ mã còn niêm yết hôm nay.",
           "Kế hoạch ghi 2022–2023. Năm 2023 thuộc holdout nên phần 2023 làm sau khi mở holdout.", "",
           _md(pd.DataFrame(rows))]
    (ROOT / "docs" / "survivorship.md").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("\n".join(txt))


def gbm_report(hz: str = "month"):
    from . import gbm
    from .cli import load_panel
    panel = load_panel(hz)
    preds, models = gbm.walk_forward(panel, FEATURES, 2013, 2022)
    ev = preds.merge(panel[["date", "symbol", "exc_fwd"]], on=["date", "symbol"]).dropna(subset=["exc_fwd"])
    ev = ev[ev.date >= lock.VALID_START]
    ic_g = ic_series(ev.rename(columns={"mu_gbm": "mu"}))
    from .cli import evaluate
    ch = chosen()
    _, oos = evaluate(hz, _cfg(hz, ch[hz]), BTConfig(ch["N"], ch["M"]), panel, None, None,
                      pd.read_parquet(PARQUET / "state.parquet"))
    ev2 = oos[(oos.date >= lock.VALID_START) & (oos.date <= lock.VALID_END)].dropna(subset=["exc_fwd"])
    ic_f = ic_series(ev2)
    both = pd.concat({"fm": ic_f, "gbm": ic_g}, axis=1).dropna()
    m_d, t_d, n = nw_tstat(both["gbm"] - both["fm"], 4)
    lines = [f"# Chẩn đoán: LightGBM đối chứng, tầm {hz} ({now_vn():%d/%m/%Y})", "",
             "LightGBM dùng cùng đặc trưng, học lại đầu mỗi năm trên các kỳ đã thực hiện. Không dùng để dự báo.", "",
             f"- rank IC đoạn kiểm định: Fama–MacBeth {both['fm'].mean():.4f}, LightGBM {both['gbm'].mean():.4f} ({n} kỳ).",
             f"- Chênh (LightGBM trừ Fama–MacBeth): {m_d:.4f}, t Newey–West {t_d:.2f}.",
             f"- Số tháng LightGBM cao hơn: {(both['gbm'] > both['fm']).sum()} / {n}."]
    if t_d > 2:
        X = panel[panel.date.dt.year == 2022][[f"z_{k}" for k in FEATURES] + [f"miss_{k}" for k in FEATURES]]
        top = gbm.shap_interactions(models[max(models)], X)
        lines += ["", "LightGBM cao hơn rõ. Ba cặp tương tác lớn nhất theo SHAP (mô hình năm cuối):", "", _md(top),
                  "", "Gợi ý: xét đưa các tương tác này vào λ¹ ở lần cập nhật cấu hình sau holdout."]
    else:
        lines += ["", "Chưa thấy khác biệt rõ giữa hai mô hình. Không tìm thêm tương tác."]
    (ROOT / "docs" / "diagnostics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    both.to_csv(RESULTS / f"gbm_ic_{hz}.csv")
    print("\n".join(lines))


def write_final_config():
    ch = chosen()
    code = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    cfg = {"written_at": now_vn().isoformat(timespec="seconds"), "code_commit_before": code,
           "selection_rule": "h, w, λ¹: rank IC đoạn kiểm định từng tầm; N, M: Sharpe sau phí tầm tháng",
           "n_trials": len(_experiments()), **ch,
           "split": {"train_end": str(lock.TRAIN_END.date()), "valid": [str(lock.VALID_START.date()), str(lock.VALID_END.date())],
                     "holdout": [str(lock.HOLDOUT_START.date()), str(lock.HOLDOUT_END.date())], "live_from": str(lock.LIVE_START.date())}}
    (RESULTS / "final_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(cfg, ensure_ascii=False, indent=2))


# ---------- đề xuất điều chỉnh (bảng triệu chứng -> tham số, mục 3.7) ----------

def proposals(res: dict, lam_recent: pd.DataFrame | None, dc: pd.DataFrame | None, N: int,
              gbm_diff_t: float | None = None, lags: int = 4) -> list[dict]:
    """Mỗi dòng: triệu chứng, bằng chứng, đề xuất. Chỉ đề xuất, không tự đổi cấu hình.

    res: chỉ số đánh giá (calib_slope, ic_mean, ic_t, port_sharpe, blocked_buys).
    lam_recent: λ̂ thực hiện 12 kỳ gần nhất (cột z_*). dc: bảng phân rã (const, đặc trưng, event, idio).
    gbm_diff_t: t của (IC LightGBM − IC Fama–MacBeth).
    """
    out = []
    add = lambda s, e, d: out.append({"triệu chứng": s, "bằng chứng": e, "đề xuất": d})
    sl = res.get("calib_slope")
    if sl is not None and np.isfinite(sl) and sl < 1:
        add("Dốc hiệu chỉnh < 1 (dự báo quá tự tin)", f"dốc {sl:.2f}", "Giảm w (dựa ít hơn vào ước lượng gần), tăng h (trung bình dài hơn).")
    if lam_recent is not None and len(lam_recent) >= 6:
        for c in [c for c in lam_recent.columns if c.startswith("z_")]:
            m, t, n = nw_tstat(lam_recent[c], lags)
            k = c[2:]
            prior = SPEC.get(k, ("", 0))[1]
            if np.isfinite(t) and ((prior > 0 and t < -2) or (prior < 0 and t > 2)):
                add(f"λ thực của {k} ngược dấu kỳ vọng 12 kỳ gần nhất", f"trung bình {m:.4f}, t {t:.2f}, {n} kỳ",
                    "Xét λ¹ (tương tác với trạng thái thị trường); nếu vẫn sai thì loại đặc trưng này.")
    ict, sh = res.get("ic_t"), res.get("port_sharpe")
    if ict is not None and sh is not None and np.isfinite(ict) and np.isfinite(sh) and ict > 2 and sh <= 0:
        add("IC tốt nhưng danh mục kém", f"t IC {ict:.2f}, Sharpe {sh:.2f}", "Nới vùng giữ M; nâng ngưỡng thanh khoản.")
    bb = res.get("blocked_buys")
    if bb is not None and np.isfinite(bb) and bb / max(N, 1) > 0.1:
        add("Mã được chọn hay mở cửa ở giá trần", f"trung bình {bb:.1f} mã/kỳ không mua được (N = {N})",
            "Sửa giả định khớp lệnh; cân nhắc bỏ LIMIT.")
    if gbm_diff_t is not None and np.isfinite(gbm_diff_t) and gbm_diff_t > 2:
        add("LightGBM thắng liên tục", f"t chênh IC {gbm_diff_t:.2f}", "Tìm tương tác (SHAP) để đưa vào λ¹.")
    if dc is not None and len(dc):
        parts = dc.drop(columns=[c for c in ("check", "realized", "forecast", "cost") if c in dc]).pow(2).mean()
        share = parts.get("idio", 0) / parts.sum() if parts.sum() > 0 else 0
        if share > 0.5:
            add("Sai số dồn vào phần riêng lẻ", f"phần riêng lẻ chiếm {share:.0%} tổng bình phương sai số",
                "Thiếu cơ chế: xem lại danh sách đặc trưng.")
    return out


def proposals_md(rows: list[dict]) -> list[str]:
    head = ["## Đề xuất điều chỉnh", ""]
    if not rows:
        return head + ["Không có triệu chứng nào vượt ngưỡng. Giữ cấu hình.", ""]
    return head + [_md(pd.DataFrame(rows)), "", "Đây là đề xuất. Cấu hình chỉ đổi sau khi Thịnh đồng ý; mọi thay đổi ghi vào experiments.jsonl.", ""]


# ---------- holdout ----------

def _event_window_flags(p: pd.DataFrame, panel: pd.DataFrame) -> pd.Series:
    """1 nếu mã có sự kiện quyền (near_event) trong cửa sổ (date, end_date]."""
    ev = p.pivot_table(index="date", columns="symbol", values="near_event", aggfunc="max").fillna(0).cumsum()
    def look(d, s, e):
        if s not in ev.columns or pd.isna(e):
            return np.nan
        a = ev[s].asof(d)
        b = ev[s].asof(e)
        return float(b - a > 0)
    return pd.Series([look(d, s, e) for d, s, e in zip(panel.date, panel.symbol, panel.end_date)], index=panel.index)


def decompose(panel: pd.DataFrame, oos: pd.DataFrame, port: pd.DataFrame, N: int, ev_flag: pd.Series) -> pd.DataFrame:
    """r^p − μ̂^p = Σ_k (λ thực − λ dùng)·z̄^p_k + hằng số + sự kiện + riêng lẻ, rồi trừ chi phí.

    p: N mã μ̂ cao nhất, trọng số bằng nhau (bỏ qua vùng giữ). λ thực: hồi quy cắt ngang cùng kỳ.
    """
    keyed = panel.set_index(["date", "symbol"])
    rows = []
    for t, g in oos.groupby("date"):
        d = keyed.loc[t].reset_index()
        d = d.dropna(subset=["exc_fwd"])
        if len(d) < 50:
            continue
        cols = regressors(d, FEATURES)
        X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
        b, *_ = np.linalg.lstsq(X, d["exc_fwd"].to_numpy(float), rcond=None)
        lam = dict(zip(["const"] + cols, b))
        resid = pd.Series(d["exc_fwd"].to_numpy(float) - X @ b, index=d["symbol"])
        top = g.dropna(subset=["mu"]).nlargest(N, "mu")
        top = top[top.symbol.isin(resid.index)]
        if top.empty:
            continue
        z = d.set_index("symbol").loc[top.symbol]
        r = {"date": t, "realized": float(z["exc_fwd"].mean()), "forecast": float(top["mu"].mean()),
             "const": lam["const"] - float(top["const"].mean())}
        for k in FEATURES:
            real = lam.get(f"z_{k}", 0.0) * z[f"z_{k}"].mean() + lam.get(f"miss_{k}", 0.0) * z[f"miss_{k}"].mean()
            used = float(top[f"c_{k}"].mean()) if f"c_{k}" in top else 0.0
            r[k] = real - used
        e = resid.loc[top.symbol]
        fl = ev_flag.reindex(pd.MultiIndex.from_arrays([[t] * len(top), top.symbol])).fillna(0).to_numpy()
        r["event"] = float((e.to_numpy() * fl).sum() / len(top))
        r["idio"] = float((e.to_numpy() * (1 - fl)).sum() / len(top))
        r["cost"] = -float(port["cost"].get(t, 0.0))
        rows.append(r)
    out = pd.DataFrame(rows).set_index("date")
    out["check"] = out["realized"] - out["forecast"] - out[["const", *FEATURES, "event", "idio"]].sum(axis=1)
    return out


H1_DROP = ("ILLIQ", "SIZE", "BETA")
H1_HZ = ("month", "quarter")


def h1_test(hz: str, cfg: LambdaConfig, panel: pd.DataFrame, oos_base: pd.DataFrame, states) -> dict:
    """H1 đăng ký trước: IC của fm-0.9 bỏ ILLIQ, SIZE, BETA cao hơn cấu hình hiện tại trên holdout (một phía, 5%)."""
    from scipy import stats as sst
    from .cli import HCFG
    from .fm import walk_forward
    lags = HCFG[hz][1]
    f1 = [f for f in FEATURES if f not in H1_DROP]
    lam1 = fama_macbeth(panel.dropna(subset=["exc_fwd"]), f1)
    wf = walk_forward(panel, lam1, cfg, f1, states)
    oos1 = wf.merge(panel[["date", "symbol", "exc_fwd"]], on=["date", "symbol"], how="left")
    oos1.to_parquet(RESULTS / f"holdout_oos_h1_{hz}.parquet")
    win = lambda o: o[(o["date"] >= lock.HOLDOUT_START) & (o["date"] <= lock.HOLDOUT_END)].dropna(subset=["exc_fwd"])
    ic0, ic1 = ic_series(win(oos_base)), ic_series(win(oos1))
    d = (ic1 - ic0).dropna()
    m, t, n = nw_tstat(d, lags)
    p = float(1 - sst.t.cdf(t, max(n - 1, 1))) if np.isfinite(t) else float("nan")
    return {"tầm": hz, "IC hiện tại": round(float(ic0.mean()), 4), "IC bỏ ba nhóm": round(float(ic1.mean()), 4),
            "chênh": round(float(m), 4), "t NW": round(float(t), 2), "kỳ": int(n), "p một phía": round(p, 3),
            "kết luận": "ủng hộ H1" if np.isfinite(p) and p < 0.05 else "không ủng hộ H1"}


def holdout(open_holdout: bool):
    from .cli import HCFG, evaluate, load_inputs, load_panel, prep
    if not open_holdout:
        raise SystemExit("Cần --open-holdout. Chỉ chạy một lần, sau khi results/final_config.json đã commit.")
    if lock.holdout_opened():
        raise SystemExit("Holdout đã mở một lần (results/holdout_opened.jsonl). Không chạy lại.")
    lock.check(True)
    cfg = json.loads((RESULTS / "final_config.json").read_text(encoding="utf-8"))
    prep(open_holdout=True)
    p, prop = load_inputs()
    pn = Panel(p, prop)
    st = pd.read_parquet(PARQUET / "state.parquet")
    bt = BTConfig(cfg["N"], cfg["M"])
    lines = [f"# Holdout 01/2023–11/2026 ({now_vn():%d/%m/%Y})", "",
             f"Mở một lần. Cấu hình: results/final_config.json (ghi {cfg['written_at']}). Kết quả ghi nguyên.", ""]
    rows, decomp, h1 = [], {}, []
    for hz in HZ:
        panel = load_panel(hz)
        lam = fama_macbeth(panel.dropna(subset=["exc_fwd"]), FEATURES)
        lam.to_parquet(RESULTS / f"lambdas_{hz}_all.parquet")
        res, oos = evaluate(hz, _cfg(hz, cfg[hz]), bt, panel, lam, pn, st,
                            eval_from=lock.HOLDOUT_START, eval_to=lock.HOLDOUT_END)
        d = dsr_for(res)
        oos.to_parquet(RESULTS / f"holdout_oos_{hz}.parquet")
        if hz in H1_HZ:
            h1.append(h1_test(hz, _cfg(hz, cfg[hz]), panel, oos, st))
        rows.append({"tầm": hz, "rank IC": _fmt(res["ic_mean"], 4), "t IC": _fmt(res["ic_t"], 2), "kỳ": res["n_periods"],
                     "Q5−Q1": _fmt(res["q5_q1"], 4), "t Q5−Q1": _fmt(res["q5_q1_t"], 2), "p đơn điệu": _fmt(res["pt_p"], 3),
                     "dốc hiệu chỉnh": _fmt(res["calib_slope"], 2), "vượt/năm sau phí": _fmt(res.get("port_exc_ann")),
                     "Sharpe": _fmt(res.get("port_sharpe"), 2), "sụt giảm lớn nhất": _fmt(res.get("port_maxdd")),
                     "DSR": _fmt(d["dsr"], 2)})
        log = {"horizon": hz, "stage": "holdout", **cfg[hz], "N": cfg["N"], "M": cfg["M"], **res}
        with (RESULTS / "experiments.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now_vn().isoformat(timespec="seconds"), **log}, ensure_ascii=False, default=float) + "\n")
        if hz == "month":
            month_res = res
            ho = oos[(oos.date >= lock.HOLDOUT_START) & (oos.date <= lock.HOLDOUT_END)]
            port = bt_run(pn, ho[["date", "symbol", "mu"]], bt)
            flags = _event_window_flags(p, panel).set_axis(pd.MultiIndex.from_frame(panel[["date", "symbol"]]))
            dc = decompose(panel, ho, port, cfg["N"], flags)
            dc.to_csv(RESULTS / "holdout_decomposition_month.csv")
            decomp[hz] = dc
    lines += [_md(pd.DataFrame(rows)), ""]
    lines += ["## H1 (PREREG_v5 mục 1): bỏ ILLIQ, SIZE, BETA khỏi fm-0.9", "",
              "IC theo kỳ của hai cấu hình trên holdout, khác biệt ghép cặp theo ngày lập, t Newey–West (số trễ như tầm), một phía, mức 5%.", "",
              _md(pd.DataFrame(h1)), ""]
    (RESULTS / "holdout_h1.json").write_text(json.dumps(h1, ensure_ascii=False, indent=2, default=float) + "\n", encoding="utf-8")
    if "month" in decomp:
        dc = decomp["month"]
        tot = dc.drop(columns="check").mean()
        lines += ["## Phân rã sai số danh mục, tầm tháng (trung bình mỗi tháng)", "",
                  "thực tế − dự báo = hằng số + Σ đặc trưng (λ thực − λ dùng)·z̄ + sự kiện + riêng lẻ; chi phí tính riêng.", "",
                  _md(tot.round(4).rename("trung bình").reset_index().rename(columns={"index": "thành phần"})), "",
                  f"Kiểm tra cộng dồn: sai lệch lớn nhất {dc['check'].abs().max():.2e}.", ""]
        lam_m = pd.read_parquet(RESULTS / "lambdas_month_all.parquet")
        lam_m = lam_m[(lam_m.index >= lock.HOLDOUT_START) & (lam_m.index <= lock.HOLDOUT_END)].tail(12)
        lines += proposals_md(proposals(month_res, lam_m, dc, cfg["N"]))
    (RESULTS / "holdout_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
