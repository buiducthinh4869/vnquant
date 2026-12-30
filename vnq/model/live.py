"""Mô hình dùng cho dự báo sống từ 30/12/2026 (results/live_config.json, Thịnh duyệt sau holdout).

fm-1.0 = fm-0.9 bỏ ILLIQ, SIZE, BETA (H1 đăng ký trước, ủng hộ trên holdout). Siêu tham số h, w và tương tác lấy
nguyên từ results/final_config.json (khóa trước holdout); không chỉnh gì trên dữ liệu holdout. λ̂ ước lượng lại bằng
Fama–MacBeth không có ba đặc trưng đó (như h1_test), lưu results/lambdas_fm-1.0_{tầm}.parquet.
Hiệu chỉnh: hệ số dốc và khoảng 80% chỉ dùng kỳ đã thực hiện trong calib_months tháng gần nhất (cửa sổ lăn).
Không có live_config.json: quay về fm-0.9 như cũ (đủ để chạy lại kết quả trước 30/12/2026).
"""
from __future__ import annotations

import json
from functools import lru_cache

import pandas as pd

from ..config import PARQUET, RESULTS
from ..features import FEATURES
from .fm import LambdaConfig, fama_macbeth

PATH = RESULTS / "live_config.json"


@lru_cache(maxsize=1)
def cfg() -> dict:
    return json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else {}


def model_id() -> str:
    return cfg().get("model_id", "fm-0.9")


def features() -> list[str]:
    drop = set(cfg().get("drop", []))
    return [f for f in FEATURES if f not in drop]


def lambda_config(hz: str, final: dict) -> LambdaConfig:
    c = final[hz]
    keep = set(features())
    inter = {k: v for k, v in (c.get("interact") or {}).items() if k in keep}
    return LambdaConfig(h=c["h"], w=c["w"], interact=inter, min_periods=104 if hz == "week" else 24)


def lambdas(hz: str, panel: pd.DataFrame | None = None) -> pd.DataFrame:
    """λ̂ theo kỳ của mô hình sống. fm-0.9: results/lambdas_{tầm}.parquet. fm-1.0: tính lại khi panel mới hơn tệp."""
    if not cfg():
        return pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
    out = RESULTS / f"lambdas_{model_id()}_{hz}.parquet"
    src = PARQUET / f"panel_{hz}.parquet"
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return pd.read_parquet(out)
    if panel is None:
        panel = pd.read_parquet(src)
    lam = fama_macbeth(panel.dropna(subset=["exc_fwd"]), features())
    lam.to_parquet(out)
    return lam


def calib_window(hist: pd.DataFrame, t) -> pd.DataFrame:
    """Kỳ đã thực hiện dùng cho hiệu chỉnh tại ngày t: end_date trong calib_months tháng trước t (cửa sổ lăn)."""
    m = cfg().get("calib_months")
    if not m:
        return hist
    return hist[hist["end_date"] > pd.Timestamp(t) - pd.DateOffset(months=int(m))]
