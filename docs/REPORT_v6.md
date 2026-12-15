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
- Test vnquant: 152 passed (gồm test_atlas_export, test_wording kiểm trang atlas).
- `scripts/qa_atlas.py` trên máy: 86 kiểm tra, 0 lỗi (1440 và 375 px, EN và VI, full, lite, flat, giảm chuyển động, không lỗi console, không cuộn ngang, mỗi JS dưới 40 KB, lần tải đầu dưới 3 MB, bàn phím ghim được mã; các atlas khác vẫn chạy và menu trỏ stocks.html). Ảnh: `report/shots/atlas/`.
- Trực tiếp (https://buiducthinh4869.github.io, commit 1ef72e09): 62 kiểm tra (chế độ nhanh), 0 lỗi, lần đầu.

## Review
Một vòng, phạm vi giới hạn (tệp atlas, atlas_export, tier1 và các con số chính).
- Reviewer code: các điều bắt buộc đạt (không giá, khối lượng hay xếp loại; holdout đóng; không innerHTML; không từ cấm; số cổng tầng 1 và DSR khớp tệp kết quả; giới hạn 4 mã). Đã sửa trước khi push: hash hỏng làm sập trang; khối D không đạt cổng nhưng vẫn tô màu tín hiệu (Phần II, bước 4 của hero); câu quy tắc cổng ghi sai ("hai phần ba" thay vì "một nửa", thiếu các ngưỡng); rò rỉ trình nghe click khi vẽ lại; nhãn quý cú sốc chi phí ("chưa báo cáo" sai với 29/62 mã) và hiện quý tỷ giá; bước 3 của hero thêm phép đếm 2020–2022 (22/35) cạnh 2016–2022; hash giữ mã không tồn tại; cửa sổ holdout của ICC trong atlas_export (chưa rò rỉ, chỉ là kiểm tra sai cửa sổ).
- Reviewer ảnh chụp: "ship with fixes". Đã sửa: Phần IV dùng ước lượng khác Phần I (Phần IV hiện số sau hiệu chỉnh gộp của v3, Phần I số đã hiệu chỉnh trong kỳ; nay Phần IV cũng là số đã hiệu chỉnh, vd FPT quý −3,63% ở cả hai); đường ước lượng cũ phẳng (tách thành hai khung xếp dọc, mỗi khung một trục); nhãn trục chồng nhau ở 375 px và trục quý của cú sốc chi phí; tên đầu vào chưa dịch; thanh ghim trên điện thoại gọn còn một hàng khi chưa ghim.
- Chưa sửa (nhỏ, ghi lại): nhãn cuối hình so sánh hạng chồng nhau; chú giải màu hình phần bù; chữ hình waterfall to; Phần III mặc định ngành của mã ghim có thể trống; nút × lồng trong nút chip; combobox thiếu aria-autocomplete; tòa nhà chưa chọn được bằng phím Enter; khôi phục WebGL chưa tự vẽ lại; dấu "#" của liên kết mục xóa hash trạng thái; số "khoảng hai trăm ba mươi" viết bằng chữ ở lời dẫn; export phụ thuộc ngày chạy (build_live dùng ngày hiện tại); kiểm tra không giá chỉ duyệt ba phần tử đầu mỗi danh sách (dữ liệu hiện sạch theo quét toàn bộ của reviewer).

## QUESTIONS_v6 (đã quyết 15/12/2026, xem cuối tệp đó)
1. Tỷ giá GEM thay NHNN. 2. Số lần thử 170 vượt trần 125: nâng trần hay dừng. 3–5. Các bản đồ chi phí chưa xác minh (DCM, DPM) và các mã bị loại. 6. Teaser research.html. 7. Email cho phép của Vietcap chưa có trong `docs/legal/`. 8. Cửa sổ kết thúc 2022Q3. 9. Nhãn menu. 10. Hero không tô màu cú sốc chi phí. 11. Nền Sharpe đổi sau Q4. 12. Quy ước số 0. 13. Sai lệch tầng 1 so với PREREG.
