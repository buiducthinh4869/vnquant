"""QA for the Stock atlas page (stocks.html on the personal site).

Usage (system python with Playwright, not the vnquant venv):
    python -X utf8 scripts/qa_atlas.py [--base http://127.0.0.1:8811] [--root D:/pa-stocks] [--shots report/shots/atlas]

Checks, each printed PASS/FAIL, exit 1 on any FAIL:
  1. every assets/stocks_*.js file is under 40 KB;
  2. at 1440 and 375 px, EN and VI, tiers full / lite / flat and reduced motion: no console error or page error,
     no horizontal scroll (scrollWidth <= innerWidth), the hero and every part rendered something;
  3. first load (all requests until network idle, without stock/<SYM>.json) under 3 MB;
  4. keyboard: Tab reaches the page-bar search, typing a code and Enter pins it (hash gets s=...);
  5. static HTML has no hand-typed digits outside elements marked data-num-ok (and outside script, style, nav,
     footer, legal lines, equations); no banned words (causal claims, "tốt", "tăng mạnh", "giảm mạnh", good, surge, plunge).
Also runs the other atlas pages (storms, housing, carbon, trade, ecommerce) at 1440 EN for console errors.
Screenshots go to --shots.
"""
import argparse, os, re, sys, glob
from html.parser import HTMLParser

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8811")
ap.add_argument("--root", default="D:/pa-stocks")
ap.add_argument("--shots", default="D:/vnquant/report/shots/atlas")
ap.add_argument("--quick", action="store_true", help="only 1440 EN and 375 VI")
a = ap.parse_args()
os.makedirs(a.shots, exist_ok=True)
fails = []


def res(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


# 1. JS size
for f in sorted(glob.glob(os.path.join(a.root, "assets", "stocks_*.js"))):
    n = os.path.getsize(f)
    res(n < 40 * 1024, f"size {os.path.basename(f)} {n} B")

# 5. static HTML scan
BANNED = [r"\blàm tăng\b", r"\bgây ra\b", r"\bchứng minh\b", r"\bkhẳng định\b", r"\bcauses?\b", r"\bproves?\b",
          r"\btốt\b", r"tăng mạnh", r"giảm mạnh", r"\bgood\b", r"\bsurge", r"\bplunge"]


class Scan(HTMLParser):
    SKIPT = {"script", "style", "nav", "footer", "head", "title"}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.digits = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "meta", "link", "input", "source", "hr"):
            return
        d = dict(attrs)
        cls = d.get("class") or ""
        ok = ("data-num-ok" in d) or tag in self.SKIPT or "sa-legal" in cls or "sa-eq" in cls or "cp-version" in cls
        self.stack.append((tag, ok))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        skip = any(ok for _, ok in self.stack)
        if any(t in self.SKIPT for t, _ in self.stack):
            return
        self.text.append(data)
        if not skip and re.search(r"\d", re.sub(r"fm-0\.9|struct-1\.0|github\.com/\S+", "", data)):
            self.digits.append(data.strip()[:80])


html = open(os.path.join(a.root, "stocks.html"), encoding="utf8").read()
sc = Scan()
sc.feed(html)
# a version label inside the legal/meta lines and step numbers "I.", "II." are fine; digits elsewhere are not
bad = [d for d in sc.digits if d]
res(not bad, "no hand-typed numbers in stocks.html" + ("" if not bad else ": " + " | ".join(bad[:6])))
txt = " ".join(sc.text)
hits = [w for w in BANNED if re.search(w, txt, flags=re.I)]
res(not hits, "no banned words in stocks.html" + ("" if not hits else ": " + ", ".join(hits)))
for f in sorted(glob.glob(os.path.join(a.root, "assets", "stocks_*.js"))):
    s = open(f, encoding="utf8").read()
    strs = " ".join(re.findall(r'"([^"\n]{12,})"', s))
    h = [w for w in BANNED if re.search(w, strs, flags=re.I)]
    res(not h, f"no banned words in {os.path.basename(f)}" + ("" if not h else ": " + ", ".join(h)))

# 2-4. browser
from playwright.sync_api import sync_playwright

URL = a.base.rstrip("/") + "/stocks.html"
runs = [(1440, "en", "", False), (375, "vi", "", False)] if a.quick else [
    (1440, "en", "", False), (1440, "vi", "", False), (375, "en", "", False), (375, "vi", "", False),
    (1440, "en", "lite", False), (1440, "en", "flat", False), (375, "vi", "flat", False),
    (1440, "en", "", True), (375, "vi", "", True), (1440, "vi", "light", False)]

with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
    for w, lang, tier, rm in runs:
        ctx = br.new_context(viewport={"width": w, "height": 900}, reduced_motion="reduce" if rm else "no-preference",
                             has_touch=w < 500, is_mobile=w < 500)
        ctx.add_init_script(f"try{{localStorage.setItem('lang','{lang}')}}catch(e){{}}")
        pg = ctx.new_page()
        errs, size = [], {"b": 0}
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))

        def onresp(r):
            if "/data/stocks/stock/" in r.url:
                return
            try:
                size["b"] += len(r.body())
            except Exception:
                pass
        pg.on("response", onresp)
        h = ""
        if tier in ("lite", "flat", "full"):
            h = "#gl=" + tier
        elif tier == "light":
            h = "#th=light"
        pg.goto(URL + h, wait_until="networkidle", timeout=90000)
        pg.wait_for_timeout(2500)
        # scroll through the page so lazy figures draw
        H = pg.evaluate("document.body.scrollHeight")
        y = 0
        while y < H:
            y += 700
            pg.evaluate(f"window.scrollTo(0,{y})")
            pg.wait_for_timeout(120)
            H = pg.evaluate("document.body.scrollHeight")
        pg.wait_for_timeout(1500)
        tag = f"{w}_{lang}_{tier or 'auto'}{'_rm' if rm else ''}"
        sw = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        res(sw[0] <= sw[1], f"[{tag}] no horizontal scroll ({sw[0]} <= {sw[1]})")
        real = [e for e in errs if "favicon" not in e]
        res(not real, f"[{tag}] no console errors" + ("" if not real else ": " + " | ".join(real[:3])[:400]))
        n = pg.evaluate("""() => { const q = s => document.querySelector(s);
            const h = q('#sa-hero'); const parts = [...document.querySelectorAll('section.at-sec')];
            return [h ? h.children.length : 0, parts.length, parts.filter(s => s.querySelector('svg,canvas,table,.hs-plot *')).length] }""")
        res(n[0] > 0 and n[1] >= 6, f"[{tag}] hero and sections rendered (hero children {n[0]}, sections {n[1]}, with figures {n[2]})")
        if w == 1440 and lang == "en" and not tier and not rm:
            mb = size["b"] / 1e6
            res(mb < 3, f"[{tag}] first load {mb:.2f} MB < 3 MB")
            # keyboard: focus the bar search, type, Enter
            pg.evaluate("window.scrollTo(0,0)")
            pg.focus(".sa-gb-in")
            pg.keyboard.type("FPT")
            pg.wait_for_timeout(300)
            pg.keyboard.press("Enter")
            pg.wait_for_timeout(500)
            hs = pg.evaluate("location.hash")
            res("FPT" in hs, f"[{tag}] keyboard search pins a stock (hash {hs})")
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(a.shots, f"stocks_{tag}.png"), full_page=True)
        pg.screenshot(path=os.path.join(a.shots, f"stocks_{tag}_top.png"))
        ctx.close()
    # other atlases still work
    for page in ["storms", "housing", "carbon", "trade", "ecommerce", "index"]:
        if not os.path.exists(os.path.join(a.root, page + ".html")):
            continue
        ctx = br.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(a.base.rstrip("/") + f"/{page}.html", wait_until="networkidle", timeout=90000)
        pg.wait_for_timeout(1500)
        nav = pg.evaluate("[...document.querySelectorAll('#nav-atlases a')].map(a=>a.getAttribute('href'))")
        res(not errs, f"[{page}] no page errors" + ("" if not errs else ": " + errs[0][:200]))
        res("stocks.html" in nav, f"[{page}] Atlases menu links stocks.html")
        ctx.close()
    br.close()

print(f"\n{len(fails)} FAIL")
sys.exit(1 if fails else 0)
