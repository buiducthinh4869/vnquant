# Chẩn đoán: LightGBM đối chứng, tầm month (04/12/2026)

LightGBM dùng cùng đặc trưng, học lại đầu mỗi năm trên các kỳ đã thực hiện. Không dùng để dự báo.

- rank IC đoạn kiểm định: Fama–MacBeth 0.0586, LightGBM 0.0113 (35 kỳ).
- Chênh (LightGBM trừ Fama–MacBeth): -0.0472, t Newey–West -1.91.
- Số tháng LightGBM cao hơn: 16 / 35.

Chưa thấy khác biệt rõ giữa hai mô hình. Không tìm thêm tương tác.
