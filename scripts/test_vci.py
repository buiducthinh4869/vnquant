import time
import pandas as pd
import requests

BASE = "https://trading.vietcap.com.vn/api"
H = {"Accept": "application/json", "Content-Type": "application/json",
     "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn",
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}

def ohlc(symbols, count=10000, tf="ONE_DAY"):
    r = requests.post(f"{BASE}/chart/OHLCChart/gap-chart", headers=H, timeout=30,
                      json={"timeFrame": tf, "symbols": symbols, "to": int(time.time()), "countBack": count})
    r.raise_for_status()
    out = {}
    for sym, d in zip(symbols, r.json()):
        df = pd.DataFrame({k: d.get(k, []) for k in "tohlcv"})
        if len(df):
            df["date"] = pd.to_datetime(df["t"].astype(int), unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.date
        out[sym] = df
    return out

print("1) Symbols")
r = requests.get(f"{BASE}/price/symbols/getAll", headers=H, timeout=30)
print("   HTTP", r.status_code)
syms = pd.DataFrame(r.json())
print("   total:", len(syms), "| cols:", list(syms.columns)[:10])
if {"board", "type"} <= set(syms.columns):
    print(syms.groupby(["board", "type"]).size().to_string())

print("\n2) Daily bars HPG, VNM, DSE in one request")
t0 = time.time(); res = ohlc(["HPG", "VNM", "DSE"]); print(f"   {time.time()-t0:.1f}s")
for s, df in res.items():
    print(f"   {s}: {len(df)} bars, {df['date'].min()} -> {df['date'].max()}" if len(df) else f"   {s}: empty")

print("\n3) Indices")
for s, df in ohlc(["VNINDEX", "HNXIndex", "HNXUpcomIndex"]).items():
    print(f"   {s}: {len(df)} bars" + (f", from {df['date'].min()}" if len(df) else ""))

print("\n4) HPG days with return < -7.5% (beyond HOSE limit)")
df = res["HPG"]
if len(df):
    df["ret"] = df["c"].astype(float).pct_change()
    j = df.loc[df["ret"] < -0.075, ["date", "c", "ret"]]
    print("   none -> likely adjusted" if j.empty else j.tail(10).to_string())

print("\n5) 20 back-to-back requests")
t0, errs = time.time(), 0
for _ in range(20):
    try: ohlc(["FPT"], count=5)
    except Exception as e: errs += 1; last = e
print(f"   {time.time()-t0:.1f}s, errors: {errs}" + (f" ({last})" if errs else ""))
