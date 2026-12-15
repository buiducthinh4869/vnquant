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
