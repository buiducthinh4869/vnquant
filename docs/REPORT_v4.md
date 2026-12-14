# Báo cáo v4 (14/12/2026)

Mục mở đầu mới: năm mã mô hình kỳ vọng vượt thị trường nhiều nhất và năm mã kém thị trường nhiều nhất ở tầm đang chọn, theo bản mẫu đã duyệt, giữ nguyên màu.

Đã làm
- `top_bottom.json` từ `vnq publish` (mặc định fm-0.9, có nút chuyển sang struct-1.0); test đối chiếu 30 số.
- `vnq_top.js`: chùm đường kỳ hạn, ma trận mã × tầm, 10 hình nhỏ; số chạy, đường mới vẽ từ hôm nay ra, vòng sóng, dải tầm, con trỏ đọc giá trị, nút Chạy qua bốn tầm, thanh trượt phát lại các kỳ trước, thẻ mã có dòng hạng 8 cuối tháng gần nhất. Không gì tự chạy ngoài lần vẽ đầu; lần vẽ đầu bắt đầu khi mục vào màn hình (ở 1440×900 mục nằm ngay dưới mép màn hình). Reduced-motion: không tween.
- Song ngữ; số EN 1,234.5, VI 1.234,5; không từ cấm, không giá.
- QA và review độc lập: PROGRESS.md; ảnh ở docs/screens/v4/.

Khác với PLAN_v4
- Dữ liệu quá khứ là bảng cuối tháng dựng lại, không phải bảng thứ Sáu hằng tuần, nên nút ghi "Xem các kỳ trước". Khi có bảng tuần đóng băng, trang tự đổi nhãn sang frozen.
- Mục `#dots` giữ ở dưới, không đánh số lại.

Cần Thịnh quyết: docs/QUESTIONS_v4.md (Q4, Q5, Q7).
