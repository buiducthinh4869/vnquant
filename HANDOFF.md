# HANDOFF (v3, 14/12/2026)

Nhánh `v3`. Kế hoạch: docs/PLAN_v3.md. Việc cần Thịnh quyết: docs/QUESTIONS_v3.md.

Đã xong
- Bước 0: trạng thái ghi ở PROGRESS.md; 104 test qua lúc nhận.
- Bước 1: vnq/model/value.py (`python -m vnq model blockA`), results/v3/omega.csv, roe_forecast_eval.csv, blockA_ic.csv, icc_panel.parquet.
- Bước 2: vnq/model/blockB.py (`model blockB --hz ...`, `model blockB-report`), results/v3/blockB_ic.csv.
- Bước 3: vnq/model/bayes.py (`model bayes --hz ...`), results/v3/validation_v3.md, compare_v3.csv, posterior_v1.json, posterior_path.csv. v1.0 thua 0.9 ở mọi tầm (QUESTIONS Q8): web mặc định 0.9.
- Bước 4: ledger hai mô hình (fm-0.9, struct-1.0), các mục (3) (4) (6) (7) (8) (10) có test; lệnh `model v3-live`, `model holdout-v3 --open-holdout` (chưa chạy).

Trạng thái (14/12/2026): v3 đã xong và đã gộp vào main (7253139), push, Pages triển khai thành công.
- Hai vòng review (mô hình, web) và cách sửa: docs/PROGRESS.md. Báo cáo: docs/REPORT_v3.md, ảnh docs/screens/v3/.
- Holdout 2023–11/2026 vẫn đóng. Task Scheduler chưa tạo (run_daily.ps1 đã có `model v3-live` ngày thứ Sáu).

Còn lại (nhỏ, xem cuối PROGRESS.md)
- Vùng chạm < 44 px: thanh trượt tốc độ player, ô chọn ngành, nút EN/VI.
- Nhãn "new" ở rổ đầu tiên; màu struct-1.0 trùng màu nhóm thanh khoản.
- Việc cần Thịnh quyết: docs/QUESTIONS_v3.md (Q1–Q11), nhất là Q8 (v1.0 thua 0.9 theo IC) và Q10 (khi nào mở holdout).
