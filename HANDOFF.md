# HANDOFF (v6, 15/12/2026, phiên 4)

Kế hoạch: docs/PLAN_v6.md. Spec atlas: docs/ATLAS_SPEC.md. Trang cá nhân làm ở worktree `D:\pa-stocks` (nhánh `stock-atlas`, đã push lên main 1ef72e09). `D:\buiducthinh4869.github.io` (main) là của phiên khác: không đụng.

Đã xong và commit: tầng 1 (cổng không đạt), DSR Q2, atlas-export + test, qa_atlas.py, chuyển hướng site/, toàn bộ stocks.html (hero, thanh trang, Phần I–IV, About), cache tag `?v=20261215g`, mục Stock atlas trong CLAUDE.md của trang cá nhân. Test vnquant: 152 passed. Báo cáo: docs/REPORT_v6.md.

Đã push (15/12/2026): trang cá nhân 1ef72e09 (QA trực tiếp 62/62), vnquant v5 → main. Còn lại: các mục nhỏ trong REPORT_v6 "Chưa sửa" và QUESTIONS_v6.

Phiên 4, sau push: Thịnh quyết QUESTIONS_v6 (xem cuối tệp). Đang làm: hero v2 (bỏ kể chuyện theo cuộn, chọn bằng tab today|past|cost, khối 3D mềm có bóng) do subagent trong D:\pa-stocks; xong thì xem ảnh report/shots/atlas/hero_v2, qa_atlas --quick, commit, rebase origin/main, push HEAD:main, QA trực tiếp.

## Hero v2: bản sửa nhanh ĐÃ PUSH (272fc66e, QA trực tiếp 62/62): bỏ cuộn kể chuyện (chip thành tab), nền sáng, khung Hôm nay là đường chân trời theo vốn hóa, ánh sáng mềm + bóng, camera xoay chậm khi rảnh. Phần dưới là đặc tả bản đầy đủ nếu muốn làm tiếp (khối bo cạnh, Phát lại quá khứ, đèn hiệu mã ghim, nhãn nổi, cửa sổ sáng ban đêm).
Yêu cầu của Thịnh: bỏ kể chuyện theo cuộn (cuộn chỉ là cuộn trang); người xem chọn bằng tab; khối 3D rõ, mềm, trực quan; "sống động, không như biểu đồ chết". Trang trực tiếp vẫn là hero cũ (đã push, chạy được).
Đặc tả đầy đủ: ba tab `v=today|past|cost` (Hôm nay: chiều cao = |ước lượng đã hiệu chỉnh| theo tầm của thanh trang, màu nâu/xanh theo chiều, xám khi verdict none; Quá khứ: chọn tháng 2016-01..2022-11, nút Phát, nắp màu = kết quả tháng sau, đếm 2020–2022 = 22/35; Khối chi phí: xám vì cổng không đạt). Nền sáng mặc định. Sống động: mọc lên theo sóng, camera xoay chậm khi rảnh, nắng trôi nhẹ, sương và bầu trời, cửa sổ sáng ban đêm, di chuột nâng khối, đèn hiệu cho mã ghim, nhãn nổi 5 cao/5 thấp; chỉ chạy khi hero trong khung nhìn; tắt hết khi giảm chuyển động.
Ghi chú kỹ thuật (đã khảo sát):
- Chỉ `stocks_hero_*.js` dùng `SA.H`: thay cả 6 tệp tự do. qa_atlas chỉ cần `#sa-hero` có con.
- stocks_core.js: đổi `th` mặc định "dark" → "light" ở `S.st` và `DEF`; thêm khóa hash `v` (readHash, DEF, writeHash).
- Số liệu: 235 mã; trên thị trường 136/128/145 (tháng/quý/năm); phân vị 97 của |cal| 1,69/2,94/15,95 (dùng chia chiều cao theo tầm); verdict tháng signal, quý weak, năm none; past 83 kỳ, p97 |m| 1,9; tầng 1 có 62 mã, 33 mã trong hero.
- Khối bo cạnh: không dùng RoundedBoxGeometry từ CDN (import `three` trần, cần import map; đường /+esm tải three lần hai). Tự làm: hộp đơn vị nhiều đoạn + thuộc tính dấu, vá MeshStandardMaterial bằng onBeforeCompile (p = sgn·max(s/2 − r, 0) + n·r, chia lại cho tỷ lệ instance); hình học gốc vẫn là hộp nên raycast và bóng giữ nguyên.
- Bố cục tệp: _core (giao diện, tầng, tải three, treemap có lề, bậc màu), _stage (camera tự căn, tween chiều cao/màu, nhập liệu, nhãn), _city (khối bo cạnh instanced, bệ ngành, đèn bán cầu + nắng, bóng ở tầng full), _flat (SVG), _panel (thẻ, danh sách ẩn top-10, nút góc), _views (thay _story: tab, chọn tháng, khối chi phí, mount, mất WebGL). stocks.html: bỏ `.sah-pin`, `.sah-steps`; giữ `.sah-const[data-num-ok]`; cache tag `?v=20261215i`; cập nhật gạch đầu dòng hero trong CLAUDE.md của trang.
- Kiểm: node --check, < 40 KB/tệp, `python -X utf8 scripts/qa_atlas.py --root D:/pa-stocks --quick`, ảnh vào report/shots/atlas/hero_v2/, rồi commit trong D:\pa-stocks, `git fetch; git rebase origin/main; git push origin HEAD:main`, QA trực tiếp.

## Cập nhật 30/12/2026
- Hero: một phiên khác đã làm tiếp sau 272fc66e (Market city v3 rồi v4 ngày 15/12: thành phố kính trên bản đồ phố tối, mỗi ngành một màu, phát lại các tháng cũ, nhãn nổi, đèn hiệu mã ghim; khung như atlas thương mại). Đặc tả "Hero v2" ở trên đã lỗi thời; xem mục Stock atlas trong CLAUDE.md của trang cá nhân.
- Dữ liệu trang: data_date 03/12/2026 (parquet tải 04/12). Làm mới khi có số cuối tháng 12: `vnq daily` (hoặc backfill tăng thêm), `vnq db`, `vnq features --freq month`, dự báo, `vnq publish`, `vnq atlas-export --dest D:\pa-stocks\data\stocks` (worktree phải ở origin/main), `scripts/qa_atlas.py`, push. Holdout vẫn đóng.

## Mở holdout (30/12/2026, Thịnh chọn "mở một lần")
- Trước khi mở: cài H1 trong vnq/model/report.py (h1_test; chạy thử trên 2020–2022: IC 0,0515 → 0,0752, t 1,72), commit results/final_config.json (fm-0.9, quy tắc chọn sẵn) và results/v3/final_config_v3.json (struct-1.0, confirmed).
- Lệnh: `python -m vnq model holdout --open-holdout` (ghi results/holdout_report.md, holdout_h1.json, holdout_oos_*.parquet, holdout_decomposition_month.csv, experiments.jsonl stage holdout) rồi `python -m vnq model holdout-v3 --open-holdout` (results/v3/holdout_v3.md). KHÔNG chạy lại lần hai: lock ghi results/holdout_opened.jsonl.
- Sau đó: phân tích sai số (năm, ngành, nhóm tín hiệu, hiệu chỉnh) → docs/HOLDOUT_v6.md; đưa lên atlas (atlas-export: holdout opened, chỉ số gộp, không lợi suất từng mã); cập nhật dữ liệu `vnq daily` cho bảng xếp hạng mới.

## Atlas: bài kiểm tra cuối (30/12/2026, sau khi mở holdout)
- Xong: `atlas_export.holdout_json()` ghi `data/stocks/holdout.json` (chỉ số gộp, không mã nào; test kiểm). meta.holdout = {from, to 2026-11-30, opened, opened_at}.
- Trang: mục `#sa-test` (assets/stocks_test.js) sau "Tin được ước lượng đến đâu"; đoạn About/primer đã sửa "holdout đã mở một lần". Đã push personal site 618dca16.
- Còn: khi `vnq cycle --force month` (đang tải dữ liệu Vietcap) xong: `.venv/Scripts/python.exe -X utf8 -m vnq atlas-export --dest D:/pa-stocks/data/stocks`, rồi commit data/stocks trong D:/pa-stocks, push HEAD:main, QA live.
- Đề xuất chờ Thịnh: fm-1.0 bỏ ILLIQ/SIZE/BETA; hiệu chỉnh lại theo cửa sổ lăn; báo cáo so cả thị trường lẫn bình quân đều; dừng struct-1.0; chạy lại sổ ghi tuần (xem docs/HOLDOUT_v6.md).

## Triển khai 5 đề xuất (Thịnh đồng ý 30/12/2026) — đang làm
- Kế hoạch: results/live_config.json (fm-1.0: bỏ ILLIQ/SIZE/BETA, cửa sổ hiệu chỉnh 36 tháng, mốc bình quân đều, struct-1.0 nghỉ) + vnq/model/live.py; publish.horizon và ledger dùng live; ledger MODELS = (fm-1.0,); Windows Task Scheduler chạy `vnq cycle` + rank-weekly + atlas-export tối thứ Sáu.
- Không chỉnh siêu tham số trên holdout: h, w lấy nguyên từ final_config.json.
- XONG 30/12/2026 16:45: fm-1.0 sống (results/live_config.json, vnq/model/live.py), dự báo 29/12 đóng băng (results/frozen/*/2026-12-29.fm-1.0.json), bảng tuần đóng băng, sổ ghi dòng chính = fm-1.0, mốc bình quân đều (basket ew/exc_ew; track_record cột 6). Atlas cập nhật dữ liệu 29/12, QA live 0 FAIL.
- Rổ tháng đúng lịch đầu tiên của fm-1.0: thứ Sáu cuối tháng 1/2027 (29/01/2027).
- CÒN: đăng ký Task Scheduler "vnquant-weekly" (thứ Sáu 18:30, StartWhenAvailable) chạy `bash -lc /d/vnquant/scripts/weekly.sh` — bị chặn tự động, cần Thịnh duyệt. Lệnh PowerShell: Register-ScheduledTask -TaskName vnquant-weekly (xem lịch sử phiên 30/12). Chưa có thì chạy tay `bash scripts/weekly.sh` mỗi tối thứ Sáu.
- Lưu ý: trang atlas vẫn dùng khóa "fm-0.9" cho các hình kiểm định (đúng: kiểm định là của fm-0.9); xếp hạng hiện tại là fm-1.0, có ghi chú ở #sa-top và About.
