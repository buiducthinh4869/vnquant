"""python -m vnq <lệnh>. Xem `python -m vnq -h`."""
from __future__ import annotations

import argparse
import sys


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="vnq")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("backfill", help="tải lịch sử, có resume")
    b.add_argument("--run", required=True, help="tên lần chạy, ví dụ backfill_20261204")
    b.add_argument("--symbols", help="danh sách mã, cách nhau bằng dấu phẩy")
    b.add_argument("--pilot", action="store_true", help="20 mã thử: VN30 + 5 UPCOM ít thanh khoản + 5 DELISTED")
    b.add_argument("--datasets", help="mặc định: tất cả")

    n = sub.add_parser("normalize", help="thô -> parquet")
    n.add_argument("--datasets", help="mặc định: tất cả")

    sub.add_parser("db", help="tạo lại view DuckDB")
    q = sub.add_parser("qa", help="sinh data/logs/qa_YYYYMMDD.md")
    q.add_argument("--symbols")

    d = sub.add_parser("daily", help="chụp dữ liệu hằng ngày")
    d.add_argument("--no-fs", action="store_true", help="bỏ tải báo cáo tài chính")
    t = sub.add_parser("timing", help="đo giờ price-history có phiên mới")
    t.add_argument("--symbols", default="HPG,FPT,VNM")

    for name in ("features", "model", "publish", "cycle", "form-baskets", "rank-weekly", "score", "atlas-export"):
        sub.add_parser(name, add_help=False)

    a, rest = p.parse_known_args(argv)
    a.rest = rest
    split = (lambda s: [x.strip() for x in s.split(",") if x.strip()] if s else None)

    if a.cmd == "backfill":
        from .fetch import backfill
        backfill(a.run, split(a.symbols), a.pilot, split(a.datasets))
    elif a.cmd == "normalize":
        from .normalize import normalize_all
        normalize_all(split(a.datasets))
    elif a.cmd == "db":
        from .db import build_views
        build_views()
    elif a.cmd == "qa":
        from .qa import run_qa
        print(run_qa(split(a.symbols)))
    elif a.cmd == "daily":
        from .daily import run_daily
        run_daily(with_fs=not a.no_fs)
    elif a.cmd == "timing":
        from .daily import probe_timing
        probe_timing(split(a.symbols))
    elif a.cmd == "features":
        from .features import cli
        cli(a.rest)
    elif a.cmd == "model":
        from .model.cli import cli
        cli(a.rest)
    elif a.cmd == "publish":
        from .publish import cli
        cli(a.rest)
    elif a.cmd == "cycle":
        from .cycle import cli
        cli(a.rest)
    elif a.cmd == "atlas-export":
        from .atlas_export import cli
        cli(a.rest)
    elif a.cmd in ("form-baskets", "rank-weekly", "score"):
        from .ledger import cli
        cli(a.cmd, a.rest)


if __name__ == "__main__":
    main()
