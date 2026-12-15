# Đăng ký trước v5 (ghi 15/12/2026, trước khi chạy giai đoạn 4–5)

Theo quyết định của Thịnh trong docs/PLAN_v6.md (Q3, Q14). Tệp này ghi những gì sẽ kiểm, và danh sách chính xác các lần thử còn lại. Không sửa sau khi đã nhìn kết quả; mọi thay đổi ghi thêm ở cuối, có ngày.

## 1. Giả thuyết chỉ kiểm khi mở holdout (Q3)

H1. Bỏ nhóm thanh khoản, quy mô, rủi ro (ILLIQ, SIZE, BETA) khỏi fm-0.9 làm IC tầm tháng và quý cao hơn cấu hình hiện tại trên holdout 2023–11/2026.
- Phép thử: IC trung bình theo kỳ của hai cấu hình trên holdout, khác biệt ghép cặp theo ngày lập, t Newey–West (số trễ như tầm). Một phía, mức 5%.
- Cấu hình so sánh: đúng như diag_ablation (cùng h = 60, w = 0,25, cùng quy tắc tiên nghiệm theo dấu, tiên nghiệm tính lại trên tập tín hiệu còn lại).
- Nguồn gốc: quan sát trên 2020–2022 (docs/DIAG_v5.md mục 4), nên không dùng để đổi cấu hình trước holdout.
- Không đổi mô hình mặc định trước khi kiểm.

## 2. Đếm số lần thử (Q2, Q14)

- Trước v6: 97 dòng trong results/experiments.jsonl (76 cấu hình, 3 quy tắc danh mục, 18 chẩn đoán).
- Q2: ghi lưới khối B của v3 (results/v3/blockB_grid_{week,month,quarter,year}.csv, 18 cấu hình mỗi tầm, 72 dòng) vào experiments.jsonl, stage `v3_blockB_grid`. Tổng sau bước này: 169. Con số này đã vượt ngưỡng 125 mà Thịnh đặt ở Q14 (ghi QUESTIONS_v6 Q1); phương án an toàn: không thêm lần thử nào ngoài danh sách dưới đây.
- Chạy lại backtest danh mục N = 10, M = 20 của tầm quý và năm cho cấu hình đã chọn để có Sharpe danh mục và DSR (Q2). Đây là đo lại cấu hình đã có, không phải cấu hình mới; ghi stage `valid_port_rerun` với `trial: false` và không tính vào tổng.

## 3. Danh sách chính xác các lần thử còn lại

Giai đoạn 4 (tầng 1, chỉ dùng kết quả kinh doanh, không dùng lợi suất):
1. `tier1_v5`: dự báo ΔGM và g^R theo IO_MAP bản chốt (vnq/v5/iomap.py, đóng băng 15/12/2026), D1, D2, D3 (chi phí và giá đầu ra Pink Sheet, tỷ giá; không có chỉ báo cầu của Cục Thống kê), quý 2019Q2–2022Q4, đánh giá theo ngành và gộp, cổng Q13. Một lần thử.

Giai đoạn 5 (chỉ khi cổng tầng 1 đạt; mọi kết quả ghi "thăm dò"):
2. `nest_D`: struct-1.0 + khối D (η_R, η_C, η_A), Spec D6.
3. `nest_D_roe`: như 2, thêm dự báo ROE tầng 1 thay ROÊ_1 trong ICC (chỉ giữ nếu sai số ROE thấp hơn baseline ở ít nhất 2 trong 3 năm 2020–2022).
4. `event_sue`: nghiên cứu sự kiện CAR [−20, −1], [0, +20] của nhóm ŜUE^D cao trừ thấp.
5–9. Biến thể (a) y trừ trung bình ngành, winsorize; (b) khoảng 80% và P(vượt) theo biến động riêng; (c) hiệu chỉnh hiển thị b_within; (d) tổ hợp fm-0.9 và struct có khối D; (e) dải giữ hạng rộng hơn. Mỗi biến thể một lần thử.

Tối đa 9 lần thử mới. Tổng tối đa: 169 + 9 = 178. DSR tính trên tổng số thật.

## 4. Cổng tầng 1 (Q13, giữ)

Gộp các ngành có:
- tương quan hạng (Spearman, trong từng quý, trung bình theo quý) giữa ΔGM dự báo và ΔGM thật ≥ 0,15, với t ≥ 2 theo phân phối t 14 bậc tự do (sai số chuẩn từ chuỗi theo quý);
- tỷ lệ đúng chiều ΔGM (tính trong từng quý, trung bình theo quý) ≥ 55%, và cận dưới khoảng tin cậy 90% (t 14 bậc tự do trên chuỗi theo quý) nằm trên 50%;
- ít nhất một nửa số ngành có tương quan hạng dương.
Báo theo từng ngành dù cổng gộp đạt hay không.

## Ghi chú sau khi chạy tầng 1 (15/12/2026, không đổi kết luận)
- Quy ước chưa đăng ký: dự báo ΔGM bằng 0 được tính là sai chiều. Độ nhạy: bỏ số 0 thì đúng chiều 55,0% (cận dưới 0,517). Kết luận giữ "không đạt" theo quy ước đã chạy. Lần sau phải đăng ký quy ước này trước.
- Sai lệch cửa sổ và IO_MAP mục 8: xem docs/TIER1_v5.md.

## Bổ sung cho lần kiểm định sau (15/12/2026, trước khi mở holdout)
- Tỷ lệ đúng chiều: dự báo bằng 0 bị loại và báo cáo số lượng; nếu quá 10% thì thêm bản tính nửa đúng (QUESTIONS_v6 mục 12).
- Không thêm lần thử trên giai đoạn kiểm định (trần 125, tổng thật 170; QUESTIONS_v6 mục 2).
- IO_MAP mục 8 (dấu nhiên liệu bằng 0 cho điện than, khí) cài trong mã trước khi chạy.
