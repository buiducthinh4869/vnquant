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
