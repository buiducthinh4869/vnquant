"""Ảnh chụp trang để so với website cá nhân. Chạy: python scripts/shots.py <url> <tên> [--vi] [--sec id,id]
Cuộn hết trang để các mục nạp chậm (lazy mount) được vẽ, rồi ghi site/_shots/<tên>_{1440,375}.png (cả trang)
và <tên>_<id>_{1440,375}.png cho từng mục trong --sec. In lỗi console và chiều rộng cuộn ngang."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

url, name = sys.argv[1], sys.argv[2]
vi = "--vi" in sys.argv
secs = sys.argv[sys.argv.index("--sec") + 1].split(",") if "--sec" in sys.argv else []
widths = (1440, 375)
out = Path(__file__).resolve().parents[1] / "site" / "_shots"
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in widths:
        pg = b.new_page(viewport={"width": w, "height": 900})
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        if vi:
            pg.add_init_script("localStorage.setItem('lang','vi')")
        pg.goto(url, wait_until="networkidle")
        h = pg.evaluate("document.documentElement.scrollHeight")
        for y in range(0, h + 900, 600):
            pg.evaluate(f"window.scrollTo(0, {y})")
            pg.wait_for_timeout(120)
        pg.wait_for_load_state("networkidle")
        pg.wait_for_timeout(900)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        pg.screenshot(path=str(out / f"{name}_{w}.png"), full_page=True)
        for s in secs:
            el = pg.query_selector(f"#{s}")
            if el:
                el.screenshot(path=str(out / f"{name}_{s}_{w}.png"))
        print(f"{name} {w}px: scrollWidth {sw}, errors {errs[:6]}")
    b.close()
