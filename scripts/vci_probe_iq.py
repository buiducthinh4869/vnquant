"""Mục f: báo cáo tài chính, sự kiện, khối ngoại qua trading.vietcap.com.vn/api/iq-insight-service.
Chỉ gọi trading.vietcap.com.vn, cách nhau ít nhất 0,35 giây."""
import json, re, sys, time
import requests

HOST = "https://trading.vietcap.com.vn"
IQ = HOST + "/api/iq-insight-service"
H = {"Accept": "application/json", "Content-Type": "application/json", "Referer": HOST + "/", "Origin": HOST,
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
S = requests.Session(); S.headers.update(H); _last = 0.0

def get(url, **kw):
    global _last
    time.sleep(max(0, 0.35 - (time.time() - _last)))
    r = S.get(url, timeout=30, **kw); _last = time.time()
    if r.status_code in (403, 429): print("!! HTTP", r.status_code, url); sys.exit(2)
    return r

def desc(x, d=0):
    if isinstance(x, dict): return {k: desc(v, d + 1) for k, v in list(x.items())[:60]} if d < 2 else f"dict[{len(x)}]"
    if isinstance(x, list): return [f"list[{len(x)}]", desc(x[0], d + 1) if x else None]
    return x if not isinstance(x, str) else x[:40]

def probe(path, params=None, n=900):
    r = get(IQ + path, params=params)
    try: j = r.json()
    except Exception: print(f"\n[{path}] HTTP {r.status_code} khong phai JSON {r.text[:80]!r}"); return None
    print(f"\n[{path}] {params or ''} HTTP {r.status_code} status={j.get('status')} code={j.get('code')} msg={str(j.get('msg') or j.get('message'))[:120]}")
    print("   ", json.dumps(desc(j.get("data")), ensure_ascii=False, default=str)[:n])
    return j.get("data")

print("=== Ten endpoint trong ma web cong khai")
paths = set()
home = get(HOST + "/", headers={"Accept": "text/html"}).text
for p in sorted(set(re.findall(r'(?:src|href)="(/[^"]+\.js[^"]*)"', home))):
    if not re.search(r"main|remoteEntry|vietcap-core", p): continue
    t = get(HOST + p, headers={"Accept": "*/*"}).text
    for x in re.findall(r'["\'`]([A-Za-z0-9_\-/${}.:]*(?:iq-insight-service|gap-chart|symbols/get|market-watch|price-history|oreign|financial-statement)[A-Za-z0-9_\-/${}.?=&]*)["\'`]', t): paths.add(x[:120])
print("\n".join("   " + x for x in sorted(paths)[:60]) or "   khong thay")

print("\n=== Bao cao tai chinh")
d = probe("/v1/company/HPG/financial-statement", {"section": "INCOME_STATEMENT"})
if isinstance(d, dict):
    for k in ("years", "quarters"):
        rows = d.get(k) or []
        if rows:
            print(f"   {k}: {len(rows)} ky, {rows[0].get('yearReport')}/{rows[0].get('lengthReport')} -> {rows[-1].get('yearReport')}/{rows[-1].get('lengthReport')}")
            dk = [x for x in rows[0] if re.search(r"date|Date|publish|update|create", x)]
            print("   truong ngay:", {x: rows[-1].get(x) for x in dk})
for sec in ("BALANCE_SHEET", "CASH_FLOW"):
    d2 = probe("/v1/company/HPG/financial-statement", {"section": sec}, 300)
probe("/v1/company/HPG/statistics-financial", n=400)

print("\n=== Su kien")
for path, pr in [("/v1/events", {"ticker": "HPG", "fromDate": "20100101", "toDate": "20261231", "eventCode": "DIV,ISS", "page": 0, "size": 100}),
                 ("/v1/events", {"ticker": "HPG", "fromDate": "20100101", "toDate": "20261231", "eventCodes": "DIV,ISS", "page": 0, "size": 100}),
                 ("/v2/events", {"tickers": "HPG", "fromDate": "20100101", "toDate": "20261231", "eventCodes": "DIV,ISS", "page": 0, "size": 100})]:
    d = probe(path, pr, 700)
    c = (d or {}).get("content") if isinstance(d, dict) else d
    if isinstance(c, list) and c:
        print("   so dong:", len(c), "| khoa:", list(c[0])); break

print("\n=== Khoi ngoai theo ngay, lich su gia")
for path, pr in [("/v1/company/HPG/price-history", {"timeFrame": "ONE_DAY", "page": 0, "size": 5}),
                 ("/v1/company/HPG/price-history", {"page": 0, "size": 5}),
                 ("/v1/company/HPG/foreign-trading", {"page": 0, "size": 5}),
                 ("/v1/company/HPG/proprietary-history", {"timeFrame": "ONE_DAY", "page": 0, "size": 5}),
                 ("/v1/company/HPG/insider-transaction", {"page": 0, "size": 5}),
                 ("/v1/company/details", {"ticker": "HPG"}),
                 ("/v1/company/HPG", None)]:
    probe(path, pr, 700)
