# Chẩn đoán mô hình v5: bản đồ thất bại (giai đoạn 1, 15/12/2026)

Sinh bởi `python -m vnq.v5.diag` (log: data/logs/v5_diag*.txt); sửa theo reviewer bằng `python -m vnq.v5.diag --post-only`. Số liệu: `results/v5/diag_*.csv`. Đoạn kiểm định 2020–2022 (kỳ có end_date ≤ 31/12/2022); 2015–2019 là giả ngoài mẫu. Holdout 2023–2026 không mở. Trước 2022 mẫu có thiên lệch sống sót (docs/survivorship.md); BCTC chỉ có từ 2018 nên trước 2018 nhóm cơ bản và khối A trống.

Cách đọc: IC là tương quan hạng giữa ước lượng và lợi suất vượt thị trường thực tế, trung bình theo kỳ. Q5−Q1 là nhóm 20% ước lượng cao nhất trừ nhóm 20% thấp nhất, sau phí 0,4% một vòng mua bán nhân tỷ lệ mã mới.

## Tóm tắt bằng lời thường

1. **Số cũ được tái tạo đúng**, nhưng một phần do cách tính: từ 01/2020 đến 10/2020, hệ số hiệu chỉnh gộp cuộn của tầm tháng âm nên ước lượng đã hiệu chỉnh của fm-0.9 đảo ngược thứ hạng ở 10 trong 35 kỳ. Xếp theo ước lượng thô (thứ tự trang đang dùng hôm nay), Q5−Q1 sau phí tầm tháng là +2,5%/tháng (t Newey–West 2,3), không phải +0,75% (t 0,5).
2. **fm-0.9 có tín hiệu ở tầm tháng, tín hiệu yếu ở tầm quý, và chưa đủ kỳ độc lập ở tầm năm (2020–2022).** struct-1.0 chưa thấy khác biệt ở tầm nào.
3. **Tín hiệu của fm-0.9 tầm tháng không có trong 2015–2019** (IC −0,009). Cấu hình được chọn trên 2020–2022, nên kết quả 2020–2022 lạc quan.
4. **Nhóm cơ bản (BM, ROE, dồn tích) mang phần lớn tín hiệu**; nhóm thanh khoản, quy mô, rủi ro làm giảm IC trong 2020–2022.
5. **2022 mất tín hiệu vì giá trị, quy mô, beta và thanh khoản đi ngược kỳ vọng cùng lúc**: mã rẻ theo giá trị sổ sách, mã nhỏ, mã beta cao và mã kém thanh khoản giảm mạnh hơn, trong khi khả năng sinh lời (ROE, EP) vẫn đi cùng kết quả tốt hơn. Mô hình chậm đổi hướng chủ yếu vì tiên nghiệm dấu cố định chiếm 75% trọng số λ. Năm 2022 là năm thị trường giảm và phân tán cao nhất của 2015–2022.
6. **Ước lượng của fm-0.9 rộng hơn thực tế ở tầm quý và năm**: trong cùng một ngày, chênh lệch thực tế giữa các mã bằng khoảng 0,47 (quý) và 0,33 (năm) lần chênh lệch ước lượng. Ở tầm tháng (0,78, sai số chuẩn 0,38) chưa phân biệt được với 1.

## 1. Đối chiếu với số trong Bối cảnh (diag_replication.csv)

Định nghĩa cũ (compare_v3): IC trên μ̂ thô; Q5−Q1 và độ dốc trên μ̂ đã hiệu chỉnh (mu_cal).

| Tầm | Mô hình | IC | t | Q5−Q1 sau phí | t | Dốc gộp | Dốc trong ngày | Số kỳ đảo hạng |
|---|---|---|---|---|---|---|---|---|
| tháng | fm-0.9 | 0,0586 | 2,51 | 0,0075 | 0,52 | 0,082 | 0,409 | 10 |
| quý | fm-0.9 | 0,0551 | 1,52 | 0,0482 | 1,97 | 0,248 | 0,427 | 0 |
| năm | fm-0.9 | 0,0642 | 8,02 | 0,1263 | 4,78 | 0,177 | 0,934 | 0 |
| tháng | struct-1.0 | 0,0109 | 0,31 | 0,0105 | 0,64 | −0,198 | 1,145 | – |
| quý | struct-1.0 | −0,0078 | −0,15 | 0,0272 | 0,50 | −0,228 | 0,483 | – |
| năm | struct-1.0 | 0,0173 | 0,51 | 0,0456 | 0,67 | −1,558 | 0,581 | – |

Khớp từng số với Bối cảnh (IC 0,059 / 0,055 / 0,064; t Q5−Q1 0,5 / ≈2; dốc 0,08 và 0,41). Không chạm điều kiện dừng.

Phát hiện mới: ở 10 kỳ đầu 2020, mu_cal = b_gộp · μ̂ với b_gộp < 0, nên nhóm cao và nhóm thấp đổi chỗ. b_gộp âm vì hồi quy gộp bị chi phối bởi biến động chung theo thời gian, không phải thứ tự giữa các mã. Hệ số gộp mà trang đang dùng (site/data/forecasts_month.json, calib.slope) là 0,68, dương, nên thứ hạng trên trang không bị đảo; nhưng số Q5−Q1 tầm tháng trong validation_v3.md đánh giá thấp thứ tự mà trang dùng.

## 2. Tin được đến đâu (diag_scoreboard.csv; xếp theo μ̂ thô)

| Tầm | Mô hình | IC | Q5−Q1 sau phí | Khoảng 90% (bootstrap khối) | t NW | t bootstrap | Kỳ thắng | Kỳ độc lập | b_within (sai số chuẩn) | 1/b_within | Nhận định |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tháng | fm-0.9 | 0,059 | +2,46% | +0,77% đến +4,17% | 2,26 | 2,38 | 22/35 | 33 | 0,78 (0,38) | 1,3 | Có tín hiệu |
| quý | fm-0.9 | 0,055 | +4,82% | +1,40% đến +8,78% | 1,97 | 2,17 | 20/33 | 11 | 0,47 (0,31) | 2,1 | Tín hiệu yếu |
| năm | fm-0.9 | 0,064 | +12,6% | không tính (2 kỳ độc lập) | 4,78 | 6,89 | 17/23 | 2 | 0,33 (0,18) | 3,0 | Chưa thấy khác biệt |
| tháng | struct-1.0 | 0,011 | +1,05% | −0,99% đến +3,15% | 0,64 | 0,86 | 17/35 | 33 | 1,14 (1,05) | 0,9 | Chưa thấy khác biệt |
| quý | struct-1.0 | −0,008 | +2,72% | −3,68% đến +11,6% | 0,50 | 0,58 | 17/33 | 11 | 0,48 (0,77) | 2,1 | Chưa thấy khác biệt |
| năm | struct-1.0 | 0,017 | +4,56% | không tính (2 kỳ độc lập) | 0,67 | 0,71 | 11/23 | 2 | 0,58 (0,48) | 1,7 | Chưa thấy khác biệt |

Quy tắc nhận định (ghi trước trong PLAN_v5): Chưa thấy khác biệt khi |t| < 1 hoặc dưới 5 kỳ độc lập; Tín hiệu yếu khi 1 ≤ t < 2; Có tín hiệu khi t ≥ 2 và ít nhất 10 kỳ độc lập. Ba chỗ PLAN_v5 chưa nói và đã chọn phương án thận trọng (QUESTIONS_v5 Q1): t là số nhỏ hơn về trị tuyệt đối giữa t Newey–West và t bootstrap khối (2.000 lần, khối dài bằng tầm, tức 1, 3, 12 kỳ lập); t ≥ 2 nhưng 5–9 kỳ độc lập xếp Tín hiệu yếu; t ≤ −1 với đủ kỳ độc lập xếp Ngược chiều. Với t bootstrap, fm-0.9 tầm quý sẽ là Có tín hiệu (2,17); với t Newey–West là Tín hiệu yếu (1,97). Sai số chuẩn của b_within: Driscoll–Kraay (Newey–West trên tổng điểm theo ngày, cùng số trễ), vì cửa sổ kết quả của các ngày lập chồng nhau. Kỳ độc lập: kỳ lập không chồng lấn, cho phép chồng tối đa 10% của H (ngày lập là cuối tháng, tầm tính theo phiên). Ở tầm năm không ghi khoảng bootstrap: 23 kỳ lập chỉ có 2 kỳ độc lập, khoảng tính được (+11,1% đến +16,9%) hẹp giả tạo.

Lời thường: ở tầm tháng, nhóm fm-0.9 xếp cao thường vượt nhóm xếp thấp sau phí, với đủ kỳ độc lập; ở tầm quý cũng vậy nhưng bằng chứng yếu hơn. Cấu hình được chọn trên chính 2020–2022, nên các số này lạc quan. Ở tầm năm, chênh lệch lớn nhưng chỉ có 2 năm không chồng nhau, nên chưa đủ để tin.

## 3. Theo năm (diag_slices.csv, slice = year)

IC fm-0.9: tháng 2015 0,049; 2016 −0,020; 2017 −0,072; 2018 0,023; 2019 −0,024; 2020 0,088; 2021 0,077; 2022 0,005. Quý: 0,162; 0,015; −0,066; 0,063; 0,018; 0,119; 0,090; −0,077. Năm: 0,120; 0,017; −0,028; 0,102; 0,096; 0,055; 0,075.

- Trên 2015–2019 (giả ngoài mẫu), fm-0.9 tầm tháng có IC −0,009 (t −0,5) và Q5−Q1 −1,0%/tháng; tầm quý 0,038 (t 1,5); tầm năm 0,061 (t 2,3). t theo từng năm bị bỏ trống khi chuỗi ngắn hơn 2·(số trễ + 1) kỳ (tầm quý dưới 14 kỳ, tầm năm dưới 26 kỳ). Tín hiệu tầm tháng của 2020–2021 không lặp lại ở 2015–2019.
- Năm 2017 là năm xấu thứ hai sau 2022 ở mọi tầm (IC tháng −0,072, t −2,6).
- struct-1.0 tầm quý có IC cao ở 2015 (0,31) và ở 2015–2019 (0,16), do khối B. Reviewer kiểm: không phải rò rỉ từ λ hay hậu nghiệm (giữ λ khối B ở cuối 2014, IC 2015 vẫn 0,309). Năm 2015 chưa có ICC nên ước lượng là β·z_B; hiệu ứng đến từ chính các tín hiệu (IC đơn biến có dấu năm 2015: BETA −0,30, REV −0,19, ROOM −0,15, MOM +0,13). Chỉ có khoảng 4 kỳ độc lập, 130–176 mã, mẫu còn niêm yết; chưa loại trừ thiên lệch sống sót hay lỗi thời điểm trong features.py (QUESTIONS_v5 Q4).

## 4. Nhóm tín hiệu và bỏ từng nhóm

IC của phần đóng góp từng nhóm (diag_slices.csv, slice = group:valid; diag_group_year.csv):

| Tầm | Đà và đảo chiều | Thanh khoản, quy mô, rủi ro | Dòng tiền | Cơ bản |
|---|---|---|---|---|
| tháng 2020–2022 | 0,021 | −0,016 | 0,003 | 0,081 (t 3,1) |
| quý 2020–2022 | −0,011 | −0,039 | −0,015 | 0,124 (t 2,9) |
| năm 2020–2021 | −0,071 | 0,014 | −0,022 | 0,166 |

Bỏ từng nhóm, ước lượng lại λ̂ với cùng cấu hình (diag_ablation.csv; 12 lần thử ghi vào experiments.jsonl). Lưu ý (reviewer): tiên nghiệm của mỗi tín hiệu là trung vị |λ̂| của các tín hiệu cùng dấu, nên bỏ một nhóm cũng đổi tiên nghiệm của các tín hiệu còn lại (chiếm 75% λ khi w = 0,25). Chênh lệch IC dưới đây gồm cả hiệu ứng đó.

| Tầm | Đủ | Bỏ đà | Bỏ thanh khoản | Bỏ dòng tiền | Bỏ cơ bản |
|---|---|---|---|---|---|
| tháng | 0,059 | 0,045 | 0,078 | 0,057 | 0,017 |
| quý | 0,055 | 0,063 | 0,088 | 0,061 | −0,041 |
| năm | 0,064 | 0,115 | 0,091 | 0,075 | −0,034 |

- Bỏ nhóm cơ bản làm mất gần hết IC ở mọi tầm: tín hiệu của fm-0.9 trong 2020–2022 chủ yếu đến từ BM, ROE và dồn tích.
- Bỏ nhóm thanh khoản, quy mô, rủi ro làm IC tăng ở mọi tầm (tháng 0,059 → 0,078). Đây là quan sát trên chính đoạn kiểm định, nên không được dùng để đổi cấu hình (QUESTIONS_v5 Q3).
- struct-1.0: khối A (ICC) có IC 0,037 (tháng), 0,054 (quý), 0,113 (năm); khối B có IC âm ở cả ba tầm (−0,032, −0,041, −0,033). Khối B kéo struct-1.0 xuống. Sáu phép tính IC từng khối này cũng ghi vào experiments.jsonl.

## 5. Từng tín hiệu (diag_signals.csv, diag_signal_ic_year.csv)

Hai loại số, cần đọc riêng: λ̂ là hệ số đa biến (hồi quy y lên cả 16 tín hiệu cùng lúc); IC đơn biến có dấu là tương quan hạng của một tín hiệu với y, nhân với dấu kỳ vọng (dương = đúng chiều kỳ vọng).

λ̂ trung bình, t Newey–West, trên 2010–2019 (với nhóm cơ bản chỉ 2018–2019 vì không có BCTC trước 2018) và 2020–2022. Đúng dấu kỳ vọng trong 2020–2022 với |t| ≥ 2: MAX (tháng t −4,3; quý −7,3), ILLIQ tháng (t 2,9), BM (tháng t 2,5; quý 2,7), ROE quý (t 2,2). ACC có t −3,2 (tháng) và −4,7 (quý) đúng dấu, dù λ̂ 2010–2019 ở hai tầm này gần 0 (tầm năm −0,098, t −1,8). λ̂ tầm năm lớn bất thường (BM 2020 1,49, BETA 0,63 với z trong [−0,5; 0,5]) vì BM, EP, SIZE tương quan mạnh với nhau; không nên đọc từng hệ số tầm năm riêng lẻ.

λ̂ đổi dấu năm 2022 (cùng dấu với 2010–2019 ở 2020 và 2021, ngược dấu ở 2022):
- tháng: REV, ROOMFULL, BM (0,097 và 0,077 → −0,009), EP, ROE (0,049 và 0,029 → −0,027).
- quý: ROOMFULL, BM (0,276 và 0,239 → −0,020), EP, ROE (0,120 và 0,112 → −0,030), INV.

IC đơn biến có dấu năm 2022 (diag_signal_ic_year.csv) cho bức tranh khác với λ̂ đa biến:
- Đi ngược kỳ vọng: BM tháng −0,039, quý −0,177; SIZE tháng −0,084, quý −0,260 (mã lớn vượt mã nhỏ); BETA tháng −0,124, quý −0,284 (mã beta cao kém hơn); ILLIQ tháng −0,042, quý −0,110.
- Vẫn đúng chiều: ROE tháng +0,057, quý +0,179; EP +0,046, +0,115; MAX +0,074, +0,262; ACC +0,044, +0,049.
- ROE chỉ đổi dấu trong hồi quy đa biến; đơn biến, khả năng sinh lời vẫn đi cùng kết quả tốt hơn năm 2022.
- λ̂ SIZE năm 2022 (quý +0,155: mã lớn tốt hơn) cùng dấu với λ̂ học từ 2010–2019 (quý +0,033, tháng +0,003); nó chỉ ngược với dấu tiên nghiệm (−1).

## 6. Theo ngành, vốn hóa, trạng thái thị trường

- **Ngành** (IC trong ngành, 2020–2022): fm-0.9 dương ở 11/12 ngành tầm tháng (trừ 5700 Du lịch −0,055). Năm 2022 tầm quý âm ở ngân hàng (−0,27), điện nước (−0,26), du lịch (−0,41), thực phẩm (−0,16), bất động sản (−0,15).
- **Trừ trung bình ngành của y**: IC fm-0.9 gần như không đổi (tháng 0,059 → 0,050; quý 0,055 → 0,046). Tín hiệu chủ yếu là thứ tự trong ngành, không phải đặt cược ngành. Năm 2022 IC quý sau khi trừ là −0,086: thất bại 2022 cũng nằm trong từng ngành.
- **Vốn hóa** (ngũ phân vị): fm-0.9 có IC dương ở cả năm nhóm tầm tháng (0,064 đến 0,089). Năm 2022, nhóm vốn hóa lớn nhất có IC −0,029 (tháng). struct-1.0 chỉ có IC dương ở nhóm nhỏ nhất (2022 tháng: nhóm nhỏ 0,081, hai nhóm lớn −0,085).
- **Trạng thái thị trường** (ngưỡng sigma_z là trung vị 2010–2019): trong 2020–2022, fm-0.9 tầm tháng có IC 0,089 (t 5,7) khi xu hướng tăng và 0,018 (t 0,5) khi xu hướng giảm; struct-1.0 đảo chiều hẳn khi xu hướng giảm (tháng −0,093, quý −0,133). Trên cả 2015–2022, khác biệt theo xu hướng của fm-0.9 nhỏ (0,020 và 0,009), nên chưa phải quy luật ổn định. Các lát cắt có 5–35 kỳ chồng nhau; t chỉ để tham khảo và bị bỏ trống khi chuỗi quá ngắn. Chi phí giao dịch trong lát cắt không liên tục tính theo kỳ liền trước trong lát cắt, không phải kỳ liền trước thật (sai lệch nhỏ).

## 7. Sai số đến từ đâu (diag_decomp.csv)

Tỷ trọng trong tổng bình phương sai số (y − μ̂), 2020–2022, fm-0.9: thị trường chung 13% (tháng), 13% (quý), 18% (năm); ngành 13%, 12%, 14%; cửa sổ ±3 phiên quanh ngày công bố BCTC (phần ròng, cột event_net) 6,7%, 5,7%, 3,9%; phần riêng còn lại 67%, 70%, 65%. Phần ròng của cửa sổ công bố = Σ(phần sự kiện × phần riêng) / Σ e², cộng với rest_net đúng bằng phần riêng; nó tính cả hiệp phương sai âm giữa phần sự kiện và phần còn lại, vốn triệt tiêu gần hết bình phương của phần sự kiện năm 2022 (cột cross_event_rest −0,11 và −0,15).

Theo năm, phần ròng quanh ngày công bố: tầm tháng 6,8% (2020), 7,2% (2021), 5,6% (2022); tầm quý 5,5%, 5,5%, 7,2%. Phần chung tăng từ 5–12% lên 22% (tháng) và 19% (quý) năm 2022.

Lời thường: phần lớn sai số là biến động riêng của từng mã. Khoảng 4–7% sai số nằm quanh ngày công bố BCTC và không tăng rõ năm 2022, nên số liệu này chưa là bằng chứng riêng cho khối D; nó chỉ cho biết giới hạn trên khiêm tốn của phần sai số mà dự báo kết quả kinh doanh có thể giải thích ở tầm tháng và quý. Phần chung theo ngày không ảnh hưởng thứ hạng nhưng làm mức ước lượng sai. Ngày công bố lấy theo `publicDate_is`; phần sự kiện đã trừ trung bình ngày × ngành.

## 8. Hai mô hình giống nhau đến đâu (diag_model_corr.csv)

Tương quan hạng giữa ước lượng fm-0.9 và struct-1.0, trung bình theo kỳ, 2020–2022: tháng 0,16; quý 0,45; năm 0,69. Ở tầm tháng hai mô hình xếp hạng gần như khác nhau. Năm 2018 tầm tháng tương quan là −0,93: hậu nghiệm β của struct-1.0 khi đó âm nên khối B xếp ngược fm-0.9.

## 9. Hiệu chỉnh

- b_within (hồi quy y lên μ̂ có hiệu ứng cố định theo ngày, sai số chuẩn Driscoll–Kraay), fm-0.9: tháng 0,78 (sai số chuẩn 0,38), quý 0,47 (0,31), năm 0,33 (0,18; chỉ khoảng 2 kỳ độc lập nên sai số chuẩn vẫn có thể thấp hơn thực). Trên 2015–2019: −0,35, 0,09, 0,47. Hệ số phóng đại 1/b_within: 1,3, 2,1, 3,0.
- Bảng 10 nhóm (diag_deciles.csv): fm-0.9 tầm tháng, nhóm ước lượng thấp nhất (−1,8%) có thực tế −0,3%, nhóm cao nhất (+1,7%) có thực tế +2,5%; tăng gần đơn điệu. Mức chung của y dương vì lợi suất trung bình cộng đều của các mã cao hơn danh mục thị trường theo vốn hóa trong 2020–2021.
- Tỷ lệ vượt thị trường thực tế (diag_rankgroups.csv), fm-0.9: 5 mã đầu 55% (tháng), 55% (quý), 67% (năm); 5 mã cuối 39%, 43%, 50%.

## 10. Vì sao 2022 mất tín hiệu

Trả lời được một phần, với bằng chứng sau:
1. **Giá trị đi ngược, khả năng sinh lời vẫn đúng chiều.** IC đơn biến có dấu năm 2022: BM −0,039 (tháng), −0,177 (quý); ROE +0,057, +0,179; EP +0,046, +0,115. Phần đóng góp của nhóm cơ bản, nơi BM có trọng số lớn, có IC 0,132 (2020), 0,087 (2021), 0,020 (2022) ở tầm tháng và 0,227, 0,124, −0,014 ở tầm quý.
2. **Quy mô, beta, thanh khoản đi ngược kỳ vọng.** IC đơn biến có dấu năm 2022: SIZE −0,084 (tháng), −0,260 (quý); BETA −0,124, −0,284; ILLIQ −0,042, −0,110. IC phần đóng góp của nhóm thanh khoản, quy mô, rủi ro: −0,077 (tháng), −0,192 (quý). Bỏ nhóm này (kèm thay đổi tiên nghiệm, mục 4), IC 2022 tăng từ 0,005 lên 0,055 (tháng) và từ −0,077 lên 0,018 (quý).
3. **Vì sao mô hình chậm đổi hướng.** Với w = 0,25, 75% của λ dùng ở mỗi ngày là tiên nghiệm có dấu cố định (mã nhỏ, kém thanh khoản, giá trị cao được chấm cao hơn). λ̂ SIZE học từ 2010–2019 vốn đã gần 0 hoặc cùng dấu với 2022 (mục 5); chính tiên nghiệm dấu giữ mô hình nghiêng về mã nhỏ.
4. **Bối cảnh thị trường.** 2022 có sigma_z trung bình cao nhất 2015–2022 (0,48) và xu hướng trung bình −0,45 (diag_states.csv). Trong 2020–2022, fm-0.9 tầm tháng có IC 0,018 khi xu hướng giảm, so với 0,089 khi xu hướng tăng. Phần sai số chung theo ngày tăng từ 5–12% lên 22%.
5. **Không phải do đặt cược ngành**: IC sau khi trừ trung bình ngành của y năm 2022 vẫn âm (quý −0,086).

Lời thường: năm 2022 thị trường giảm sâu. Mã rẻ theo giá trị sổ sách, mã nhỏ, mã beta cao và mã kém thanh khoản giảm mạnh hơn; mã có lợi nhuận tốt vẫn khá hơn. Mô hình đặt phần lớn trọng số vào dấu định trước, nên tiếp tục chấm cao các mã nhỏ và rẻ.

Chưa trả lời được: vì sao các nhóm này đổi chiều (bán giải chấp ký quỹ, dòng tiền rút khỏi mã nhỏ, hay thay đổi lãi suất). Chỉ có 11 kỳ tháng của 2022 và một năm duy nhất; cần dữ liệu ký quỹ hoặc lãi suất (khối D, docs/DATA_v5.md) để kiểm. Năm 2017 cũng xấu nhưng có kiểu khác (nhóm thanh khoản và đà lệch, không có dữ liệu cơ bản).

## 11. Số lần thử và DSR (diag_dsr.csv)

Cập nhật 15/12/2026 (PLAN_v6 Q2). Số dòng là lần thử trong results/experiments.jsonl hiện là 170: 76 cấu hình (stage `valid`), 72 dòng lưới khối B của v3 (ghi bổ sung), 3 quy tắc danh mục, 18 chẩn đoán (12 lần bỏ nhóm của fm-0.9, 6 IC từng khối của struct-1.0) và 1 dòng tầng 1. Ba dòng chạy lại danh mục (stage `valid_port_rerun`, `"trial": false`, `"basis": "post_q4"`) không tính vào số lần thử.

Danh mục đã chọn N = 10, M = 20, cấu hình (h, w, λ¹) của từng tầm theo quy tắc ghi trước, chạy lại trên 2020-01-01..2022-12-31 (35 kỳ, không dùng dữ liệu có end_date từ 2023-01-01). Sharpe theo kỳ, Sharpe năm hóa và DSR theo số lần thử:

| Tầm | Sharpe theo kỳ | Sharpe năm hóa | DSR, 22 lần thử | DSR, 76 | DSR, 170 |
|---|---|---|---|---|---|
| tháng | 0,354 | 1,23 | 0,948 | 0,935 | 0,927 |
| quý | 0,291 | 1,01 | 0,895 | 0,875 | 0,862 |
| năm | 0,306 | 1,06 | 0,917 | 0,899 | 0,887 |

Cột 22 là số lần thử có Sharpe danh mục (cách validation_report.md); cột 170 là tổng số dòng là lần thử. Ngưỡng Sharpe kỳ vọng sr0 là 0,073, 0,091 và 0,102 theo ba cột.

Nền tính khác bản cũ. Sharpe theo kỳ của tháng ghi ngày 4/12 là 0,291 (năm hóa 1,01) và DSR 0,872 với 97 lần thử; chạy lại sau sửa Q4 (fundamentals theo thời điểm công bố, commit 9e7e626) cho 0,354. Chênh lệch phù hợp với việc đặc trưng và λ̂ đã đổi; chưa tách riêng phần đóng góp của từng thay đổi. Phương sai Sharpe giữa các lần thử lấy từ 22 Sharpe đã ghi trước sửa Q4, nên là số gần đúng so với nền hiện tại; chỉ Sharpe của danh mục đã chọn và số lần thử được cập nhật. Số lần thử 170 vượt trần 125 trong PLAN_v6 (QUESTIONS_v6 mục 2).

## Giới hạn

- 2015–2019 là giả ngoài mẫu: λ và hậu nghiệm chỉ dùng kỳ đã kết thúc trước ngày lập, nhưng h, w chọn trên 2020–2022, tập tương tác (fm-0.9 tầm quý: LIMIT, MAX, MOM, REV × xu hướng; khối B) chọn bằng t trên λ̂ 2010–2019, và trước 2018 không có BCTC.
- Thiên lệch sống sót trước 2022.
- Lát cắt theo ngành, vốn hóa, trạng thái có ít kỳ (5–35); t chỉ để tham khảo.
- Phân rã sai số theo phiên quanh ngày công bố là xấp xỉ (cộng lợi suất vượt theo ngày, không gộp lãi kép).
