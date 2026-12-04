"""Tầng 1: Fama–MacBeth và λ dùng để dự báo (mục 3.2).

Mỗi kỳ t: hồi quy cắt ngang (OLS) lợi nhuận vượt H phiên tới lên hằng số, các z_k và biến chỉ báo
thiếu (chỉ những biến có biến thiên trong kỳ). Được λ̂_{k,t}.

λ dùng tại ngày t chỉ dùng các kỳ s có cửa sổ lợi nhuận đã kết thúc (end_date_s <= t):
    λ_k = w · EWMA_h(λ̂_k) + (1 - w) · λ_k^prior
- EWMA_h: trung bình trượt mũ có chu kỳ bán rã h kỳ.
- λ_k^prior = dấu tiên nghiệm × trung vị |trung bình λ̂_j| của các đặc trưng j cùng dấu tiên nghiệm.
  Dấu tiên nghiệm 0 thì λ^prior = 0.
- Tùy chọn λ_k = λ_k^0 + λ_k^1 s_t (s = sigma_z, trend), chỉ cho đặc trưng có |t| > 2 trên đoạn huấn luyện.
μ̂_i = λ_0 + Σ_k λ_k z_{k,i} (+ λ của biến chỉ báo thiếu).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..features import FEATURES, SPEC
from .stats import nw_tstat

STATE_COLS = ["sigma_z", "trend"]


def regressors(df: pd.DataFrame, features: list[str], min_obs: int = 20) -> list[str]:
    """z_k chỉ vào hồi quy kỳ đó nếu có ít nhất `min_obs` mã có giá trị thật (không thiếu) và có biến thiên.
    Kỳ không đủ: λ_k = NaN (không ước lượng), thay vì 0."""
    cols = []
    for k in features:
        z, m = f"z_{k}", f"miss_{k}"
        have = (df[m] < 0.5) if m in df else pd.Series(True, index=df.index)
        if have.sum() >= min_obs and df.loc[have, z].std() > 1e-9:
            cols.append(z)
            if m in df and 0 < df[m].mean() < 1:
                cols.append(m)
    return cols


def cross_section(df: pd.DataFrame, features: list[str], y: str = "exc_fwd") -> dict:
    d = df.dropna(subset=[y])
    cols = regressors(d, features)
    X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
    yy = d[y].to_numpy(float)
    if len(d) < len(cols) + 5:
        return {}
    beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
    out = {"const": beta[0], **dict(zip(cols, beta[1:]))}
    out["n"] = len(d)
    return out


def fama_macbeth(panel: pd.DataFrame, features: list[str], y: str = "exc_fwd") -> pd.DataFrame:
    """λ̂ theo ngày lập dự báo. panel cần: date, end_date, y, z_*, miss_*."""
    rows = []
    for t, g in panel.groupby("date"):
        r = cross_section(g, features, y)
        if r:
            r["date"], r["end_date"] = t, g["end_date"].max()
            rows.append(r)
    lam = pd.DataFrame(rows).set_index("date").sort_index()
    return lam


def summarize(lam: pd.DataFrame, lags: int, features: list[str]) -> pd.DataFrame:
    rows = []
    for k in features:
        c = f"z_{k}"
        if c not in lam:
            continue
        m, t, n = nw_tstat(lam[c], lags)
        sign = SPEC[k][1]
        rows.append({"feature": k, "mechanism": SPEC[k][0], "prior_sign": sign, "lambda_mean": m,
                     "t_nw": t, "n": n, "sign_agrees": (np.sign(m) == sign) if sign else None})
    return pd.DataFrame(rows)


@dataclass
class LambdaConfig:
    h: float = 36            # chu kỳ bán rã EWMA, tính theo kỳ (tháng: 36; tuần: 156)
    w: float = 0.5           # trọng số của EWMA so với tiên nghiệm
    interact: dict = field(default_factory=dict)  # feature -> list biến trạng thái được bật
    min_periods: int = 24    # số kỳ đã thực hiện tối thiểu trước khi dự báo


def prior_lambdas(lam_hist: pd.DataFrame, features: list[str]) -> dict:
    """λ^prior_k = dấu_k × trung vị |trung bình λ̂_j| trên các j cùng dấu tiên nghiệm."""
    means = {k: lam_hist[f"z_{k}"].mean() for k in features if f"z_{k}" in lam_hist}
    out = {}
    for sgn in (+1, -1):
        grp = [k for k in means if SPEC[k][1] == sgn]
        mag = float(np.nanmedian([abs(means[k]) for k in grp])) if grp else 0.0
        for k in grp:
            out[k] = sgn * mag
    for k in means:
        out.setdefault(k, 0.0)
    return out


def interaction_tests(lam_train: pd.DataFrame, states: pd.DataFrame, features: list[str], lags: int) -> pd.DataFrame:
    """Hồi quy λ̂_{k,t} lên [1, sigma_z_t, trend_t] trên đoạn huấn luyện, sai số Newey–West."""
    import statsmodels.api as sm
    rows = []
    s = states.reindex(lam_train.index)[STATE_COLS]
    for k in features:
        c = f"z_{k}"
        if c not in lam_train:
            continue
        d = pd.concat([lam_train[c], s], axis=1).dropna()
        if len(d) < 36:
            continue
        res = sm.OLS(d[c], sm.add_constant(d[STATE_COLS])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
        for v in STATE_COLS:
            rows.append({"feature": k, "state": v, "coef": res.params[v], "t": res.tvalues[v]})
    return pd.DataFrame(rows)


def lambdas_at(t: pd.Timestamp, lam: pd.DataFrame, cfg: LambdaConfig, features: list[str],
               states: pd.DataFrame | None = None, extra_cols: list[str] | None = None) -> dict | None:
    """λ dùng tại ngày t, chỉ từ các kỳ có end_date <= t."""
    hist = lam[lam["end_date"] <= t]
    if len(hist) < cfg.min_periods:
        return None
    prior = prior_lambdas(hist, features)
    out = {}
    cols = ["const"] + [f"z_{k}" for k in features] + (extra_cols or [])
    for c in cols:
        if c not in hist:
            continue
        x = hist[c].dropna()
        if x.empty:
            continue
        k = c[2:] if c.startswith("z_") else None
        ew = x.ewm(halflife=cfg.h).mean().iloc[-1]
        state_t = states.loc[t] if states is not None and t in states.index else None
        if k and k in cfg.interact and state_t is not None:
            sv = cfg.interact[k]
            S = states
            if S is not None:
                d = pd.concat([x, S.reindex(x.index)[sv]], axis=1).dropna()
                if len(d) >= cfg.min_periods:
                    wts = 0.5 ** ((len(d) - 1 - np.arange(len(d))) / cfg.h)
                    X = np.column_stack([np.ones(len(d))] + [d[v].to_numpy(float) for v in sv])
                    Wh = np.sqrt(wts)
                    b, *_ = np.linalg.lstsq(X * Wh[:, None], d[c].to_numpy(float) * Wh, rcond=None)
                    ew = b[0] + sum(b[i + 1] * float(state_t[v]) for i, v in enumerate(sv) if pd.notna(state_t[v]))
        pr = prior.get(k, 0.0) if k else 0.0
        out[c] = cfg.w * ew + (1 - cfg.w) * pr
    return out


def predict(df_t: pd.DataFrame, lam_t: dict) -> pd.DataFrame:
    """μ̂ và đóng góp của từng đặc trưng (biến thiếu tính vào đặc trưng của nó)."""
    contrib = pd.DataFrame(index=df_t.index)
    missing = pd.DataFrame(index=df_t.index)   # phần của đóng góp đến từ chỉ báo thiếu (miss_k)
    for c, v in lam_t.items():
        if c == "const":
            continue
        if c in df_t:
            k = c[2:] if c.startswith("z_") else c[5:]
            contrib[k] = contrib.get(k, 0.0) + v * df_t[c].astype(float)
            if c.startswith("miss_"):
                missing[k] = v * df_t[c].astype(float)
    mu = lam_t.get("const", 0.0) + contrib.sum(axis=1)
    out = df_t[["date", "symbol"]].copy()
    out["mu"] = mu
    out["const"] = lam_t.get("const", 0.0)
    for k in contrib:
        out[f"c_{k}"] = contrib[k]
    for k in missing:
        out[f"m_{k}"] = missing[k]
    return out


def walk_forward(panel: pd.DataFrame, lam: pd.DataFrame, cfg: LambdaConfig, features: list[str],
                 states: pd.DataFrame | None = None, dates=None) -> pd.DataFrame:
    """Dự báo ngoài mẫu tại mỗi ngày: λ chỉ từ kỳ đã thực hiện."""
    extra = [c for c in lam.columns if c.startswith("miss_")]
    out = []
    for t, g in panel.groupby("date"):
        if dates is not None and t not in dates:
            continue
        lt = lambdas_at(t, lam, cfg, features, states, extra)
        if lt is None:
            continue
        p = predict(g, lt)
        out.append(p)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()
