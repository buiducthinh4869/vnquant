"""Kiểm tra thêm cho mục c, d, e, f. Chỉ gọi trading.vietcap.com.vn, cách nhau ít nhất 0,35 giây."""
import re, sys, time, datetime as dt
import pandas as pd
import requests

BASE = "https://trading.vietcap.com.vn/api"
H = {"Accept": "application/json", "Content-Type": "application/json",
     "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn",
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
S = requests.Session(); S.headers.update(H)
_last = 0.0

def call(method, url, **kw):
    global _last
    time.sleep(max(0, 0.35 - (time.time() - _last)))
    r = S.request(method, url, timeout=30, **kw); _last = time.time()
    if r.status_code in (401, 403, 429):
        print(f"!! HTTP {r.status_code} {url} {r.text[:200]!r}")
        if r.status_code in (403, 429): sys.exit(2)
    return r

def bars(sym, count=10000, to=None):
    r = call("POST", f"{BASE}/chart/OHLCChart/gap-chart",
             json={"timeFrame": "ONE_DAY", "symbols": [sym], "to": int(to or time.time()), "countBack": count})
    j = r.json() if r.ok else []
    if not j: return pd.DataFrame()
    d = j[0]; df = pd.DataFrame({k: d.get(k, []) for k in "tohlcv"})
    df["val"] = d.get("accumulatedValue") or None
    df["av"] = d.get("accumulatedVolume") or None
    if len(df):
        df["date"] = pd.to_datetime(df["t"].astype("int64"), unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.date
        for k in ["o", "h", "l", "c", "v", "val", "av"]: df[k] = pd.to_numeric(df[k], errors="coerce")
    return df

def head(s): print(f"\n===== {s} =====")

head("c2. HE SO DIEU CHINH, suy tu gia tri giao dich (val, trieu dong)")
print("val*1e6/v = gia trung binh goc trong phien; chia cho (h+l+c)/3 da tra ve -> he so. He so doi o dung ngay su kien.")
for s in ["FPT", "HPG", "MWG", "VNM"]:
    df = bars(s); df = df[df["date"] >= dt.date(2025, 1, 1)].copy()
    df["f"] = df["val"] * 1e6 / df["v"] / ((df["h"] + df["l"] + df["c"]) / 3)
    df["fm"] = df["f"].rolling(5).median()
    print(f"\n{s}: {df['val'].notna().mean():.0%} phien co val; he so theo thang (trung vi):")
    m = df.groupby([d.strftime("%Y-%m") for d in df["date"]])["f"].median().round(4)
    print("   " + ", ".join(f"{k}:{v}" for k, v in m.items()))
    if s == "FPT":
        w = df[(df["date"] >= dt.date(2025, 6, 9)) & (df["date"] <= dt.date(2025, 6, 17)) |
               (df["date"] >= dt.date(2025, 7, 16)) & (df["date"] <= dt.date(2025, 7, 24))]
        print(w[["date", "c", "v", "val", "f"]].to_string(index=False))

head("c3. CHENH LECH GIA DONG CUA TRUNG HOP CAC BAO (ma da huy niem yet)")
df = bars("ROS"); print(df.tail(3)[["date", "c", "v"]].to_string(index=False), "\n(nguon web: ROS gia cuoi 2.510 dong)")

head("c4. BIEN DO > 7,5%: VNM 2007, va 30 ma HSX ngau nhien")
df = bars("VNM"); df["ret"] = df["c"].pct_change()
print(df[(df["date"] >= dt.date(2007, 1, 22)) & (df["date"] <= dt.date(2007, 2, 5))][["date", "o", "h", "l", "c", "v", "ret"]].to_string(index=False))
syms = pd.DataFrame(call("GET", f"{BASE}/price/symbols/getAll").json())
hsx = syms[(syms["type"] == "STOCK") & (syms["board"] == "HSX")]["symbol"].sample(30, random_state=7).tolist()
tot = 0; rows = []
for s in hsx:
    df = bars(s)
    if df.empty: rows.append((s, 0, "-", 0, 0, 0, "-")); continue
    df["ret"] = df["c"].pct_change(); df = df[df["v"] > 0]
    d2 = df[df["date"] >= dt.date(2013, 1, 15)]
    big = d2[d2["ret"].abs() > 0.075]; tot += len(big)
    rows.append((s, len(df), df["date"].min(), int((d2["v"] == 0).sum()), len(big), int((d2["ret"] < -0.075).sum()), "; ".join(f"{r.date}:{r.ret:+.1%}" for r in big.itertuples())[:110]))
print("ma, so nen co v>0, nen dau, so phien v=0, so phien |ret|>7,5% tu 15/1/2013, trong do < -7,5%, vi du")
for r in rows: print("  ", *r)
print("tong so phien |ret|>7,5% tren 30 ma (tu 15/1/2013):", tot)
z = [(s, int((bars(s)["v"] == 0).sum())) for s in ["FLC", "HAI", "AMD", "KLF"]]
print("so nen v=0 cua ma bi dinh chi:", z)
for s in ["VNINDEX"]:
    df = bars(s); sat = df[[d.weekday() == 5 for d in df["date"]]]
    print("VNINDEX cac ngay thu Bay:", [str(d) for d in sat["date"]][:15], len(sat))

head("d2. KHOI LUONG THEO THANG: ty le v khong chia het cho 100 (HPG)")
df = bars("HPG"); df = df[df["date"] >= dt.date(2020, 1, 1)]
g = (df["v"] % 100 != 0).groupby([d.strftime("%Y-%m") for d in df["date"]]).mean().round(2)
print("   " + ", ".join(f"{k}:{v}" for k, v in g.items()))
print("HPG accumulatedVolume khac v o bao nhieu phien:", int((df["av"] != df["v"]).sum()), "/", len(df))

head("e2. TOAN BO 241 MA CO PHIEU DELISTED")
dl = syms[(syms["board"] == "DELISTED") & (syms["type"] == "STOCK")]["symbol"].tolist()
L = []
for s in dl:
    b = bars(s)
    if b.empty: L.append((s, None, None, 0, 0)); continue
    b2 = b[b["v"] > 0]
    L.append((s, b["date"].min(), b2["date"].max() if len(b2) else None, len(b), int((b["v"] == 0).sum())))
L = pd.DataFrame(L, columns=["sym", "first", "last_v", "n", "n_v0"])
print("so ma:", len(L), "| rong:", int((L["n"] == 0).sum()), list(L[L["n"] == 0]["sym"])[:20])
print("nam cua phien cuoi co giao dich:", L["last_v"].dropna().map(lambda d: d.year).value_counts().sort_index().to_dict())
print("nam cua nen dau tien:", L["first"].dropna().map(lambda d: d.year).value_counts().sort_index().to_dict())
print("trung binh so nen v=0 moi ma:", round(L["n_v0"].mean(), 1))

head("f2. KHOI NGOAI TRONG getList va cac dia chi trong trang web")
j = call("POST", f"{BASE}/price/symbols/getList", json={"symbols": ["HPG", "FPT", "VNM"]}).json()
print("khoa matchPrice:", list(j[0]["matchPrice"].keys()))
for x in j:
    m = x["matchPrice"]
    print("  ", x["listingInfo"]["symbol"], {k: v for k, v in m.items() if "oreign" in k or "oom" in k}, "isDelisted", x["listingInfo"].get("isDelisted"), x["listingInfo"].get("tradingDate"))
home = call("GET", "https://trading.vietcap.com.vn/", headers={"Accept": "text/html"})
print("trang chu: HTTP", home.status_code, len(home.content), "byte")
js = sorted(set(re.findall(r'(?:src|href)="(/?[^"]+\.js[^"]*)"', home.text)))
print("file js:", js[:20])
paths = set()
for p in js[:12]:
    u = p if p.startswith("http") else "https://trading.vietcap.com.vn/" + p.lstrip("/")
    if "trading.vietcap.com.vn" not in u: print("   bo qua (khac ten mien):", u); continue
    r = call("GET", u, headers={"Accept": "*/*"})
    for x in re.findall(r'["\'`](/?(?:api/)?(?:market-watch|price|chart|foreign|market-data-service|iq-insight-service|data-mt|company|finance|event)[A-Za-z0-9_\-/${}.]*)["\'`]', r.text): paths.add(x)
    print("   ", u[-60:], r.status_code, len(r.content))
for x in sorted(paths): print("     ", x)

head("f3. THU DIA CHI IQ TREN CUNG TEN MIEN trading.vietcap.com.vn")
for u in [f"{BASE}/iq-insight-service/v1/company/HPG", f"{BASE}/iq-insight-service/v1/company/HPG/financial-statement?section=INCOME_STATEMENT",
          f"{BASE}/iq-insight-service/v1/events?ticker=HPG", f"{BASE}/market-watch/ForeignVolumeChart/getAll"]:
    r = call("GET", u); print(f"   GET {u[len(BASE):]} -> HTTP {r.status_code} {r.text[:120]!r}")
