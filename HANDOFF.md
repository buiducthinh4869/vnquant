# HANDOFF (v6, 15/12/2026, phiên 4)

Kế hoạch: docs/PLAN_v6.md. Spec atlas: docs/ATLAS_SPEC.md. Trang cá nhân làm ở worktree `D:\pa-stocks` (nhánh `stock-atlas`, commit WIP chỉ ở máy, mới nhất f44970cd). `D:\buiducthinh4869.github.io` (main) là của phiên khác: không đụng.

Đã xong và commit: tầng 1 (cổng không đạt), DSR Q2, atlas-export + test, qa_atlas.py, chuyển hướng site/, toàn bộ stocks.html (hero, thanh trang, Phần I–IV, About), cache tag `?v=20261215e`, mục Stock atlas trong CLAUDE.md của trang cá nhân. Test vnquant: 152 passed. Bản nháp docs/REPORT_v6.md (còn chỗ QA và review).

Đã push (15/12/2026): trang cá nhân 1ef72e09 (QA trực tiếp 62/62), vnquant v5 → main. Còn lại: các mục nhỏ trong REPORT_v6 "Chưa sửa" và QUESTIONS_v6.
1. QA: server `cd D:\pa-stocks; python -m http.server 8811 --bind 127.0.0.1`; `python -X utf8 scripts/qa_atlas.py --root D:/pa-stocks` (system python). Sửa lỗi.
2. Một reviewer code (phạm vi: tệp stocks_*, atlas_export, tier1) + một reviewer ảnh chụp (report/shots/atlas).
3. Điền REPORT_v6, PROGRESS.
4. Push trang cá nhân: trong D:\pa-stocks `git fetch origin; git rebase origin/main` (gộp WIP thành 1 commit), `git push origin stock-atlas:main`; chờ Pages; `python -X utf8 scripts/qa_atlas.py --base https://buiducthinh4869.github.io --quick`. Hỏng 3 lần thì revert.
5. vnquant: `git checkout main; git merge --no-ff v5; git push origin main` (không commit report/, results/final_config.json).
