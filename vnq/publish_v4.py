"""Phần v4 của `python -m vnq publish` (docs/PLAN_v4.md, Bước 1): site/data/top_bottom.json cho mục mở đầu
"Năm mã cao nhất, năm mã thấp nhất".

Chỉ đọc các file mà publish và publish_v3 vừa ghi (forecasts_v3.json, screener.json, forecasts_month.json), nên chạy
lại riêng được: `python -m vnq publish --top-only`. Không có giá cổ phiếu, không có chuỗi giá (docs/legal.md).

top_bottom.json
  model, models, data_date, first_session, horizons [month, quarter, year], gate {model: [3 bool]}
  stocks [{s, n_vi, n_en, sec_vi, sec_en, bd, cap (tỷ đồng), pe, pb, roe (%),
           m[4] (% vượt thị trường), p[4] (% P vượt), r[4] (hạng), lo[4], hi[4] (khoảng 80%, %),
           alt {mô hình khác: {m, p, r, lo, hi}}}]           theo mô hình mặc định; null khi mã không được xếp hạng
  past {model, hz "month", kind frozen|rebuilt, dates (≤ 52), n [số mã xếp hạng mỗi ngày],
        r [[hạng tầm tháng theo thứ tự stocks]], m [[ước lượng tầm tháng, %]]}
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .config import SITE_DATA

HZS = ("month", "quarter", "year")   # v5: bỏ tầm tuần khỏi trang (PLAN_v5, quyết định 1)
BOARD = {"HSX": "HOSE", "HOSE": "HOSE", "HNX": "HNX", "UPCOM": "UPCoM"}
MAX_PAST = 52


def _r(x, d):
    return None if x is None else round(float(x), d)


def next_session(iso: str) -> str:
    """Phiên kế tiếp theo ngày làm việc (thứ Hai–thứ Sáu). Không biết ngày nghỉ lễ."""
    d = dt.date.fromisoformat(iso) + dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d.isoformat()


def _est(rows_by_hz: dict, s: str) -> dict | None:
    out = {"m": [], "p": [], "r": [], "lo": [], "hi": []}
    any_ = False
    for hz in HZS:
        r = rows_by_hz.get(hz, {}).get(s)
        if r is None:
            for k in out:
                out[k].append(None)
            continue
        any_ = True
        _, rank, mu, lo, hi, p = r
        out["m"].append(_r(mu * 100, 2))
        out["p"].append(_r(p * 100, 1))
        out["r"].append(int(rank))
        out["lo"].append(_r(lo * 100, 1))
        out["hi"].append(_r(hi * 100, 1))
    return out if any_ else None


def _rank_desc(vals: list) -> list:
    """Hạng 1 = ước lượng cao nhất; null giữ null. Hòa: theo thứ tự xuất hiện (như sort ổn định)."""
    idx = sorted((i for i, v in enumerate(vals) if v is not None), key=lambda i: -vals[i])
    out = [None] * len(vals)
    for k, i in enumerate(idx):
        out[i] = k + 1
    return out


def top_bottom(data_dir: Path = SITE_DATA) -> dict:
    fc = json.loads((data_dir / "forecasts_v3.json").read_text(encoding="utf-8"))
    sc = json.loads((data_dir / "screener.json").read_text(encoding="utf-8"))
    fm = json.loads((data_dir / "forecasts_month.json").read_text(encoding="utf-8"))
    default = fc["default_model"]
    models = [default] + [m for m in fc["models"] if m != default]
    rows = {m: {hz: {r[0]: r for r in fc["models"][m][hz]["rows"]} for hz in HZS if hz in fc["models"][m]} for m in models}
    gate = {m: [bool(fc["models"][m].get(hz, {}).get("gate")) for hz in HZS] for m in models}
    cols = sc["columns"]
    prof = {r[0]: dict(zip(cols, r)) for r in sc["rows"]}
    secs = sc["sectors"]
    univ = sorted({s for m in models for hz in rows[m] for s in rows[m][hz]})
    stocks = []
    for s in univ:
        p = prof.get(s, {})
        sec = secs.get(str(p.get("sector")), {})
        o = {"s": s, "n_vi": p.get("name_vi") or s, "n_en": p.get("name_en") or p.get("name_vi") or s,
             "sec_vi": sec.get("vi", ""), "sec_en": sec.get("en", ""), "bd": BOARD.get(str(p.get("board")).upper(), p.get("board")),
             "cap": None if p.get("cap") is None else round(p["cap"] / 1e9),
             "pe": _r(p.get("pe"), 1), "pb": _r(p.get("pb"), 2), "roe": None if p.get("roe") is None else _r(p["roe"] * 100, 1)}
        e = _est(rows[default], s) or {k: [None] * len(HZS) for k in ("m", "p", "r", "lo", "hi")}
        o.update(e)
        o["alt"] = {m: _est(rows[m], s) for m in models[1:]}
        stocks.append(o)
    # các bảng xếp hạng trước đây: chỉ có tầm tháng của fm-0.9 (forecasts_month.json)
    past = None
    ps = fm.get("past") or {}
    if ps.get("dates") and fm.get("past_kind") and default == "fm-0.9":
        pos = {s: i for i, s in enumerate(ps["symbols"])}
        # ngày xếp hạng trước: bỏ ngày ≥ data_date (bảng hôm nay đã có ở trên, không phải bảng dựng lại)
        keep = [i for i, d in enumerate(ps["dates"]) if d < fc["data_date"]][-MAX_PAST:]
        dates = [ps["dates"][i] for i in keep]
        mus = [ps["mu"][i] for i in keep]
        R, M, N = [], [], []
        for mu in mus:
            rk = _rank_desc(mu)
            R.append([rk[pos[o["s"]]] if o["s"] in pos else None for o in stocks])
            M.append([_r(mu[pos[o["s"]]] * 100, 2) if o["s"] in pos and mu[pos[o["s"]]] is not None else None for o in stocks])
            N.append(sum(v is not None for v in mu))
        past = {"model": "fm-0.9", "hz": "month", "kind": fm["past_kind"], "dates": dates, "n": N, "r": R, "m": M}
    return {"model": default, "models": models, "data_date": fc["data_date"], "first_session": next_session(fc["data_date"]),
            "horizons": list(HZS), "gate": gate, "stocks": stocks, "past": past}


def publish_v4(data_dir: Path = SITE_DATA) -> dict:
    obj = top_bottom(data_dir)
    (data_dir / "top_bottom.json").write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
                                              encoding="utf-8")
    n_past = len(obj["past"]["dates"]) if obj["past"] else 0
    print(f"publish v4: top_bottom.json, {len(obj['stocks'])} mã, mô hình {obj['model']}, {n_past} ngày xếp hạng trước"
          + (f" ({obj['past']['kind']})" if obj["past"] else ""))
    return {"model": obj["model"], "n_past": n_past}
