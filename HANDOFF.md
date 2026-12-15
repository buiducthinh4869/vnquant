# HANDOFF (v6, 15/12/2026)

Đang làm docs/PLAN_v6.md (v5 giai đoạn 4–6 + Stock atlas trên trang cá nhân D:\buiducthinh4869.github.io).

Đã xong:
- PLAN_v6.md chép nguyên văn.
- Q4: tests/test_timing_real.py tìm ra rò rỉ ở nhóm cơ bản (TTM và trễ 4 quý dùng quý cũ có known_date muộn hơn). Đã sửa vnq/features.py (fs_pit_events) và vnq/model/value.py (che quý chưa biết). Số cũ lưu ở results/v5/pre_q4/.

Đang chạy lại pipeline (venv):
  .venv\Scripts\python.exe -X utf8 -m vnq features --freq month,week,wm
  .venv\Scripts\python.exe -X utf8 -m vnq model prep
  .venv\Scripts\python.exe -X utf8 -m vnq model fm
  .venv\Scripts\python.exe -X utf8 -m vnq model blockA ; ... blockB --hz month,quarter,year ; ... bayes
  .venv\Scripts\python.exe -X utf8 -m vnq.v5.diag --no-log
  .venv\Scripts\python.exe -X utf8 -m vnq publish
Sau đó: so IC với results/v5/pre_q4 (dừng trước push nếu lệch > 0,02).
