"""Kiem tra lai theo nhan xet cua reviewer. Chi goi trading.vietcap.com.vn, cach nhau it nhat 0,35 giay (tru phan do toc do)."""
import sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import requests

HOST = "https://trading.vietcap.com.vn"; IQ = HOST + "/api/iq-insight-service/v1"
H = {"Accept": "application/json", "Content-Type": "application/json", "Referer": HOST + "/", "Origin": HOST,
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
S = requests.Session(); S.headers.update(H); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=20)); _last = 0.0

def req(m, u, **kw):
    global _last
    time.sleep(max(0, 0.35 - (time.time() - _last))); r = S.request(m, u, timeout=60, **kw); _last = time.time()
    if r.status_code in (401, 403, 429): print("!! HTTP", r.status_code, u); sys.exit(2)
    return r

def full(s):
    out, p = [], 0
    while True:
        j = req("GET", f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": p, "size": 1000}).json()
        if j.get("status") != 200: raise RuntimeError(f"{s}: status {j.get('status')}")
        d = j["data"]; c = d["content"]; out += c; p += 1
        if not c or len(out) >= d["totalElements"]: break
    df = pd.DataFrame(out)
    if len(df): df["d"] = df["tradingDate"].str[:10]; df = df.sort_values("d").reset_index(drop=True)
    return df

def gap(s):
    j = req("POST", HOST + "/api/chart/OHLCChart/gap-chart", json={"timeFrame": "ONE_DAY", "symbols": [s], "to": int(time.time()), "countBack": 10000}).json()
    if not j: return pd.DataFrame(columns=["d", *"ohlcv"])
    g = pd.DataFrame({k: pd.to_numeric(pd.Series(j[0][k])) for k in "tohlcv"})
    g["d"] = pd.to_datetime(g["t"], unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.strftime("%Y-%m-%d"); return g

print("=== r1. Dong thua trong price-history so voi gap-chart")
for s in ("FLC", "HAI", "ROS", "AMD", "KLF", "POM"):
    p, g = full(s), gap(s); x = p[~p["d"].isin(g["d"])]; lv = p.loc[p["totalMatchVolume"].fillna(0) > 0, "d"].max(); glv = g.loc[g["v"] > 0, "d"].max()
    print(f"\n{s}: price-history {len(p)}, gap-chart {len(g)}, dong chi co o price-history {len(x)} ({x['d'].min()} -> {x['d'].max()}), phien cuoi khop lenh>0: ph {lv} / gap {glv}")
    a = p[p["d"] > lv]; print(f"   sau phien cuoi: {len(a)} dong, khop lenh>0: {int((a['totalMatchVolume'].fillna(0) > 0).sum())}, so gia dong cua khac nhau: {a['closePrice'].nunique()}; gap-chart sau phien cuoi: {int((g['d'] > glv).sum())} nen, tong nen v=0: {int((g['v'] == 0).sum())}")
    if len(x): print("   dong thua theo nam:", x["d"].str[:4].value_counts().sort_index().to_dict(), "| trong do khop lenh = 0 hoac null:", int((x["totalMatchVolume"].fillna(0) == 0).sum())); print(x[["d", "closePrice", "totalMatchVolume", "totalDealVolume", "totalVolume"]].iloc[[0, -1]].to_string(index=False))

print("\n=== r2. So toan bo o/h/l/c (dieu chinh) va khoi luong giua hai endpoint")
for s in ("HPG", "FPT", "MWG", "VNM", "REE"):
    m = full(s).merge(gap(s), on="d"); r = []
    for a, b in (("openPriceAdjusted", "o"), ("highestPriceAdjusted", "h"), ("lowestPriceAdjusted", "l"), ("closePriceAdjusted", "c")):
        e = (m[a] / m[b] - 1).abs(); r.append(f"{b}: lech>0,1% {int((e > .001).sum())}, max {e.max():.4f}")
    y = m[m["d"] < "2026"]; print(f"   {s}: {len(m)} ngay | {' ; '.join(r)} | v khac totalMatchVolume truoc 2026: {int((y['v'] != y['totalMatchVolume']).sum())}/{len(y)}; tu 2026: {int((m['v'] != m['totalMatchVolume'])[m['d'] >= '2026'].sum())}; ngay dau lech 2026: {m.loc[(m['d'] >= '2026') & (m['v'] != m['totalMatchVolume']), 'd'].min()}")
    if s == "HPG":
        q = m[m["d"] < "2021"]; print(f"      HPG truoc 2021: v % 10 != 0: {int((q['v'] % 10 != 0).sum())}/{len(q)} phien")

print("\n=== r3. Chi so so voi ngay giao dich cua co phieu")
ree = set(gap("REE")["d"])
for s, cal in (("VNINDEX", "REE"), ("HNXIndex", None), ("HNXUpcomIndex", None)):
    g = set(gap(s)["d"]); c = sorted(x for x in ree if x >= min(g)); miss = [x for x in c if x not in g]; extra = sorted(g - ree)
    print(f"   {s} (so voi lich REE, cung san chi voi VNINDEX): thieu {len(miss)}, theo nam {pd.Series([x[:4] for x in miss]).value_counts().sort_index().to_dict() if miss else {}}; ngay co ma REE khong co: {len(extra)} {extra[:6]}")

print("\n=== r4. Khoi ngoai REE theo nam: ty le dong foreignBuy/SellVolumeTotal khac 0, null")
p = full("REE"); y = p["d"].str[:4]
print("   khac 0:", ((p["foreignBuyVolumeTotal"].fillna(0) != 0) | (p["foreignSellVolumeTotal"].fillna(0) != 0)).groupby(y).mean().round(2).to_dict())
print("   null:", p["foreignBuyVolumeTotal"].isna().groupby(y).mean().round(2).to_dict())

print("\n=== r5. Bao cao tai chinh: thu tu ba ngay (moi quy, 12 ma)")
n = late = upd = 0
for s in ("HPG", "VCB", "FPT", "MWG", "VNM", "REE", "SSI", "PVB", "GAS", "DGC", "HAG", "SAM"):
    for x in (req("GET", f"{IQ}/company/{s}/financial-statement", params={"section": "INCOME_STATEMENT"}).json().get("data") or {}).get("quarters") or []:
        a, b, c = (pd.Timestamp(x[k]) if x.get(k) else None for k in ("publicDate", "createDate", "updateDate"))
        if a is None or b is None or c is None: continue
        n += 1; late += b.normalize() > a; upd += (c.normalize() - max(a, b.normalize())).days > 7
print(f"   {n} quy: createDate sau publicDate {late}; updateDate muon hon max(public, create) qua 7 ngay: {upd}")

print("\n=== r6. Toc do price-history (trang 1000 dong), 20 giay moi muc")
syms = pd.DataFrame(req("GET", HOST + "/api/price/symbols/getAll").json()); live = syms[(syms["type"] == "STOCK") & syms["board"].isin(["HSX", "HNX", "UPCOM"])]["symbol"].sample(160, random_state=11).tolist()
def one(s):
    t = time.time()
    try: r = S.get(f"{IQ}/company/{s}/price-history", params={"timeFrame": "ONE_DAY", "page": 0, "size": 1000}, timeout=30); return r.status_code, r.json().get("status"), time.time() - t
    except Exception as e: return type(e).__name__, None, time.time() - t
for rate in (1, 2, 5):
    st, f = time.time(), []
    with ThreadPoolExecutor(20) as ex:
        for i in range(rate * 20): time.sleep(max(0, st + i / rate - time.time())); f.append(ex.submit(one, live[i % len(live)]))
        res = [x.result() for x in f]
    print(f"   {rate} req/s: {len(res)} lan, {pd.Series([str(x[:2]) for x in res]).value_counts().to_dict()}, tre trung vi {pd.Series([x[2] for x in res]).median():.2f}s, p95 {pd.Series([x[2] for x in res]).quantile(.95):.2f}s")
    if any(x[0] in (403, 429) for x in res): print("   !! bi chan"); break
    time.sleep(5)
