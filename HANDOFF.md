# HANDOFF (v3, 14/12/2026)

Nhánh `v3`. Kế hoạch: docs/PLAN_v3.md. Việc cần Thịnh quyết: docs/QUESTIONS_v3.md.

Đã xong
- Bước 0: trạng thái ghi ở PROGRESS.md; 104 test qua lúc nhận.
- Bước 1: vnq/model/value.py (`python -m vnq model blockA`), results/v3/omega.csv, roe_forecast_eval.csv, blockA_ic.csv, icc_panel.parquet.
- Bước 2: vnq/model/blockB.py (`model blockB --hz ...`, `model blockB-report`), results/v3/blockB_ic.csv.
- Bước 3: vnq/model/bayes.py (`model bayes --hz ...`), results/v3/validation_v3.md, compare_v3.csv, posterior_v1.json, posterior_path.csv. v1.0 thua 0.9 ở mọi tầm (QUESTIONS Q8): web mặc định 0.9.
- Bước 4: ledger hai mô hình (fm-0.9, struct-1.0), các mục (3) (4) (6) (7) (8) (10) có test; lệnh `model v3-live`, `model holdout-v3 --open-holdout` (chưa chạy).

Còn lại
- Reviewer mô hình (brief trong PLAN_v3).
- Bước 5 web: site/, stock.html, JSON mới qua `python -m vnq publish`; shots; reviewer web.
- docs/REPORT_v3.md, docs/screens/v3/.
- Sau review kỹ: Thịnh cho phép gộp vào main và push.

Lệnh làm tiếp
- `python -m vnq model bayes --hz week` (nếu chưa có dòng week trong results/v3/compare_v3.csv)
- `python -m vnq publish` rồi `cd site; python -m http.server 8765`
