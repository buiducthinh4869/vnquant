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

## Giai đoạn 3 (khối D)

**Q10. Độ phủ khối D.** BCTC quý và thuyết minh chi phí theo yếu tố chỉ có từ 2018. Vì σ năm 2018 công bố khoảng tháng 3/2019, tầng 1 chỉ có khoảng 15 quý trước holdout (2019Q2–2022Q4), dưới 50% khoảng 2010–2026 mà PLAN_v5 hỏi. Theo mã, σ năm có ở 76–82% báo cáo; σ quý chỉ 35–46% và lẫn số lũy kế với số từng quý. Đã chọn: dừng ở đây như PLAN_v5 yêu cầu; đề xuất chỉ dùng σ năm (bản đã công bố gần nhất) và chỉ ước lượng tầng 1 trên 2019Q2–2022Q4. Cần quyết: có chấp nhận cửa sổ 15 quý không. Nếu không, khối D không đủ dữ liệu để làm ở v5.

**Q11. Nguồn ngoài.**
- World Bank Pink Sheet: CC BY 4.0, tháng, không có bản lưu theo ngày công bố. Đề xuất dùng giá tháng m từ ngày 10 tháng m+1. Cần quyết: đồng ý dùng.
- Cục Thống kê (nso.gov.vn): có lịch công bố từ nay, chưa kiểm lịch 2019–2022; số tháng bị sửa và không có vintage; chân trang ghi bản quyền thuộc Cục Thống kê và yêu cầu ghi nguồn. Đã chọn: dừng nguồn này. Cần quyết: có dùng không; nếu dùng thì có chấp nhận việc đọc tay số công bố lần đầu từ các báo cáo tháng không.
- NHNN (sbv.gov.vn): tỷ giá trung tâm hằng ngày từ 2016, lãi suất, tín dụng; không thấy điều khoản dùng lại. Đã chọn: dừng. Cần quyết: có dùng tỷ giá trung tâm không.
- Giá trong nước (thép, xi măng, lợn hơi, urê): chưa tìm được chuỗi công khai có ngày công bố. Đã chọn: dừng. Hệ quả: thép và xi măng không có giá đầu ra; chỉ đo được phía chi phí.
- Kế hoạch lợi nhuận ĐHĐCĐ: không có trong dữ liệu Vietcap hiện có (events chỉ có cổ tức, phát hành); nghị quyết trên HOSE, HNX dạng PDF, chưa đọc được điều khoản. Đã chọn: dừng (mốc phụ).

**Q12. Bảng ánh xạ docs/IO_MAP_v5.md (đăng ký trước).** Cần Thịnh duyệt:
- danh sách mã từng ngành, gồm phần bổ sung tay, vì ICB4 chỉ có cho 349 trên 614 mã phi tài chính;
- hàng hóa đại diện cho đầu vào không có giá: dầu thô cho hạt nhựa và xơ polyester, than Úc cho than luyện cốc;
- trọng số w_{s,m};
- dấu kỳ vọng. Riêng ngành điện ghi dấu 0 hoặc − cho giá nhiên liệu, vì hợp đồng với EVN chuyển phần lớn chi phí; cần chọn một dấu.

Chưa nhìn lợi suất hay kết quả kinh doanh nào theo các chỉ báo này.

**Q13. Cổng tầng 1.** PLAN_v5 đề xuất, gộp các ngành:
- tương quan hạng của ΔGM dự báo với ΔGM thật ≥ 0,15, t ≥ 2, phân cụm theo quý;
- tỷ lệ đúng chiều ΔGM ≥ 55%;
- ít nhất một nửa số ngành có dấu dương.

Với 15 quý, t phân cụm theo quý có ít bậc tự do. Đề xuất giữ nguyên cổng, thêm hai điều:
- t tính bằng sai số chuẩn phân cụm theo quý, có hiệu chỉnh mẫu nhỏ (t phân phối với 14 bậc tự do);
- mốc so sánh "cùng quý năm trước" cho ΔGM là 0, nên tỷ lệ đúng chiều cần vượt 50% với khoảng tin cậy.

Cần quyết: giữ hay sửa cổng.

**Q14. Số lần thử.** Đang có 97 trên ngưỡng 100. Giai đoạn 4–5 có ít nhất 3 phép so sánh lồng nhau và 5 biến thể (a)–(e), nên sẽ vượt 100. Cần quyết: nâng ngưỡng (DSR vẫn tính với tổng số thử), hay bớt biến thể.
