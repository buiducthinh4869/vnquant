"""Lưu phản hồi thô dạng jsonl.gz. Mỗi dòng là một phản hồi (một trang).

Đường dẫn: data/raw/{dataset}/{run}/{key}.jsonl.gz
- run: "backfill_YYYYMMDD" hoặc "daily_YYYYMMDD" (ngày giờ Việt Nam lúc bắt đầu chạy).
- Ghi vào file .part rồi đổi tên khi xong, nên file .jsonl.gz luôn đầy đủ.
- Không bao giờ ghi đè: file đã có thì bỏ qua (đó cũng là cơ chế resume).
"""
from __future__ import annotations

import gzip
import json
import os
import uuid
from pathlib import Path
from typing import Iterable, Iterator

from .config import LOGS, RAW, now_vn


def raw_path(dataset: str, run: str, key: str) -> Path:
    return RAW / dataset / run / f"{key}.jsonl.gz"


def exists(dataset: str, run: str, key: str) -> bool:
    return raw_path(dataset, run, key).exists()


def write(dataset: str, run: str, key: str, records: Iterable[dict]) -> int:
    """Ghi nguyên tử. Trả số dòng. Ném FileExistsError nếu file đã có."""
    p = raw_path(dataset, run, key)
    if p.exists():
        raise FileExistsError(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.part")  # riêng mỗi tiến trình
    n = 0
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    try:
        os.link(tmp, p)   # tạo tên đích; báo FileExistsError nếu đã có (không bao giờ ghi đè)
    finally:
        os.remove(tmp)
    return n


def read(path: Path) -> Iterator[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def runs(dataset: str) -> list[str]:
    d = RAW / dataset
    return sorted(x.name for x in d.iterdir() if x.is_dir()) if d.exists() else []


def files(dataset: str, run: str | None = None) -> list[Path]:
    base = RAW / dataset
    if not base.exists():
        return []
    pat = f"{run}/*.jsonl.gz" if run else "*/*.jsonl.gz"
    return sorted(base.glob(pat))


def log_line(name: str, row: dict):
    LOGS.mkdir(parents=True, exist_ok=True)
    row = {"ts": now_vn().isoformat(timespec="seconds"), **row}
    with (LOGS / f"{name}.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
