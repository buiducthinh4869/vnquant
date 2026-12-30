# vnquant

Mô hình nghiên cứu xếp hạng cổ phiếu Việt Nam theo lợi nhuận kỳ vọng so với thị trường (tháng, quý, năm). Kết quả đăng trên Stock atlas của trang cá nhân: https://buiducthinh4869.github.io/stocks.html (từ v6, 15/12/2026; `site/` ở đây chỉ còn trang chuyển hướng).

- Kế hoạch đầy đủ: docs/PLAN.md. Tiến độ: docs/PROGRESS.md. Pháp lý dữ liệu: docs/legal.md.
- Dữ liệu gốc: Vietcap, dùng với sự cho phép cho mục đích phi thương mại. Nội dung chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư.

## Cài đặt (Windows, Python 3.12)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
```

Không cần khóa API. Client chỉ gọi endpoint đọc dữ liệu công khai, tối đa 1 request/giây (tính chung cho mọi tiến trình qua tệp data/logs/.vci_gate).

## Thứ tự chạy

```powershell
python -m vnq backfill --run backfill_YYYYMMDD   # tải toàn bộ lịch sử, có resume (vài giờ)
python -m vnq normalize                          # thô jsonl.gz -> data/parquet
python -m vnq db                                 # bảng theo thời điểm + view DuckDB
python -m vnq qa                                 # data/logs/qa_YYYYMMDD.md
python -m vnq features --freq month,week         # đặc trưng -> data/parquet/features_*.parquet
python -m vnq model prep                         # ghép lợi nhuận vượt tương lai (holdout bị che)
python -m vnq model fm                           # λ̂ Fama–MacBeth, kiểm định tương tác
python -m vnq model grid; python -m vnq model grid_nm   # lưới cấu hình trên 2020–2022
python -m vnq model report; python -m vnq model survivorship; python -m vnq model gbm
python -m vnq model final                        # results/final_config.json, rồi commit
python -m vnq model holdout --open-holdout       # mở holdout MỘT lần
python -m vnq publish                            # site/data/*.json (đầu vào của atlas-export)
python -m vnq atlas-export --dest <repo trang cá nhân>/data/stocks   # 4 kiểm tra rồi mới chép; không sửa tay data/stocks
python -X utf8 scripts/qa_atlas.py [--base https://buiducthinh4869.github.io]   # QA trang (system python có Playwright)
python -m vnq daily                              # cập nhật hằng ngày (sau giờ giao dịch)
```

## Thư mục

| Thư mục | Nội dung | Commit |
|---|---|---|
| vnq/ | Code: client VCI, tải, làm sạch, đặc trưng, mô hình, publish | có |
| tests/ | Test trên dữ liệu giả có đáp án | có |
| data/ | Dữ liệu thô, parquet, DuckDB, log | không |
| results/ | Cấu hình, nhật ký thử nghiệm, báo cáo, dự báo đóng băng | có (trừ *.parquet) |
| site/ | Trang chuyển hướng sang stocks.html (xem site/CLAUDE.md) | có |
| docs/ | Kế hoạch, tiến độ, pháp lý, ghi chép | có |
| _attic_dnse/ | Code cũ dùng DNSE, giữ lại để tham khảo | không |
