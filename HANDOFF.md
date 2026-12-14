# HANDOFF (v3, 14/12/2026)

Nhánh `v3`. Kế hoạch: docs/PLAN_v3.md. Việc cần Thịnh quyết: docs/QUESTIONS_v3.md.

Đã xong
- Bước 0: trạng thái ghi ở PROGRESS.md; 104 test qua lúc nhận.
- Bước 1: vnq/model/value.py (`python -m vnq model blockA`), results/v3/omega.csv, roe_forecast_eval.csv, blockA_ic.csv, icc_panel.parquet.
- Bước 2: vnq/model/blockB.py (`model blockB --hz ...`, `model blockB-report`), results/v3/blockB_ic.csv.
- Bước 3: vnq/model/bayes.py (`model bayes --hz ...`), results/v3/validation_v3.md, compare_v3.csv, posterior_v1.json, posterior_path.csv. v1.0 thua 0.9 ở mọi tầm (QUESTIONS Q8): web mặc định 0.9.
- Bước 4: ledger hai mô hình (fm-0.9, struct-1.0), các mục (3) (4) (6) (7) (8) (10) có test; lệnh `model v3-live`, `model holdout-v3 --open-holdout` (chưa chạy).

Còn lại (cập nhật 14/12/2026, sau commit a860237)
- Reviewer mô hình: đã chạy; các mục N1, V1–V4, N2–N4, N10 đã sửa (commit 8d32c04). Ghi kết quả vào PROGRESS.md.
- Bước 5 web: trang chủ v3 và stock.html đã xong, chụp 1440/375 EN/VI không lỗi console, không cuộn ngang. Reviewer web đang chạy (nền).
- Sau reviewer web: sửa mục nghiêm trọng; docs/REPORT_v3.md + docs/screens/v3/; PROGRESS.md.
- Sau review kỹ: gộp v3 vào main và push (Thịnh cho phép).

Lệnh làm tiếp
- `cd site; python -m http.server 8765` (Python hệ thống có Playwright: `python scripts/shots.py http://127.0.0.1:8765/index.html v3idx`)
- `python -m vnq publish` nếu đổi publish_v3.py
- Gộp: `git checkout main; git merge --no-ff v3; git push origin main`
