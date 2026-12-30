"""python -m vnq atlas-export --dest "<PERSONAL>/data/stocks" [--skip-publish]

Dữ liệu cho Stock atlas trên trang cá nhân (docs/PLAN_v6.md, B1). Chạy `vnq publish`, dựng các tệp
vào thư mục tạm, chạy bốn kiểm tra, và chỉ chép sang --dest khi mọi kiểm tra qua (như s09 của
Trade atlas). Không ai sửa tay --dest.

Kiểm tra:
1. Không có trường giá, khối lượng, giá trị khớp, chuỗi giá, khuyến nghị hay giá mục tiêu Vietcap.
2. Không có kết quả thực tế (lợi suất vượt thị trường đã xảy ra) nào có ngày kết thúc >= 2023-01-01.
3. 30 số rút ngẫu nhiên khớp results/.
4. Lần tải đầu (mọi tệp trừ stock/) dưới 3 MB.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import tempfile
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .config import PARQUET, RESULTS, ROOT, now_vn

SITE = ROOT / "site" / "data"
V5 = RESULTS / "v5"
HZS = ["month", "quarter", "year"]
HOLD = "2023-01-01"
ICC_HOLD = "2022-01-01"   # icc r[3] = lợi suất 12 tháng sau ngày khung
MAX_FIRST = 3 * 1024 * 1024
VERSION = "1.0"
CHANGELOG = [
    {"version": "1.0", "date": "2026-12-15",
     "en": "First version on this site (moved from vnquant). Fundamentals are now strictly point in time: a trailing "
           "or year-ago figure is used only once every quarter it needs was published. This changed the information "
           "coefficients of fm-0.9 by less than 0.02 and those of struct-1.0 by up to 0.03; no verdict changed. "
           "Input–output block: first-stage forecasts of gross margins, which did not pass their gate.",
     "vi": "Bản đầu trên trang này (chuyển từ vnquant). Số cơ bản nay đúng thời điểm chặt hơn: số bốn quý gộp hoặc "
           "cùng kỳ năm trước chỉ dùng khi mọi quý cần đến đã công bố. Hệ số IC của fm-0.9 đổi dưới 0,02, của "
           "struct-1.0 đổi tới 0,03; không nhận định nào đổi. Khối đầu vào–đầu ra: tầng 1 dự báo biên lợi nhuận gộp, "
           "chưa qua cổng."},
]
FORBID = ("price", "close", "open", "high", "low", "vol", "volume", "adv", "match", "target", "rating", "recommend",
          "khuyen", "tp_", "rel")
FORBID_EXACT = {"adv20", "fnet20", "pnet20", "rel", "close", "open", "volume", "price", "targetPrice", "rating",
                "match_val", "match_vol"}


def _j(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _w(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=_num), encoding="utf-8")


def _num(x):
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (pd.Timestamp,)):
        return x.strftime("%Y-%m-%d")
    raise TypeError(type(x))


def _r(x, k=2):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if not np.isfinite(x) else round(x, k)


# ------------------------------------------------------------------ khối D
def tier1_json() -> dict:
    from .v5 import iomap
    from .v5.tier1 import build_live
    gate = _j(V5 / "tier1_gate.json")
    sec = pd.read_csv(V5 / "tier1_sectors.csv")
    ser = pd.read_csv(V5 / "tier1_series.csv")
    pq = pd.read_csv(V5 / "tier1_quarters.csv")
    pred = pd.read_csv(V5 / "tier1_pred.csv")
    pred = pred[pd.to_datetime(pred["kd"]) < HOLD]
    live = build_live()
    firms = {}
    for s, g in pred.groupby("symbol"):
        firms[s] = {"group": g["group"].iloc[0],
                    "hist": [[q, _r(a * 100, 2), _r(b * 100, 2)] for q, a, b in zip(g["q"], g["dgm_hat"], g["dgm"])],
                    "sigma": _r(g["sigma"].iloc[-1], 3)}
    for r in live.itertuples():
        f = firms.setdefault(r.symbol, {"group": r.group, "hist": []})
        f.update({"live_q": r.q_cost, "fx_q": r.q_fx, "dc": _r(r.dc * 100, 2), "dc_in": _r(r.dc_raw * 100, 2), "dfx": _r(r.dfx * 100, 2),
                  "sigma": _r(r.sigma, 3), "sigma_miss": int(r.sigma_miss)})
    return {
        "frozen": iomap.FROZEN, "window": gate["window"], "gate": {
            k: gate[k] for k in ("rho_dgm", "hit_dgm", "rho_gr", "n_sectors", "n_sectors_pos", "pass_rho", "pass_hit",
                                 "pass_sectors", "pass")},
        "sectors": [{"k": r.sector, "en": iomap.SECTORS[r.sector][0], "vi": iomap.SECTORS[r.sector][1],
                     "n_firms": int(r.n_firms), "n_obs": int(r.n_obs), "rho": _r(r.rho_dgm, 3), "hit": _r(r.hit_dgm, 3),
                     "rho_gr": _r(r.rho_gr, 3), "pi": _r(r.pi, 3), "pi_lo": _r(r.pi_lo90, 3), "pi_hi": _r(r.pi_hi90, 3),
                     "mae_model": _r(r.mae_e_model / 1e9, 1), "mae_naive": _r(r.mae_e_naive / 1e9, 1)}
                    for r in sec.itertuples()],
        "quarters": [[r.q, _r(r.rho_dgm, 3), _r(r.hit_dgm, 3), int(r.n)] for r in pq.itertuples()],
        "series": {s: [[r.q, _r(r.cost_index, 1), _r(r.gm_median * 100, 2)] for r in g.itertuples()]
                   for s, g in ser.groupby("sector")},
        "groups": {g: {"sector": v["sector"], "en": iomap.SUBNAMES[g][0], "vi": iomap.SUBNAMES[g][1],
                       "members": v["members"], "w": v["w"], "out": v["out"], "lag": v["lag"], "sign": v["sign"]}
                   for g, v in iomap.GROUPS.items()},
        "excluded": iomap.EXCLUDED,
        "firms": firms,
    }


# ------------------------------------------------------------------ hero
def hero_json(tb: dict, sb: dict, t1: dict) -> dict:
    ins = pd.read_parquet(PARQUET / "instruments.parquet", columns=["symbol", "icbCode2"]).drop_duplicates("symbol")
    icb = dict(zip(ins["symbol"], ins["icbCode2"].astype(str)))
    from .v5 import iomap
    mem = iomap.members()
    cal, raw, beat = sb["calib"]["fm-0.9"], sb["raw"]["fm-0.9"], sb["beat"]["fm-0.9"]
    st = []
    for r in tb["stocks"]:
        f = t1["firms"].get(r["s"], {})
        st.append({"s": r["s"], "n_vi": r["n_vi"], "n_en": r["n_en"], "sec": icb.get(r["s"], ""), "sec_vi": r["sec_vi"],
                   "sec_en": r["sec_en"], "sub": mem.get(r["s"]), "cap": r["cap"], "pe": r["pe"], "pb": r["pb"],
                   "roe": r["roe"], "r": r["r"],
                   "cal": [_r(m * cal[h] / 1.0, 2) if m is not None else None for m, h in zip(r["m"], HZS)],
                   "raw": [_r(m * raw[h], 2) if m is not None else None for m, h in zip(r["m"], HZS)],
                   "dc": f.get("dc")})
    n = len(st)
    # tỷ lệ vượt thực tế theo nhóm hạng: 5 đầu, 5 cuối, thập phân vị (đoạn kiểm định)
    ev = pd.read_parquet(V5 / "diag_ev_fm-0.9_month.parquet", columns=["date", "symbol", "mu", "exc_fwd", "end_date"])
    ev = ev[(ev["date"] >= "2016-01-01") & (ev["end_date"] < HOLD)].dropna(subset=["mu", "exc_fwd"])
    past = []
    for d, g in ev.groupby("date"):
        g = g.sort_values("mu", ascending=False)
        past.append({"d": d.strftime("%Y-%m-%d"), "s": g["symbol"].tolist(),
                     "m": [_r(x * 100, 1) for x in g["mu"]], "y": [_r(x * 100, 1) for x in g["exc_fwd"]]})
    live = []
    p = tb["past"]
    for i, d in enumerate(p["dates"]):
        if d >= HOLD:
            live.append({"d": d, "r": p["r"][i], "m": p["m"][i]})
    return {"data_date": tb["data_date"], "model": "fm-0.9", "horizons": HZS, "n": n,
            "calib": cal, "raw": raw, "beat": beat, "verdict": {h: sb["rows"]["fm-0.9"][h]["verdict"] for h in HZS},
            "b_within": {h: sb["rows"]["fm-0.9"][h]["b_within"] for h in HZS},
            "stocks": st, "past": past, "past_live": {"symbols": p.get("symbols"), "dates": live},
            "tier1_pass": t1["gate"]["pass"]}


# ------------------------------------------------------------------ tệp mã
def slim_stock(s: dict) -> dict:
    out = {k: s[k] for k in ("symbol", "data_date", "name_vi", "name_en", "sector_vi", "sector_en", "board", "sector",
                             "horizons", "feature_pct", "contrib") if k in s}
    prof = s.get("profile", {})
    out["profile"] = {"values": {k: v for k, v in prof.get("values", {}).items() if k not in FORBID_EXACT},
                      "pct": {k: v for k, v in prof.get("pct", {}).items() if k not in FORBID_EXACT}}
    out["history"] = [[d, m, None] for d, m, *_ in s.get("history", [])]
    v3 = dict(s.get("v3", {}))
    v3["past"] = [[d, e, (o if (o is not None and d < "2022-12-01") else None)] for d, e, o in v3.get("past", [])]
    out["v3"] = v3
    return out


def slim_screener(sc: dict) -> dict:
    keep = [i for i, c in enumerate(sc["columns"]) if c not in FORBID_EXACT]
    return {"data_date": sc["data_date"], "columns": [sc["columns"][i] for i in keep],
            "rows": [[r[i] for i in keep] for r in sc["rows"]], "sectors": sc.get("sectors")}


def slim_icc(icc: dict) -> dict:
    """Bỏ lợi suất vượt 12 tháng SAU ngày khung khi cửa sổ kết thúc từ 2023 (khung từ 2022-01-01; kết quả trong holdout)."""
    fr = []
    for f in icc["frames"]:
        hold = f["date"] >= ICC_HOLD
        fr.append({"date": f["date"], "rows": [[r[0], r[1], r[2], None if hold else r[3]] for r in f["rows"]]})
    return {**{k: v for k, v in icc.items() if k != "frames"}, "frames": fr}


# ------------------------------------------------------------------ kiểm tra
def check_forbidden(tmp: Path) -> list[str]:
    bad = []

    tok = {x.lower() for x in FORBID if x != "rel"} | {"turnover", "khoiluong", "gia"}
    exact = {x.lower() for x in FORBID_EXACT}
    seen = set()

    def hit(k: str) -> bool:
        kl = k.lower()
        if kl in exact or kl.startswith(("price", "close", "volume", "targetprice", "rating", "recommend", "turnover")):
            return True
        return any(t in tok for t in re.split(r"[^a-z0-9]+|(?<=[a-z])(?=[0-9])", re.sub(r"([a-z])([A-Z])", r"\1_\2", k).lower()) if t)

    def walk(o, path):   # mọi phần tử, mọi khóa
        if isinstance(o, dict):
            for k, v in o.items():
                if hit(str(k)) and (path.split("[")[0], k) not in seen:
                    seen.add((path.split("[")[0], k)); bad.append(f"{path}.{k}")
                walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
    for f in tmp.rglob("*.json"):
        walk(_j(f), f.relative_to(tmp).as_posix())
    sc = _j(tmp / "screener.json")
    bad += [f"screener column {c}" for c in sc["columns"] if c in FORBID_EXACT]
    return bad


def check_holdout(tmp: Path) -> list[str]:
    bad = []
    h = _j(tmp / "hero.json")
    for p in h["past"]:
        if p["d"] >= "2022-12-01":
            bad.append(f"hero past {p['d']}")
    for p in h["past_live"]["dates"]:
        if "y" in p:
            bad.append(f"hero live outcome {p['d']}")
    for f in (tmp / "stock").glob("*.json"):
        s = _j(f)
        if any(o is not None and d >= "2022-12-01" for d, e, o in s.get("v3", {}).get("past", [])):
            bad.append(f.name)
        if any(r[2] is not None for r in s.get("history", [])):
            bad.append(f"{f.name} history")
    icc = _j(tmp / "icc.json")
    bad += [f"icc {f['date']}" for f in icc["frames"] if f["date"] >= ICC_HOLD and any(r[3] is not None for r in f["rows"])]
    t1 = _j(tmp / "tier1.json")
    for s, f in t1["firms"].items():
        if any(q >= "2022Q4" and y is not None for q, _, y in f["hist"]):
            bad.append(f"tier1 {s}")
    for s, rows in t1["series"].items():
        if any(q >= "2022Q4" and g is not None for q, _, g in rows):
            bad.append(f"tier1 series {s}")
    return bad


def check_numbers(tmp: Path, k: int = 30, seed: int = 0) -> list[str]:
    """30 số rút ngẫu nhiên, mỗi số đối chiếu với tệp gốc trong results/."""
    rng = random.Random(seed)
    tests = []
    sbc = pd.read_csv(V5 / "diag_scoreboard.csv")
    sb = _j(tmp / "scoreboard.json")
    for _, r in sbc.iterrows():
        tests.append((f"IC {r['model']} {r['horizon']}", sb["rows"][r["model"]][r["horizon"]]["ic"], r["ic"], 5e-4))
    sec = pd.read_csv(V5 / "tier1_sectors.csv")
    t1 = {s["k"]: s for s in _j(tmp / "tier1.json")["sectors"]}
    for _, r in sec.iterrows():
        tests.append((f"tier1 rho {r['sector']}", t1[r["sector"]]["rho"], r["rho_dgm"], 5e-4))
        tests.append((f"tier1 pi {r['sector']}", t1[r["sector"]]["pi"], r["pi"], 5e-4))
    ev = pd.read_parquet(V5 / "diag_ev_fm-0.9_month.parquet", columns=["date", "symbol", "mu", "exc_fwd"])
    ev["d"] = ev["date"].dt.strftime("%Y-%m-%d")
    ev = ev.set_index(["d", "symbol"])
    h = _j(tmp / "hero.json")
    for _ in range(40):
        p = rng.choice(h["past"])
        i = rng.randrange(len(p["s"]))
        r = ev.loc[(p["d"], p["s"][i])]
        tests.append((f"hero outcome {p['d']} {p['s'][i]}", p["y"][i], float(r["exc_fwd"]) * 100, 0.051))
    rng.shuffle(tests)
    bad = []
    for name, a, b, tol in tests[:k]:
        if a is None or not np.isfinite(b) or abs(a - b) > tol:
            bad.append(f"{name}: {a} vs {b}")
    return bad


def check_size(tmp: Path) -> tuple[int, list[str]]:
    n = sum(f.stat().st_size for f in tmp.rglob("*") if f.is_file() and "stock" not in f.relative_to(tmp).parts)
    return n, ([f"lần tải đầu {n / 1e6:.2f} MB > 3 MB"] if n > MAX_FIRST else [])


# ------------------------------------------------------------------ chính
def build(tmp: Path) -> dict:
    tb, sb = _j(SITE / "top_bottom.json"), _j(SITE / "scoreboard.json")
    for f in ("top_bottom", "scoreboard", "diag", "forecasts_v3", "posterior", "model_compare"):
        shutil.copy(SITE / f"{f}.json", tmp / f"{f}.json")
    shutil.copy(SITE / "calib_v3.json", tmp / "calib.json")
    _w(tmp / "icc.json", slim_icc(_j(SITE / "icc.json")))
    _w(tmp / "screener.json", slim_screener(_j(SITE / "screener.json")))
    for f in (SITE / "stock").glob("*.json"):
        _w(tmp / "stock" / f.name, slim_stock(_j(f)))
    t1 = tier1_json()
    _w(tmp / "tier1.json", t1)
    _w(tmp / "hero.json", hero_json(tb, sb, t1))
    ex = [json.loads(l) for l in (RESULTS / "experiments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    n_trials = sum(1 for e in ex if e.get("trial", True))
    dsr = pd.read_csv(V5 / "diag_dsr.csv") if (V5 / "diag_dsr.csv").exists() else None
    meta = {
        "version": VERSION, "data_date": tb["data_date"], "generated_at": now_vn().isoformat(timespec="seconds"),
        "model": "fm-0.9", "models": ["fm-0.9", "struct-1.0"], "horizons": HZS, "n_stocks": len(tb["stocks"]),
        "holdout": {"from": HOLD, "opened": False}, "valid": ["2020-01-01", "2022-12-31"],
        "n_trials": n_trials, "dsr": dsr.to_dict("records") if dsr is not None else None,
        "gates": {"scoreboard": {m: {h: sb["rows"][m][h]["verdict"] for h in HZS} for m in sb["rows"]},
                  "tier1": t1["gate"]["pass"]},
        "sources": [
            {"k": "vietcap", "en": "Vietcap (prices, financial statements, foreign trading), used with permission for non-commercial purposes",
             "vi": "Vietcap (giá, báo cáo tài chính, giao dịch nước ngoài), dùng với sự cho phép cho mục đích phi thương mại",
             "licence": "non-commercial permission"},
            {"k": "pinksheet", "en": "World Bank Commodity Price Data (The Pink Sheet), monthly", "vi": "World Bank, giá hàng hóa tháng (Pink Sheet)",
             "licence": "CC BY 4.0", "url": "https://www.worldbank.org/en/research/commodity-markets"},
            {"k": "gem", "en": "World Bank Global Economic Monitor: VND per USD, monthly average", "vi": "World Bank, Global Economic Monitor: tỷ giá VND/USD trung bình tháng",
             "licence": "CC BY 4.0", "url": "https://datacatalog.worldbank.org/dataset/global-economic-monitor"}],
        "repo": "https://github.com/buiducthinh4869/vnquant",
        "changelog": CHANGELOG,
    }
    from .model import live
    lc = live.cfg()
    if lc:
        meta["live"] = {"model": lc["model_id"], "from": lc["live_from"], "drop": lc["drop"], "calib_months": lc["calib_months"],
                        "retired": lc.get("retired", []), "benchmarks": lc.get("benchmarks", [])}
    hj = holdout_json()
    if hj:
        _w(tmp / "holdout.json", hj)
        meta["holdout"] = {"from": HOLD, "to": HOLD_END, "opened": True, "opened_at": hj["opened_at"]}
    _w(tmp / "meta.json", meta)
    return meta


# ------------------------------------------------------------------ holdout (mở một lần 30/12/2026): chỉ số gộp, không mã nào
HOLD_END = "2026-11-30"


def holdout_json() -> dict | None:
    from .model import lock
    from .model.report import dsr_for
    if not lock.holdout_opened():
        return None
    op = [json.loads(l) for l in (RESULTS / "holdout_opened.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    opened_at = next(o["at"] for o in op if o.get("kind", "open") == "open")
    ex = [json.loads(l) for l in (RESULTS / "experiments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ho = {e["horizon"]: e for e in ex if e.get("stage") == "holdout"}
    L = json.loads((RESULTS / "v6" / "learn.json").read_text(encoding="utf-8"))
    fmL, stL = L["models"]["fm-0.9"], L["models"].get("struct-1.0", {})
    sv = pd.read_csv(RESULTS / "v3" / "holdout_v3.csv").set_index("horizon")
    fm, st = {}, {}
    for h in HZS:
        e = ho[h]
        vs = fmL[h]["summary"]["valid"]
        fm[h] = {"ic": _r(e["ic_mean"], 4), "t": _r(e["ic_t"], 2), "n": int(e["n_periods"]), "q5q1": _r(e["q5_q1"], 4),
                 "q5q1_t": _r(e["q5_q1_t"], 2), "slope": _r(e["calib_slope"], 2), "sharpe": _r(e.get("port_sharpe"), 2),
                 "dsr": _r(dsr_for(e)["dsr"], 2), "ic_valid": vs["ic"]["mean"], "t_valid": vs["ic"]["t"], "slope_valid": vs["calib_slope"],
                 "top5": fmL[h]["summary"]["holdout"]["top5_beat"], "bot5": fmL[h]["summary"]["holdout"]["bot5_trail"],
                 "quint": fmL[h]["summary"]["holdout"]["quintiles"],
                 "groups": {g: [x["valid"]["mean"], x["holdout"]["mean"], x["holdout"]["t"]] for g, x in fmL[h]["groups"].items()},
                 "regime": {k: [v["mean"], v["t"], v["n"]] for k, v in fmL[h]["regime"].items()}}
        if h in sv.index:
            r = sv.loc[h]
            st[h] = {"ic": _r(r["ic_mean"], 4), "t": _r(r["ic_t"], 2), "n": int(r["n_periods"]), "cover80": _r(r["cover80"], 3),
                     "q5q1": _r(r["q5_q1_net"], 4)}
    year = {}
    for mid, tag in (("fm-0.9", "fm-09"), ("struct-1.0", "struct-10")):
        year[mid] = {}
        for h in HZS:
            f = RESULTS / "v6" / f"learn_year_{tag}_{h}.csv"
            if f.exists():
                d = pd.read_csv(f)
                year[mid][h] = [[int(a), _r(b, 4)] for a, b in zip(d["date"], d["ic"]) if a >= 2016]
    feats = {}
    for h in ("month", "quarter"):
        d = pd.read_csv(RESULTS / "v6" / f"learn_signals_fm-09_{h}.csv")
        feats[h] = [[r.feature, r.group, _r(r.ic_valid, 4), _r(r.ic_holdout, 4), _r(r.t_holdout, 2)] for r in d.itertuples()]
    sec = pd.read_csv(RESULTS / "v6" / "learn_sector_fm-09_quarter.csv")
    sec = sec[sec["n_holdout"] >= 30]
    sectors = [[str(int(c)).zfill(4), _r(a, 4), _r(b, 4)] for c, a, b in zip(sec["sec"], sec["ic_valid"], sec["ic_holdout"])]
    dc = pd.read_csv(RESULTS / "holdout_decomposition_month.csv", index_col=0).drop(columns="check").mean()
    pm = pd.read_parquet(PARQUET / "panel_month.parquet", columns=["date", "exc_fwd"])
    pm = pm[(pm["date"] >= HOLD) & (pm["date"] <= HOLD_END)]
    uni = pm.groupby("date")["exc_fwd"].mean()
    return {"window": [HOLD, HOLD_END], "opened_at": opened_at, "fm": fm, "struct": st, "year": year, "features": feats,
            "sectors": sectors, "decomp": [[k, _r(v, 4)] for k, v in dc.items()],
            "h1": json.loads((RESULTS / "holdout_h1.json").read_text(encoding="utf-8")),
            "universe": {"all": _r(uni.mean(), 4), "by_year": [[int(y), _r(v, 4)] for y, v in uni.groupby(uni.index.year).mean().items()]}}


def run(dest: Path, skip_publish: bool = False) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not skip_publish:
        from .publish import cli as publish
        publish([])
    from .v5 import tier1
    if not (V5 / "tier1_gate.json").exists():
        tier1.main(["--no-log"])
    tmp = Path(tempfile.mkdtemp(prefix="atlas_"))
    meta = build(tmp)
    res = {"1 không giá": check_forbidden(tmp), "2 không holdout": check_holdout(tmp), "3 khớp results": check_numbers(tmp)}
    size, sb = check_size(tmp)
    res["4 dung lượng"] = sb
    ok = True
    for k, v in res.items():
        print(f"GATE {k}: {'PASS' if not v else 'FAIL'}" + ("" if not v else " " + "; ".join(v[:10])))
        ok = ok and not v
    print(f"lần tải đầu {size / 1e6:.2f} MB; {len(list((tmp / 'stock').glob('*.json')))} tệp stock/")
    if not ok:
        print("KHÔNG chép: có kiểm tra không qua")
        return 1
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(tmp, dest)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"đã chép sang {dest} (version {meta['version']}, data_date {meta['data_date']})\nDONE")
    return 0


def cli(argv):
    ap = argparse.ArgumentParser(prog="vnq atlas-export")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--skip-publish", action="store_true")
    a = ap.parse_args(argv)
    raise SystemExit(run(Path(a.dest), a.skip_publish))
