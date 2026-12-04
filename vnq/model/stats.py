"""Thống kê dùng chung, mỗi hàm có test trên dữ liệu giả (tests/test_stats.py)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats as st


def nw_tstat(x, lags: int) -> tuple[float, float, int]:
    """Trung bình, t Newey–West (nhân Bartlett, `lags` trễ), số quan sát."""
    x = np.asarray(pd.Series(x).dropna(), dtype=float)
    n = len(x)
    if n < 3:
        return float("nan"), float("nan"), n
    m = x.mean()
    e = x - m
    s = e @ e / n
    for L in range(1, min(lags, n - 1) + 1):
        w = 1 - L / (lags + 1)
        s += 2 * w * (e[L:] @ e[:-L]) / n
    se = math.sqrt(max(s, 0) / n)
    return float(m), float(m / se) if se > 0 else float("nan"), n


def rank_ic(pred: pd.Series, real: pd.Series) -> float:
    """Tương quan hạng (Spearman) giữa dự báo và thực tế trên một lát cắt."""
    m = pred.notna() & real.notna()
    if m.sum() < 5:
        return float("nan")
    return float(st.spearmanr(pred[m], real[m]).statistic)


def stationary_bootstrap_idx(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """Chỉ số của một mẫu bootstrap dừng (Politis–Romano)."""
    idx = np.empty(n, dtype=int)
    idx[0] = rng.integers(n)
    p = 1.0 / mean_block
    for i in range(1, n):
        idx[i] = rng.integers(n) if rng.random() < p else (idx[i - 1] + 1) % n
    return idx


def monotonic_test(port: pd.DataFrame, n_boot: int = 2000, mean_block: float = 6.0, seed: int = 0) -> dict:
    """Kiểm định quan hệ đơn điệu tăng Patton–Timmermann (2010).
    port: mỗi cột là lợi nhuận một nhóm (thấp -> cao), mỗi dòng một kỳ.
    H0: tồn tại i với mu_{i+1} - mu_i <= 0. H1: mọi chênh lệch > 0.
    J = min_i trung bình(chênh lệch); p = tỷ lệ J* bootstrap (đã trừ trung bình) >= J."""
    X = port.dropna().to_numpy(dtype=float)
    D = np.diff(X, axis=1)
    n = len(D)
    if n < 10:
        return {"J": float("nan"), "p": float("nan"), "n": n}
    dbar = D.mean(axis=0)
    J = dbar.min()
    rng = np.random.default_rng(seed)
    Jb = np.empty(n_boot)
    for b in range(n_boot):
        ii = stationary_bootstrap_idx(n, mean_block, rng)
        Jb[b] = (D[ii].mean(axis=0) - dbar).min()
    return {"J": float(J), "p": float((Jb >= J).mean()), "n": n, "diffs": dbar.tolist()}


def sharpe(r: pd.Series, periods_per_year: float) -> float:
    r = pd.Series(r).dropna()
    if len(r) < 3 or r.std(ddof=1) == 0:
        return float("nan")
    return float(r.mean() / r.std(ddof=1) * math.sqrt(periods_per_year))


def max_drawdown(r: pd.Series) -> float:
    lvl = (1 + pd.Series(r).fillna(0)).cumprod()
    return float((lvl / lvl.cummax() - 1).min())


def deflated_sharpe(sr: float, n_obs: int, skew: float, kurt: float, sr_trials: list[float]) -> dict:
    """Deflated Sharpe Ratio (Bailey & López de Prado 2014). sr, sr_trials: Sharpe theo kỳ (không năm hóa).
    kurt: độ nhọn thường (bằng 3 với phân phối chuẩn)."""
    N = max(len(sr_trials), 1)
    v = float(np.var(sr_trials, ddof=1)) if N > 1 else 0.0
    g = 0.5772156649
    sr0 = math.sqrt(v) * ((1 - g) * st.norm.ppf(1 - 1 / N) + g * st.norm.ppf(1 - 1 / (N * math.e))) if N > 1 else 0.0
    den = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-12))
    z = (sr - sr0) * math.sqrt(n_obs - 1) / den
    return {"dsr": float(st.norm.cdf(z)), "sr0": float(sr0), "n_trials": N}
