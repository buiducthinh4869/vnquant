# Câu hỏi v5 cho Thịnh

Mỗi mục: điều chưa rõ, phương án an toàn đã chọn, điều cần Thịnh quyết.

## Giai đoạn 1–2: chẩn đoán và trang

**Q1. Quy tắc nhận định "Tin được đến đâu?".** PLAN_v5 không nói t là t nào, không nói trường hợp t ≥ 2 nhưng 5–9 kỳ độc lập, và không nói t ≤ −1.
- Đã chọn (thận trọng): t là số nhỏ hơn về trị tuyệt đối giữa t Newey–West và t bootstrap khối; t ≥ 2 với 5–9 kỳ độc lập → Tín hiệu yếu; t ≤ −1 với ít nhất 5 kỳ độc lập → Ngược chiều (nhãn mới).
- Hệ quả: fm-0.9 tầm quý là Tín hiệu yếu (t NW 1,97; t bootstrap 2,17 sẽ cho Có tín hiệu).
- Cần quyết: giữ quy tắc này, hay dùng một t cố định.

**Q2. Đếm số lần thử.** experiments.jsonl có 97 dòng (76 cấu hình, 3 quy tắc danh mục, 18 chẩn đoán v5). Lưới cấu hình khối B của v3 (results/v3/blockB_grid_*.csv) chưa được ghi.
- Nếu tính lưới này, tổng vượt 100, chạm điều kiện dừng của PLAN_v5. Đã chọn: không ghi bổ sung, nêu ở đây.
- DSR tầm quý và năm không tính lại được vì danh mục N = 10 của hai tầm chưa ghi trong experiments.jsonl; cần chạy lại backtest.
- vnq/model/report.py đếm `len(_experiments())`, nên final_config.json sẽ ghi 97 nếu chạy lại.
- Cần quyết: có tính lưới khối B vào DSR không; có chạy lại backtest quý, năm để tính DSR không.

**Q3. Không đổi cấu hình theo kết quả chẩn đoán.** Bỏ nhóm thanh khoản, quy mô, rủi ro làm IC 2020–2022 tăng ở mọi tầm. Đây là quan sát trên chính đoạn kiểm định, và còn lẫn hiệu ứng tiên nghiệm (tiên nghiệm phụ thuộc tập tín hiệu). Đã chọn: không đổi cấu hình. Mọi thay đổi để giai đoạn sau, theo quy tắc sửa mô hình.

**Q4. struct-1.0 năm 2015.** IC tầm quý 0,31 năm 2015 đến từ khối B (BETA, REV, ROOM, MOM), không từ λ hay hậu nghiệm. Có thể do thiên lệch sống sót (130–176 mã) hoặc thời điểm trong features.py. Đã chọn: ghi trong DIAG_v5, chưa kiểm features.py. Cần quyết: có kiểm features.py cho năm 2015 không.

**Q5. Hiệu chỉnh trên trang.** Hình mở đầu mặc định hiện ước lượng nhân b_within (2020–2022, trong ngày), có nút chuyển sang ước lượng thô. b_within tầm năm 0,33 dựa trên khoảng 2 kỳ độc lập. Đã chọn: dùng như PLAN_v5 yêu cầu, ghi rõ trên trang. Ngoài ra, giá trị trên trang của fm-0.9 vốn đã nhân hệ số gộp của forecasts_{hz}.json, nên hệ số áp lên trang là b_within / hệ số gộp.

**Q6. Trục đứng ±5% của hình hiệu chỉnh mười nhóm.** Tầm tháng vừa ±5%. Tầm quý và năm có giá trị ngoài ±5% (năm: −15% đến +13%). Đã chọn: ±5% khi đủ chỗ, nới ra bội số 5% gần nhất khi không đủ, ghi trong chú thích.

**Q7. Hình phân tán ở mục "Mô hình đã sai thế nào?".** PLAN_v5 nói biểu đồ mười nhóm "thay scatter". Đã chọn: bỏ bản nhỏ của hình phân tán ở màn mở đầu, thêm hình mười nhóm vào phần (2); giữ hình phân tán đầy đủ ở mục sai số vì nó có phần phân rã sai số theo tháng. Cần quyết: có bỏ hẳn hình phân tán không.

**Q8. Dòng "bản thử trước ra mắt" (Test version).** meta.json có status "dev", nên dòng trạng thái vẫn ghi "(bản thử trước ra mắt)" trên mọi trang, kể cả stock.html và sector.html. Đã chọn: giữ nguyên theo PLAN_v5. Bỏ khi status đổi sang bản chính thức.

**Q9. P(vượt) trên trang mã.** Mục #top đã thay P(vượt) bằng tỷ lệ vượt thực tế của nhóm hạng. Thẻ hai mô hình trên stock.html (vnq_stock3.js) vẫn có cột P(vượt) từ forecasts_v3.json. Đã chọn: giữ, vì PLAN_v5 nói về hình mở đầu và bảng bên phải. Câu nhận định mới ở đầu trang mã dùng tỷ lệ vượt thực tế. Cần quyết: có thay cả cột này không.
