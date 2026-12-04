"""Đo giờ price-history có phiên mới: chạy probe_timing lúc 15:30, 17:00, 18:30, 20:00 (giờ VN) hôm nay.
Kết quả: data/logs/timing.jsonl. Mỗi lần 6 request, nhịp 1 giây."""
import sys
import time
from datetime import datetime

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from vnq.config import VN, now_vn  # noqa: E402
from vnq.daily import probe_timing  # noqa: E402

TIMES = ["11:55", "15:30", "17:00", "18:30", "20:00"]
for hm in TIMES:
    h, m = map(int, hm.split(":"))
    target = now_vn().replace(hour=h, minute=m, second=0, microsecond=0)
    wait = (target - now_vn()).total_seconds()
    if wait < -60:
        continue
    if wait > 0:
        time.sleep(wait)
    print(f"--- {hm}", flush=True)
    probe_timing(["HPG", "FPT", "VNM"])
