# vnquant: prompt v4. Mục mở đầu "Năm mã cao nhất, năm mã thấp nhất" theo bản mẫu đã duyệt

Bản này thay prompt v4 trước (bản dựa trên hero của Trade atlas, đã bỏ).

Mở session bằng `/model opus`, tại `D:\vnquant`. Thịnh có thể vắng mặt: không chờ trả lời. Việc cần Thịnh quyết thì ghi vào `docs/QUESTIONS_v4.md`, chọn phương án an toàn, rồi làm tiếp.

Bước đầu tiên: chép nguyên văn prompt này vào `docs/PLAN_v4.md`. Nguyên tắc công bố A–I và PLAN_v3 vẫn giữ hiệu lực.

# Bối cảnh

Thịnh đã duyệt nội dung và màu của một bản mẫu: `docs/proto/top5_bottom5.html`. Thịnh chép file này vào repo từ chat ngày 14/12/2026. Nếu file chưa có thì dừng và ghi vào QUESTIONS_v4.md.

Bản mẫu gồm ba hình nối nhau, tất cả dùng dữ liệu thật của fm-0.9:

1. **Hình chính: chùm đường kỳ hạn.**
   - Trục ngang là tầm (hôm nay, 1 tuần, 1 tháng, 1 quý, 1 năm), thang log theo số phiên.
   - Trục dọc là lợi suất vượt thị trường kỳ vọng.
   - Đường đen đậm là thị trường (mốc 0).
   - Mặc định chỉ hiện 5 mã vượt thị trường nhiều nhất và 5 mã kém thị trường nhiều nhất ở tầm đang chọn.
   - Nút **Hiện cả 235 mã** và **Hiện khoảng 80%** chỉ bật khi người đọc bấm.
2. **Ma trận mã × tầm.** Bản đồ nhiệt: nâu cho vượt thị trường, xanh xám cho kém thị trường. Độ đậm theo |giá trị| chia cho max |giá trị| của cả 235 mã ở tầm đó. Mỗi ô ghi số.
3. **Đường kỳ hạn của từng mã.** 10 hình nhỏ, chấm đậm ở tầm đang chọn.

Hai yêu cầu Thịnh nhấn mạnh: **giữ nguyên màu**, và **trang phải có tính động hơn**.

# Màu (giữ nguyên, không đổi)

- 5 mã cao nhất, từ hạng 1 đến hạng 5: `#5a2c12 #7a401d #9a5b2c #b77a4c #cf9b6f`.
- 5 mã thấp nhất, từ mã kém nhất trở lên: `#1d3445 #2e4a5c #4b6675 #6b8796 #93aab6`.
- Nhiệt ma trận: từ `#f4ede4` đến `#5a2c12` cho giá trị dương, từ `#edf1f3` đến `#1d3445` cho giá trị âm, lũy thừa 0,8.
- Các mã khác: `#b9b5ac`. Thị trường: mực `#23272b`. Nền giấy `#faf9f5`.

# Chuyển động (mỗi chuyển động gắn với một thay đổi của dữ liệu)

Bản mẫu đã có:
- Đường của mã mới vào nhóm được vẽ từ "hôm nay" ra "1 năm", nối nhau theo thứ hạng. Mã ở lại thì đường trượt sang vị trí mới.
- Số trong nhãn, ô ma trận và hình nhỏ chạy từ giá trị cũ đến giá trị mới.
- Ô ma trận đổi màu lần lượt theo cột rồi theo hàng.
- Một vòng sóng tỏa ra quanh chấm ở tầm vừa chọn.
- Một dải nhạt đánh dấu tầm đang chọn trên trục ngang.
- Con trỏ dọc đi theo chuột, ghi "khoảng 6 tuần", và nhãn bên phải đọc giá trị tại con trỏ.
- Nút **Chạy qua bốn tầm**: người đọc bấm mới chạy, mỗi tầm 3,5 giây, có thanh tiến độ, bấm lại để dừng.
- Rê chuột vào đường, ô hay hình nhỏ thì cả ba hình cùng làm nổi mã đó và hiện thẻ thu gọn: tên, ngành, sàn, vốn hóa, dự báo bốn tầm, hạng, P(vượt thị trường), P/E, P/B, ROE.

Thêm ở bản thật:
1. **Phát lại các tuần trước.** Nút **Xem các tuần trước** cho thanh trượt theo ngày xếp hạng, dùng `forecasts_month.json` → `past` (các bảng xếp hạng thứ Sáu hằng tuần). Khi kéo, nhóm 5 cao và 5 thấp đổi theo tuần, đường trượt và số chạy.
   - Ghi rõ `past_kind`: frozen là bảng đã đóng băng; rebuilt là dựng lại bằng quy tắc hiện tại, không phải bảng đã công bố.
   - Không có `past` cho tầm khác tháng thì nút chỉ hiện ở tầm tháng.
2. **Thẻ của mã** thêm một dòng thứ hạng 8 tuần gần nhất (sparkline nhỏ), nếu có dữ liệu `past`.
3. **Khi trang tải xong:** vẽ đường tuần tự lần đầu một lần duy nhất. Sau đó không có gì tự chạy.
4. `prefers-reduced-motion`: tắt mọi tween, hình hiện ngay ở trạng thái cuối. Nút Chạy vẫn đổi tầm nhưng không có chuyển cảnh.

# Câu chữ

- Ghi "vượt thị trường nhiều nhất" và "kém thị trường nhiều nhất".
- Không dùng "tốt", "không tốt", "tăng mạnh", "giảm mạnh", vì mô hình dự báo lợi suất so với thị trường, không dự báo giá tăng hay giảm.
- Câu kết luận phía trên hình được sinh từ dữ liệu (như bản mẫu), câu ngắn.
- Tầm tuần thêm một câu: "Ở tầm tuần, chênh lệch giữa các mã rất nhỏ; mô hình gần như không phân biệt được." Cho cả EN.
- Song ngữ đầy đủ theo site/CLAUDE.md. Số EN 1,234.5, VI 1.234,5.
- Test câu chữ hiện có phải qua.

# Các bước

1. **Dữ liệu.** `vnq publish` ghi `site/data/top_bottom.json`, gồm:
   - mỗi mã của universe: s, tên VI/EN, ngành VI/EN, sàn, vốn hóa, P/E, P/B, ROE, m[4], p[4], r[4], lo[4], hi[4];
   - `past` (tối đa 52 tuần): dates, và với mỗi ngày, hạng tầm tháng của từng mã;
   - `model`, `data_date`, `first_session`.

   Dùng mô hình mặc định của `forecasts_v3.json` (`default_model`), có nút chuyển sang mô hình kia. Viết test đối chiếu 30 số với `forecasts_v3.json` và `screener.json`. **Không** đưa giá cổ phiếu vào (docs/legal.md).
2. **Code.** Chuyển bản mẫu thành `site/assets/vnq_top.js` (< 40 KB, bảng TX EN/VI, tooltip bằng `textContent`, vẽ lại khi `langchange`).
   - Đặt làm **mục đầu tiên** của `index.html`, ngay sau dòng trạng thái, thay mục rổ hiện tại. Mục rổ chuyển xuống dưới.
   - Vẽ theo `clientWidth` bằng ResizeObserver, không dùng viewBox cố định. Lý do: ở 390 px bản mẫu bị thu nhỏ nên chữ quá bé.
   - Dưới 600 px:
     - hình chính cao 320 px;
     - nhãn mã bên phải chỉ ghi mã, không ghi số;
     - thẻ thông tin hiện dưới hình khi chạm, không đi theo ngón tay;
     - 10 hình nhỏ chia 2 hàng × 5, như bản mẫu.
3. **Phát lại các tuần trước**, như mục Chuyển động.
4. **QA.**
   - Chụp `scripts/shots.py` ở 1440 px và 375 px, EN và VI, ở bốn tầm.
   - Thêm một ảnh khi đang rê chuột và một ảnh khi bật cả 235 mã.
   - Không lỗi console, không cuộn ngang, file JS < 40 KB.
   - Đo thời gian vẽ khi bật 235 mã. Nếu lâu hơn 50 ms mỗi khung hình thì vẽ 235 đường bằng canvas.

# Dừng lại và ghi QUESTIONS_v4.md

- `past` không có hoặc ít hơn 4 ngày.
- Mô hình mặc định trong `forecasts_v3.json` khác `fm-0.9` (để Thịnh biết hình sẽ khác bản mẫu).
- Bất kỳ việc nào cần push, bật Pages, mở holdout, đổi chân trang pháp lý.

# Kiểm tra cuối

Gọi subagent `reviewer` (định nghĩa trong PLAN_v3), brief:

> Bạn không viết code này. Đọc docs/PLAN_v4.md, docs/proto/top5_bottom5.html, site/assets/vnq_top.js, site/data/top_bottom.json và ảnh trong site/_shots/v4/. Kiểm tra:
> (1) màu đúng như PLAN_v4, đúng thứ tự hạng;
> (2) 20 số trên hình và trong thẻ khớp JSON, JSON khớp forecasts_v3.json;
> (3) chuyển động tắt khi bật reduced-motion, không có gì tự chạy ngoài lần vẽ đầu;
> (4) câu chữ không có từ cấm, không có giá;
> (5) 375 px đọc được, vùng chạm ≥ 44 px, dùng được bằng bàn phím (Tab qua chú giải và ô ma trận mở được thẻ);
> (6) phần phát lại ghi đúng frozen hoặc rebuilt.
>
> Liệt kê vấn đề theo mức nghiêm trọng, kèm file:line và cách sửa.

Sửa các vấn đề nghiêm trọng, ghi kết quả vào PROGRESS.md. Commit trên nhánh `v4`, không push. Báo cáo ngắn ở `docs/REPORT_v4.md`.
