# Câu hỏi v4 (14/12/2026)

Mỗi câu ghi phương án đã chọn để làm tiếp. Thịnh đổi được bằng một dòng.

Kiểm tra điều kiện dừng của PLAN_v4:
- `docs/proto/top5_bottom5.html` có (chép từ chat 14/12/2026). Không dừng.
- `past` có 52 ngày (≥ 4). Ngày cuối (03/12/2026) trùng `data_date` nên bị bỏ: còn 51 ngày cuối tháng. Không dừng.
- `default_model` trong `forecasts_v3.json` là `fm-0.9`, đúng mô hình của bản mẫu. Không dừng.
- Không push, không bật Pages, không mở holdout, không đổi chân trang pháp lý.

## Q1. Các bảng xếp hạng trước là theo tháng, không theo tuần
PLAN_v4 viết "các bảng xếp hạng thứ Sáu hằng tuần". Dữ liệu hiện có (`forecasts_month.json` → `past`) là các ngày cuối tháng 09/2022–11/2026 (51 ngày sau khi bỏ ngày trùng hôm nay), `past_kind` = rebuilt; `ledger/frozen/` chưa có bảng tuần nào.
Đã chọn: nút ghi "Xem các kỳ trước" / "Past rankings" (không ghi "tuần"); câu dưới thanh trượt ghi rõ bảng dựng lại bằng quy tắc hiện tại, không phải bảng đã công bố. Khi `publish.py` chuyển `past_kind` sang frozen (từ hai bảng tuần đóng băng trở lên), trang tự ghi "Bảng đã đóng băng vào ngày đó" mà không cần sửa code. Dòng thứ hạng trong thẻ là 8 kỳ gần nhất, không phải 8 tuần.

## Q2. Hạng trong quá khứ tính trên universe hiện tại
`past.symbols` là 235 mã của universe hôm nay; ở mỗi ngày cũ chỉ những mã có ước lượng mới được xếp (180–235 mã). Hạng cũ vì vậy là hạng trong nhóm mã còn trong universe hôm nay, không phải hạng trong universe của ngày đó. Câu kết luận ghi "trong N mã"; câu dưới thanh trượt ghi "trong các mã có trong danh sách hôm nay".
Đã chọn: giữ như vậy. Muốn đúng universe từng ngày thì `publish.py` phải xuất thêm mã đã rời universe.

## Q3. top_bottom.json có thêm ước lượng tầm tháng trong quá khứ
PLAN_v4 chỉ yêu cầu hạng. Để số chạy và đường trượt khi kéo thanh trượt, `past.m` giữ thêm ước lượng tầm tháng (%, đã suy ra, không phải giá). File 224 KB.

## Q4. Màu khi mô hình chưa qua phép thử
site/CLAUDE.md: kết quả chưa qua phép thử vẽ màu xám. PLAN_v4: giữ nguyên màu. Ở fm-0.9 tầm tuần và mọi tầm của struct-1.0, cổng lớp 2 chưa qua.
Đã chọn: giữ màu PLAN_v4 (Thịnh yêu cầu rõ), và thêm câu ngay dưới câu kết luận: tầm tuần dùng câu PLAN_v4; các tầm khác chưa qua phép thử ghi "Ở tầm này mô hình chưa qua phép thử: chưa thấy khác biệt rõ." Nếu muốn theo quy tắc xám, đổi `UPS`/`DNS` thành xám khi `gate` sai (một dòng trong `build()`).

## Q5. Vị trí mục mới
Mục mới (`#top`, không đánh số, tiêu đề "Năm mã vượt thị trường nhiều nhất, năm mã kém thị trường nhiều nhất") đặt ngay sau dòng trạng thái, trước thanh dính và mục 1 (`#dots`). Trong repo hiện tại mục đầu tiên là `#dots` (12 mã cao, thấp mỗi tầm), không phải mục rổ; mục rổ `#baskets` vốn đã ở dưới. Không đánh số lại các mục để không làm hỏng các câu "mục 3", "mục 6" trên trang.
Câu hỏi: có bỏ `#dots` vì trùng nội dung không? Hiện giữ.

## Q6. Phiên bắt đầu tính lợi suất
`first_session` = ngày làm việc kế tiếp sau `data_date` (04/12/2026), không biết lịch nghỉ lễ. Nếu có lịch phiên trong `data/`, nên lấy từ đó.

## Q7. Vùng chạm trên máy tính
Nút trong mục mới cao 40 px khi dùng chuột (theo site/CLAUDE.md: 40 px, 44 px trên màn hình cảm ứng) và 44 px dưới 600 px hoặc trên màn hình cảm ứng. Dòng ma trận cao 24 px và ô chú giải 25 px khi dùng chuột (reviewer ghi là dưới mức 40 px của site); 44 px trên cảm ứng và dưới 600 px. Giữ để ma trận gọn; mỗi mã còn mở được từ đường, chú giải và hình nhỏ. Muốn 40 px thì đổi `rh` trong `drawHeat`.

## Q8. Công bố
Nhánh `v4` chưa push (PLAN_v4). Làm trong môi trường đám mây không ghi được vào repo GitHub; thay đổi được giao dưới dạng gói git (`v4.bundle`) và bản vá. Thịnh áp vào `D:\vnquant`, chạy `python -m vnq publish` (hoặc `--top-only`), xem lại rồi tự gộp và push.
