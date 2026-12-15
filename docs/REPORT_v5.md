# Báo cáo v5

## Giai đoạn 0 (15/12/2026)

- Đã làm: kiểm kê bảng parquet và độ phủ theo năm của các khoản mục BCTC cho khối D (docs/INVENTORY_v5.md).
- Phát hiện: dữ liệu có đủ doanh thu, giá vốn, SG&A, nợ vay theo quý từ 2018. Chưa có thuyết minh chi phí theo yếu tố (Vietcap có mục này, chưa tải), không có doanh thu bộ phận, không có trạng thái ngoại tệ ròng.
- File: vnq/v5/inventory.py, results/v5/inventory_*.csv, docs/INVENTORY_v5.md.

## Giai đoạn 1 (15/12/2026)

- Đã làm: chẩn đoán fm-0.9 và struct-1.0 theo năm, nhóm tín hiệu, ngành, vốn hóa, trạng thái thị trường; bỏ từng nhóm; phân rã sai số; tương quan hai mô hình; kỳ độc lập và bootstrap khối; b_within; bảng 10 nhóm (docs/DIAG_v5.md).
- Kết quả chính: fm-0.9 có tín hiệu ở tầm tháng (Q5−Q1 sau phí +2,5%/tháng, t NW 2,3, 33 kỳ độc lập), tín hiệu yếu ở tầm quý (+4,8%, t NW 1,97, 11 kỳ); tầm năm chỉ có 2 kỳ độc lập. struct-1.0 chưa thấy khác biệt. Nhóm cơ bản mang phần lớn tín hiệu; nhóm thanh khoản, quy mô, beta làm giảm IC.
- Vì sao 2022 mất tín hiệu: giá trị (BM), quy mô, beta và thanh khoản đi ngược kỳ vọng trong năm thị trường giảm, phân tán cao, còn ROE, EP vẫn đúng chiều; mô hình chậm đổi hướng vì tiên nghiệm dấu chiếm 75% λ. Chưa trả lời được vì sao các nhóm đổi chiều (cần dữ liệu ký quỹ, lãi suất).
- Reviewer: không thấy rò rỉ; đã sửa phần phân rã sai số, câu chuyện 2022, quy tắc t, sai số chuẩn, số lần thử (97).
- Giới hạn: kết quả 2020–2022 lạc quan vì cấu hình chọn trên chính đoạn này; trên 2015–2019 fm-0.9 tầm tháng không có tín hiệu (IC −0,009).
- File: vnq/v5/diag.py, results/v5/diag_*.csv, docs/DIAG_v5.md.

## Giai đoạn 2 (15/12/2026)

- Đã làm: trình bày lại trang chủ. Bỏ tầm tuần. Thêm:
  - bảng "Tin được đến đâu?" cho ba tầm;
  - ước lượng hiệu chỉnh b_within làm mặc định;
  - tỷ lệ vượt thực tế theo nhóm hạng;
  - sáu thẻ "Mô hình làm gì";
  - bản đồ thất bại theo năm × nhóm và theo ngành;
  - hiệu chỉnh mười nhóm;
  - mục Bayes của struct-1.0;
  - chế độ so sánh ghim mã, ngành;
  - trang ngành (khung);
  - câu nhận định đầu trang mã.

  #dots bị bỏ; #learn, #trust và bảng kỹ thuật vào Phương pháp. Mọi số đọc từ scoreboard.json, diag.json, do `vnq publish` ghi.
- Kiểm: ảnh chụp 1440 và 375 px, EN và VI, cho index, stock, sector: không lỗi console, không cuộn ngang. 140 test qua. JS lớn nhất 37 KB.
- Còn để ngỏ: QUESTIONS_v5 Q8 (dòng bản thử giữ vì status dev), Q9 (cột P(vượt) trên thẻ trang mã).

## Giai đoạn 3 (15/12/2026)

- Đã làm: khảo sát nguồn cho khối D (docs/DATA_v5.md), bảng ánh xạ ngành đăng ký trước (docs/IO_MAP_v5.md), câu hỏi Q10–Q14.
- Phát hiện:
  - Thuyết minh chi phí theo yếu tố của Vietcap có ở 76–82% báo cáo năm 2018–2025, kèm ngày công bố (trung vị 86 ngày sau cuối năm). Bản quý chỉ 35–46% và lẫn số lũy kế, nên chỉ dùng bản năm.
  - Không có doanh thu bộ phận và trạng thái ngoại tệ.
  - World Bank Pink Sheet đủ cho phần lớn đầu vào (CC BY 4.0) nhưng thiếu thép, hạt nhựa, clinker, lợn hơi.
  - Cục Thống kê, NHNN, giá trong nước, kế hoạch ĐHĐCĐ: tạm dừng vì chưa rõ điều khoản hoặc ngày công bố.
- Điểm dừng theo PLAN_v5: khối D chỉ có khoảng 15 quý trước holdout (2019Q2–2022Q4), dưới 50% khoảng 2010–2026 (Q10). Số lần thử 97/100, giai đoạn 4–5 sẽ vượt ngưỡng (Q14).
- Chưa nhìn lợi suất hay kết quả kinh doanh nào theo các chỉ báo khối D.
- File: docs/DATA_v5.md, docs/IO_MAP_v5.md, docs/QUESTIONS_v5.md, vnq/v5/fetch_note.py, results/v5/note_coverage_{year,quarter,sector}.csv, data/raw/v5/SOURCES.md (không commit).
