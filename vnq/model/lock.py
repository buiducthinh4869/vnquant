"""Khóa holdout bằng code (mục 3.5).

Mọi kết quả (λ̂, IC, danh mục) chỉ được dùng các kỳ có cửa sổ lợi nhuận KẾT THÚC trước 01/01/2023,
trừ khi gọi với open_holdout=True. Mở được khi và chỉ khi results/final_config.json đã được commit
và không có thay đổi chưa commit. Mỗi lần mở được ghi vào results/holdout_opened.jsonl.
"""
from __future__ import annotations

import json
import subprocess

import pandas as pd

from ..config import RESULTS, ROOT, now_vn

TRAIN_END = pd.Timestamp("2019-12-31")
VALID_START = pd.Timestamp("2020-01-01")
VALID_END = pd.Timestamp("2022-12-31")
HOLDOUT_START = pd.Timestamp("2023-01-01")
HOLDOUT_END = pd.Timestamp("2026-11-30")
LIVE_START = pd.Timestamp("2026-12-01")
FINAL_CONFIG = RESULTS / "final_config.json"


class HoldoutLocked(RuntimeError):
    pass


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def final_config_committed() -> bool:
    rel = FINAL_CONFIG.relative_to(ROOT).as_posix()
    tracked = _git("ls-files", rel) == rel
    clean = _git("status", "--porcelain", "--", rel) == ""
    return FINAL_CONFIG.exists() and tracked and clean


def holdout_opened() -> bool:
    """Đã có lần mở holdout (kind = open) chưa."""
    p = RESULTS / "holdout_opened.jsonl"
    return p.exists() and any(json.loads(l).get("kind", "open") == "open" for l in p.read_text(encoding="utf-8").splitlines() if l.strip())


def check(open_holdout: bool) -> pd.Timestamp:
    """Trả ngày cuối cùng mà cửa sổ lợi nhuận được phép chạm tới.
    Lần đầu ghi kind = open; các lần sau (dự báo thực sau khi đã mở) ghi kind = reuse."""
    if not open_holdout:
        return HOLDOUT_START - pd.Timedelta(days=1)
    if not final_config_committed():
        raise HoldoutLocked("Chưa mở holdout: results/final_config.json phải tồn tại và đã commit, không có thay đổi chưa commit.")
    RESULTS.mkdir(parents=True, exist_ok=True)
    kind = "reuse" if holdout_opened() else "open"
    with (RESULTS / "holdout_opened.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": now_vn().isoformat(timespec="seconds"), "kind": kind,
                            "final_config_commit": _git("log", "-1", "--format=%H", "--", "results/final_config.json")}) + "\n")
    return pd.Timestamp("2100-01-01")


def mask_targets(df: pd.DataFrame, end_col: str, target_cols: list[str], open_holdout: bool) -> pd.DataFrame:
    """Đặt target = NaN cho các dòng có cửa sổ kết thúc sau ngày cho phép."""
    last_ok = check(open_holdout)
    df = df.copy()
    bad = df[end_col] > last_ok
    df.loc[bad, target_cols] = float("nan")
    return df
