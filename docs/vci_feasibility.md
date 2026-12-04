# Vietcap (VCI) có đủ làm nguồn giá không? Thử ngày 04/12/2026

## Kết luận

**Đủ làm nguồn giá chính cho mã đang niêm yết.** Không cần đăng nhập, không bị chặn trong lúc thử.

**Chưa đủ để backtest trước năm 2022**, vì thiếu các mã đã hủy niêm yết.

Nên lấy giá từ `price-history`: có giá gốc, giá điều chỉnh, khối lượng và khối ngoại từng ngày. Phải bỏ các dòng không có giao dịch.

Đây là địa chỉ không chính thức, Vietcap có thể đổi hoặc tắt bất cứ lúc nào. Chưa đọc điều khoản sử dụng.

## Bảng a–g

Bằng chứng nằm trong `docs/vci_probe_output.txt`, tìm theo tên mục ghi ở cột 3.

| Mục | Kết quả | Bằng chứng | Tin cậy |
|---|---|---|---|
| a. Độ sâu | REE, SAM từ 28/07/2000; HAP 04/08/2000; VNM 19/01/2006; FPT 13/12/2006. Trong 5 mã này, REE, SAM, HAP lùi trước 2006. `countBack` 10000 không bị cắt, không cần phân trang | `a.` | Cao với cổ phiếu; Vừa với chỉ số (thiếu phiên) |
| b. Nhiều mã/lần | Chỉ 1 mã. Gửi 2, 3, 10, 50, 100 mã đều nhận `[]` kèm HTTP 200. Phản hồi có trường `symbol` | `b.` | Cao |
| c. Điều chỉnh giá | Đã điều chỉnh cho cổ phiếu thưởng, cổ tức cổ phiếu, cổ tức tiền. 3/3 sự kiện cùng kết luận | `4.`, `c2.`, `r2` | Cao; Vừa cho quyền mua |
| d. Khối lượng | Đơn vị cổ phiếu, chỉ khớp lệnh, không điều chỉnh theo chia tách | `d.`, `d2.`, `r2` | Vừa (đối chiếu web ít) |
| e. Hủy niêm yết | `getAll` có 241 cổ phiếu `DELISTED`; 230 mã có lịch sử. Danh sách gần như chỉ đủ từ 2022 | `e.`, `e2.`, `e3.`, `r1` | Cao về hiện trạng |
| f. Dữ liệu khác | Có khối ngoại theo ngày, báo cáo tài chính (kèm ngày công bố), sự kiện | `vci_probe_iq`, `vci_probe_hist` | Cao là có; Vừa về chất lượng |
| g. Tốc độ | 1, 2, 5 request/giây: 0 lỗi. Tải hết 1.517 mã ở 1/giây: 25 phút (`gap-chart`) hoặc 96 phút (`price-history`) | `g1.`, `g2.`, `r6` | Vừa (mỗi mức 20–30 giây) |

## Chi tiết

### a. Độ sâu lịch sử

- Gửi `to` sớm hơn nến đầu tiên thì trả 0 nến, tức đã hết dữ liệu. `countBack` 5000, 10000, 20000 đều trả 4.978 nến FPT.
- `t` luôn là 00:00 UTC. Đổi sang giờ Việt Nam thành 07:00 cùng ngày, nên không lệch ngày. HPG khớp ngày với `price-history` 4.748/4.748.
- **Chỉ số thiếu phiên.** So với ngày giao dịch của REE: VNINDEX (từ 05/01/2004) thiếu 13 phiên (12 phiên năm 2008, 1 phiên năm 2009) và có thừa thứ Bảy 16/08/2008. HNXIndex (từ 14/07/2005) lệch 91 ngày, UPCoM (từ 25/06/2009) lệch 86 ngày. REE thuộc HOSE nên hai con số sau chỉ để tham khảo.

### c. Giá điều chỉnh

| Mã, ngày không hưởng quyền | Giá gốc trước → sau | Giá tham chiếu | Giá điều chỉnh trước → sau | Phép thử |
|---|---|---|---|---|
| MWG 16/06/2022, 1:1 | 147.700 → 79.000 | 73.900 | 69.516 → 74.363 | 147.700 / 2 = 73.850 |
| HPG 17/06/2022, 30% + 500đ | 31.000 → 23.200 | 23.500 | 15.866 → 15.690 | (31.000 − 500) / 1,3 = 23.462 |
| FPT 21/07/2025, 20:3 | 126.000 → 110.300 | 109.600 | 95.055 → 95.689 | 126.000 / 1,15 = 109.565 |

- Giá gốc rơi đúng tỷ lệ chia, giá điều chỉnh liền mạch. Nên giá đã điều chỉnh.
- Cổ tức tiền cũng được tính: hệ số HPG đổi 1,3214 lần; nếu chỉ chia cổ phiếu thì là 1,3000.
- Giá mở, cao, thấp, đóng điều chỉnh của `price-history` trùng `gap-chart` trên toàn bộ lịch sử HPG, FPT, MWG, VNM, REE.
- **Quyền mua cổ phiếu chưa chắc.** HPG 16/06/2017 ổn. VNM 29/01/2007: sàn không hạ giá tham chiếu (160.000) nhưng chuỗi điều chỉnh vẫn chia 1,053, nên lợi nhuận ngày đó thành +10,6% trong khi giá gốc tăng 5%.
- **EVE 19/01/2022**: −11% ở cả giá gốc lẫn điều chỉnh, vượt biên độ HOSE, không có sự kiện trong ±15 ngày. Chưa giải thích được.
- 30 mã HSX ngẫu nhiên có 869 phiên |thay đổi| > 7,5% từ 15/01/2013, nằm ở 10 mã. Nhiều mã có thể từng ở sàn có biên độ rộng hơn, nhưng chưa kiểm tra từng mã.

### d. Khối lượng

- **Đơn vị cổ phiếu.** FPT 18/07/2025: giá trị 822.800,73 triệu ÷ 6.512.306 = 126.346đ, gần giá gốc 126.000đ. Phép này cũng cho thấy khối lượng không điều chỉnh.
- **Đối chiếu web:** Vietstock ghi trung bình 5 phiên 11.560.420 và khối lượng phiên 04/12 đang chạy 3.760.900. Thay số đang chạy này vào chuỗi VCI thì ra đúng 11.560.420, tức **tổng** 4 phiên 30/11–03/12 khớp. Phiên 04/02/2026: VCI 145.541.970, Vietstock 145.418.100 (lệch 0,085%), Finhay "gần 145 triệu". Chưa đối chiếu được đủ 2–3 phiên riêng lẻ.
- **Không gồm thỏa thuận:** cột `v` bằng `totalMatchVolume` ở mọi phiên trước 2026 của 5 mã. Thỏa thuận nằm ở `totalDealVolume`.
- **Định nghĩa đổi theo thời gian (HPG):** 01/2021–08/2022 luôn chia hết cho 100; 9/2022 đến 5/2026 thì không, có thể do tính cả lô lẻ; từ 6/2026 `gap-chart` lại chia hết cho 100, còn `price-history` thì không. Ngày bắt đầu lệch khác nhau theo mã: REE 29/05/2026, HPG 05/06/2026, MWG 20/10/2026, VNM 25/11/2026. Dùng một nguồn chỉ bỏ được mốc 2026, không bỏ được mốc 9/2022.
- `accumulatedValue` của `gap-chart` **sai thang đo trước 2025** (khoảng 0,015–0,028 lần giá trị thật năm 2022 và 2024). Không dùng. `averagePrice` của `price-history` gồm cả thỏa thuận, không phải giá bình quân khớp lệnh.

### e. Mã đã hủy niêm yết

- FLC, ROS, HAI, AMD, GAB, KLF đều có lịch sử và nhãn `DELISTED`. POM nay ở UPCoM nên vẫn giao dịch. Giá cuối của ROS là 2.510đ, khớp nhadautu.vn; một bài khác ghi 2.520đ.
- 241 mã: `gap-chart` có 207, `price-history` bù thêm 23, còn 11 mã rỗng (BPW, CT5, DKH, HGA, HGC, IPH, MXC, PYU, T12, TAC, TS5).
- **Dòng giả ở cả hai endpoint.** FLC ngừng ngày 08/09/2022 nhưng `gap-chart` có thêm 460 dòng và `price-history` thêm 819 dòng, khối lượng 0 (HAI: 462 và 821; AMD: 338 và 697; KLF: 336 và 695). Trung bình mỗi mã `DELISTED` có 1.053 nến khối lượng 0. **Cắt mọi dòng sau phiên khớp lệnh cuối cùng.** Với mã đang niêm yết, nến khối lượng 0 là ngày không khớp lệnh, không phải lúc nào cũng là lỗi.
- **`gap-chart` bỏ sót phiên thật.** ROS thiếu 4 phiên có giao dịch, ví dụ 27/04/2022 (18.918.000 cổ phiếu), mà `price-history` có.
- **Danh sách không đủ cho quá khứ.** Trong 207 mã có nến ở `gap-chart`, 191 mã có phiên khớp lệnh. Năm của phiên cuối: 2016: 1, 2017: 3, 2021: 5, 2022: 26, 2023: 57, 2024: 28, 2025: 39, 2026: 32. Thử 4 mã cũ nhớ theo trí nhớ: HLA và BBT có, DVD và VTF không có trong `getAll`. Backtest trước 2022 sẽ chỉ thấy các công ty sống sót.

### f. Endpoint dùng được

Tất cả nằm trên `https://trading.vietcap.com.vn` và không đòi đăng nhập khi thử. `{IQ}` = `/api/iq-insight-service/v1`.

| Endpoint | Tham số | Trả về | Độ sâu (HPG) |
|---|---|---|---|
| `POST /api/chart/OHLCChart/gap-chart` | `timeFrame, symbols` (1 mã)`, to, countBack` | `o,h,l,c,v,t`, đã điều chỉnh | 15/11/2007 |
| `GET /api/price/symbols/getAll` | — | 3.896 mã, loại, sàn, ngành | Hiện tại |
| `GET /api/price/symbols/getByGroup` | `group=VN30` | Thành phần rổ | Hiện tại |
| `POST /api/price/symbols/getList` | `symbols` (100 mã được) | Bảng giá, khối ngoại, room | Trong ngày |
| `POST /api/market-watch/LEData/getAll` | `symbol, limit, truncTime` | Từng lệnh khớp | Trong ngày |
| `GET {IQ}/company/{mã}/price-history` | `timeFrame, page, size` (tối đa 1000) | Giá gốc và điều chỉnh, khối lượng, khối ngoại, room | 4.748 dòng, từ 15/11/2007 |
| `GET {IQ}/company/{mã}/proprietary-history` | như trên | Tự doanh | 1.921 dòng, từ 02/01/2019 |
| `GET {IQ}/company/{mã}/insider-transaction` | `page, size` | Giao dịch nội bộ | 236 dòng |
| `GET {IQ}/company/{mã}/financial-statement` | `section=INCOME_STATEMENT`, `BALANCE_SHEET`, `CASH_FLOW` | Số liệu quý và năm, ba trường ngày | 35 quý, 8 năm, từ quý 1/2018 |
| `GET {IQ}/company/{mã}/statistics-financial` | — | Chỉ số tài chính theo quý | 40 dòng |
| `GET {IQ}/events` | `ticker, fromDate, toDate, eventCode=DIV,ISS, page, size` | Ngày GDKHQ, ngày chốt, ngày công bố, tỷ lệ | 38 sự kiện, từ 2007 |
| `GET {IQ}/company/{mã}` và `{IQ}/company/details?ticker=` | — | Hồ sơ, số cổ phiếu | Hiện tại |

Lưu ý chất lượng:

- **Khối ngoại:** HPG từ 15/11/2007; REE từ 05/07/2007. Ở REE, dữ liệu null toàn bộ trước 2007, 77% null năm 2007, 36% năm 2008, gần 0% sau đó. Từ 2012, nhiều ngày bằng 0 và không phân biệt được "không giao dịch" với "thiếu".
- **Sự kiện có lỗi nhập:** FPT 07/11/2008 có ngày chốt 11/11/2009; MWG có ngày GDKHQ 26/03/2022 là thứ Bảy. Không có giá phát hành quyền mua, nên không tự tính được hệ số.
- **Ngày công bố báo cáo:** trong 420 quý của 12 mã, `createDate` muộn hơn `publicDate` ở 25 quý; `updateDate` muộn hơn cả hai trên 7 ngày ở 64 quý. Không rõ lần cập nhật đó có sửa số hay không, và chưa xác minh múi giờ của `createDate`. Số lấy về là bản hiện tại. Backtest nên dùng ngày muộn nhất trong ba ngày cộng 1 phiên; cách này **vẫn chưa loại hết** rủi ro nhìn trước tương lai. Nên chụp dữ liệu mỗi ngày từ nay.

Không dùng được: `POST /data-mt/graphql` (thân rỗng `{}`), `{IQ}/company/{mã}/foreign-trading` (404), `GET /api/market-watch/ForeignVolumeChart/getAll` (404, chưa thử POST).

`iq.vietcap.com.vn` không được gọi, vì phạm vi chỉ cho phép `trading.vietcap.com.vn`. Để tìm tên endpoint, có tải các file JavaScript công khai của trang `trading.vietcap.com.vn`; không tìm được gì từ đó.

### g. Tốc độ

| Loại gọi | 1/giây | 2/giây | 5/giây |
|---|---|---|---|
| `gap-chart`, 10 nến, 30 giây | 30/30 OK | 60/60 OK | 150/150 OK |
| `price-history`, 1.000 dòng, 20 giây | 20/20 OK | 40/40 OK | 100/100 OK (trễ trung vị 0,64 giây) |

Chưa gặp 429, 403 hay timeout nên chưa biết giới hạn thật. Chưa thử tải liên tục nhiều giờ.

Ước tính cho 1.517 mã (HSX 412, HNX 299, UPCoM 806):

| Cách tải | 1/giây | 2/giây | 5/giây |
|---|---|---|---|
| `gap-chart`, 1 lần gọi/mã | 25,3 phút | 12,6 phút | 5,1 phút |
| `price-history`, 3,8 trang/mã = 5.765 lần | 96,1 phút | 48,0 phút | 19,2 phút |

Thêm 241 mã hủy niêm yết ở 1/giây: `gap-chart` +4,0 phút; `price-history` khoảng +15 phút nếu cũng 3,8 trang. Số 3,8 là trung bình của 25 mã. Tải hết `price-history` cỡ 10 GB JSON thô.

## Rủi ro

1. Không chính thức, có thể tắt lặng lẽ: GraphQL cũ vẫn trả 200 nhưng thân rỗng. Kiểm tra cả `status` và `code` trong thân phản hồi, vì lỗi có thể nằm trong HTTP 200.
2. Giá điều chỉnh đổi mỗi khi có sự kiện mới. Lưu cả giá gốc và giá điều chỉnh.
3. Dòng giả sau khi ngừng giao dịch; `gap-chart` bỏ sót phiên.
4. Định nghĩa khối lượng đổi vào 9/2022 và giữa 2026.
5. Thiếu mã hủy niêm yết trước 2022.
6. Cập nhật cuối ngày chưa kiểm tra: lúc 10:36, `gap-chart` đã có nến dở 04/12 còn `price-history` mới đến 03/12.
7. Chưa có nguồn giá độc lập đối chiếu nhiều phiên.

## Khuyến nghị

1. Dùng VCI làm nguồn giá chính cho mã đang niêm yết: `price-history` cho lịch sử, `getAll` cho danh sách mã, `gap-chart` cho chỉ số (bổ sung phiên thiếu) và kiểm tra chéo.
2. Tải lần đầu ở 1 request/giây, khoảng 2 giờ, lưu parquet theo mã, mỗi ngày kiểm tra số phiên.
3. Còn thiếu: mã hủy niêm yết trước 2022; báo cáo tài chính trước 2018; nguồn giá thứ hai để kiểm tra chéo; điều khoản sử dụng của Vietcap.
4. Trước khi viết vào `vnq/`: đo giờ `price-history` có nến ngày mới, và thử tải liên tục khoảng 1 giờ.

## Nguồn web (đọc ngày 04/12/2026)

- FPT: ngày chốt 22/7, tỷ lệ 20:3 ([vneconomy](https://vneconomy.vn/fpt-chot-ngay-phat-hanh-hon-222-trieu-co-phieu-tang-von-len-tren-17-000-ty-dong.htm)). Ngày GDKHQ 21/07/2025 chỉ thấy trong tóm tắt kết quả tìm kiếm.
- MWG: "Ngày 16/6/2022, giá cổ phiếu MWG giảm xuống còn khoảng một nửa đúng vào ngày chia 1:1" ([24hmoney](https://24hmoney.vn/news/mwg-chia-tien-mat-co-tuc-bang-tien-mat-va-co-tuc-bang-co-phieu-c30a2841539.html)).
- HPG: GDKHQ cổ tức tiền 17/6, chốt 20/6 ([nguoiquansat](https://nguoiquansat.vn/lich-tra-co-tuc-bang-tien-cua-9-doanh-nghiep-60975.html), đọc qua tóm tắt tìm kiếm).
- Khối lượng HPG: [Vietstock](https://finance.vietstock.vn/hpg/thong-ke-giao-dich.htm) ("KLGD/Ngày (1 tuần) 11,560,420", "Nhiều nhất 52 tuần (04/02/2026) 145,418,100", "Ít nhất 52 tuần (04/12/2026) 3,760,900", trang ghi 10:28), và [Finhay](https://www.finhay.com.vn/en/ban-tin-chung-khoan-04-02).
- ROS: giá cuối 2.510đ, hủy niêm yết 5/9/2022 ([nhadautu](https://nhadautu.vn/tung-len-toi-200000-dong-co-phieu-ros-vua-bi-huy-niem-yet-voi-gia-2510-dong-cp-d68925.html)).
- Trang VSD không đọc được do lỗi chứng chỉ. Dòng "nguon web" trong output của `vci_probe_check.py` và ghi chú sự kiện trong `vci_probe_af.py` là chữ gõ sẵn trong script, không phải dữ liệu tải về.

## Ghi chú về script và vnstock

- `scripts/test_vci.py` giữ nguyên theo đề bài và **lỗi ở mục 4**, vì mục 2 gửi 3 mã nên nhận `[]`. Mục 5 chưa chạy; tốc độ đo ở `vci_probe_rate.py` và `vci_probe_review.py`.
- Cột "so phien v=0" ở `vci_probe_check.py` (mục c4) luôn bằng 0 do lọc trước khi đếm. Đừng dùng cột đó; số đúng ở mục r1.
- `requirements.txt` chưa có `requests`, chưa sửa vì ngoài phạm vi bước này.
- vnstock/vnai: không cài, không import. Quét tên file trên ổ C và D: 0 kết quả, 154 thư mục không có quyền đọc, bỏ qua WinSxS, Thùng rác và System Volume Information.
