# HANDOFF (v5, 15/12/2026)

Nhánh `v5`, chưa push. Dùng `.venv\Scripts\python.exe` (python hệ thống 3.14 lỗi khi đọc parquet). Không dùng `python -` trong Git Bash.

## Đã xong
- Giai đoạn 0 (a2dc382): INVENTORY_v5.md.
- Giai đoạn 1 (24aa9bf): `python -m vnq.v5.diag --no-log` → results/v5/diag_*.csv, docs/DIAG_v5.md. Reviewer giai đoạn 1 đang chạy; sửa các lỗi nghiêm trọng nó nêu.

## Đang làm: giai đoạn 2 (trang)
- Đã có: vnq/publish_v5.py (scoreboard.json, diag.json), nối vào vnq/publish.py (`python -m vnq publish --v5-only`), publish_v4.HZS bỏ tuần, test_no_week_horizon_v5.
- vnq_top.js đang chuyển sang 3 tầm (K3, HZN, hl(k) = "hz"+(k+1)); panel() chuyển sang VQ.TB.panel trong file mới site/assets/vnq_top_panel.js (bản cũ ở scratchpad old_panel.js). Cần thêm khóa TX: calOn, calOff, estc, takec, v_signal, v_weak, v_none, calNote, rawNote; sửa pbeat, play.
- Còn: bảng "Tin được đến đâu?", thẻ mô hình làm gì, waterfall, bản đồ thất bại, hiệu chỉnh 10 nhóm, Bayes; bỏ #dots; dời #learn/#trust vào Phương pháp; so sánh (hash); sector.html; câu nhận định stock.html; shots.py; pytest; reviewer.

## Giai đoạn 3
- fetch_note chạy nền (log data/logs/v5_fetch_note.txt) → `python -m vnq.v5.fetch_note --coverage`.
- Viết DATA_v5.md, IO_MAP_v5.md, QUESTIONS_v5.md, data/raw/v5/SOURCES.md. Rồi DỪNG, báo cáo.
