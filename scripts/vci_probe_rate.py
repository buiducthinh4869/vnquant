"""Mục g (tốc độ) và vài kiểm tra nốt. Chỉ gọi trading.vietcap.com.vn.
Đo 1, 2, 5 request/giây, mỗi mức 30 giây. Dừng ngay khi gặp 429/403."""
import sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import requests

HOST = "https://trading.vietcap.com.vn"
IQ = HOST + "/api/iq-insight-service/v1"
H = {"Accept": "application/json", "Content-Type": "application/json", "Referer": HOST + "/", "Origin": HOST,
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
S = requests.Session(); S.headers.update(H)
S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=20))
syms = pd.DataFrame(S.get(HOST + "/api/price/symbols/getAll", timeout=30).json())
live = syms[(syms["type"] == "STOCK") & syms["board"].isin(["HSX", "HNX", "UPCOM"])]
print("so co phieu dang niem yet (HSX+HNX+UPCOM):", len(live), "| DELISTED:", int(((syms["type"] == "STOCK") & (syms["board"] == "DELISTED")).sum()))

def gap(sym, count):
    t0 = time.time()
    try:
        r = S.post(HOST + "/api/chart/OHLCChart/gap-chart", timeout=15, json={"timeFrame": "ONE_DAY", "symbols": [sym], "to": int(time.time()), "countBack": count})
        return r.status_code, time.time() - t0, len(r.content), (len(r.json()) if r.ok else 0)
    except Exception as e: return type(e).__name__, time.time() - t0, 0, 0

print("\n=== g1. Toc do: gap-chart countBack=10 (nho), tung ma mot")
allsyms = live["symbol"].tolist()
for rate in (1, 2, 5):
    n, start, futs = rate * 30, time.time(), []
    with ThreadPoolExecutor(20) as ex:
        for i in range(n):
            time.sleep(max(0, start + i / rate - time.time()))
            futs.append(ex.submit(gap, allsyms[i % len(allsyms)], 10))
        res = [f.result() for f in futs]
    codes = pd.Series([str(x[0]) for x in res]).value_counts().to_dict()
    lat = pd.Series([x[1] for x in res])
    print(f"   {rate} req/s: {n} lan goi trong {time.time()-start:.1f}s, ma tra ve {codes}, do tre trung vi {lat.median():.2f}s, p95 {lat.quantile(.95):.2f}s, rong {sum(1 for x in res if x[3]==0)}")
    if any(x[0] in (403, 429) for x in res): print("   !! bi chan"); sys.exit(2)
    time.sleep(5)

print("\n=== g2. Thoi gian tai lich su day du (30 ma ngau nhien, 1 req/s)")
lat = []; size = []
for s in live["symbol"].sample(30, random_state=3):
    t = time.time(); c, d, b, k = gap(s, 10000); lat.append(d); size.append(b); time.sleep(max(0, 1 - (time.time() - t)))
L = pd.Series(lat); print(f"   gap-chart: trung vi {L.median():.2f}s, p95 {L.quantile(.95):.2f}s, trung binh {sum(size)/len(size)/1e3:.0f} KB, rong {sum(1 for b in size if b < 10)}")
lat = []; size = []
for s in live["symbol"].sample(10, random_state=4):
    t = time.time(); r = S.get(f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": 0, "size": 1000}, timeout=30)
    lat.append(time.time() - t); size.append(len(r.content)); time.sleep(max(0, 1 - (time.time() - t)))
print(f"   price-history size=1000: trung vi {pd.Series(lat).median():.2f}s, max {max(lat):.2f}s, trung binh {sum(size)/len(size)/1e6:.2f} MB")

N = len(live); pages = 0
for s in live["symbol"].sample(25, random_state=5):
    j = S.get(f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": 0, "size": 1}, timeout=30).json()
    pages += -(-((j.get("data") or {}).get("totalElements") or 0) // 1000); time.sleep(0.4)
ppm = pages / 25
print("   so trang 1000 dong trung binh moi ma (25 ma):", ppm)
for rate in (1, 2, 5):
    print(f"   uoc tinh: {N} ma tai {rate} req/s: gap-chart {N/rate/60:.1f} phut; price-history {N*ppm/rate/60:.1f} phut")
D = 241
print(f"   them {D} ma huy niem yet tai 1 req/s: gap-chart +{D/60:.1f} phut")

print("\n=== e3. Cac ma DELISTED ma gap-chart tra rong: price-history co khong")
time.sleep(1)
dl = syms[(syms["board"] == "DELISTED") & (syms["type"] == "STOCK")]["symbol"].tolist()
empty = []
for s in dl:
    c, d, b, k = gap(s, 10000); time.sleep(0.35)
    if k == 0: empty.append(s)
got = []
for s in empty:
    j = S.get(f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": 0, "size": 1}, timeout=30).json(); time.sleep(0.35)
    if ((j.get("data") or {}).get("totalElements") or 0) > 0: got.append(s)
print(f"   gap-chart rong {len(empty)}; price-history co du lieu cho {len(got)}; van rong: {sorted(set(empty) - set(got))}")
print("   thu them ma khong co trong getAll:")
for s in ("DVD", "VTF", "HLA", "BBT"):
    j = S.get(f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": 0, "size": 1}, timeout=30).json(); time.sleep(0.35)
    print("     ", s, "trong getAll:", bool((syms["symbol"] == s).any()), "| price-history:", (j.get("data") or {}).get("totalElements"))
