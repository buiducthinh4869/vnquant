#!/usr/bin/env bash
# Sổ ghi dự báo sống hằng tuần (Thịnh duyệt 30/12/2026). Task Scheduler gọi tối thứ Sáu 18:30 (chạy bù khi máy mở lại).
# 1. tải dữ liệu, đặc trưng, dự báo fm-1.0 (vnq cycle; tháng mới thì ước lượng lại λ̂)
# 2. đóng băng bảng xếp hạng tuần; rổ tháng nếu là phiên hình thành; chấm sổ (ledger tự commit)
# 3. xuất atlas sang D:/pa-stocks, commit data/stocks, push lên main của trang cá nhân; push vnquant
# Lỗi ở bước nào thì dừng ở đó; nhật ký ở data/logs/weekly_YYYYMMDD.txt.
set -euo pipefail
cd /d/vnquant
export PYTHONPATH=/d/vnquant PATH="/c/Program Files/Git/cmd:$PATH"
LOG="data/logs/weekly_$(date +%Y%m%d).txt"
PY=".venv/Scripts/python.exe -X utf8"
exec > >(tee -a "$LOG") 2>&1
echo "== $(date '+%F %T') bắt đầu"
$PY -m vnq cycle
$PY -m vnq rank-weekly
$PY -m vnq form-baskets
$PY -m vnq score
git push -q origin v5 && git push -q origin v5:main
cd /d/pa-stocks
git fetch -q origin
git merge -q --ff-only origin/main
cd /d/vnquant
$PY -m vnq atlas-export --skip-publish --dest D:/pa-stocks/data/stocks
cd /d/pa-stocks
git add data/stocks
if ! git diff --cached --quiet; then
  git commit -q -m "Stock atlas: weekly data $(date +%F)"
  git push -q origin HEAD:main
fi
echo "== $(date '+%F %T') DONE"
