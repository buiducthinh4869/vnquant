"""Mục c, d, e, f: xem kỹ price-history, proprietary-history, events, financial-statement.
Chỉ gọi trading.vietcap.com.vn, cách nhau ít nhất 0,35 giây."""
import datetime as dt, json, sys, time
import pandas as pd
import requests

HOST = "https://trading.vietcap.com.vn"; IQ = HOST + "/api/iq-insight-service/v1"
H = {"Accept": "application/json", "Content-Type": "application/json", "Referer": HOST + "/", "Origin": HOST,
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
S = requests.Session(); S.headers.update(H); _last = 0.0

def req(m, url, **kw):
    global _last
    time.sleep(max(0, 0.35 - (time.time() - _last)))
    r = S.request(m, url, timeout=60, **kw); _last = time.time()
    if r.status_code in (401, 403, 429): print("!! HTTP", r.status_code, url); sys.exit(2)
    return r

def page(sym, what="price-history", **p):
    t0 = time.time(); r = req("GET", f"{IQ}/company/{sym}/{what}", params={"timeFrame": "ONE_DAY", "page": 0, "size": 50, **p})
    try: d = r.json().get("data") or {}
    except Exception: d = {}
    return d.get("content") or [], d.get("totalElements"), r, time.time() - t0

def ohlc(sym):
    j = req("POST", HOST + "/api/chart/OHLCChart/gap-chart", json={"timeFrame": "ONE_DAY", "symbols": [sym], "to": int(time.time()), "countBack": 10000}).json()
    if not j: return pd.DataFrame()
    d = j[0]; df = pd.DataFrame({k: pd.to_numeric(pd.Series(d[k])) for k in "tohlcv"})
    df["date"] = pd.to_datetime(df["t"], unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.date
    return df

print("=== 1. price-history: mot dong mau (HPG)")
rows, tot, r, _ = page("HPG", size=2)
print(json.dumps(rows[1] if len(rows) > 1 else rows, ensure_ascii=False, default=str))

print("\n=== 2. Kich thuoc trang toi da")
for n in (50, 100, 500, 1000, 5000, 10000):
    rows, tot, r, s = page("HPG", size=n); print(f"   size={n}: HTTP {r.status_code}, nhan {len(rows)} dong / tong {tot}, {len(r.content)} byte, {s:.1f}s {r.text[:100] if not rows else ''}")

def full(sym, what="price-history"):
    out, p = [], 0
    while True:
        rows, tot, r, _ = page(sym, what, page=p, size=1000)
        out += rows; p += 1
        if not rows or len(out) >= (tot or 0) or p > 60: break
    return pd.DataFrame(out), tot

print("\n=== 3. Do day cua tung truong theo nam (HPG, REE): dong dau, dong cuoi, so dong co gia tri khac 0 va khac null")
H_ = {}
for s in ("HPG", "REE", "MWG", "FPT"):
    df, tot = full(s); H_[s] = df
    if df.empty: print(s, "rong"); continue
    dcol = "tradingDate" if "tradingDate" in df else [c for c in df if "date" in c.lower()][0]
    df["d"] = df[dcol].astype(str).str[:10]
    print(f"\n{s}: {len(df)}/{tot} dong, {df['d'].min()} -> {df['d'].max()}, mau ngay tho: {df[dcol].iloc[0]!r}, trung ngay {df['d'].duplicated().sum()}")
    num = df.drop(columns=[c for c in df.columns if df[c].dtype == object])
    if s in ("HPG", "REE"):
        for c in num.columns:
            ok = num[c].notna() & (num[c] != 0)
            if ok.any(): print(f"     {c}: co gia tri {ok.mean():.0%} dong, tu {df.loc[ok, 'd'].min()}")

print("\n=== 4. Gia goc va gia dieu chinh quanh su kien (price-history) so voi gap-chart")
EV = [("MWG", "2022-06-16"), ("HPG", "2022-06-17"), ("FPT", "2025-07-21")]
for s, d in EV:
    df = H_[s].copy().sort_values("d"); g = ohlc(s); g["d"] = g["date"].astype(str)
    m = df.merge(g[["d", "c", "v"]], on="d", how="left")
    i = m.index[m["d"] >= d][0]
    cols = [c for c in ("d", "openPrice", "closePrice", "referencePrice", "closePriceAdjusted", "rateAdjusted", "totalMatchVolume", "totalDealVolume", "totalVolume", "c", "v") if c in m]
    print(f"\n{s} quanh {d}"); print(m.loc[i - 3:i + 2, cols].to_string(index=False))

print("\n=== 5. Doi chieu khoi luong gap-chart (v) voi price-history, HPG theo nam")
m = H_["HPG"].merge(ohlc("HPG").assign(d=lambda x: x["date"].astype(str))[["d", "c", "v"]], on="d", how="inner")
for c in ("totalMatchVolume", "totalVolume"):
    if c in m:
        x = (m["v"] / m[c]).where(m[c] > 0); y = m["d"].str[:4]
        print(f"   trung vi v / {c} theo nam:", x.groupby(y).median().round(4).to_dict())
        print(f"   ty le phien bang nhau tuyet doi theo nam:", (m["v"] == m[c]).groupby(y).mean().round(2).to_dict())
print(f"   HPG: gap-chart {len(ohlc('HPG'))} nen, price-history {len(H_['HPG'])} dong, khop ngay {len(m)}")

print("\n=== 6. Su kien: ngay GDKHQ chinh thuc cua 3 ma")
for s in ("HPG", "FPT", "MWG"):
    d = req("GET", f"{IQ}/events", params={"ticker": s, "fromDate": "20000101", "toDate": "20271231", "eventCode": "DIV,ISS", "page": 0, "size": 200}).json()["data"]
    e = pd.DataFrame(d["content"]); print(f"\n{s}: {len(e)} su kien, tong {d.get('totalElements')}")
    print(e[["eventCode", "exrightDate", "recordDate", "publicDate", "exerciseRatio", "eventTitleVi"]].assign(eventTitleVi=e["eventTitleVi"].str[:70]).to_string(index=False))

print("\n=== 7. proprietary-history, insider-transaction: mau")
for w in ("proprietary-history", "insider-transaction"):
    rows, tot, r, _ = page("HPG", w, size=1); print(w, "tong", tot, json.dumps(rows, ensure_ascii=False, default=str)[:900])
    rows, tot, r, _ = page("HPG", w, size=1, page=(tot or 1) - 1); print("   dong cuoi (cu nhat):", json.dumps(rows, ensure_ascii=False, default=str)[:300])

print("\n=== 8. Bao cao tai chinh: ngay cong bo")
for s in ("HPG", "VCB", "FPT", "ROS", "PVB"):
    d = req("GET", f"{IQ}/company/{s}/financial-statement", params={"section": "INCOME_STATEMENT"}).json().get("data") or {}
    q = d.get("quarters") or []; y = d.get("years") or []
    print(f"   {s}: {len(q)} quy, {len(y)} nam")
    for x in q[:2] + q[-4:]: print("      ", x.get("yearReport"), x.get("lengthReport"), "publicDate", x.get("publicDate"), "create", x.get("createDate"), "update", x.get("updateDate"))

print("\n=== 9. Ma da huy niem yet va UPCOM qua price-history")
for s in ("FLC", "ROS", "HAI", "VIS", "VHI", "POM", "BSR"):
    rows, tot, r, _ = page(s, size=1); print(f"   {s}: HTTP {r.status_code}, tong {tot}, moi nhat {rows[0].get('tradingDate') if rows else None}")
