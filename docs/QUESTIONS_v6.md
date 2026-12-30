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

## Quyết định (15/12/2026)

Thịnh: mục 7 và 9 do anh quyết; các mục kỹ thuật còn lại Claude tự quyết theo lý do dưới đây.

1. **Tỷ giá**: giữ World Bank GEM. Trung bình tháng của tỷ giá thực tế, có giấy phép CC BY, tải lại được tự động; tỷ giá trung tâm NHNN chỉ tải tay và cú sốc chi phí dùng biến động so với cùng kỳ, nên chênh lệch giữa hai nguồn nhỏ so với biến động giá hàng hóa.
2. **Số lần thử**: giữ trần 125 và **dừng mọi lần thử mới trên giai đoạn kiểm định**. DSR dùng tổng thật 170. Lần kiểm tra tiếp theo chỉ là H1 (PREREG_v5) trên holdout khi mở; không tinh chỉnh thêm trước đó.
3. **DCM**: giữ chỉ số khí tự nhiên của Pink Sheet, ghi là chưa xác minh. Cổng đã không đạt nên không đổi kết luận.
4. **DPM**: giữ cơ cấu chi phí từ báo chí, đánh dấu nguồn σ là báo chí trong IO_MAP.
5. **TIS, POM, LAS, BFC, SFG**: không bổ sung bản đồ bây giờ (mỗi lần bổ sung là một lần thử mới, mà mục 2 đã dừng lần thử).
6. **Teaser research.html**: không thêm.
7. **Vietcap**: Thịnh xác nhận được phép phân tích dữ liệu này; không lưu email trong repo và không cần nhắc thêm trên trang. Dòng pháp lý đã duyệt giữ nguyên.
8. **Cửa sổ 2019Q1–2022Q3**: chấp nhận; 2022Q4 thuộc holdout.
9. **Menu**: Thịnh giữ như hiện tại (mục Stocks / Chứng khoán trỏ stocks.html).
10. **Tô màu cú sốc chi phí trong hero**: giữ ẩn khi cổng tầng 1 không đạt.
11. **Nền Sharpe**: không chạy lại 22 lần thử. Phương sai Sharpe giữa các lần thử là đầu vào bậc hai của DSR; DSR cả ba tầm đều trên 0,85 với ba mức số lần thử (22, 76, 170), nên chạy lại không đổi nhận định mà tốn thời gian tính.
12. **Quy ước số 0**: kết quả v5 giữ "không đạt". Từ lần kiểm định sau (đăng ký trước trong PREREG): dự báo bằng 0 không phải dự báo chiều, nên **loại khỏi tỷ lệ đúng chiều và báo cáo riêng số lượng**; nếu quá 10% dự báo bằng 0 thì báo cáo thêm bản tính nửa đúng.
13. **Sai lệch so với PREREG**: chấp nhận, đã ghi trong TIER1_v5. Dấu nhiên liệu bằng 0 cho điện than, khí (IO_MAP mục 8) phải được cài trong mã trước bất kỳ lần chạy nào trên holdout.

## Quyết định 30/12/2026 (sau holdout)
Thịnh đồng ý cả năm đề xuất của docs/HOLDOUT_v6.md: (1) fm-1.0 = fm-0.9 bỏ ILLIQ, SIZE, BETA, giữ nguyên siêu tham số đã khóa; (2) hiệu chỉnh độ tự tin theo cửa sổ lăn; (3) báo kết quả so với cả thị trường theo vốn hóa và bình quân đều; (4) dừng struct-1.0 cho xếp hạng; (5) chạy lại sổ ghi dự báo hằng tuần.
