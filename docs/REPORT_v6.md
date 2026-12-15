# Báo cáo v6: tầng 1 khối D và Stock atlas trên trang cá nhân

Ngày: 15/12/2026. Kế hoạch: `docs/PLAN_v6.md`. Câu hỏi còn mở: `docs/QUESTIONS_v6.md`.

## Đường dẫn
- Trang: https://buiducthinh4869.github.io/stocks.html (mục "Stocks / Chứng khoán" trong menu Atlases, nhóm "Markets & prices").
- Các trang cũ của vnquant (`/vnquant/`, `stock.html?s=`, `sector.html`, `methods.html`) chuyển hướng về trang mới.

## Phần A: tầng 1 khối D (giai đoạn 4)
Câu hỏi: nếu đã biết giá hàng hóa đầu vào và tỷ giá đến quý q, có đoán được biên lợi nhuận gộp quý đó tăng hay giảm trước khi báo cáo ra không?

Trả lời: **không đủ để dùng.** Cổng đăng ký trước không đạt, nên không làm giai đoạn 5 (tầng 2). Trên trang, mọi kết quả khối D ghi "thăm dò" và không vào xếp hạng.
- Xếp hạng doanh nghiệp theo mức thay đổi biên: tương quan hạng 0,209 (t 5,04), đạt ngưỡng. Phần lớn đến từ việc biên lợi nhuận quay về mức cùng quý năm trước, không từ cú sốc chi phí. Riêng cú sốc chi phí chỉ cho 0,06 (t 1,4).
- Đoán đúng chiều tăng hay giảm: 50,7% (90%: 46,4–54,9%), không đạt ngưỡng 55%. Nếu bỏ 64 dự báo bằng 0 thì là 55,0%, nhưng quy ước đó không đăng ký trước nên không dùng (QUESTIONS_v6 mục 12).
- 7/9 ngành có tương quan dương.

Theo ngành, nói thường (59 mã, 2019Q1–2022Q3; chi tiết `docs/TIER1_v5.md`):
- **Điện, thép, thủy sản, nhựa**: thứ hạng khá nhất (0,20–0,34), nhưng đoán chiều chỉ khoảng một nửa, trừ nhựa (70%).
- **Thực phẩm, dệt may**: thứ hạng dương yếu (0,16–0,19), đoán chiều dưới một nửa.
- **Xi măng**: gần như không có tín hiệu (0,08).
- **Hóa chất, phân bón**: thứ hạng âm. Ở đây giá bán (urê, DAP) đi cùng giá đầu vào, nên cú sốc chi phí không ép được biên lợi nhuận. Mô hình hiện không có giá đầu ra.
- Ở hầu hết ngành, biên lợi nhuận gộp hầu như không đổi theo cú sốc chi phí đo được (π gần 1). Mỗi ngành chỉ 3–12 mã, nên kết quả từng ngành nhiễu.

DSR (Q2, nền sau sửa Q4, 170 lần thử thật): tháng 0,927; quý 0,862; năm 0,887. Tầm năm chỉ dựa trên khoảng 2 kỳ độc lập.

## Phần B: Stock atlas
- `vnq atlas-export` ghi `data/stocks/` của trang cá nhân. Đạt cả 4 kiểm tra (không giá, không xếp loại Vietcap, holdout đóng, số khớp). Lần tải đầu 1,29 MB.
- `stocks.html`: hero 3D "Thành phố thị trường" (ba mức hiển thị full, lite, flat; mất WebGL có nút thử lại), thanh ghim mã, các Phần I–IV, Giới thiệu. Menu đồng bộ với các atlas khác.
- vnquant: `site/*.html` thành trang chuyển hướng; `site/CLAUDE.md` ghi chỗ mới. PERSONAL/CLAUDE.md có mục "Stock atlas"; mục "Content facts" không đổi.

## Kiểm tra
QA_PLACEHOLDER

## Review
REVIEW_PLACEHOLDER

## Còn lại trong QUESTIONS_v6
1. Tỷ giá GEM thay NHNN. 2. Số lần thử 170 vượt trần 125: nâng trần hay dừng. 3–5. Các bản đồ chi phí chưa xác minh (DCM, DPM) và các mã bị loại. 6. Teaser research.html. 7. Email cho phép của Vietcap chưa có trong `docs/legal/`. 8. Cửa sổ kết thúc 2022Q3. 9. Nhãn menu. 10. Hero không tô màu cú sốc chi phí. 11. Nền Sharpe đổi sau Q4. 12. Quy ước số 0. 13. Sai lệch tầng 1 so với PREREG.
