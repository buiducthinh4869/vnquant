"""Tầng 3: LightGBM đối chứng, chỉ để chẩn đoán (mục 3.4). Không vào dự báo.

Cùng đặc trưng (z_*, miss_*), cùng cách đi tới (walk-forward): đầu mỗi năm huấn luyện lại trên các kỳ
có cửa sổ lợi nhuận đã kết thúc trước ngày huấn luyện, rồi dự báo các kỳ trong năm đó.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PARAMS = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, verbose=-1)


def walk_forward(panel: pd.DataFrame, features: list[str], start_year: int, end_year: int,
                 y: str = "exc_fwd", seed: int = 0) -> tuple[pd.DataFrame, dict]:
    import lightgbm as lgb
    cols = [f"z_{k}" for k in features] + [f"miss_{k}" for k in features]
    preds, models = [], {}
    for yr in range(start_year, end_year + 1):
        t0 = pd.Timestamp(f"{yr}-01-01")
        train = panel[(panel["end_date"] < t0)].dropna(subset=[y])
        test = panel[(panel["date"] >= t0) & (panel["date"] < pd.Timestamp(f"{yr + 1}-01-01"))]
        if len(train) < 5000 or test.empty:
            continue
        # cắt đuôi biến phụ thuộc mỗi kỳ ở 1% và 99% để cây không chạy theo vài mã cực đoan
        yt = train.groupby("date")[y].transform(lambda s: s.clip(s.quantile(0.01), s.quantile(0.99)))
        m = lgb.LGBMRegressor(random_state=seed, **PARAMS)
        m.fit(train[cols], yt)
        p = test[["date", "symbol"]].copy()
        p["mu_gbm"] = m.predict(test[cols])
        preds.append(p)
        models[yr] = m
    return (pd.concat(preds, ignore_index=True) if preds else pd.DataFrame()), models


def shap_interactions(model, X: pd.DataFrame, top: int = 3, sample: int = 3000, seed: int = 0) -> pd.DataFrame:
    """Ba cặp tương tác lớn nhất theo trung bình |SHAP interaction|."""
    import shap
    Xs = X.sample(min(sample, len(X)), random_state=seed)
    iv = shap.TreeExplainer(model).shap_interaction_values(Xs)
    M = np.abs(iv).mean(axis=0)
    cols = list(X.columns)
    rows = [{"a": cols[i], "b": cols[j], "mean_abs": float(M[i, j] * 2)}
            for i in range(len(cols)) for j in range(i + 1, len(cols))]
    return pd.DataFrame(rows).sort_values("mean_abs", ascending=False).head(top)
