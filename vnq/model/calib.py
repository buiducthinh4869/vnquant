"""Mức tin cậy (mục 3.8). Chỉ dùng sai số dự báo NGOÀI MẪU trong quá khứ.

Tại ngày t, lịch sử dùng được = các dự báo ngoài mẫu có cửa sổ lợi nhuận đã kết thúc (end_date <= t).
1. Hệ số dốc hiệu chỉnh b: hồi quy lợi nhuận vượt thực tế lên μ̂ (gộp). μ̂_cal = b · μ̂.
   b < 1 nghĩa là dự báo quá tự tin.
2. Khoảng 80%: phân vị 10% và 90% của (thực tế - μ̂_cal) trong cùng nhóm thập phân vị μ̂ (theo kỳ).
3. Xác suất vượt thị trường: hồi quy isotonic của 1{thực tế > 0} lên μ̂.
Mức mô hình: rank IC 24 tháng gần nhất. A: IC > 0,05 và t > 2; B: IC > 0,02; C: còn lại.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from .stats import nw_tstat, rank_ic


def decile(mu: pd.Series, dates: pd.Series) -> pd.Series:
    """Thập phân vị của μ̂ trong mỗi kỳ (0..9)."""
    r = mu.groupby(dates).rank(pct=True)
    return np.minimum((r * 10).astype(int), 9)


class Calibrator:
    def __init__(self, hist: pd.DataFrame):
        """hist: date, end_date, mu, exc_fwd (ngoài mẫu, đã thực hiện)."""
        h = hist.dropna(subset=["mu", "exc_fwd"])
        self.n = len(h)
        x, y = h["mu"].to_numpy(float), h["exc_fwd"].to_numpy(float)
        xc = x - x.mean()
        self.slope = float((xc @ (y - y.mean())) / (xc @ xc)) if self.n > 30 and xc @ xc > 0 else 1.0
        h = h.assign(dec=decile(h["mu"], h["date"]), err=y - self.slope * x)
        q = h.groupby("dec")["err"].quantile([0.1, 0.9]).unstack()
        self.q10, self.q90 = q[0.1].to_dict(), q[0.9].to_dict()
        self.iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        self.iso.fit(x, (y > 0).astype(float))

    def apply(self, cur: pd.DataFrame) -> pd.DataFrame:
        """cur: date, symbol, mu. Thêm mu_cal, lo80, hi80, p_beat."""
        out = cur.copy()
        out["mu_cal"] = self.slope * out["mu"]
        dec = decile(out["mu"], out["date"])
        out["lo80"] = out["mu_cal"] + dec.map(self.q10)
        out["hi80"] = out["mu_cal"] + dec.map(self.q90)
        out["p_beat"] = self.iso.predict(out["mu"].to_numpy(float))
        return out


def grade(ic: pd.Series, lags: int) -> dict:
    """ic: chuỗi rank IC theo kỳ (24 tháng gần nhất đã thực hiện)."""
    m, t, n = nw_tstat(ic, lags)
    if n < 6 or np.isnan(m):
        g = "C"
    elif m > 0.05 and t > 2:
        g = "A"
    elif m > 0.02:
        g = "B"
    else:
        g = "C"
    return {"grade": g, "ic_mean": m, "ic_t": t, "n": n}


def rolling_calibrated(oos: pd.DataFrame, min_hist: int = 2000) -> pd.DataFrame:
    """Áp dụng hiệu chỉnh tại từng ngày chỉ với lịch sử đã thực hiện trước ngày đó (để đánh giá)."""
    out = []
    for t, g in oos.groupby("date"):
        hist = oos[(oos["end_date"] <= t)]
        if hist["exc_fwd"].notna().sum() < min_hist:
            continue
        out.append(Calibrator(hist).apply(g))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def ic_series(oos: pd.DataFrame, col: str = "mu") -> pd.Series:
    return oos.dropna(subset=["exc_fwd"]).groupby("date").apply(
        lambda g: rank_ic(g[col], g["exc_fwd"]), include_groups=False)
