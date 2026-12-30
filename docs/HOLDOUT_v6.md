# Holdout 2023–11/2026: dự báo đúng đến đâu, sai ở đâu (30/12/2026)

Nguồn số: `results/holdout_report.md`, `results/holdout_h1.json`, `results/holdout_decomposition_month.csv`, `results/v3/holdout_v3.md`, `results/v6/learn.json` và `results/v6/learn_*.csv` (`python -m vnq.v6.learn`). Holdout mở một lần ngày 30/12/2026, sau khi commit `results/final_config.json` (fm-0.9) và `results/v3/final_config_v3.json` (struct-1.0) (commit f123085, đã push trước khi mở). Phần 1–2 là phép thử đăng ký trước. Phần 3–5 là phân tích mô tả **sau khi đã thấy kết quả**: dùng để học, không phải bằng chứng.

## 1. Câu hỏi
Hai mô hình xếp hạng khoảng 235 mã thanh khoản theo mức có thể vượt hoặc kém thị trường. Thị trường ở đây là trung bình theo vốn hóa của các mã thanh khoản. Câu hỏi: trên 47 tháng chưa từng dùng để chọn mô hình, thứ hạng có còn đúng không, và nếu sai thì sai ở đâu?

## 2. Kết quả theo phép thử đã đăng ký

**fm-0.9** (rank IC: tương quan thứ hạng giữa ước lượng và kết quả, trung bình theo kỳ):

| Tầm | IC 2020–2022 | IC holdout | t holdout | Dốc hiệu chỉnh holdout | Danh mục 10 mã, Sharpe sau phí |
|---|---|---|---|---|---|
| Tháng | 0,055 | 0,018 | 1,85 | 0,21 | −0,55 |
| Quý | 0,053 | 0,036 | 4,65 | 0,14 | −0,93 |
| Năm | 0,055 | −0,001 | −0,04 | −0,05 | −1,03 |

- Thứ hạng **vẫn đúng chiều nhưng yếu đi**. Tầm quý giữ được khoảng hai phần ba độ mạnh và t cao hơn vì có nhiều kỳ hơn. Tầm tháng còn một phần ba. Tầm năm mất hẳn.
- **Danh mục 10 mã thua thị trường sau phí ở mọi tầm.** DSR gần 0. Thứ hạng đúng chiều trung bình, nhưng chưa đủ để mười mã đứng đầu thắng một thị trường bị vài mã lớn kéo lên (mục 3).
- **Mô hình quá tự tin.** Dốc hiệu chỉnh 0,21 nghĩa là mỗi điểm ước lượng thực tế chỉ đi được khoảng 0,2 điểm. Ở 2020–2022 dốc là 0,73.

**H1 (đăng ký trước, PREREG_v5): bỏ nhóm thanh khoản, quy mô, rủi ro (ILLIQ, SIZE, BETA) làm IC cao hơn.** Được ủng hộ rõ:
- tầm tháng: 0,018 → 0,059 (chênh 0,041, t 5,0, p < 0,001);
- tầm quý: 0,036 → 0,104 (chênh 0,069, t 6,6, p < 0,001).

**struct-1.0** (giá trị ICC + tín hiệu ngắn hạn, cập nhật Bayes): **sai chiều** ở tháng (IC −0,022, t −1,2), quý (−0,040, t −2,7) và năm (−0,088, t −3,0). Khoảng 80% chứa kết quả 87–90% số lần, tức khoảng quá rộng chứ không quá hẹp. Năm nào của holdout cũng âm ở tầm quý.

## 3. Sai ở đâu: thị trường 2023–2026 khác giai đoạn huấn luyện
- **Mã lớn kéo thị trường.** Mã thanh khoản trung bình (bình quân đều) kém thị trường theo vốn hóa 0,6 điểm mỗi tháng trong holdout, và 1,8 điểm mỗi tháng trong 2025. Cả năm nhóm ngũ phân vị của fm-0.9 đều có lợi suất vượt âm. Vì vậy chỉ 40% mã trong top 5 vượt thị trường, dù thứ hạng giữa các nhóm vẫn đúng chiều.
- **Theo năm** (IC tầm quý): 2023 0,034; 2024 0,045; 2025 0,018; 2026 0,049. Năm 2025, năm mã lớn dẫn mạnh nhất, là năm kém nhất. Tầm tháng 2025: −0,006.
- **Theo trạng thái thị trường** (tầm tháng): tháng thị trường giảm IC 0,064 (t 6,2), tháng thị trường tăng −0,013. Mô hình hữu ích khi thị trường đi xuống, kém khi một nhóm mã lớn kéo thị trường đi lên.

## 4. Sai như thế nào: tín hiệu nào đổi chiều
IC của điểm từng nhóm tín hiệu (đã nhân dấu kỳ vọng), tầm quý, 2020–2022 → holdout:

| Nhóm | 2020–2022 | Holdout | t holdout |
|---|---|---|---|
| Thanh khoản, quy mô, rủi ro | −0,003 | −0,133 | −3,7 |
| Dòng tiền, room ngoại | −0,033 | −0,044 | −6,0 |
| Xu hướng | −0,027 | 0,038 | 1,1 |
| Cơ bản | 0,118 | 0,071 | 4,8 |

- **Quy mô và thanh khoản đi ngược hẳn.** Mô hình kỳ vọng mã nhỏ và kém thanh khoản có phần bù, nhưng ở holdout mã lớn, thanh khoản cao lại thắng. IC của −SIZE là −0,13 (t −4,7), của ILLIQ là −0,10 (t −4,7). Hệ số SIZE thực hiện trong 12 tháng cuối ngược dấu kỳ vọng (t 2,4). Đây là phần lớn nhất trong phân rã sai số của danh mục: −0,77 điểm mỗi tháng.
- **Cơ bản vẫn giữ.** EP (lợi nhuận trên giá) 0,11 (t 4,8), ROE 0,10 (t 3,0), ACC (chất lượng lợi nhuận) 0,04 (t 2,9), MAX (tránh mã kiểu xổ số) 0,11 (t 4,4). Riêng BM (giá trị sổ sách trên giá) đổi chiều: 0,095 → −0,041. INV (đầu tư thấp) cũng đổi chiều: −0,060, t −3,5. Điều này cũng phù hợp với việc struct-1.0, dựa trên giá trị ICC, sai.
- **LIMIT (chạm trần, sàn)** −0,077 (t −5,0) và **dòng tiền khối ngoại** âm nhẹ.
- **Phân rã sai số danh mục tầm tháng** (thực tế − dự báo, trung bình mỗi tháng): dự báo +1,71 điểm, thực tế −0,24. Phần chênh gồm SIZE −0,77, hằng số −0,41, ROE −0,33, REV −0,30, PROP −0,28, phần riêng lẻ −0,25, phí −0,22, BM −0,19, INV −0,15. Kiểm tra cộng dồn khớp đến 5,6·10⁻¹⁷.
- **Theo ngành** (IC trong ngành, tầm quý, ngành có ít nhất 8 mã mỗi kỳ): khá ở tiện ích 0,17, ngân hàng 0,13, y tế 0,13, xây dựng và vật liệu 0,07. Kém ở hàng cá nhân và gia dụng −0,06, dịch vụ tài chính (chứng khoán) −0,03, thực phẩm và đồ uống −0,01. Mỗi ngành chỉ có ít mã nên các số này nhiễu; ngành có dưới 30 kỳ đủ mã (du lịch, bán lẻ, công nghệ) bị bỏ qua.

## 5. Điểm mạnh, điểm yếu của bài kiểm tra này
- Mạnh: cấu hình chốt và push trước khi mở; 47 tháng chưa dùng; phép thử H1 đăng ký từ 15/12; phân rã cộng dồn khớp.
- Yếu: tầm năm chỉ khoảng 3 kỳ độc lập. Phần 3–5 là mô tả sau khi thấy kết quả và có nhiều so sánh, nên các t ở đây không phải phép thử. Holdout nay đã dùng: mọi thay đổi từ đây chỉ kiểm được trên dự báo sống từ 12/2026.

## 6. Bài học và đề xuất (chưa làm, cần Thịnh đồng ý)
1. **fm-1.0 = fm-0.9 bỏ ILLIQ, SIZE, BETA**, tức H1. Đây là thay đổi duy nhất có bằng chứng đăng ký trước. Kiểm tiếp trên dự báo sống, ghi sổ đóng băng hằng tuần.
2. **Hiệu chỉnh lại độ tự tin**: thu hẹp ước lượng theo dốc thực hiện gần đây (cửa sổ trượt), thay vì dốc cố định của 2020–2022.
3. **Đo thắng thua so với cả thị trường lẫn bình quân đều**: báo cáo cả hai, vì khi vài mã lớn kéo chỉ số, "vượt thị trường" phần lớn là câu chuyện quy mô.
4. **struct-1.0 dừng ở bản hiện tại** (không dùng xếp hạng của nó). Xem lại tín hiệu giá trị: BM và ICC đổi chiều, trong khi EP và ROE vẫn giữ.
5. **Khởi động lại sổ ghi dự báo sống hằng tuần** (`vnq daily`, ledger). Từ nay đây là phép thử sạch duy nhất.
