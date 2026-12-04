"""Hồ sơ từng mã cho web (trang Mã cổ phiếu và Bảng mã): chỉ số đã tính, theo thời điểm T.

Mọi số chỉ dùng thông tin đã biết tại T:
- giá, khối ngoại: phiên <= T; tự doanh: tradingDate <= T (công bố sau giờ đóng cửa cùng ngày);
- BCTC: quý mới nhất có known_date <= T (known_date = ngày muộn nhất trong ba ngày + 1 phiên);
- sự kiện: chỉ sự kiện có known_date <= T (phiên sau ngày công bố).
Không đăng chuỗi giá; chỉ đăng con số tổng hợp (trung bình, tổng 20 phiên, tỷ số).
Không dùng xếp hạng hay giá mục tiêu của chuyên viên Vietcap (có trong company.parquet).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PARQUET

WIN = 20  # số phiên cho thanh khoản và dòng tiền

# trường của Bảng mã, theo thứ tự cột; nhóm dùng để chia mục trên trang
FIELDS = {
    "pe": "valuation", "pb": "valuation", "roe": "valuation", "roa": "valuation", "margin": "valuation",
    "rev_g": "valuation", "ni_g": "valuation",
    "cap": "liquidity", "adv20": "liquidity", "room_left": "liquidity", "foreign_own": "liquidity",
    "fnet20": "liquidity", "pnet20": "liquidity",
}
REV_FIELDS = ("isa3_is", "isa1_is")  # doanh thu thuần, nếu thiếu thì doanh thu


def _num(s):
    return pd.to_numeric(s, errors="coerce")


def fs_ttm(fs: pd.DataFrame) -> pd.DataFrame:
    """Một dòng mỗi (mã, quý): LNST, doanh thu TTM và cùng kỳ năm trước; vốn chủ, tổng tài sản và số 4 quý trước."""
    q = fs[fs["lengthReport"].between(1, 4)].copy()
    rev = next((c for c in REV_FIELDS if c in q), None)
    out = pd.DataFrame({
        "symbol": q["symbol"].values, "qid": (q["yearReport"].astype(int) * 4 + q["lengthReport"].astype(int) - 1).values,
        "known_date": pd.to_datetime(q["known_date"]).values,
        "ni": _num(q.get("isa22_is")).values, "ni_all": _num(q.get("isa20_is")).values,
        "rev": _num(q[rev]).values if rev else np.nan,
        "equity": _num(q.get("bsa78_bs")).values, "assets": _num(q.get("bsa53_bs")).values})
    out["ni"] = out["ni"].where(out["ni"].notna() & (out["ni"] != 0), out["ni_all"])
    out = out.sort_values(["symbol", "qid"]).drop_duplicates(["symbol", "qid"], keep="last").reset_index(drop=True)
    g = out.groupby("symbol")
    consec = (out["qid"] - g["qid"].shift(3)) == 3
    for k in ("ni", "rev"):
        out[f"{k}_ttm"] = g[k].transform(lambda s: s.rolling(4, min_periods=4).sum()).where(consec)
    lag = out[["symbol", "qid", "equity", "assets", "ni_ttm", "rev_ttm"]].assign(qid=lambda d: d["qid"] + 4)
    out = out.merge(lag, on=["symbol", "qid"], how="left", suffixes=("", "_l4"))
    return out


def fundamentals_at(fs: pd.DataFrame, cap: pd.Series, T: pd.Timestamp) -> pd.DataFrame:
    """Chỉ số cơ bản tại T từ quý mới nhất đã biết (trong vòng 2 năm). cap: vốn hóa tại T theo mã (đồng)."""
    t = fs_ttm(fs)
    t = t[(t["known_date"] <= T) & (t["known_date"] > T - pd.Timedelta(days=730))]
    t = t.sort_values(["symbol", "qid"]).groupby("symbol").tail(1).set_index("symbol")
    pos = lambda s: s.where(s > 0)
    c = cap.reindex(t.index)
    avg_eq = pos((t["equity"] + t["equity_l4"]) / 2)
    avg_as = pos((t["assets"] + t["assets_l4"]) / 2)
    out = pd.DataFrame(index=t.index)
    out["pe"] = c / pos(t["ni_ttm"])                        # lỗ: không có P/E
    out["pb"] = c / pos(t["equity"])
    out["roe"] = t["ni_ttm"] / avg_eq
    out["roa"] = t["ni_ttm"] / avg_as
    out["margin"] = t["ni_ttm"] / pos(t["rev_ttm"])
    out["rev_g"] = t["rev_ttm"] / pos(t["rev_ttm_l4"]) - 1
    out["ni_g"] = t["ni_ttm"] / pos(t["ni_ttm_l4"]) - 1    # chỉ khi năm trước có lãi
    out["fs_quarter"] = [f"Q{q % 4 + 1}/{q // 4}" for q in t["qid"]]
    return out.replace([np.inf, -np.inf], np.nan)


def market_at(p: pd.DataFrame, prop: pd.DataFrame | None, T: pd.Timestamp) -> pd.DataFrame:
    """Vốn hóa, giá trị khớp trung bình 20 phiên, room ngoại, khối ngoại và tự doanh ròng 20 phiên tại T."""
    dates = np.sort(p.loc[p["date"] <= T, "date"].unique())[-WIN:]
    w = p[p["date"].isin(dates)]
    g = w.groupby("symbol")
    last = w.sort_values("date").groupby("symbol").tail(1).set_index("symbol")
    out = pd.DataFrame({
        "cap": last["market_cap"],
        "adv20": g["match_val"].sum() / len(dates),          # phiên không giao dịch tính là 0
        "room_left": last["f_avail_pct"], "foreign_own": last["f_owned_pct"],
        "fnet20": g["f_net_val"].sum(min_count=1),
        "traded20": g["match_vol"].apply(lambda s: int((s > 0).sum())),
        "last_date": last["date"]})
    if prop is not None and len(prop):
        d = pd.to_datetime(prop["tradingDate"])
        pr = prop[(d >= pd.Timestamp(dates[0])) & (d <= T)]
        out["pnet20"] = pr.groupby("symbol")["totalTradeNetValue"].sum(min_count=1).reindex(out.index)
    else:
        out["pnet20"] = np.nan
    return out


EVENT_KIND = {"DIV": ("Cash or stock dividend", "Cổ tức"), "ISS": ("Share issue", "Phát hành thêm")}


def events_at(ev: pd.DataFrame, T: pd.Timestamp, back_days: int = 90) -> dict[str, list]:
    """Sự kiện đã công bố trước T, có ngày GDKHQ từ T - 90 ngày trở đi (gồm cả sắp tới)."""
    if ev is None or ev.empty:
        return {}
    e = ev[(pd.to_datetime(ev["known_date"]) <= T)].copy()
    e["exright_date"] = pd.to_datetime(e["exright_date"])
    e = e[e["exright_date"] >= T - pd.Timedelta(days=back_days)].sort_values("exright_date")
    out: dict[str, list] = {}
    for r in e.itertuples():
        kind = "RIGHTS" if getattr(r, "is_rights", False) else r.event_code
        out.setdefault(r.symbol, []).append({
            "date": f"{r.exright_date:%Y-%m-%d}", "kind": kind,
            "title_vi": (getattr(r, "eventTitleVi", None) or getattr(r, "eventNameVi", None) or None),
            "title_en": (getattr(r, "eventTitleEn", None) or getattr(r, "eventNameEn", None) or None),
            "upcoming": bool(r.exright_date > T)})
    return out


def build(p: pd.DataFrame, T: pd.Timestamp, boards: pd.Series) -> pd.DataFrame:
    """Bảng mã: mã đang niêm yết, có ít nhất một phiên khớp trong 20 phiên gần nhất."""
    prop = pd.read_parquet(PARQUET / "prop_pit.parquet") if (PARQUET / "prop_pit.parquet").exists() else None
    m = market_at(p, prop, T)
    m = m[(m["traded20"] > 0) & m.index.map(lambda s: boards.get(s) in ("HSX", "HNX", "UPCOM"))]
    fsp = PARQUET / "fs_quarterly_pit.parquet"
    f = fundamentals_at(pd.read_parquet(fsp), m["cap"], T) if fsp.exists() else pd.DataFrame(index=m.index)
    tab = m.join(f, how="left")
    for k in FIELDS:
        if k not in tab:
            tab[k] = np.nan
    return tab


def percentiles(tab: pd.DataFrame) -> pd.DataFrame:
    """Thứ hạng phần trăm (0 đến 1) của mỗi trường trong Bảng mã; ô trống giữ trống."""
    return tab[list(FIELDS)].rank(pct=True)


def risk_at(pn, T: pd.Timestamp) -> pd.DataFrame:
    """Rủi ro của từng mã tại T (số suy ra, không phải chuỗi giá): vol (độ lệch chuẩn năm hóa của lợi nhuận ngày, 252 phiên,
    cần >= 120 phiên có giao dịch), mdd3 (mức sụt giảm tối đa từ đỉnh trong 756 phiên, số âm), beta (252 phiên so với
    lợi nhuận thị trường vốn hóa của dự án, cần >= 120 phiên)."""
    i = pn.dates.get_loc(T)
    r = pn.ret.iloc[max(0, i - 251): i + 1]
    ok = r.notna() & ~pn.no_trade.iloc[max(0, i - 251): i + 1]
    rr = r.where(ok)
    n = ok.sum()
    vol = (rr.std() * np.sqrt(252)).where(n >= 120)
    m = pn.r_m.iloc[max(0, i - 251): i + 1]
    rc = rr.sub(rr.mean())
    mc = m - m.mean()
    cov = rc.mul(mc, axis=0).sum() / (n - 1)
    var_m = (mc.to_frame().values ** 2).repeat(rr.shape[1], 1)
    var_m = pd.DataFrame(var_m, index=rr.index, columns=rr.columns).where(rr.notna()).sum() / (n - 1)
    beta = (cov / var_m).where(n >= 120)
    c = np.exp(np.log1p(pn.ret.iloc[max(0, i - 755): i + 1].fillna(0).clip(lower=-0.99)).cumsum())
    mdd = (c / c.cummax() - 1).min().where(pn.present.iloc[max(0, i - 755): i + 1].sum() >= 120)
    return pd.DataFrame({"vol": vol, "mdd3": mdd, "beta": beta})
