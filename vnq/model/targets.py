"""Biến phụ thuộc: lợi nhuận vượt thị trường H phiên tới (mục 3.1).

Dự báo lập sau phiên t. Lợi nhuận tính từ giá mở cửa phiên t+1 (lúc khớp được lệnh) tới giá đóng
cửa phiên t+H, theo giá điều chỉnh. Mã ngừng giao dịch hoặc hủy niêm yết trong cửa sổ: giữ giá khớp
cuối (lợi nhuận các ngày còn lại = 0).

Lợi nhuận thị trường cùng cửa sổ = danh mục mua và giữ, trọng số vốn hóa cuối phiên t, trên
universe đủ thanh khoản ngày t: r_m = tổng w_i R_i.
Lợi nhuận vượt = R_i - r_m.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..features import Panel

HORIZONS = {"week": 5, "month": 21, "quarter": 63, "year": 252}


def forward_returns(pn: Panel, H: int) -> tuple[pd.DataFrame, pd.Series]:
    """(R: ma trận lợi nhuận cửa sổ [mở cửa t+1, đóng cửa t+H] theo ngày lập dự báo t, ngày kết thúc cửa sổ)."""
    L = np.log1p(pn.ret.fillna(0).clip(lower=-0.99)).cumsum()
    cc = np.expm1(L.shift(-H) - L)                       # đóng cửa t -> đóng cửa t+H
    lc = pn.close_adj.where(~pn.no_trade & (pn.close_adj > 0)).ffill()   # đóng cửa có khớp gần nhất
    gap = (pn.open_adj.shift(-1) / lc - 1)               # đóng cửa t -> mở cửa t+1
    gap = gap.where(np.isfinite(gap) & (pn.open_adj.shift(-1) > 0) & (lc > 0) & ~pn.no_trade.shift(-1, fill_value=True), 0.0)
    R = (1 + cc) / (1 + gap) - 1
    end = pd.Series(pn.dates, index=pn.dates).shift(-H)
    R.loc[end.isna()] = np.nan  # cửa sổ chưa kết thúc: chưa có lợi nhuận
    return R, end


def excess_targets(pn: Panel, dates: pd.DatetimeIndex, H: int) -> pd.DataFrame:
    """Bảng dài (date, symbol, ret_fwd, mkt_fwd, exc_fwd, end_date) cho mã đủ thanh khoản tại ngày lập."""
    R, end = forward_returns(pn, H)
    R = R.loc[dates]
    liq = pn.liquid.loc[dates]
    w = pn.cap.loc[dates].where(liq)
    w = w.div(w.sum(axis=1), axis=0)
    mkt = (w * R.fillna(0)).sum(axis=1, min_count=1).where(R.notna().any(axis=1))
    out = R.where(liq).stack(future_stack=True).rename("ret_fwd").reset_index()
    out.columns = ["date", "symbol", "ret_fwd"]
    out = out.dropna(subset=["ret_fwd"])
    out["mkt_fwd"] = out["date"].map(mkt)
    out["exc_fwd"] = out["ret_fwd"] - out["mkt_fwd"]
    out["end_date"] = out["date"].map(end)
    return out.reset_index(drop=True)
