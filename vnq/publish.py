"""python -m vnq publish: sinh site/data/*.json (chỉ số đã suy ra, không chuỗi giá).

forecasts_{tầm}.json  ngày dự báo, mức mô hình, top 30 (μ̂ hiệu chỉnh, khoảng 80%, xác suất, đóng góp theo nhóm cơ chế)
stock/{mã}.json        ba tầm, đóng góp, thứ hạng đặc trưng, lịch sử dự báo và thực tế (lợi nhuận vượt, theo tháng)
mechanisms.json        λ̂ theo đặc trưng: huấn luyện, kiểm định, cổng, chuỗi trung bình 12 kỳ;
                       cum: λ̂ từng tháng (phần bù lũy kế vẽ trên web), tháng biến động cao, ranh giới các đoạn
forecasts_{tầm}.json   còn có all (mọi mã xếp hạng: μ̂, khoảng 80%, xác suất, thập phân vị, nhóm, 3 cơ chế lớn nhất)
                       và past (μ̂ hiệu chỉnh ở các ngày dự báo trước, dựng lại ngoài mẫu, để chạy theo thời gian)

Holdout (01/2023 đến 11/2026): trước khi mở, không con số nào dùng kết quả thực tế có end_date sau 31/12/2022
(hiệu chỉnh, mức tin cậy, IC, lịch sử dự báo và thực tế của từng mã).
track_record.json      rank IC theo kỳ, danh mục thử nghiệm sau phí, theo đoạn (kiểm định, holdout, thực)
meta.json              ngày dữ liệu, trạng thái, số mã

Trạng thái "dev" khi chưa có results/final_config.json hoặc chưa mở holdout: không đóng băng.
Trạng thái "live": dự báo đóng băng một lần ở results/frozen/{tầm}/{ngày}.json, SHA-256 ở results/frozen/manifest.jsonl.
"""
from __future__ import annotations

import argparse
import hashlib
import json

import numpy as np
import pandas as pd

from .config import PARQUET, RESULTS, ROOT, SITE_DATA, now_vn
from . import profile as prof
from .features import FEATURES, SPEC, Panel
from .model import lock
from .model.backtest import BTConfig, run as bt_run
from .model.calib import Calibrator, grade, ic_series
from .model.fm import LambdaConfig, summarize, walk_forward

LABEL = {
    "MOM": ("12-month momentum", "Đà tăng 12 tháng"),
    "REV": ("Last month's move (reversal)", "Biến động tháng trước (đảo chiều)"),
    "ILLIQ": ("Illiquidity", "Kém thanh khoản"),
    "SIZE": ("Size", "Quy mô"),
    "BETA": ("Beta", "Beta"),
    "MAX": ("Biggest one-day gain", "Phiên tăng mạnh nhất"),
    "LIMIT": ("Days at the price limit", "Số phiên chạm trần, sàn"),
    "FFLOW": ("Foreign net buying", "Khối ngoại mua ròng"),
    "ROOM": ("Foreign room left", "Room ngoại còn lại"),
    "ROOMFULL": ("Foreign room full", "Hết room ngoại"),
    "PROP": ("Broker proprietary buying", "Tự doanh mua ròng"),
    "BM": ("Book value to price", "Giá trị sổ sách trên giá"),
    "EP": ("Earnings to price", "Lợi nhuận trên giá"),
    "ROE": ("Return on equity", "ROE"),
    "INV": ("Asset growth", "Tăng tài sản"),
    "ACC": ("Accruals", "Dồn tích"),
}
GROUPS = {
    "trend": (("Trend and reversal", "Xu hướng và đảo chiều"), ["MOM", "REV", "MAX", "LIMIT"]),
    "liquidity": (("Liquidity, size, risk", "Thanh khoản, quy mô, rủi ro"), ["ILLIQ", "SIZE", "BETA"]),
    "flows": (("Investor flows", "Dòng tiền nhà đầu tư"), ["FFLOW", "ROOM", "ROOMFULL", "PROP"]),
    "fundamentals": (("Fundamentals", "Cơ bản doanh nghiệp"), ["BM", "EP", "ROE", "INV", "ACC"]),
}
# tầm trên web (prompt v2): tháng, quý, năm. Tầm tuần vẫn ước lượng trong results/ nhưng không đăng.
HZ = {"month": ("month", 4, 12), "quarter": ("month", 6, 12), "year": ("month", 12, 12)}
DEFAULT = {"N": 20, "M": 40, "week": {"h": 156, "w": 0.5, "interact": {}}, "month": {"h": 36, "w": 0.5, "interact": {}},
           "quarter": {"h": 36, "w": 0.5, "interact": {}}, "year": {"h": 36, "w": 0.5, "interact": {}}}


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def r6(x):
    """Dự báo của mọi mã (beeswarm, heatmap): 6 chữ số, vì μ̂ tháng chỉ cỡ 0,001 và làm tròn 4 chữ số gom chấm thành cột."""
    return None if x is None or not np.isfinite(x) else round(float(x), 6)


def status() -> tuple[str, dict]:
    fc = RESULTS / "final_config.json"
    opened = lock.holdout_opened()
    if fc.exists() and opened:
        return "live", json.loads(fc.read_text(encoding="utf-8"))
    if fc.exists():
        return "dev", json.loads(fc.read_text(encoding="utf-8"))
    return "dev", DEFAULT


# ngành ICB cấp 2 (mã trong danh sách mã của nguồn); tên tiếng Việt theo cách nguồn dùng
ICB2 = {"0500": ("Oil & Gas", "Dầu khí"), "1300": ("Chemicals", "Hóa chất"), "1700": ("Basic Resources", "Tài nguyên cơ bản"),
        "2300": ("Construction & Materials", "Xây dựng và vật liệu"), "2700": ("Industrial Goods & Services", "Hàng và dịch vụ công nghiệp"),
        "3300": ("Automobiles & Parts", "Ô tô và phụ tùng"), "3500": ("Food & Beverage", "Thực phẩm và đồ uống"),
        "3700": ("Personal & Household Goods", "Hàng cá nhân và gia dụng"), "4500": ("Health Care", "Y tế"),
        "5300": ("Retail", "Bán lẻ"), "5500": ("Media", "Truyền thông"), "5700": ("Travel & Leisure", "Du lịch và giải trí"),
        "6500": ("Telecommunications", "Viễn thông"), "7500": ("Utilities", "Điện, nước, khí đốt"), "8300": ("Banks", "Ngân hàng"),
        "8500": ("Insurance", "Bảo hiểm"), "8600": ("Real Estate", "Bất động sản"), "8700": ("Financial Services", "Dịch vụ tài chính"),
        "9500": ("Technology", "Công nghệ thông tin")}


def names() -> pd.DataFrame:
    inst = pd.read_parquet(PARQUET / "instruments.parquet").drop_duplicates("symbol", keep="last").set_index("symbol")
    # tên tiếng Anh: nguồn không có tên ngắn, nên bỏ hậu tố pháp lý của tên đầy đủ ("... Joint Stock Company")
    en_full = inst["enOrganName"].astype("string").str.replace(
        r"[\s,\-]*(Joint[\s-]+Stock[\s-]+(Company|Corporation)|JSC|Corporation|Company|Co\.?,?\s*Ltd\.?)\s*$", "", regex=True, case=False)
    en_full = en_full.str.replace(r"[\s,\-]*(Joint[\s-]+Stock[\s-]+(Company|Corporation)|JSC)\s*$", "", regex=True, case=False).str.strip()
    out = pd.DataFrame({"name_vi": inst["organShortName"].fillna(inst["organName"]),
                        "name_en": inst["enOrganShortName"].fillna(en_full.where(en_full.str.len() > 0, inst["enOrganName"])),
                        "board": inst["board"]})
    code = inst["icbCode2"].astype("string").str.zfill(4) if "icbCode2" in inst else pd.Series(pd.NA, index=inst.index)
    out["sector"] = code.where(code.isin(list(ICB2)))
    out["sector_en"] = out["sector"].map(lambda c: ICB2[c][0] if isinstance(c, str) else None)
    out["sector_vi"] = out["sector"].map(lambda c: ICB2[c][1] if isinstance(c, str) else None)
    return out


def seen_until(T: pd.Timestamp) -> pd.Timestamp:
    """Ngày kết thúc kỳ muộn nhất được dùng kết quả thực tế: T nếu đã mở holdout, nếu chưa thì hết đoạn kiểm định."""
    return T if lock.holdout_opened() else min(T, lock.VALID_END)


NEW_FEATURES = {"LIMIT", "FFLOW", "ROOM", "ROOMFULL", "PROP"}  # đặc trưng riêng thị trường Việt Nam: cổng |t| > 3


def gate_ok(k: str, mean: float, t: float) -> bool:
    """Cổng của một cơ chế trên đoạn huấn luyện: |t| ≥ 2 (đặc trưng mới: > 3) và cùng dấu tiên nghiệm nếu có."""
    prior = SPEC[k][1]
    need = 3 if k in NEW_FEATURES else 2
    return bool(np.isfinite(t) and abs(t) >= need and (prior == 0 or np.sign(mean) == prior))


def segment(d: pd.Timestamp) -> str:
    if d <= lock.TRAIN_END:
        return "train"
    if d <= lock.VALID_END:
        return "valid"
    if d <= lock.HOLDOUT_END:
        return "holdout"
    return "live"


def groups_of(row: pd.Series, slope: float, rnd=None) -> dict:
    """Phân rã mu_cal = base + Σ nhóm + missing (cộng đúng bằng mu_cal).
    base: phần chung cho mọi mã cùng kỳ (hằng số). missing: phần đến từ chỉ báo thiếu dữ liệu, tách khỏi nhóm."""
    r4_ = rnd or r4
    num = lambda v: 0.0 if v is None or pd.isna(v) else float(v)
    out = {g: r4_(slope * sum(num(row.get(f"c_{k}")) - num(row.get(f"m_{k}")) for k in ks)) for g, (_, ks) in GROUPS.items()}
    out["missing"] = r4_(slope * sum(num(row.get(f"m_{k}")) for _, ks in GROUPS.values() for k in ks))
    out["base"] = r4_(slope * num(row.get("const")))
    return out


def horizon(hz: str, cfg: dict, nm: pd.DataFrame, st: pd.DataFrame):
    freq, lags, ppy = HZ[hz]
    from .model import live
    panel = pd.read_parquet(PARQUET / f"panel_{hz}.parquet")
    lam = live.lambdas(hz, panel)
    lc = live.lambda_config(hz, cfg)
    oos = walk_forward(panel, lam, lc, live.features(), st)
    oos = oos.merge(panel[["date", "symbol", "exc_fwd", "end_date"]], on=["date", "symbol"], how="left")
    T = oos["date"].max()
    hist = oos[oos["end_date"] <= seen_until(T)].dropna(subset=["exc_fwd"])
    cal = Calibrator(live.calib_window(hist, T))
    cur = cal.apply(oos[oos["date"] == T])
    ic = ic_series(hist)
    recent = ic[ic.index >= ic.index.max() - pd.DateOffset(months=24)] if len(ic) else ic
    g = grade(recent, lags)
    cur = cur.sort_values("mu_cal", ascending=False).reset_index(drop=True)
    cur["rank"] = np.arange(1, len(cur) + 1)
    return {"panel": panel, "oos": oos, "T": T, "cal": cal, "cur": cur, "ic": ic, "grade": g, "lags": lags, "ppy": ppy,
            "hist": hist, "model_id": live.model_id(), "lam": lam, "lc": lc}


def feat_contrib(r: pd.Series, slope: float) -> dict:
    """Đóng góp của từng cơ chế (không gồm phần thiếu dữ liệu), cùng đơn vị với μ̂ hiệu chỉnh."""
    num = lambda v: 0.0 if v is None or pd.isna(v) else float(v)
    return {k: slope * (num(r.get(f"c_{k}")) - num(r.get(f"m_{k}"))) for k in FEATURES}


def all_rows(h: dict) -> list:
    """Mọi mã được xếp hạng (beeswarm trang chủ): s, mu, lo, hi, p, d (thập phân vị 1..10), g (nhóm), k (3 cơ chế lớn nhất)."""
    cur, slope = h["cur"], h["cal"].slope
    dec = (cur["mu_cal"].rank(pct=True, method="first") * 10).clip(upper=10).apply(np.ceil).astype(int)
    out = []
    for (_, r), d in zip(cur.iterrows(), dec):
        fc = feat_contrib(r, slope)
        top = sorted(((k, v) for k, v in fc.items() if abs(v) > 0), key=lambda kv: -abs(kv[1]))[:3]
        g = groups_of(r, slope, r6)
        out.append({"s": r["symbol"], "mu": r6(r["mu_cal"]), "lo": r4(r["lo80"]), "hi": r4(r["hi80"]), "p": r4(r["p_beat"]),
                    "d": int(d), "g": g, "k": [[k, r6(v)] for k, v in top]})
    return out


PAST = {"month": 52, "quarter": 36, "year": 36}  # số ngày dự báo trước đó để chạy theo thời gian


def past_rows(hz: str, h: dict) -> dict:
    """μ̂ hiệu chỉnh của các mã đang xếp hạng ở PAST[hz] ngày dự báo gần nhất. Hệ số hiệu chỉnh tại mỗi ngày d chỉ dùng
    kỳ có end_date ≤ min(d, seen_until): đúng như người đọc ở ngày d có thể biết. Không có kết quả thực tế nào ở đây."""
    oos, hist = h["oos"], h["hist"]
    dates = sorted(oos["date"].unique())
    if hz == "year":  # tầm năm lập theo tháng: lấy ngày cuối mỗi tháng có trong oos
        dates = sorted(pd.Series(dates).groupby(pd.Series(dates).dt.to_period("M")).max())
    dates = dates[-PAST[hz]:]
    syms = h["cur"]["symbol"].tolist()
    mu = []
    for d in dates:
        from .model import live
        hh = live.calib_window(hist[hist["end_date"] <= min(pd.Timestamp(d), seen_until(h["T"]))], d)
        slope = Calibrator(hh).slope if len(hh) > 30 else 1.0
        g = oos[oos["date"] == d].set_index("symbol")["mu"].reindex(syms) * slope
        mu.append([r6(v) for v in g])
    return {"dates": [f"{pd.Timestamp(d):%Y-%m-%d}" for d in dates], "symbols": syms, "mu": mu}


def relative_index(pn: Panel, sessions: int = 1260, step: int = 5) -> pd.DataFrame:
    """Lợi nhuận tương đối so với thị trường, chỉ số 100 ở đầu cửa sổ 5 năm (hoặc ở phiên đầu của mã nếu niêm yết sau):
    exp(Σ log(1 + r_i) − log(1 + r_m)). Lấy mẫu mỗi 5 phiên và phiên cuối. Số suy ra, không phải giá."""
    ret = pn.ret.iloc[-sessions:]
    rm = pn.r_m.iloc[-sessions:].fillna(0)
    alive = pn.present.iloc[-sessions:].cumsum() > 0
    L = (np.log1p(ret.fillna(0).clip(lower=-0.99)).sub(np.log1p(rm), axis=0)).where(alive).cumsum()
    idx = 100 * np.exp(L)
    keep = list(range(0, len(idx), step))
    if keep[-1] != len(idx) - 1:
        keep.append(len(idx) - 1)
    return idx.iloc[keep]


def past_or_frozen(hz: str, h: dict) -> dict:
    """Play của mục 3: tầm tháng dùng các bảng xếp hạng tuần đã đóng băng (ledger/frozen/weekly) khi có từ 2 bảng;
    nếu chưa, dùng ước lượng dựng lại (past_rows) và ghi rõ past_kind = "rebuilt"."""
    if hz == "month":
        d = ROOT / "ledger" / "frozen" / "weekly"
        fs = sorted(d.glob("*.json")) if d.exists() else []
        if len(fs) >= 2:
            ws = [json.loads(f.read_text(encoding="utf-8")) for f in fs][-PAST["month"]:]
            syms = h["cur"]["symbol"].tolist()
            mu = [[({r["s"]: r["mu"] for r in w["rows"]}).get(s) for s in syms] for w in ws]
            return {"past": {"dates": [w["formed_on"] for w in ws], "symbols": syms, "mu": mu}, "past_kind": "frozen"}
    return {"past": past_rows(hz, h), "past_kind": "rebuilt"}


def row_out(r: pd.Series, nm: pd.DataFrame, slope: float) -> dict:
    s = r["symbol"]
    info = nm.loc[s] if s in nm.index else pd.Series(dtype=object)
    txt = lambda k: None if pd.isna(info.get(k)) else str(info.get(k))
    return {"symbol": s, "name_vi": txt("name_vi"), "name_en": txt("name_en"), "sector_vi": txt("sector_vi"),
            "sector_en": txt("sector_en"), "board": txt("board"), "rank": int(r["rank"]), "mu": r4(r["mu_cal"]),
            "lo80": r4(r["lo80"]), "hi80": r4(r["hi80"]), "p_beat": r4(r["p_beat"]), "groups": groups_of(r, slope)}


def freeze(hz: str, T: pd.Timestamp, cur: pd.DataFrame, mid: str = "fm-0.9") -> str | None:
    d = RESULTS / "frozen" / hz
    d.mkdir(parents=True, exist_ok=True)
    p = d / (f"{T:%Y-%m-%d}.json" if mid == "fm-0.9" else f"{T:%Y-%m-%d}.{mid}.json")
    if p.exists():
        return hashlib.sha256(p.read_bytes()).hexdigest()
    body = {"horizon": hz, "model_id": mid, "forecast_date": f"{T:%Y-%m-%d}", "frozen_at": now_vn().isoformat(timespec="seconds"),
            "rows": [{"symbol": r.symbol, "mu": r4(r.mu_cal), "lo80": r4(r.lo80), "hi80": r4(r.hi80), "p_beat": r4(r.p_beat)}
                     for r in cur.itertuples()]}
    b = (json.dumps(body, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    p.write_bytes(b)
    h = hashlib.sha256(b).hexdigest()
    with (RESULTS / "frozen" / "manifest.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"file": f"{hz}/{p.name}", "sha256": h}) + "\n")
    return h


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def track(H: dict, pn: Panel, cfg: dict) -> dict:
    out = {}
    for hz, h in H.items():
        ic = h["ic"]
        # mục 7 là kiểm định lịch sử: không gồm kỳ live (kết quả live chỉ ở sổ ghi, mục 2)
        ic = ic[[segment(d) != "live" for d in ic.index]]
        rec = {"ic": [[f"{d:%Y-%m-%d}", r4(v), segment(d)] for d, v in ic.items() if np.isfinite(v)]}  # ic từ hist: đã chặn holdout
        for seg in ("valid", "holdout"):
            s = ic[[segment(d) == seg for d in ic.index]]
            if len(s) >= 6:
                from .model.stats import nw_tstat
                m, t, n = nw_tstat(s, h["lags"])
                rec[f"ic_{seg}"] = {"mean": r4(m), "t": r4(t), "n": n}
        if hz == "month":
            oos = h["oos"]
            fc = oos[oos["date"] > lock.TRAIN_END][["date", "symbol", "mu"]]
            port = bt_run(pn, fc, BTConfig(cfg["N"], cfg["M"]))
            port = port[[d <= h["T"] and segment(d) in ("valid", "holdout") and (segment(d) != "holdout" or lock.holdout_opened())
                         for d in port.index]]
            # cột 6 (từ 30/12/2026): lợi nhuận sau phí trừ bình quân đều của universe cùng ngày lập, cùng tầm tháng
            pm = h["panel"]
            ew = pm[pm["liquid"] == 1].groupby("date")["ret_fwd"].mean() if "liquid" in pm else pm.groupby("date")["ret_fwd"].mean()
            rec["portfolio"] = [[f"{d:%Y-%m-%d}", r4(r.ret_net), r4(r.mkt), r4(r.exc), segment(d),
                                 r4(r.ret_net - ew.get(d, np.nan)) if d in ew.index else None] for d, r in port.iterrows()]
            rec["benchmarks"] = {"mkt": "cap-weighted liquid universe", "ew": "equal-weighted liquid universe"}
            rec["dsr"] = dsr_valid(port)
        rec["ic_year"] = [[int(y), r4(g.mean()), int(len(g)), segment(g.index[0])]
                          for y, g in ic[ic.index > lock.TRAIN_END].groupby(ic[ic.index > lock.TRAIN_END].index.year)]
        rec["calib"] = calib_deciles(h)
        out[hz] = rec
    return out


def calib_deciles(h: dict) -> dict:
    """Hiệu chỉnh ngoài mẫu theo thập phân vị của μ̂, mỗi đoạn (kiểm định; holdout nếu đã mở): μ̂ hiệu chỉnh trung bình
    (hệ số dốc chỉ từ kỳ đã thực hiện trước ngày lập) và lợi nhuận vượt thực tế trung bình. Không gồm kết quả live."""
    from .model.calib import decile
    hist = h["hist"]
    hist = hist[hist["date"] > lock.TRAIN_END]
    out = {}
    dates = sorted(hist["date"].unique())
    rows = []
    for d in dates:
        g = hist[hist["date"] == d]
        past = h["oos"][(h["oos"]["end_date"] <= d)].dropna(subset=["exc_fwd"])
        slope = Calibrator(past).slope if len(past) > 30 else 1.0
        rows.append(g.assign(mu_cal=slope * g["mu"]))
    if not rows:
        return out
    df = pd.concat(rows)
    df["dec"] = decile(df["mu"], df["date"])
    df["seg"] = [segment(d) for d in df["date"]]
    for seg, g in df[df["seg"].isin(["valid", "holdout"])].groupby("seg"):
        m = g.groupby("dec").agg(mu=("mu_cal", "mean"), exc=("exc_fwd", "mean"), n=("exc_fwd", "size"))
        out[seg] = [[int(k) + 1, r6(r.mu), r6(r.exc), int(r.n)] for k, r in m.iterrows()]
    return out


def dsr_valid(port: pd.DataFrame) -> dict | None:
    """Deflated Sharpe của danh mục tầm tháng trên đoạn kiểm định, so với mọi cấu hình đã thử (results/experiments.jsonl)."""
    from .model.report import _experiments
    from .model.stats import deflated_sharpe
    v = port[[segment(d) == "valid" for d in port.index]]["exc"].dropna()
    if len(v) < 12 or v.std() == 0:
        return None
    trials = [e["sr_period"] for e in _experiments() if "sr_period" in e and e["sr_period"] == e["sr_period"]]
    sr = float(v.mean() / v.std())
    d = deflated_sharpe(sr, len(v), float(v.skew()), float(v.kurt() + 3), trials) if len(trials) > 1 else {"dsr": None}
    return {"sr_month": r4(sr), "dsr": r4(d.get("dsr")), "n_trials": len(trials), "n_months": int(len(v))}


def mechanisms(H: dict, st: pd.DataFrame) -> dict:
    out = {"features": []}
    fa = RESULTS / "lambdas_month_all.parquet"
    lam = pd.read_parquet(fa if lock.holdout_opened() and fa.exists() else RESULTS / "lambdas_month.parquet")
    lam = lam[lam["end_date"] <= seen_until(H["month"]["T"])]
    tr = summarize(lam[lam.index <= lock.TRAIN_END], 4, FEATURES).set_index("feature")
    va = summarize(lam[lam.index >= lock.VALID_START], 4, FEATURES).set_index("feature")
    for k in FEATURES:
        grp = next(g for g, (_, ks) in GROUPS.items() if k in ks)
        roll = lam[f"z_{k}"].rolling(12, min_periods=12).mean().dropna() if f"z_{k}" in lam else pd.Series(dtype=float)
        t_tr = tr.loc[k, "t_nw"] if k in tr.index else np.nan
        prior = SPEC[k][1]
        ok = gate_ok(k, tr.loc[k, "lambda_mean"] if k in tr.index else np.nan, t_tr)
        out["features"].append({
            "key": k, "label_en": LABEL[k][0], "label_vi": LABEL[k][1], "group": grp, "mechanism_vi": SPEC[k][0],
            "prior_sign": prior, "train": {"mean": r4(tr.loc[k, "lambda_mean"]) if k in tr.index else None, "t": r4(t_tr)},
            "valid": {"mean": r4(va.loc[k, "lambda_mean"]) if k in va.index else None,
                      "t": r4(va.loc[k, "t_nw"]) if k in va.index else None},
            "gate": "pass" if ok else "no_clear",
            "roll12": [[f"{d:%Y-%m-%d}", r4(v)] for d, v in roll.items()]})
    out["groups"] = {g: {"en": l[0], "vi": l[1], "features": ks} for g, (l, ks) in GROUPS.items()}
    out["cum"] = cum_lambdas(lam, st)
    return out


def flows_by_sector(pn: Panel, sector: pd.Series, months: int = 60) -> dict:
    """Mua ròng của khối ngoại và tự doanh, cộng theo ngành ICB cấp 2 và theo tháng, tỷ đồng (số tổng hợp, không theo mã).
    Tháng chưa đủ phiên (tháng hiện tại) vẫn ghi, kèm số phiên."""
    out = {"months": [], "sessions": [], "sectors": [], "foreign": [], "prop": []}
    sec = sector.reindex(pn.syms)
    codes = sorted(c for c in sec.dropna().unique())
    per = pn.dates.to_period("M")
    keep = per >= per.max() - (months - 1)
    out["months"] = [str(p) for p in per[keep].unique()]
    out["sessions"] = [int(n) for n in pd.Series(1, index=per[keep]).groupby(level=0).sum()]
    out["sectors"] = codes
    for key, M in (("foreign", pn.f_net), ("prop", pn.prop)):
        if M is None:
            out[key] = None
            continue
        x = M[keep].T.groupby(sec).sum(min_count=1).T          # phiên × ngành
        x = x.groupby(per[keep]).sum(min_count=1) / 1e9
        x = x.reindex(columns=codes)
        out[key] = [[r4(v) for v in x[c]] for c in codes]
        # tháng không có số nào (nguồn chưa có) để trống
    return out


def cum_lambdas(lam: pd.DataFrame, st: pd.DataFrame) -> dict:
    """λ̂ từng tháng theo ngày lập (web cộng dồn), tháng biến động cao (σ_m tại ngày lập trên trung vị các tháng vẽ),
    đoạn của từng tháng và ranh giới đoạn."""
    lam = lam.sort_index()
    sig = st["sigma_m"].reindex(lam.index, method="ffill")
    hi = (sig > sig.median()).tolist()
    return {"dates": [f"{d:%Y-%m-%d}" for d in lam.index], "seg": [segment(d) for d in lam.index],
            "hi_vol": [bool(v) for v in hi],
            "lam": {k: [r4(v) for v in lam[f"z_{k}"]] for k in FEATURES if f"z_{k}" in lam},
            "bounds": {"valid": str(lock.VALID_START.date()), "holdout": str(lock.HOLDOUT_START.date()),
                       "live": str(lock.LIVE_START.date())}}


def baskets_out(H: dict, nm: pd.DataFrame, tab: pd.DataFrame, risk: pd.DataFrame, data_date) -> dict:
    """Mục 1: rổ đỉnh và rổ đáy đóng băng mới nhất (chính thức hoặc bản thử). Ước lượng là số đã đóng băng, không tính lại.
    Thêm tên, ngành, rủi ro (biến động 252 phiên, sụt giảm tối đa 3 năm, beta) và giá trị khớp trung bình 20 phiên tại
    ngày dữ liệu. Chưa có rổ nào: trả basket = None."""
    from .ledger import LEDGER, _baskets
    bs = _baskets(LEDGER)
    grades = {hz: h["grade"]["grade"] for hz, h in H.items()}
    if not bs:
        return {"basket": None, "grades": grades, "data_date": f"{data_date:%Y-%m-%d}"}
    off = [x for x in bs if x[1]["status"] == "official"]
    path, b = (off or bs)[-1]
    est = {hz: {r["s"]: r for r in e["rows"]} for hz, e in b["horizons"].items()}
    n_hz = {hz: len(e["rows"]) for hz, e in b["horizons"].items()}

    def row(s, side):
        info = nm.loc[s] if s in nm.index else pd.Series(dtype=object)
        txt = lambda k: None if pd.isna(info.get(k)) else str(info.get(k))
        rk = risk.loc[s] if s in risk.index else pd.Series(dtype=float)
        out = {"s": s, "name_vi": txt("name_vi"), "name_en": txt("name_en"), "sector": txt("sector"),
               "vol": r4(rk.get("vol")), "mdd3": r4(rk.get("mdd3")), "beta": r4(rk.get("beta")),
               "adv20": r4(tab.at[s, "adv20"]) if s in tab.index else None,
               "new": s in b.get(f"{side}_new", []), "est": {}}
        for hz, e in est.items():
            r = e.get(s)
            if r:
                out["est"][hz] = {"mu": r["mu"], "lo": r["lo"], "hi": r["hi"], "p": r["p"], "rank": r["rank"]}
        return out

    def summary(side):
        o = {}
        for hz, e in est.items():
            rows = [e[s] for s in b[side] if s in e]
            if rows:
                o[hz] = {"mu": r6(np.mean([r["mu"] for r in rows])), "lo": r6(np.mean([r["lo"] for r in rows])),
                         "hi": r6(np.mean([r["hi"] for r in rows])), "p": r4(np.mean([r["p"] for r in rows])),
                         "rank_mean": r4(np.mean([r["rank"] for r in rows])), "n": n_hz[hz]}
        return o

    return {"basket": {"id": b["id"], "formed_on": b["formed_on"], "first_session": b["first_session_expected"],
                       "model_version": b["model_version"], "status": b["status"], "file": path.name,
                       "grades_at_formation": {hz: e.get("grade") for hz, e in b["horizons"].items()},
                       **{side: [row(s, side) for s in b[side]] for side in ("top", "bottom")},
                       **{f"{side}_out": b.get(f"{side}_out", []) for side in ("top", "bottom")},
                       "summary": {side: summary(side) for side in ("top", "bottom")}},
            "grades": grades, "data_date": f"{data_date:%Y-%m-%d}"}


def publish():
    from .ledger import model_version
    stt, cfg = status()
    st = pd.read_parquet(PARQUET / "state.parquet")
    nm = names()
    p = pd.read_parquet(PARQUET / "prices_daily.parquet")
    data_date = p["date"].max()
    pn = Panel(p, pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None)
    H = {hz: horizon(hz, cfg, nm, st) for hz in HZ}
    for hz, h in H.items():
        cur, slope = h["cur"], h["cal"].slope
        sha = freeze(hz, h["T"], cur, h["model_id"]) if stt == "live" else None
        write(SITE_DATA / f"forecasts_{hz}.json", {
            "horizon": hz, "model_id": h["model_id"], "status": stt, "forecast_date": f"{h['T']:%Y-%m-%d}", "data_date": f"{data_date:%Y-%m-%d}",
            "grade": {k: (r4(v) if isinstance(v, float) else v) for k, v in h["grade"].items()},
            "calib": {"slope": r4(slope), "n": h["cal"].n}, "universe": len(cur), "sha256": sha,
            "top": [row_out(r, nm, slope) for _, r in cur.head(30).iterrows()],
            "all": all_rows(h), **past_or_frozen(hz, h)})
    # từng mã: những mã có trong universe ở tầm tháng
    zcols = [f"z_{k}" for k in FEATURES]
    mp = H["month"]["panel"]
    zt = mp[mp["date"] == H["month"]["T"]].set_index("symbol")[zcols]
    pct = zt.rank(pct=True)
    hist = H["month"]["oos"]
    hist = hist[hist["date"] >= H["month"]["T"] - pd.DateOffset(months=36)]
    # hồ sơ: mọi mã đang niêm yết có giao dịch trong 20 phiên (không chỉ mã được xếp hạng)
    tab = prof.build(p, data_date, nm["board"])
    pc = prof.percentiles(tab)
    ev = prof.events_at(pd.read_parquet(PARQUET / "events_pit.parquet") if (PARQUET / "events_pit.parquet").exists() else None, data_date)
    mcur = H["month"]["cur"].set_index("symbol")
    sec = nm["sector"].reindex(tab.index)
    mu_m = mcur["mu_cal"].reindex(tab.index)
    sec_rank = mu_m.groupby(sec).rank(ascending=False)
    sec_n = mu_m.groupby(sec).transform("count")
    sectors = []
    for code, g in tab.groupby(sec):
        mm = mu_m.reindex(g.index).dropna()
        sectors.append({"sector": code, "sector_en": ICB2[code][0], "sector_vi": ICB2[code][1], "n": int(len(g)),
                        "n_ranked": int(len(mm)), "mu_month": r4(mm.mean()) if len(mm) else None,
                        "pe_median": r4(g["pe"].median()), "pb_median": r4(g["pb"].median()), "roe_median": r4(g["roe"].median()),
                        "cap": r4(g["cap"].sum())})
    cols = ["symbol", "name_vi", "name_en", "sector", "board", "rank_month", "mu_month"] + list(prof.FIELDS)
    rows = []
    for s in tab.index:
        r = tab.loc[s]
        rows.append([s, nm.at[s, "name_vi"] if s in nm.index else None, nm.at[s, "name_en"] if s in nm.index else None,
                     sec.get(s) if isinstance(sec.get(s), str) else None, nm.at[s, "board"] if s in nm.index else None,
                     int(mcur.at[s, "rank"]) if s in mcur.index else None, r4(mu_m.get(s))]
                    + [r4(r[k]) for k in prof.FIELDS])
    g_m = H["month"]["grade"]
    write(SITE_DATA / "screener.json", {"status": stt, "data_date": f"{data_date:%Y-%m-%d}", "columns": cols, "rows": rows,
                                        "grade_month": g_m["grade"], "universe_month": len(mcur),
                                        "sectors": {c: {"en": v[0], "vi": v[1]} for c, v in ICB2.items()},
                                        "by_sector": sorted(sectors, key=lambda d: -(d["cap"] or 0))})
    rel = relative_index(pn)
    lim_m = seen_until(H["month"]["T"])
    slope_at = {d: (lambda hh: Calibrator(hh).slope if len(hh) > 30 else 1.0)(H["month"]["hist"][H["month"]["hist"]["end_date"] <= min(d, lim_m)])
                for d in map(pd.Timestamp, sorted(hist["date"].unique()))}
    for s in tab.index:
        obj = {"symbol": s, "status": stt, "data_date": f"{data_date:%Y-%m-%d}", "horizons": {}}
        for hz, h in H.items():
            r = h["cur"][h["cur"]["symbol"] == s]
            if len(r):
                obj["horizons"][hz] = {**row_out(r.iloc[0], nm, h["cal"].slope), "of": len(h["cur"])}
                for k in ("name_vi", "name_en", "sector_vi", "sector_en", "board"):
                    obj["horizons"][hz].pop(k)
        info = nm.loc[s] if s in nm.index else pd.Series(dtype=object)
        for k in ("name_vi", "name_en", "sector_vi", "sector_en", "board", "sector"):
            v = info.get(k)
            obj[k] = None if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v)
        r = tab.loc[s]
        obj["profile"] = {"values": {k: r4(r[k]) for k in prof.FIELDS}, "pct": {k: r4(pc.at[s, k]) for k in prof.FIELDS},
                          "fs_quarter": r.get("fs_quarter") if isinstance(r.get("fs_quarter"), str) else None,
                          "of": int(len(tab)),
                          "sector_rank": {"r": int(sec_rank[s]), "n": int(sec_n[s])} if pd.notna(sec_rank.get(s)) else None,
                          "sector_mu_month": next((d["mu_month"] for d in sectors if d["sector"] == sec.get(s)), None),
                          "sector_pe_median": next((d["pe_median"] for d in sectors if d["sector"] == sec.get(s)), None),
                          "events": ev.get(s, [])}
        obj["feature_pct"] = {k: r4(pct.loc[s, f"z_{k}"]) for k in FEATURES if s in pct.index and pd.notna(pct.loc[s, f"z_{k}"])}
        hs = hist[hist["symbol"] == s]
        lim = seen_until(H["month"]["T"])
        obj["history"] = [[f"{d:%Y-%m-%d}", r4(m), r4(e) if ed <= lim else None]
                          for d, m, e, ed in zip(hs["date"], hs["mu"], hs["exc_fwd"], hs["end_date"])]
        obj["contrib"] = [[f"{r.date:%Y-%m-%d}", groups_of(r._asdict(), slope_at[pd.Timestamp(r.date)], r6)]
                          for r in hs.itertuples(index=False)]
        if s in rel.columns:
            v = rel[s].dropna()
            obj["rel"] = [[f"{d:%Y-%m-%d}", round(float(x), 2)] for d, x in v.items()]
        write(SITE_DATA / "stock" / f"{s}.json", obj)
    write(SITE_DATA / "mechanisms.json", mechanisms(H, st) | {"flows": flows_by_sector(pn, nm["sector"])})
    write(SITE_DATA / "track_record.json", track(H, pn, cfg))
    write(SITE_DATA / "meta.json", {
        "status": stt, "data_date": f"{data_date:%Y-%m-%d}", "generated_at": now_vn().isoformat(timespec="seconds"),
        "n_symbols": int(p["symbol"].nunique()), "universe_month": len(H["month"]["cur"]),
        "first_year": int(p["date"].min().year), "config": {"N": cfg["N"], "M": cfg["M"]},
        "split": {"train_end": "2019-12-31", "valid": ["2020-01-01", "2022-12-31"], "holdout": ["2023-01-01", "2026-11-30"]},
        "stocks": sorted(tab.index.tolist()), "n_screener": int(len(tab)), "model_version": model_version(),
        "horizons": list(HZ)})
    write(SITE_DATA / "baskets.json", baskets_out(H, nm, tab, prof.risk_at(pn, data_date), data_date))
    # sổ ghi (prompt v2, mục F): bản sao ledger/ledger.json; trang đọc site/data/ledger.json
    lj = ROOT / "ledger" / "ledger.json"
    if lj.exists():
        write(SITE_DATA / "ledger.json", json.loads(lj.read_text(encoding="utf-8")))
        lc = ROOT / "ledger" / "ledger.csv"
        if lc.exists():
            (SITE_DATA / "ledger.csv").write_bytes(lc.read_bytes())
    from .publish_v3 import publish_v3
    v3 = publish_v3(H, nm, cfg, st, data_date)
    if v3:
        mp = SITE_DATA / "meta.json"
        write(mp, {**json.loads(mp.read_text(encoding="utf-8")), "v3": v3})
    # v4 (docs/PLAN_v4.md): mục mở đầu năm mã cao nhất, năm mã thấp nhất; đọc các file vừa ghi ở trên
    if (SITE_DATA / "forecasts_v3.json").exists():
        from .publish_v4 import publish_v4
        publish_v4()
    # v5 (docs/PLAN_v5.md): scoreboard.json, diag.json từ results/v5
    from .publish_v5 import publish_v5
    publish_v5()
    print(f"publish ({stt}): data {data_date:%Y-%m-%d}, " + ", ".join(f"{hz} {h['T']:%Y-%m-%d} n={len(h['cur'])} mức {h['grade']['grade']}" for hz, h in H.items()))


def cli(argv):
    ap = argparse.ArgumentParser(prog="vnq publish")
    ap.add_argument("--top-only", action="store_true", help="chỉ ghi lại top_bottom.json từ site/data hiện có")
    ap.add_argument("--v5-only", action="store_true", help="chỉ ghi lại top_bottom.json, scoreboard.json, diag.json từ site/data và results/v5")
    a = ap.parse_args(argv)
    if a.v5_only:
        from .publish_v4 import publish_v4
        from .publish_v5 import publish_v5
        publish_v4()
        publish_v5()
        return
    if a.top_only:
        from .publish_v4 import publish_v4
        publish_v4()
        return
    publish()
