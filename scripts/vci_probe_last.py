"""Kiem tra not: buoc nhay gia la (VNM 2007, EVE 2022), quyen mua HPG 2017, khoi luong HPG tung phien.
Chi goi trading.vietcap.com.vn, cach nhau it nhat 0,35 giay."""
import time
import pandas as pd
import requests

IQ = "https://trading.vietcap.com.vn/api/iq-insight-service/v1"
H = {"Accept": "application/json", "Referer": "https://trading.vietcap.com.vn/",
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}

def full(s):
    out, p = [], 0
    while True:
        d = requests.get(f"{IQ}/company/{s}/price-history", headers=H, timeout=60, params={"timeFrame": "ONE_DAY", "page": p, "size": 1000}).json().get("data") or {}
        time.sleep(0.35); c = d.get("content") or []; out += c; p += 1
        if not c or len(out) >= d.get("totalElements", 0): break
    df = pd.DataFrame(out); df["d"] = df["tradingDate"].str[:10]
    return df.sort_values("d").reset_index(drop=True)

C = ["d", "referencePrice", "openPrice", "closePrice", "closePriceAdjusted", "totalMatchVolume"]
for s, d in (("VNM", "2007-01-29"), ("EVE", "2022-01-19"), ("HPG", "2017-06-16")):
    df = full(s); i = df.index[df["d"] >= d][0]
    df["he_so"] = (df["closePrice"] / df["closePriceAdjusted"]).round(4)
    print(f"\n{s} quanh {d}"); print(df.loc[i - 3:i + 2, C + ["he_so"]].to_string(index=False))
    e = requests.get(f"{IQ}/events", headers=H, timeout=30, params={"ticker": s, "fromDate": "20060101", "toDate": "20271231", "eventCode": "DIV,ISS", "page": 0, "size": 200}).json()["data"]["content"]
    time.sleep(0.35)
    print("   su kien gan do:", [(x["exrightDate"][:10], x["eventTitleVi"][:60]) for x in e if x.get("exrightDate") and abs((pd.Timestamp(x["exrightDate"][:10]) - pd.Timestamp(d)).days) <= 15])

print("\nHPG: khoi luong tung phien (khop lenh, thoa thuan, tong), de doi chieu bao")
df = full("HPG"); df = df[df["d"].isin(["2025-06-25", "2025-06-26", "2025-07-01", "2026-02-04", "2026-02-26", "2026-05-25", "2026-11-26", "2026-12-01", "2026-12-02", "2026-12-03"])]
print(df[["d", "closePrice", "closePriceAdjusted", "totalMatchVolume", "totalDealVolume", "totalVolume"]].to_string(index=False))
