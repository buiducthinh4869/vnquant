# Stock atlas: spec chung cho các phần làm song song (v6, 15/12/2026)

Đọc trước: `D:\vnquant\docs\PLAN_v6.md` (mục Phần B, nhất là B2–B4), `D:\buiducthinh4869.github.io\CLAUDE.md` (Design rules, Housing atlas, Trade atlas, Hero version 2.0), `D:\vnquant\site\CLAUDE.md` (quy tắc chữ, màu, pháp lý, hợp đồng dữ liệu cũ). Trang cá nhân thắng khi khác nhau.

PERSONAL cho việc này = worktree `D:\pa-stocks` (nhánh `stock-atlas`; thư mục `D:\buiducthinh4869.github.io` là của phiên khác đang làm atlas thương mại điện tử: KHÔNG đọc ghi ở đó trừ CLAUDE.md và tệp atlas cũ để tham khảo; KHÔNG commit, KHÔNG push: người điều phối commit). Không sửa tệp của atlas khác (trade_*, housing_*, carbon_*, storm, atlas_toc.*). Không đụng `assets/ecom_*.js` (việc của người khác).

## Ai sở hữu tệp nào (chỉ sửa tệp của mình)

| Phần | Tệp JS (mỗi tệp < 40 KB) | CSS | HTML trong stocks.html |
|---|---|---|---|
| Điều phối | stocks_core.js (`window.SA`), stocks_sect.js (màu ngành), stocks_bar.js (thanh trang), stocks_terms.js | stocks.css | đầu trang, PRIMER, ABOUT, chân trang |
| A. Hero | stocks_hero_core.js, stocks_hero_city.js, stocks_hero_flat.js, stocks_hero_story.js, stocks_hero_panel.js (tách thêm nếu cần, tiền tố stocks_hero_) | stocks_hero.css | giữa `<!-- HERO:BEGIN -->` và `<!-- HERO:END -->`; thẻ script ở dòng `<!-- SCRIPTS:HERO -->` |
| B. Phần I–II | stocks_p1*.js, stocks_p2*.js | stocks_p12.css | giữa PART12:BEGIN/END; script ở `<!-- SCRIPTS:PART12 -->` |
| C. Phần III–IV | stocks_p3*.js, stocks_p4*.js | stocks_p34.css | giữa PART34:BEGIN/END; script ở `<!-- SCRIPTS:PART34 -->` |

Mỗi phần tự thêm `<link rel="stylesheet" href="assets/stocks_<x>.css?v=20261215a">` vào `<head>` ngay sau dòng stocks.css (dùng Edit, đọc lại tệp trước khi sửa vì người khác cũng sửa stocks.html). Cần thay đổi trong tệp của người khác (ví dụ một hàm mới trong SA): KHÔNG tự sửa; ghi vào báo cáo cuối, và tạm viết hàm trong tệp của mình.

## Lõi `window.SA` (assets/stocks_core.js, đọc mã để biết đủ)

- `SA.add(en, vi)`, `SA.t(k, vars)`; `SA.lang()`, `SA.vi()`; `SA.onLang(fn)` (vẽ lại khi đổi ngôn ngữ), `SA.onResize(fn)` (vẽ lại khi đổi độ rộng); `SA.reduced()`, `SA.dur(ms)`; `SA.touch()`, `SA.narrow()`.
- Số: `SA.nf(x, dp)` (EN 1,234.5; VI 1.234,5; dấu trừ U+2212), `SA.sp(v)` cho số đã là điểm % có dấu (+1,3% / −0,4%), `SA.pct(share)`, `SA.cap(bn)` vốn hóa (tỷ đồng), `SA.date(iso, short)`, `SA.qlab("2021Q3")`, `SA.name(r)`, `SA.secName(r)`, `SA.fold(s)` (bỏ dấu để tìm).
- Màu: `SA.C` (up `#9a5b2c`, down `#4e6876`, none `#b9b5ac`, ink, muted, rule, paper, accent, groups), `SA.UPS` (5 mã cao, hạng 1→5), `SA.DNS` (5 mã thấp, thấp nhất trước), `SA.heat(v, vmax)` (nhiệt ma trận PLAN_v4), `SA.rankCol(r, n)`, `SA.MC` (màu hai mô hình), `SA.PINC` (4 màu nhận diện mã ghim), `SA.pinCol(sym)`, `SA.secCol(code)` và `SA.SECT[code] = {c, en, vi}` (19 ngành ICB cấp 2, mã như "1700"; tệp stocks_sect.js nạp sau core).
- Dữ liệu: `SA.load("hero")` → Promise (bộ nhớ đệm, thử lại một lần), `SA.loadAll([...])`, `SA.stock(sym)` (data/stocks/stock/SYM.json, tải theo nhu cầu). `SA.lazy(el, fn)` vẽ khi gần màn hình; `SA.fail(el, err)` ghi chú lỗi.
- Thẻ rê chuột: `SA.tip.show(ev, title, lines)`, `SA.tip.move(ev)`, `SA.tip.hide()`; lines là `[[nhãn, giá trị, màu?], "dòng chữ"]`, dựng bằng textContent. `SA.stockLines(r, hz, hero)` cho các dòng chuẩn của một mã (ngành, vốn hóa, hạng, ước lượng hiệu chỉnh và thô, tỷ lệ vượt nhóm hạng, P/E·P/B·ROE, độ tin cậy). `SA.beatOf(hero, rank, hz)`.
- Trạng thái và hash (replaceState): `SA.st = {s: [mã ghim], h: "month"|"quarter"|"year", sv: "3d"|"2d", th: "dark"|"light", gl: ""|"full"|"lite"|"flat", m: "fm-0.9"|"struct-1.0"}`; `SA.set(k, v)`; `SA.on(k, fn)` với k = "s" (danh sách ghim đổi), "h", "sv", "th", "m", "focus" (mã vừa được chọn), "full" (đã đủ 4 mã); `SA.pin(sym)`, `SA.unpin(sym)`, `SA.active(default)` (mã cuối cùng được ghim). Mặc định h = quarter.
- Mọi hình theo thanh trang: tầm `SA.st.h`, các mã ghim `SA.st.s`, mã đang xem `SA.active("HPG")`.

## Dữ liệu `data/stocks/` (chỉ đọc; ghi bởi `python -m vnq atlas-export`)

Đọc tệp thật để biết cấu trúc. Tóm tắt:
- `meta.json`: version, data_date, n_stocks, holdout {from, opened:false}, valid, n_trials, gates {scoreboard {model {hz: verdict}}, tier1}, sources [{k, en, vi, licence, url}], repo, changelog [{version, date, en, vi}].
- `hero.json`: data_date, n (235), calib, raw (hệ số cho tầm), beat {hz: {top5, bottom5, dec[10, thấp nhất trước], n_dates}}, verdict {hz: none|weak|signal}, b_within {hz}, stocks [{s, n_vi, n_en, sec (mã ICB2), sec_vi, sec_en, sub (nhóm con khối D hoặc null), cap (tỷ đồng), pe, pb, roe (%), r [hạng 3 tầm], cal [ước lượng hiệu chỉnh, điểm %, 3 tầm], raw [thô], dc (cú sốc chi phí quý hiện tại, điểm %, chỉ mã khối D)}], past [{d, s [mã theo ước lượng giảm dần], m [ước lượng thô tháng, %], y [lợi suất vượt thị trường thực tế tháng sau, %]}] (2016-01 đến 2022-11, mỗi tháng), past_live {dates [{d, r, m}]} (2023 trở đi: chỉ ước lượng, KHÔNG có kết quả), tier1_pass (false).
- `top_bottom.json` (như site/CLAUDE.md của vnquant: stocks [{s, n_vi, n_en, sec_vi, sec_en, bd, cap, pe, pb, roe, m, p, lo, hi, r, alt}], past, gate), `scoreboard.json` (rows {model {hz: ic, wins, n, q5q1, lo90, hi90, t, n_ind, b_within, inflation, verdict, ic_y}}, calib, raw, beat), `diag.json` (failmap, sectors, deciles, signals, ablation, decomp, corr, posterior, waterfall, coverage, states), `forecasts_v3.json`, `posterior.json`, `calib.json`, `model_compare.json`, `icc.json`, `screener.json`.
- `tier1.json` (khối D, tầng 1): gate {rho_dgm {mean, t, df, lo90, hi90, n_q}, hit_dgm {...}, rho_gr, n_sectors, n_sectors_pos, pass_rho, pass_hit, pass_sectors, pass (false)}, window ["2019Q1","2022Q3"], sectors [{k, en, vi, n_firms, n_obs, rho, hit, rho_gr, pi, pi_lo, pi_hi, mae_model, mae_naive}], quarters [[q, rho, hit, n]], series {sector: [[q, cost_index (2019 = 100), gm_median (%, đến 2022Q3)]]}, groups {nhóm con: {sector, en, vi, members, w {hàng hóa: trọng số}, out, lag, sign}}, excluded {mã: lý do}, firms {mã: {group, hist [[q, ΔGM dự báo, ΔGM thật] điểm %], sigma, live_q, dc, dc_in, dfx, sigma_miss}}.
- `stock/SYM.json` (như vnquant: horizons, profile, feature_pct, contrib, history (không có kết quả), v3 {now, icc, fade, roe, ab, past [[ngày, ước lượng, kết quả hoặc null]]}).

## Quy tắc (mọi phần)

- Song ngữ: chữ tĩnh trong HTML là `<span data-l="en">…</span><span data-l="vi" lang="vi">…</span>`; chữ do script vẽ nằm trong bảng `SA.add(en, vi)` của tệp đó. Tiếng Việt câu ngắn, không tính từ mạnh, không ngoặc kép nhấn mạnh, không gạch dài.
- Không câu nhân quả: không "làm tăng", "gây ra", "chứng minh", "khẳng định", "causes", "proves"; không "tốt", "tăng mạnh", "giảm mạnh" (EN: "good", "surge", "plunge"). Nói "mô hình ước lượng", "thường", "phù hợp với", "is associated with".
- Không số gõ tay trong HTML: mọi số lấy từ JSON. Dòng trích dẫn hằng số (ví dụ "2020–2022", "0,4% một vòng") đặt trong phần tử có `data-num-ok`.
- Không giá, không khối lượng, không giá trị khớp, không khuyến nghị hay giá mục tiêu. Không lợi suất thực tế nào sau 2022.
- Kết quả khối D (tầng 1) luôn kèm nhãn "thăm dò" / "exploratory" và nói rõ chưa qua cổng: tầng 1 không đạt (tỷ lệ đúng chiều 51%, cần ≥ 55%).
- Cổng: kết quả không qua phép thử vẽ màu `SA.C.none` và câu nói "chưa thấy khác biệt rõ".
- Thiết kế: giấy, mực, Newsreader (đọc) và Be Vietnam Pro (nhãn), khung 72rem từ 1000px, cột chữ 40rem; mỗi mục `section.at-sec` có `.at-head` (h2 câu hỏi bên trái, `p.at-how` bên phải), rồi hình: `.hs-bar` điều khiển, `p.hs-take` (tối đa hai câu, sinh từ dữ liệu), `.hs-plot`, chú giải, ghi chú. Không bảng hồi quy, sai số chuẩn, tên phép thử trong phần chính (để trong `details`). Không trang trí, bóng, gradient, chữ in hoa toàn bộ.
- 375 px không cuộn ngang; vùng chạm ≥ 44 px trên cảm ứng (40 px chuột); bàn phím: phần tử có thẻ rê chuột có `tabindex="0"`, Enter mở/chọn; reduced-motion: không chuyển cảnh.
- Mọi hình vẽ lại khi `SA.onLang` và `SA.onResize`.
- SVG dùng class riêng (`sa-svg`), không dùng `cp-svg`.

## Kiểm thử tại chỗ

Máy chủ tĩnh đã chạy ở http://127.0.0.1:8811/ (gốc D:\pa-stocks). Ảnh chụp: Python hệ thống có Playwright (`python`, KHÔNG phải venv của vnquant), ví dụ viết một script nhỏ trong thư mục scratch của bạn, chụp `http://127.0.0.1:8811/stocks.html` ở 1440 và 375 px, EN và VI (bấm nút `button[data-lang=vi]`), in lỗi console và `document.documentElement.scrollWidth`. Lưu ảnh vào `D:\vnquant\report\shots\atlas\dev_<phần>\`. `node --check <tệp>` cho cú pháp. Kích thước: `wc -c assets/stocks_*.js`.

## Báo cáo cuối của mỗi phần

Danh sách tệp, kích thước, những gì đã làm theo PLAN_v6, những gì chưa, các thay đổi cần ở tệp người khác, ảnh đã chụp, lỗi console còn lại.
