# vnquant website

**Moved (v6, 2026-12-15).** The display now lives on Thinh's personal site as the Stock atlas, `https://buiducthinh4869.github.io/stocks.html` (repo `buiducthinh4869.github.io`, its CLAUDE.md section "Stock atlas"; data in its `data/stocks/`, written only by `python -m vnq atlas-export --dest <personal>/data/stocks`). Every HTML page in this folder is now a redirect stub (meta refresh plus a link): `index.html` → `/stocks.html`, `stock.html?s=X` → `/stocks.html#s=X`, `sector.html` → `/stocks.html#sa-p3`, `methods.html` → `/stocks.html#sa-about`, the other old pages → `/stocks.html`. Keep `.nojekyll`. `site/data/` is still written by `vnq publish` so the data history stays in this repo. The notes below describe the old pages (kept in git history and in `assets/`) and still hold for the data contract.

Static site, served by GitHub Pages from the `site/` folder of `buiducthinh4869/vnquant` (target URL https://buiducthinh4869.github.io/vnquant/; Pages stays off until `docs/legal/` holds Vietcap's written permission, see `docs/legal.md`). Plain HTML, CSS and JavaScript. No build step, no framework. `.nojekyll` must stay. Relative paths only, so the site works under `/vnquant/` and from `python -m http.server` in `site/`.

Design system: the one of Thinh's personal site (`buiducthinh4869.github.io`, its CLAUDE.md, sections Design rules, Bilingual rule, Housing atlas, Storm atlas). This file only records what is specific to vnquant; when the two disagree, the personal site wins, except where noted below.

## Files

- `index.html`: the one page, "Stock atlas" / "Bản đồ cổ phiếu" (prompt v3, docs/PLAN_v3.md). Title, opening screen (`.vq-hero`: three numbers, `vnq_v3.js`; v5 removed the small scatter), status line, sticky bar, then:
  0. `#top` (v4, docs/PLAN_v4.md, `vnq_top.js`, `vnq_top_tx.js`, `vnq_top_panel.js`): five stocks furthest above and five furthest below the market at a chosen horizon (month, quarter, year; v5 dropped the week); term curves, stock × horizon matrix, small multiples; Play over the three horizons; past rankings (month, `past`). v5: estimates calibrated by default (`scoreboard.json` `calib`, button Raw uses `raw`); the right panel shows the realised beat rate of the stock's rank group (`beat`) instead of P(beat); the model follows `VQ.st.m` (chosen in `#compare`), with only a Back-to-fm-0.9 button here. Unnumbered, right after the status line.
  `#sb` (v5, `vnq_v5.js`): "How far can the estimates be trusted?", one row per horizon from `scoreboard.json`, verdict by the pre-registered rule.
  1. `#how` (v5, `vnq_v5.js`): six cards data → signals → λ → estimate (waterfall of the rank-1 quarter stock) → calibration → result, each with figure, verdict and formulas in a details block (`diag.json`).
  2. `#fail` (`vnq_v5b.js`): IC by year × signal group, and by sector (links to `sector.html`). 3. `#calib`: ten groups, vertical axis ±5% when it fits. 4. `#bayes`: struct-1.0 prior → end-2022 posterior of κ, β per horizon.
  5. `#icc`: ICC relative to the median against the 12-month return over the market, Play over quarter ends; not-due outcomes hollow on the axis (`vnq_icc.js`).
  6. `#miss`: estimate against outcome, cumulative fit with 90% band, Play by month, error decomposition below (`vnq_miss.js`).
  `#learn` and `#trust` (`vnq_learn.js`) and the v3 validation table (`.vq-cmp-t`, `vnq_cmp.js`) now sit in details blocks inside Methods (v5).
  7. `#compare`: cumulative top − bottom fifth after costs (2020–2022) and the model pills for the whole page (`vnq_cmp.js`); then `#baskets` and `#ledger` (unnumbered).
  8. `#track`: historical tests of fm-0.9.
  Details: `#fm09` (the fm-0.9 figures `#rank`, `#why`, `#mech`), `#about` Methods (with model v1.0), `#rules`, `#changelog`.
- Compare mode (`vnq_pin.js`, every page): pin up to 4 stocks (`#pin=HPG,FPT`) or 3 sectors (`#pins=8300`); the hash follows internal links; a sticky bar opens a comparison table.
- `sector.html?s=<ICB2 code>` (`vnq_sector.js`, v5 skeleton): ranked stocks of the sector, IC within the sector.
- `stock.html?s=SYM`: one stock (`body.vq-stockpage`; v5: a verdict sentence from the data and a pin button under the title, `vnq_pin.js`): `#stock3` (`vnq_stock3.js`: card of both models, ICC vs sector, ROE and fade, blocks A and B, past estimates) and `#stock` (fm-0.9 figures, `vnq_stock.js`, `vnq_stock2.js`). `VQ.goStock` opens this page when the current page has no `#stock`.
- Old pages (`stocks.html`, `screener.html`, `mechanisms.html`, `signals.html`, `reliability.html`, `methods.html`) are redirect stubs to `index.html#...&go=<section>`.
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
- v3 (`vnq/publish_v3.py`; percent values are in points, shares as fractions as noted):
  - `forecasts_v3.json`: `default_model`, `v1_loses_ic` {hz: bool}, `round_trip_cost`, `models` {fm-0.9 | struct-1.0: {week, month, quarter, year: {date, n, gate, conf, rows [[s, rank, mu, lo80, hi80, p_beat]]}}} (shares).
  - `model_compare.json`: `rows` (results/v3/compare_v3.csv: ic_mean, ic_t, q5_q1_net, calib_slope, slope_within, p_slope_pos, cover80, brier, n_periods), `valid_spread` {model: {hz: [[date, net spread]]}}, `ledger` (live counts per model, group, horizon).
  - `posterior.json`: `path` {hz: [[date, κ mean, κ sd, β mean, β sd]]} (validation run), `v1` {hz: {a, kappa, d_miss, beta: [mean, sd, P(>0)], as_of}}, `kappa_order`, `omega` [[sector, mean, lo90, hi90, n pairs]], `omega_all`, `omega_cutoff`.
  - `icc.json`: `frames` [{date, rows [[s, sector, ICC − median (points), 12-month return over the market (points) or null]]}].
  - `miss.json`: month, `models` {model: {dates, points [[period index, estimate, outcome]] (1 in 2 stocks), fit [[a, b, Vaa, Vab, Vbb]] cumulative, clustered by date, decomp [[date, rms common, rms idiosyncratic]]}} (points).
  - `calib_v3.json`: {model: {hz: {reliability [[stated p, share beat, n]], outside80 [[date, share]], brier}}}.
  - `stock/{SYM}.json` key `v3`: `now` {model: {hz: [rank, n, mu, lo, hi, p]}}, `icc` [[date, ICC − median, sector median]], `fade` {date, omega, med, path [[years, ROE]]}, `roe` [[known_date, ROE]], `ab` [[date, A, B]], `past` [[date, estimate, outcome or null]] (points; validation run before 2023, v1.0 from 2023).
- v4 (`vnq/publish_v4.py`, also `python -m vnq publish --top-only`): `top_bottom.json` {model, models, data_date, first_session, horizons (v5: month, quarter, year), gate {model: [3]}, stocks [{s, n_vi, n_en, sec_vi, sec_en, bd, cap (VND bn), pe, pb, roe (%), m, p, lo, hi (%, 3 horizons), r, alt {other model: {m, p, r, lo, hi}}}], past {model, hz month, kind, dates (< data_date, ≤ 52), n, r, m}}.
- v5 (`vnq/publish_v5.py`, also `python -m vnq publish --v5-only`; from `results/v5/diag_*`, `python -m vnq.v5.diag`):
  - `scoreboard.json`: `horizons`, `models`, `rule`, `rows` {model: {hz: ic, ic_t, wins, n, q5q1, lo90, hi90, t (bootstrap), t_nw, t_rule, n_ind, b_within, b_se, b_pooled, inflation, verdict none | weak | signal | reverse, ic_y [2020, 2021, 2022]}}, `calib` {model: {hz: factor applied to top_bottom values for the calibrated view}}, `raw` (factor for raw μ̂), `beat` {model: {hz: top5, bottom5, dec [10, lowest first], n_dates}}.
  - `diag.json`: `years`, `pseudo_until`, `failmap` {model: {hz: groups, rows [[year, ic, q5q1, win share]], group_ic [[year, ic per group]]}}, `group_valid`, `coverage` [[year, n reports, revenue, short-term debt, interest]], `sectors` {model: {hz: [[code, en, vi, ic 2020–22, ic 2022, n dates]]}}, `states`, `deciles` {model: {hz: [[decile, pred, y, lo90, hi90, beat]]}}, `signals`, `ablation`, `decomp`, `corr`, `posterior` {hz: {kappa, beta: {prior [mean, sd], post [mean, sd], p_pos}, as_of, v1_prior}}, `waterfall` {s, date, parts [[group, share]], mu, k}.
- `mechanisms.json`: `features`, `groups`, `cum` {dates, seg, hi_vol, lam, bounds}, `flows` {months, sessions, sectors, foreign, prop} (VND bn net buying per sector and month).
- `track_record.json`: per horizon `ic` (no live dates), `ic_valid`, `ic_holdout`, `ic_year` [[year, mean, n, segment]], `calib` {valid, holdout: [[tenth, mean estimate, mean actual, n]]}; month also `portfolio` (valid and holdout only) and `dsr` {sr_month, dsr, n_trials, n_months}.

## Workflow

1. `python -m vnq publish` (after `vnq model prep`), then serve: `cd site; python -m http.server 8765`.
2. Screenshots at 1440 and 375 px, EN and VI: `python scripts/shots.py http://127.0.0.1:8765/<page> <name> [--vi]`; compare with the personal site's `housing.html` the same way.
3. Before publishing: the stage 5 reviewer (docs/PLAN.md) checks every number on the page against the JSON and the JSON against `results/`.
