# Tầng 2: sự kiện cắt margin (ghi chép, 04/12/2026)

## Nguồn tìm được

- HOSE công bố danh sách chứng khoán không đủ điều kiện giao dịch ký quỹ qua API công khai của hsx.vn:
  - Danh sách hiện hành (73 mã, có ngày công bố và lý do): `https://api.hsx.vn/l/api/v1/1/securities/margin-trade?pageIndex=1&pageSize=500`
  - Mục tin "Giao dịch ký quỹ" (228 thông báo): `https://api.hsx.vn/n/api/v1/1/news/cate?aliasCate=tin-tuc/giao-dich-ky-quy&pageIndex=1&pageSize=500&promulgatingAgency=0`
- Thông báo cũ nhất: 01/2022. Tên thông báo bổ sung có mã chứng khoán. Danh sách theo quý nằm trong tệp đính kèm; chưa tìm được đường tải tệp đính kèm.
- HNX: trang hnx.vn lỗi chứng chỉ TLS khi tải tự động. Chưa thử tiếp.
- Báo chí (cafef, vneconomy, dnse): chủ yếu 2024–2026, ít bài trước 2022.
- Bản thô lưu ở data/raw/hose_margin/20261204/ (không commit).

## Số thông báo theo năm

| Năm | Bổ sung | Đưa ra | Danh sách quý | Thuộc đoạn |
|---|---|---|---|---|
| 2022 | 30 | 10 | 4 | kiểm định |
| 2023 | 40 | 6 | 1 | holdout |
| 2024 | 33 | 6 | 2 | holdout |
| 2025 | 30 | 8 | 3 | holdout |
| 2026 | 33 | 20 | 2 | holdout |

## Quyết định

Không ước lượng tầng 2 lúc này.

- Trước holdout chỉ có khoảng 30 thông báo bổ sung (năm 2022). Rừng nhân quả cần nhiều sự kiện hơn để ước lượng hiệu ứng khác nhau giữa các mã.
- Dùng sự kiện 2023–2026 bây giờ là nhìn vào đoạn holdout trước khi khóa cấu hình. Quy tắc khóa không cho phép.
- Tầng 2 không đi vào dự báo, nên bỏ qua không ảnh hưởng tầng 1.
- Sau khi mở holdout một lần, có thể chạy tầng 2 như phân tích mô tả trên toàn bộ 2022–2026, ghi rõ là phân tích sau.

Thời gian đã dùng: khoảng 40 phút trong giới hạn 2 giờ.
