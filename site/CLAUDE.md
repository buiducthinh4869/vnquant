# vnquant website

Static site, served by GitHub Pages from the `site/` folder of `buiducthinh4869/vnquant` (target URL https://buiducthinh4869.github.io/vnquant/; Pages stays off until `docs/legal/` holds Vietcap's written permission, see `docs/legal.md`). Plain HTML, CSS and JavaScript. No build step, no framework. `.nojekyll` must stay. Relative paths only, so the site works under `/vnquant/` and from `python -m http.server` in `site/`.

Design system: the one of Thinh's personal site (`buiducthinh4869.github.io`, its CLAUDE.md, sections Design rules, Bilingual rule, Housing atlas, Storm atlas). This file only records what is specific to vnquant; when the two disagree, the personal site wins, except where noted below.

## Files

- `index.html`: the one page, "Stock atlas" / "Bản đồ cổ phiếu" (prompt v2, docs/PLAN_v2.md). Status line at the top (model version, data date, grade per horizon, failure criteria H1–H4), the sticky bar (`.at-bar.vq-bar`: horizon pills Month / Quarter / Year, stock search, sector), then seven sections and three details blocks:
  1. `#baskets` "Rổ theo dõi của mô hình, tháng MM/YYYY": frozen top and bottom baskets side by side (`vnq_baskets.js`).
  2. `#ledger` "Kết quả đến nay": the full ledger, official results from the launch, the trial block apart (`vnq_ledger.js`).
  3. `#rank` "Mô hình xếp các mã ra sao?": beeswarm, basket members outlined, top and bottom 5 labelled, Play over frozen weekly rankings (`vnq_rank.js`; screener in a details block, `vnq_screen.js`).
  4. `#why` "Vì sao?": heatmap sector × signal group (`vnq_why.js`).
  5. `#mech` "Cơ chế nào đang có phần bù?": small multiples of cumulative payoffs (`vnq_mech.js`) and the sector streamgraph of foreign and broker net buying (`vnq_flows.js`).
  6. `#stock` "Một mã cụ thể": `vnq_stock.js` (estimates, profile, events, signals, past forecasts) and `vnq_stock2.js` (relative index with 80% fan, contributions over time, basket history).
  7. `#track` "Kiểm định lịch sử": calibration by tenth and IC by year (`vnq_hist7.js`), test portfolio and grades (`vnq_track.js`). Never live results.
  Details: `#about` Methods, `#rules` Publication rules (A–I in plain words), `#changelog`.
- Old pages (`stock.html`, `stocks.html`, `screener.html`, `mechanisms.html`, `signals.html`, `reliability.html`, `methods.html`) are redirect stubs to `index.html#...&go=<section>`.
- `assets/style.css`, `assets/site.js` (copied from the personal site), `assets/vnq_core.js` (`window.VQ`: loading, language, numbers, colours, tooltip, hash state `VQ.st` / `VQ.set`, events `state` and `hover-stock`, `VQ.lazy`, `VQ.place`, `VQ.player`), `assets/vnq_page.js` (bar, status line, `#go=`). Each JS file under 40 KB, own `TX` table, redraws on `langchange`.
- Load order: `site.js`, D3 7.9.0 (cdnjs, defer), `vnq_core.js`, `vnq_page.js`, then the section scripts (defer).
- `data/`: written only by `python -m vnq publish` (and `ledger.json` / `ledger.csv` copied from `ledger/` by it). Never edit by hand.
- `_shots/`, `_old/`: local only (gitignored).

## Bilingual rule

As on the personal site: every visible text exists twice, `<span data-l="en">…</span><span data-l="vi" lang="vi">…</span>`; each `<html>` carries `data-title-en` and `data-title-vi`. Text drawn by scripts lives in each file's `TX` table. Numbers: EN `1,234.5`, VI `1.234,5`; signed shares `+1.2%` / `−0.4%` (U+2212); dates EN `3 Dec 2026`, VI `03/12/2026`. Stock names: `name_vi` in VI; in EN `name_en`, else `name_vi`.

Vietnamese wording: short sentences, no strong adjectives, no quotation marks for emphasis, no long dashes for asides. Say what the data are consistent with ("phù hợp với", "thường cao hơn khoảng X%", "ước lượng cho thấy"); never "chứng minh", "khẳng định", "làm tăng", "gây ra". English the same ("is associated with", never "causes", "proves").

## Design rules

- Colours: the personal site's palette (paper `#faf9f5`, ink `#23272b`, muted `#6b6f72`, rule `#e4e1d8`, accent `#1f5f7a` for links and focus only, accent-soft `#c9dbe2`). No dark mode.
- Up and down: beats the market `--up #9a5b2c` (warm brown from the Housing price ramp), trails it `--down #4e6876` (slate). Both pass contrast against paper (≥ 3:1), the CVD check and the normal-vision check of the dataviz validator; the slate fails its chroma floor (it reads close to grey), which is accepted because every up or down value also carries its + / − sign and its side of the zero line.
- Gate: a result that did not pass its test is drawn in `--none #b9b5ac` and the sentence says "no clear difference yet" / "chưa thấy khác biệt rõ". Forecast colours follow the horizon's grade (A or B: coloured; C: grey). Signals follow their own gate (|t| ≥ 2 in 2010–2019 and the sign set before estimation). Grey is never hidden and never coloured like a real result.
- Signal groups (categorical, fixed order, the Housing atlas segment colours, already validated): trend and reversal `#2a6fc0`, liquidity, size, risk `#d9632e`, investor flows `#179a6c`, fundamentals `#5a4ac4`. Always with a legend.
- Fonts, reading width, breakpoint, justified paragraphs, no ornaments: as on the personal site. No isobar mark (not agreed for this site). Atlas pages (index, stock, signals, track record) use `.at-head`: h2 question on the left, `.at-how` in the 40rem right column; then the figure: `.hs-bar` controls, `.hs-take` (at most two sentences), `.hs-plot`, legend, note. The Methods page uses the Research-page grid (h2 in a 14rem rail).
- No regression tables, standard errors or test names in the main text; they sit in a `details.vq-methods` block (Signals, Methods).
- Tap targets ≥ 40 px (44 px on touch). Keyboard: chart rows and marks with a tooltip have `tabindex="0"`; rows that open a stock also open on Enter. `prefers-reduced-motion`: no transitions (there are no animations).
- Must work at 375 px with no horizontal scroll (check with `scripts/shots.py`, which prints `scrollWidth`).

## Legal (do not change without Thinh's confirmation)

- Footer on every page, two lines: "Dữ liệu gốc: Vietcap, dùng với sự cho phép cho mục đích phi thương mại." and "Nội dung chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư." (EN: "Source data: Vietcap, used with permission for non-commercial purposes." / "Research only. Not investment advice.").
- No ads, fees, affiliate links or links to open brokerage accounts. No raw data: no price series, no volume, no API; only derived numbers (estimates, ranges, ranks, signal payoffs, returns over the market, relative-return indexes, basket results). The ledger CSV holds only derived numbers and is allowed (prompt v2). Vietcap analyst ratings and target prices (in `company.parquet`) are never published.

## Data contract (`site/data/`, from `vnq/publish.py`)

- `meta.json`: `status`, `data_date`, `generated_at`, `n_symbols`, `universe_month`, `first_year`, `config`, `split`, `stocks`, `n_screener`, `model_version`, `horizons` ["month", "quarter", "year"].
- `forecasts_{month,quarter,year}.json`: `forecast_date`, `data_date`, `grade` {grade, ic_mean, ic_t, n}, `calib` {slope, n}, `universe`, `top` (30 rows), `all` (every ranked stock: s, mu, lo, hi, p, d tenth, g groups, k top 3 signals), `past` {dates, symbols, mu} and `past_kind` ("frozen": weekly rankings from `ledger/frozen/weekly`, month only, once there are two; else "rebuilt"). Returns are shares over the market from the next session's open. Calibration, grades and IC use only outcomes with end date ≤ min(T, 2022-12-31) until the holdout is opened.
- `baskets.json`: latest frozen basket {id, formed_on, first_session, model_version, status official | trial, file, top / bottom [20 rows: s, names, sector, vol, mdd3, beta, adv20, new, est {month, quarter, year: mu, lo, hi, p, rank}], top_out, bottom_out, summary}, `grades`. Estimates are the frozen ones.
- `ledger.json` (+ `ledger.csv`): from `python -m vnq score`, see `vnq/ledger.py`: `official` and `trial` {launch, baskets (newest first, per horizon top / bottom / spread results, stocks, misses with decomposition and events, corrections), cumulative [[date, top, bottom, spread, market]], counts, criteria}, `weekly`, `stocks` (per stock basket history), `integrity`.
- `stock/{SYM}.json`: as before (horizons month, quarter, year; profile; feature_pct; history), plus `rel` [[date, index]] (return relative to the market, 5 years, every 5 sessions, 100 at the start; not a price) and `contrib` [[date, {trend, liquidity, flows, fundamentals, missing, base}]] (month estimate, last 36 months).
- `screener.json`: unchanged.
- `mechanisms.json`: `features`, `groups`, `cum` {dates, seg, hi_vol, lam, bounds}, `flows` {months, sessions, sectors, foreign, prop} (VND bn net buying per sector and month).
- `track_record.json`: per horizon `ic` (no live dates), `ic_valid`, `ic_holdout`, `ic_year` [[year, mean, n, segment]], `calib` {valid, holdout: [[tenth, mean estimate, mean actual, n]]}; month also `portfolio` (valid and holdout only) and `dsr` {sr_month, dsr, n_trials, n_months}.

## Workflow

1. `python -m vnq publish` (after `vnq model prep`), then serve: `cd site; python -m http.server 8765`.
2. Screenshots at 1440 and 375 px, EN and VI: `python scripts/shots.py http://127.0.0.1:8765/<page> <name> [--vi]`; compare with the personal site's `housing.html` the same way.
3. Before publishing: the stage 5 reviewer (docs/PLAN.md) checks every number on the page against the JSON and the JSON against `results/`.
