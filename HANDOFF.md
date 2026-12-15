# HANDOFF (v6, 15/12/2026, tạm dừng theo yêu cầu của Thịnh)

Kế hoạch: docs/PLAN_v6.md. Trang cá nhân (PERSONAL) = D:\buiducthinh4869.github.io, nhánh `stock-atlas` (chưa commit).

Đã xong (vnquant, nhánh v5):
- Q4: rò rỉ ở số cơ bản TTM / trễ 4 quý đã sửa (vnq/features.py fs_pit_events, vnq/model/value.py); tests/test_timing_real.py. Đã chạy lại features, lambdas, struct-1.0, diag, publish. IC fm-0.9 đổi < 0,02; struct-1.0 đổi tới 0,03; nhận định không đổi. Thịnh cho làm tiếp và push (15/12).
- Q2: lưới khối B v3 ghi vào experiments.jsonl (vnq/v5/log_grid.py): 169 lần thử; tầng 1 thêm 1 = 170.
- IO_MAP bản chốt: vnq/v5/iomap.py (chưa viết vào docs/IO_MAP_v5.md mục "Bản chốt"). PREREG_v5.md. Tỷ giá: World Bank GEM (sbv.gov.vn trả 403).
- Giai đoạn 4 (tầng 1): vnq/v5/tier1.py, results/v5/tier1_*. Cổng KHÔNG đạt (tương quan hạng 0,21 t 5,0 đạt; đúng chiều 50,7% < 55% không đạt; 7/9 ngành dương). Không làm giai đoạn 5.
- atlas-export: vnq/atlas_export.py, `python -m vnq atlas-export --dest D:/buiducthinh4869.github.io/data/stocks [--skip-publish]`; 4 kiểm tra qua; đã chép.

Đã xong (PERSONAL, chưa commit): stocks.html (khung, vùng đánh dấu cho từng phần), assets/stocks_core.js (window.SA), assets/stocks.css; tệp giữ chỗ stocks_sect.js, stocks_bar.js, stocks_terms.js. Spec cho các phần: D:\vnquant\docs\ATLAS_SPEC.md. KHÔNG đụng assets/ecom_*.js (chưa theo dõi, của việc khác).

Còn lại:
- Docs: TIER1_v5.md, IO_MAP_v5.md mục Bản chốt, QUESTIONS_v6.md (tỷ giá GEM thay NHNN; tổng lần thử 169 > 125; DCM chưa xác minh khí; TIS, POM, NPK bị loại; teaser research.html), DIAG_v5 số mới, REPORT_v6, PROGRESS.
- Reviewer giai đoạn 4.
- Stock atlas: hero 3D (phần A), Phần I–II (B), Phần III–IV (C) theo ATLAS_SPEC.md (Thịnh đã đồng ý chạy song song bằng subagent coder; lần giao bị dừng, chưa giao); màu ngành (stocks_sect.js, kiểm bằng script palette của skill dataviz), thanh trang, primer, About, menu Atlases 5 mục trên mọi trang, scripts/qa_atlas.py, hai reviewer, CLAUDE.md của PERSONAL, chuyển hướng site/ của vnquant, push.
- Máy chủ thử: cd D:\buiducthinh4869.github.io; python -m http.server 8811 --bind 127.0.0.1
