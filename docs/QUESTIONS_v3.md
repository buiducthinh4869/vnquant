# Việc Thịnh cần quyết (v3)

Mỗi mục ghi: tình huống, phương án an toàn đã chọn trong phiên, và điều cần Thịnh quyết.

## Q1. Độ phủ ICC sát ngưỡng dừng 60% (Bước 1)

- Độ phủ ICC trên universe tháng 2020–2022 là 61,0%, vừa trên ngưỡng 60%. Trên các dòng có lợi suất đã thực hiện 2019–2022 là 57–58%.
- Lý do thiếu, trong 12.648 dòng 2020–2022:
  - 4.266 dòng không có nghiệm trong [−5%; 60%]. Trong đó 3.950 dòng có nghiệm dưới −5%: P/B cao (trung vị 2,5) so với ROE (trung vị 11%). Công thức của v3 giữ B không đổi qua các năm dự báo, nên không giải thích được P/B cao bằng tăng trưởng vốn chủ.
  - Phần còn lại là mã chưa đủ 4 quý BCTC hoặc có B ≤ 0.
- Phương án đã chọn: giữ đúng công thức và khoảng tìm nghiệm của spec. ICC thiếu thì z(ICC) = 0 và có chỉ báo thiếu (Bước 3).
- Cần quyết: có thêm tăng trưởng vốn chủ theo clean surplus (B_k = B_{k−1}(1 + ROE_k · tỷ lệ giữ lại)) không, hoặc mở rộng cận dưới của khoảng tìm nghiệm. Cả hai đổi định nghĩa ICC, nên cần một phiên bản mới.

## Q2. ω chạm trần trong giá trị cuối kỳ (Bước 1)

- ω hậu nghiệm của ngành Ngân hàng (ICB 8300) là 0,97 (khoảng 90%: 0,89–1,05). Với ω ≥ 1 + (−5%) = 0,95, giá trị cuối kỳ không hữu hạn ở cận dưới của khoảng tìm nghiệm.
- Phương án đã chọn: trong công thức ICC, ω cắt về [0; 0,94]. omega.csv vẫn ghi ω chưa cắt.
- Cần quyết: giữ mức cắt 0,94 hay dùng cách khác cho ngân hàng.

## Q3. ML hay baseline cho dự báo ROE (Bước 1, quy tắc ghi trước)

- BCTC bắt đầu từ quý 1/2018 nên ROE 4 quý có từ quý 1/2019, và cặp dự báo 1 năm đầu tiên có kết quả vào năm 2020. LightGBM huấn luyện lại đầu mỗi năm, nên năm 2020 chưa có dữ liệu huấn luyện; năm 2021 chỉ có dự báo cho 21 trên 850 dòng.
- Kết quả: ML thấp hơn baseline ở 1 trong 3 năm (2022). Theo quy tắc ghi trước, dùng baseline (động học ω).
- Không cần quyết ngay. Có thể xem lại khi ước lượng lại hằng năm (phiên bản mới).

## Q4. Lợi suất trái phiếu chính phủ (Bước 1)

- ICC tuyệt đối cần lãi suất phi rủi ro để tính phần bù. Hiện chỉ dùng ICC tương đối (trừ trung vị chéo), nên chưa cần.
- Cần sau: nguồn lợi suất trái phiếu chính phủ 10 năm theo ngày, có known_date.

## Q5. Hệ cầu Koijen–Yogo (Bước 2)

- Hướng nghiên cứu riêng: ước lượng cầu theo đặc trưng của từng nhóm nhà đầu tư (khối ngoại, tự doanh, cá nhân) và độ co giãn cầu, rồi dùng dòng tiền dự kiến làm tín hiệu cho Khối B. Không làm trong phiên này.

## Q6. Phương sai quan sát của bộ lọc Kalman (Bước 3)

- Spec: quan sát mỗi kỳ là hệ số chéo và phương sai lấy mẫu của nó. Hệ số chéo dao động giữa các kỳ nhiều hơn sai số lấy mẫu (phần bù thay đổi theo thời gian). Nếu chỉ dùng phương sai lấy mẫu, hậu nghiệm hẹp đi rất nhanh và P(κ > 0) bị phóng đại.
- Phương án đã chọn: R = phương sai lấy mẫu (White) + Σ_b, Σ_b là phần biến động theo thời gian của hệ số chéo không do lấy mẫu, ước lượng trên cùng đoạn với prior (sàn 10% phương sai theo thời gian). Q tính từ R trung bình để nửa đời thông tin là 3 năm.
- Cần quyết: chấp nhận cách này, hoặc chỉ dùng phương sai lấy mẫu như spec.

## Q7. Prior của κ trong bản kiểm định 2020–2022 (Bước 3)

- Spec lấy prior κ từ hồi quy FM 2019–2022. Dùng prior đó cho đoạn kiểm định 2020–2022 là nhìn trước kết quả.
- Phương án đã chọn: bản kiểm định dùng prior κ ~ N(0, phương sai prior của β), prior β và a từ các kỳ kết thúc trước 2015, bộ lọc cập nhật từ 2015. Bản v1.0 (dùng từ 2023) dùng đúng prior của spec.
- Hệ quả: trong đoạn kiểm định, κ học chậm (tầm năm mỗi chuỗi chỉ có 1–3 kỳ có ICC đến hạn trước 2023). Đây là một lý do v1.0 thua ở tầm năm.

## Q8. Điểm dừng: v1.0 thua 0.9 ở mọi tầm (Bước 3)

- results/v3/validation_v3.md: IC của v1.0 thấp hơn 0.9 ở tầm tháng (0,011 so với 0,059), quý (−0,006 so với 0,055) và năm (0,018 so với 0,064); tầm tuần xem bảng. Dốc hiệu chỉnh của v1.0 âm ở các tầm.
- Nguồn chính: Khối B (bỏ BCTC) yếu trên 2020–2022 (IC tháng 0,018; quý và năm âm), và κ học chậm trong bản kiểm định (Q7). ICC một mình có IC dương ở tầm năm (0,152, t 3,18) nhưng thấp hơn BM (0,241).
- Phương án đã chọn theo spec: vẫn làm web, mặc định hiển thị fm-0.9 và ghi rõ lý do. Sổ ghi vẫn đóng băng cả hai mô hình; rổ của v1.0 có trạng thái thử.
- Cần quyết: giữ v1.0 như mô hình thử song song, hay đổi thiết kế (ví dụ đưa BM, EP vào Khối B, hoặc prior κ khác cho bản kiểm định). Mọi thay đổi là một phiên bản mới.

## Q9. Sửa giá mở cửa sau phiên không khớp chưa áp vào dữ liệu đã tính (Bước 4, mục 6)

- Mã đã sửa ở ledger.Prices, backtest.open_to_open và targets.forward_returns: mẫu số là giá đóng cửa của phiên có khớp gần nhất.
- Chưa chạy lại `model prep`, `fm`, `grid`: các panel và kết quả 0.9, v1.0 hiện có tính theo công thức cũ. Ảnh hưởng chỉ ở dòng mà ngày lập là phiên không khớp. Chạy lại toàn bộ cần khoảng 1 giờ và đổi số của 0.9 đã báo; để Thịnh quyết lúc chốt cấu hình.

## Q10. Mở holdout (Bước 4)

- Holdout 2023–2026 chưa từng mở, cho cả 0.9 lẫn v1.0 (không có results/holdout_opened.jsonl).
- Lệnh, theo thứ tự, sau khi Thịnh xác nhận quy tắc thay rổ (v2, mục C) và cấu hình v3:
  1. `python -m vnq model final` rồi commit results/final_config.json (cấu hình 0.9).
  2. Sửa results/v3/final_config_v3.json thành `"confirmed": true`, commit.
  3. `python -m vnq model holdout --open-holdout` (một lần; ghi results/holdout_opened.jsonl, panel có lợi suất 2023–2026).
  4. `python -m vnq model holdout-v3 --open-holdout` (đánh giá v1.0 trên 2023–2026, ghi results/v3/holdout_v3.md).
- Nếu bước 3 chạy trước bước 2, kết quả v1.0 trên 2023–2026 được gắn nhãn đã xem trước; khi đó chỉ sổ ghi trực tiếp là phép thử sạch. Lệnh ở bước 4 tự kiểm tra thứ tự này.

## Q11. Tên phiên bản của fm-0.9 khi chốt

- ledger.model_version() đặt phiên bản của mô hình FM là "1.0" khi final_config.json được commit và holdout đã mở (theo v2). Trong v3, FM là mô hình đối chứng fm-0.9 còn struct-1.0 là mô hình mới. Đề xuất: khi chốt, ghi "version": "0.9" vào final_config.json và sửa is_official để chấp nhận 0.9 cho fm-0.9. Chưa sửa trong phiên này vì đổi định nghĩa rổ chính thức (nguyên tắc A–I).
