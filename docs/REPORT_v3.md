# Báo cáo v3 (prompt tổng v3), 14/12/2026

Nhánh `v3`. Kế hoạch: docs/PLAN_v3.md. Quyết định thay Thịnh: docs/QUESTIONS_v3.md (Q1–Q11). Holdout 2023–11/2026 chưa mở. Mọi kiểm định trước 2022 có thiên lệch sống sót (chỉ các mã còn niêm yết).

## Đã làm gì

- Khối A (vnq/model/value.py): ICC từ P/B, ROE dự báo theo quy tắc phai về trung vị với ω theo ngành (Gibbs phân tầng, ước lượng lại mỗi năm bằng dữ liệu đã biết). Quy tắc ghi trước chọn baseline (ML thấp hơn ở 1 trên 3 năm, Q3).
- Khối B (vnq/model/blockB.py): Fama–MacBeth trên tín hiệu không dùng BCTC.
- Khối C (vnq/model/bayes.py): Kalman cho phần bù κ (ICC) và β (khối B), Q đặt theo nửa đời 3 năm, chuỗi lệch pha cho tầm chồng lấn; khoảng 80% hiệu chỉnh theo nhóm biến động bằng phần dư ≤ 2022.
- Sổ ghi hai mô hình (fm-0.9, struct-1.0) và các mục reviewer (3) (4) (6) (7) (8) (10), mỗi mục một test. Lệnh `model v3-live` chạy thứ Sáu trước khi đóng băng rổ (run_daily.ps1; chưa tạo Task Scheduler).
- Web: trang chủ theo thứ tự v3 (mở đầu, 1 xếp hạng hai mô hình, 2 ICC, 3 mô hình đã sai thế nào, 4 học qua từng kỳ, 5 độ tin cậy, 6 so hai mô hình, 7 kiểm định lịch sử; các hình fm-0.9 trong khối chi tiết) và trang `stock.html?s=` cho từng mã. 129 test qua.

## v1.0 so với 0.9 (kiểm định 2020–2022)

| Tầm | IC v1.0 (t) | IC 0.9 (t) | Q5−Q1 sau phí v1.0 / 0.9 | Dốc trong kỳ v1.0 / 0.9 | Trong khoảng 80% v1.0 / 0.9 |
|---|---|---|---|---|---|
| Tuần | 0,009 (0,74) | 0,022 (2,15) | −0,2% / 0,0% | 0,37 / 0,58 | 73% / 74% |
| Tháng | 0,011 (0,31) | 0,059 (2,51) | +1,05% / +0,75% | 1,15 / 0,41 | 72% / 72% |
| Quý | −0,008 (−0,15) | 0,055 (1,52) | +2,7% / +4,8% | 0,48 / 0,43 | 75% / 74% |
| Năm | 0,017 (0,51) | 0,064 (8,02) | +4,6% / +12,6% | 0,58 / 0,93 | 73% / 72% |

v1.0 có IC thấp hơn 0.9 ở cả bốn tầm, nên điểm dừng Q8 xảy ra: web mở với fm-0.9 và nêu lý do. Ở tầm tháng, chênh lệch nhóm đỉnh trừ nhóm đáy sau phí của v1.0 lớn hơn (+1,05% so với +0,75% mỗi tháng), phù hợp với việc thứ tự ở hai đầu tốt hơn dù thứ tự chung kém hơn. Cả hai mô hình có khoảng 80% hẹp hơn mức cần (72–75% kết quả nằm trong khoảng).

## ω, κ và P(κ > 0)

- ω chung 0,66 [0,59; 0,72], τ 0,155, 9.821 cặp. Theo ngành từ 0,42 (Dịch vụ tài chính) đến 0,97 (Ngân hàng; giới hạn 0,94 trong ICC, Q2). Mọi ngành nằm trong [0, 1] với xác suất ≥ 0,74 (thấp nhất là Ngân hàng).
- Hậu nghiệm v1.0 tại 03/12/2026 (prior 2019–2022, cộng Q cho bốn năm chưa cập nhật): κ tháng 0,037 (P > 0 = 0,86), κ quý 0,106 (0,83), κ năm 0,458 (0,91). Quy về mỗi tháng, κ gần bằng nhau ở mọi tầm (0,037; 0,035; 0,038), nên kiểm định ghi trước "κ tăng theo tầm" (P = 0,72; 0,83; 0,88) chủ yếu phản ánh đơn vị đo.
- IC hạng của ICC 2019–2022: tháng 0,036 (t 1,1), quý 0,047 (t 0,9), năm 0,152 (t 3,2). Độ phủ ICC 61% (Q1).

## Điểm dừng đã gặp

- Q1: độ phủ ICC 61%, sát ngưỡng 60%; phần lớn mã thiếu ICC có P/B cao.
- Q2: ω Ngân hàng 0,97; giới hạn 0,94 trong phương trình ICC.
- Q8: v1.0 thua 0.9 ở mọi tầm theo IC; vẫn làm web, mặc định 0.9.
- Không cần mở holdout, không đổi chân trang pháp lý, không xóa file.

## Kết quả review

- Reviewer mô hình: không thấy nhìn trước tương lai; ICC, Kalman, quy tắc ML/baseline đúng; số trong validation_v3.md khớp CSV. Đã sửa: lỗi `bayes.run` ở commit cũ (N1); báo thêm dốc trong kỳ (V1); cộng Q cho thời gian không cập nhật (V2, làm P(κ tháng > 0) giảm từ 0,874 xuống 0,858); bộ lọc lấy các kỳ kết thúc sau mốc prior (V4); phương sai giữa các chuỗi (N3); nhóm biến động cho mã thiếu (N2); thêm test (N10). Ghi chú trong validation_v3.md: κ theo đơn vị mỗi tháng (V3), phần dư hiệu chỉnh của bản kiểm định (V5), Khối B lạc quan (N8), ω 2019–2020 bằng prior (N6).
- Reviewer web: 19/20 số khớp JSON; không từ cấm, không giá bằng tiền. Năm lỗi nghiêm trọng đã sửa: thẻ `</div>` thừa làm vỡ bố cục, header trang mã, ω sau giới hạn ở câu ROE, câu kết luận mục 5 che lỗi hiệu chỉnh (fm-0.9 tầm tháng có dốc −0,37), và P(vượt) dưới 50% với ước lượng dương (đã giải thích trên trang). Các mục vừa phần lớn đã sửa; chi tiết và các mục còn lại ở PROGRESS.md.

## Ảnh

docs/screens/v3/: `hero_1440.png`, `dots_1440.png`, `icc_1440.png`, `miss_1440.png`, `learn_1440.png`, `trust_1440.png`, `compare_1440.png`, `stock_VCB_1440.png`, `stock_FPT_375_vi.png`, `index_375_vi.png`.
