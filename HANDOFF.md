# HANDOFF (v6, 15/12/2026, phiên 3)

Kế hoạch: docs/PLAN_v6.md. Spec atlas: docs/ATLAS_SPEC.md. Trang cá nhân làm ở worktree `D:\pa-stocks` (nhánh `stock-atlas`, đã rebase lên origin/main 82d54d92 có atlas thương mại điện tử; commit WIP chỉ ở máy). `D:\buiducthinh4869.github.io` (main) là của phiên khác: không đụng.

Đã xong:
- vnquant: Q4, Q2 log, IO_MAP bản chốt (code + docs), PREREG, tầng 1 (cổng KHÔNG đạt; docs/TIER1_v5.md), atlas-export + tests/test_atlas_export.py, scripts/qa_atlas.py, QUESTIONS_v6.md, site/ thành trang chuyển hướng + site/CLAUDE.md.
- PERSONAL (D:\pa-stocks): menu Atlases: mục Stocks trỏ stocks.html trên 11 trang (giữ menu hai nhóm của website); stocks.html (nav, primer, About), stocks_core.js, stocks_bar.js (thanh trang), stocks_sect.js (19 màu ngành, đã kiểm), stocks_terms.js, stocks.css.

Đang chạy (subagent, phiên 3): hero (stocks_hero_*), Phần I–II (stocks_p1*/p2*), Phần III–IV (stocks_p3*/p4*), Q2 chạy lại danh mục quý/năm cho DSR, reviewer giai đoạn 4. Nếu mất: xem tệp đã có trong D:\pa-stocks\assets và giao lại theo ATLAS_SPEC.

Còn lại sau khi các phần xong: chạy `python -X utf8 scripts/qa_atlas.py` (system python, server: cd D:\pa-stocks; python -m http.server 8811 --bind 127.0.0.1), sửa lỗi; test vnquant; reviewer code + reviewer ảnh chụp; mục "Stock atlas" trong D:\pa-stocks\CLAUDE.md; cache tag mới; REPORT_v6, PROGRESS; push: stock-atlas → main của trang cá nhân (gộp sạch, chờ Pages, QA trực tiếp), v5 → main vnquant.
