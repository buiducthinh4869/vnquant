# HANDOFF (v6, 15/12/2026 ~12:10, máy sắp hết pin)

Kế hoạch: docs/PLAN_v6.md. Spec cho các phần atlas: docs/ATLAS_SPEC.md.

QUAN TRỌNG: việc Stock atlas giờ nằm ở worktree riêng `D:\pa-stocks` (nhánh `stock-atlas` của repo trang cá nhân, chưa commit).
Thư mục `D:\buiducthinh4869.github.io` đã trả về nhánh `main`: đó là việc của phiên khác (atlas thương mại điện tử, ecom_*.js, menu Atlases hai nhóm có sẵn mục "Stocks" trỏ `/vnquant/`). Không đụng. Khi phiên kia commit lên main: rebase `stock-atlas` lên main, chỉ đổi href của mục Stocks thành `stocks.html` trên mọi trang.

Đã xong: Q4, Q2 (log lưới), IO_MAP chốt (code), PREREG, tầng 1 (cổng KHÔNG đạt: đúng chiều 50,7% < 55%), atlas-export (4 kiểm tra qua, dữ liệu ở D:\pa-stocks\data\stocks), stocks.html khung, stocks_core.js, stocks.css.
Màu 19 ngành: assets/stocks_sect.js (bảng sáng qua cả 5 kiểm tra trên #faf9f5; bảng tối qua trên #1b1d1f). Script tối ưu: scratchpad pal/ (tạm, có thể mất).

Đang chạy khi tắt máy (sẽ mất, cần giao lại nếu tệp chưa có): 3 subagent coder: A hero (stocks_hero_*.js), B Phần I–II (stocks_p1*/p2*), C Phần III–IV (stocks_p3*/p4*). Kiểm tra tệp nào đã có trong D:\pa-stocks\assets; giao lại phần còn thiếu theo ATLAS_SPEC.md.

Còn lại: stocks_bar.js, stocks_terms.js, PRIMER, ABOUT; docs (TIER1_v5, IO_MAP Bản chốt, QUESTIONS_v6, DIAG_v5, REPORT_v6, PROGRESS); reviewer giai đoạn 4; scripts/qa_atlas.py; hai reviewer; CLAUDE.md trang cá nhân; redirect site/ vnquant; push (stock-atlas → main trang cá nhân; v5 → main vnquant).
Máy chủ thử: cd D:\pa-stocks; python -m http.server 8811 --bind 127.0.0.1

Màu ngành CHƯA ghi vào stocks_sect.js (vẫn là tệp giữ chỗ). Thứ tự = mã ICB2 tăng dần (0500…9500):
- sáng: #693889,#369653,#802d69,#768b17,#47459a,#b96912,#4e7fd0,#8d2f04,#008dc1,#9f5100,#4b62b6,#9f7b00,#005499,#c45d4e,#8070ca,#8d2841,#a363b2,#1f630a,#009983
- tối: #9262b3,#5ab371,#ab5892,#93a843,#6d6fc5,#d78740,#6c9ded,#b95c3a,#37a9de,#cd7b3c,#738de2,#bd9833,#3a7ec5,#e27c6c,#9c8ee8,#b95568,#c081cf,#4c8c3e,#2eaab4
Script tạo tệp: /c/Users/User/AppData/Local/Temp/claude/s/637938904998/scratchpad/pal/mk.py "<sáng>" "<tối>"
