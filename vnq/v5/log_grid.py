"""Q2 (PLAN_v6): ghi lưới cấu hình khối B của v3 vào results/experiments.jsonl (stage v3_blockB_grid).

Mỗi dòng của results/v3/blockB_grid_{week,month,quarter,year}.csv là một cấu hình đã thử trên đoạn
kiểm định ở v3 nên tính vào tổng số lần thử của DSR. Chạy một lần; lần sau không ghi lại.
"""
import json

import pandas as pd

from ..config import RESULTS, now_vn


def main():
    path = RESULTS / "experiments.jsonl"
    txt = path.read_text(encoding="utf-8")
    if '"stage": "v3_blockB_grid"' in txt:
        print("đã ghi trước đó, bỏ qua")
        return
    n = 0
    with path.open("a", encoding="utf-8") as f:
        for hz in ("week", "month", "quarter", "year"):
            g = pd.read_csv(RESULTS / "v3" / f"blockB_grid_{hz}.csv")
            for r in g.to_dict("records"):
                rec = {"at": now_vn().isoformat(timespec="seconds"), "stage": "v3_blockB_grid", "trial": True,
                       "logged_late": "v6 Q2", **r}
                f.write(json.dumps(rec, ensure_ascii=False, default=float) + "\n")
                n += 1
    print(f"ghi {n} dòng; tổng {len(path.read_text(encoding='utf-8').splitlines())}")


if __name__ == "__main__":
    main()
