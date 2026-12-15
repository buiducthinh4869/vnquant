# Câu hỏi cho Thịnh (v6). Mỗi mục đã chọn phương án an toàn và làm tiếp.

1. **Tỷ giá NHNN.** sbv.gov.vn trả 403 với truy cập tự động. Đã dùng USD/VND theo tháng của World Bank GEM (CC BY 4.0). Trang ghi nguồn World Bank. Có cần thay bằng tỷ giá trung tâm NHNN (tải tay) không?
2. **Số lần thử vượt trần 125 (Q14).** Ghi lưới khối B của v3 vào `experiments.jsonl` theo Q2 làm tổng thành 169, thêm tầng 1 là 170, vượt trần 125 trước cả khi chạy phần còn lại. Đã không chạy thêm lần thử nào ngoài tầng 1; DSR dùng tổng thật (170). Anh muốn nâng trần hay giữ và dừng mọi lần thử mới?
3. **Công thức khí cho DCM** (urê theo giá khí) chưa xác minh trong báo cáo thường niên; đang dùng chỉ số khí tự nhiên của Pink Sheet.
4. **DPM**: cơ cấu chi phí lấy từ báo chí vì báo cáo năm thiếu thuyết minh. Đánh dấu `sigma_miss` nếu cần.
5. **TIS, POM, LAS, BFC, SFG bị loại** (xem TIER1_v5). Có muốn bổ sung bản đồ cho NPK ở v6 không (sẽ là lần thử mới)?
6. **Teaser trên research.html**: không thêm (PLAN_v6: không có bài nghiên cứu đi kèm). Anh có muốn một mục ngắn không?
7. **Tệp email cho phép của Vietcap** không có trong `docs/legal/`. Trang ghi "dùng với sự cho phép cho mục đích phi thương mại" theo chân trang đã duyệt.
8. **Cửa sổ tầng 1 kết thúc 2022Q3**, không phải 2022Q4: biết ΔGM 2022Q4 cần báo cáo công bố năm 2023 (holdout).
9. **Menu Atlases.** Một phiên khác đã đổi menu thành hai nhóm có nhãn ("Policy, trade & climate" và "Markets & prices") và đặt sẵn mục "Stocks / Chứng khoán" trong nhóm thứ hai, trỏ `/vnquant/`. Theo yêu cầu đồng bộ với website, tôi giữ cấu trúc và nhãn đó, chỉ đổi liên kết sang `stocks.html` trên mọi trang (thay vì "Stock atlas / Bản đồ cổ phiếu", mục thứ năm như PLAN_v6). Đổi nhãn nếu anh muốn.
10. **Tô màu theo cú sốc chi phí trong hero** không hiện vì tầng 1 không đạt cổng (PLAN_v6 B3).
11. **Nền Sharpe danh mục đổi sau sửa Q4.** Chạy lại danh mục N = 10, M = 20 của tầm tháng cho Sharpe theo kỳ 0,354 (năm hóa 1,23), trong khi dòng ghi ngày 4/12 là 0,291 (1,01). Đã dùng số chạy lại làm nền cho cả ba tầm (stage `valid_port_rerun`, `trial: false`, `basis: post_q4`), còn phương sai Sharpe giữa các lần thử vẫn lấy từ 22 Sharpe ghi trước sửa Q4 (số gần đúng). Có muốn chạy lại cả 22 lần thử danh mục trên nền mới để có phương sai nhất quán không? Việc đó không làm tăng số lần thử.
12. **Quy ước số 0 của tỷ lệ đúng chiều (tầng 1).** 64/777 dự báo bằng 0 đang tính là trượt. Bỏ chúng thì tỷ lệ là 55,0% (cận dưới 0,517) và cổng sẽ đạt; tính nửa đúng thì 54,7% (không đạt). Tôi giữ "không đạt" theo quy ước trong mã lúc chạy, vì đổi sau khi thấy kết quả là chọn sau. Anh quyết định quy ước nào là đúng cho lần sau? Ngoài ra, tương quan hạng đạt chủ yếu nhờ ΔGM_{q−4}, không nhờ cú sốc chi phí (xem TIER1_v5).
13. **Sai lệch tầng 1 so với PREREG**: cửa sổ 2019Q1–2022Q3 thay vì 2019Q2–2022Q4; dấu nhiên liệu bằng 0 cho điện than/khí (IO_MAP mục 8) chưa áp dụng trong mã. Không chạy lại (sẽ là lần thử mới). Chi tiết trong TIER1_v5.
