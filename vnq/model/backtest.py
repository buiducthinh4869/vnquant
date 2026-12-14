"""Danh mục thử nghiệm (mục 3.6).

Luật:
- Mỗi ngày tái cân bằng t: xếp hạng μ̂. Giữ mã đang có nếu hạng <= M (vùng giữ). Thêm mã hạng
  cao nhất chưa có cho đủ N. Trọng số bằng nhau, chỉ mua.
- Khớp ở giá mở cửa phiên t+1. Không mua được nếu giá mở cửa >= giá trần hoặc phiên đó không khớp.
  Không bán được nếu giá mở cửa <= giá sàn hoặc không khớp: mã đó giữ lại tới kỳ sau.
- Chi phí: phí 0,15% mỗi chiều; thuế bán 0,1%.
- Lợi nhuận kỳ: từ mở cửa t+1 tới mở cửa của lần khớp kế tiếp. Mã hủy niêm yết trong kỳ giữ giá khớp cuối.
- So với thị trường: danh mục vốn hóa mua và giữ trên universe đủ thanh khoản tại t, cùng cửa sổ.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..features import Panel

FEE = 0.0015
SELL_TAX = 0.001


@dataclass
class BTConfig:
    N: int = 20
    M: int = 40


def open_to_open(pn: Panel, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Lợi nhuận của mỗi mã từ mở cửa sau ngày dates[i] tới mở cửa sau ngày dates[i+1]."""
    L = np.log1p(pn.ret.fillna(0).clip(lower=-0.99)).cumsum()
    lc = pn.close_adj.where(~pn.no_trade & (pn.close_adj > 0)).ffill()   # đóng cửa có khớp gần nhất
    gap = (pn.open_adj.shift(-1) / lc - 1)
    ok = np.isfinite(gap) & (pn.open_adj.shift(-1) > 0) & (lc > 0) & ~pn.no_trade.shift(-1, fill_value=True)
    lg = np.log1p(gap.where(ok, 0.0))
    # log giá mở cửa phiên t+1 (đơn vị tương đối) = L_t + log(1+gap_t)
    lo = (L + lg).loc[dates]
    R = np.expm1(lo.shift(-1) - lo)
    return R


def tradable(pn: Panel, t: pd.Timestamp) -> tuple[pd.Series, pd.Series]:
    """(mua được, bán được) ở phiên kế sau t."""
    i = pn.dates.get_loc(t)
    if i + 1 >= len(pn.dates):
        nan = pd.Series(False, index=pn.syms)
        return nan, nan
    d = pn.dates[i + 1]
    o, ce, fl = pn.open.loc[d], pn.ceiling.loc[d], pn.floor.loc[d]
    traded = ~pn.no_trade.loc[d] & pn.present.loc[d]
    can_buy = traded & ~((o >= ce) & (ce > 0))
    can_sell = traded & ~((o <= fl) & (fl > 0))
    return can_buy.fillna(False), can_sell.fillna(False)


def run(pn: Panel, fc: pd.DataFrame, cfg: BTConfig, score: str = "mu") -> pd.DataFrame:
    """fc: date, symbol, score. Trả bảng theo kỳ: ret_gross, cost, ret_net, mkt, exc, turnover, n_hold..."""
    dates = pd.DatetimeIndex(sorted(fc["date"].unique()))
    R = open_to_open(pn, dates)
    w_mkt = pn.cap.loc[dates].where(pn.liquid.loc[dates])
    w_mkt = w_mkt.div(w_mkt.sum(axis=1), axis=0)
    hold: dict[str, float] = {}
    rows = []
    for t in dates:
        g = fc[fc["date"] == t].dropna(subset=[score]).sort_values(score, ascending=False)
        rank = pd.Series(np.arange(1, len(g) + 1), index=g["symbol"].values)
        can_buy, can_sell = tradable(pn, t)
        keep = [s for s in hold if rank.get(s, 10 ** 9) <= cfg.M or not can_sell.get(s, False)]
        blocked_buys = 0
        new = []
        for s in g["symbol"]:
            if len(keep) + len(new) >= cfg.N:
                break
            if s in hold:
                continue
            if can_buy.get(s, False):
                new.append(s)
            else:
                blocked_buys += 1
        names = keep + new
        w_new = {s: 1 / len(names) for s in names} if names else {}
        # trọng số cũ đã trôi theo giá tới mở cửa t+1 (hold lưu sau khi trôi)
        allk = set(w_new) | set(hold)
        buy = sum(max(w_new.get(s, 0) - hold.get(s, 0), 0) for s in allk)
        sell = sum(max(hold.get(s, 0) - w_new.get(s, 0), 0) for s in allk)
        cost = buy * FEE + sell * (FEE + SELL_TAX)
        r = R.loc[t]
        gross = sum(w * (r.get(s) if pd.notna(r.get(s)) else 0.0) for s, w in w_new.items())
        mkt = float((w_mkt.loc[t] * r.fillna(0)).sum()) if pd.notna(r).any() else np.nan
        net = (1 - cost) * (1 + gross) - 1
        rows.append({"date": t, "n_hold": len(names), "n_new": len(new), "blocked_buys": blocked_buys,
                     "turnover": (buy + sell) / 2, "cost": cost, "ret_gross": gross, "ret_net": net,
                     "mkt": mkt, "exc": net - mkt if pd.notna(mkt) else np.nan,
                     "valid": bool(pd.notna(r).any())})
        # trôi trọng số tới kỳ sau
        grown = {s: w * (1 + (r.get(s) if pd.notna(r.get(s)) else 0.0)) for s, w in w_new.items()}
        tot = sum(grown.values())
        hold = {s: v / tot for s, v in grown.items()} if tot > 0 else {}
    out = pd.DataFrame(rows).set_index("date")
    return out[out["valid"]].drop(columns="valid")
