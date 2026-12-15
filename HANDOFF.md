# HANDOFF (v5, 15/12/2026)

Nhánh v5, chưa push. Đã xong giai đoạn 0–3 theo docs/PLAN_v5.md; DỪNG chờ Thịnh ("làm tiếp giai đoạn 4").

- Giai đoạn 1: chẩn đoán (docs/DIAG_v5.md, results/v5/diag_*). Chạy lại: `.venv\Scripts\python.exe -X utf8 -m vnq.v5.diag` (hoặc `--post-only`).
- Giai đoạn 2: trang (index, stock, sector). Dữ liệu: `.venv\Scripts\python.exe -X utf8 -m vnq publish --v5-only`. Kiểm: `cd site; python -m http.server 8765`, rồi `python scripts/shots.py http://127.0.0.1:8765/index.html v5_index [--vi]` (Python hệ thống có playwright; venv không có). Test: `.venv\Scripts\python.exe -m pytest -q tests`.
- Giai đoạn 3: docs/DATA_v5.md, docs/IO_MAP_v5.md (dự thảo đăng ký trước), QUESTIONS_v5 Q10–Q14. NOTE Vietcap: `python -m vnq.v5.fetch_note [--coverage]`. data/raw/v5/SOURCES.md không commit (/data/ bị gitignore).
- Chờ Thịnh: Q1–Q14 trong docs/QUESTIONS_v5.md, nhất là Q10 (khối D chỉ có ~15 quý), Q11 (nguồn), Q12 (duyệt bảng ánh xạ), Q13 (cổng tầng 1), Q14 (số lần thử 97/100).
- Lưu ý: Python 3.14 hệ thống lỗi khi đọc parquet; dùng venv. Không chạy `python -` trong Git Bash.
