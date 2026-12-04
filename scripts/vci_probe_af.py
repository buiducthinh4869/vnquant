"""Thử nguồn giá Vietcap, mục a-f. Chỉ gọi trading.vietcap.com.vn, cách nhau ít nhất 0,35 giây.
Dừng ngay nếu máy chủ trả 401/403/429 (đòi đăng nhập hoặc chặn)."""
import json, sys, time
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
    r = S.request(method, url, timeout=30, **kw)
    _last = time.time()
    if r.status_code in (401, 403, 429):
        print(f"!! DUNG: HTTP {r.status_code} {url} {r.text[:200]!r}"); sys.exit(2)
    return r

def raw(symbols, count=10000, to=None):
    return call("POST", f"{BASE}/chart/OHLCChart/gap-chart",
                json={"timeFrame": "ONE_DAY", "symbols": symbols, "to": int(to or time.time()), "countBack": count})

def bars(sym, count=10000, to=None):
    j = raw([sym], count, to).json()
    if not j: return pd.DataFrame()
    d = j[0]
    df = pd.DataFrame({k: d.get(k, []) for k in "tohlcv"})
    df["val"] = d.get("accumulatedValue") or None
    if len(df):
        df["t"] = df["t"].astype("int64")
        df["date"] = pd.to_datetime(df["t"], unit="s", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.date
        for k in "ohlcv": df[k] = df[k].astype(float)
    return df

def head(s): print(f"\n===== {s} =====")

# ---------------------------------------------------------------- a
head("a. DO SAU LICH SU (countBack=10000)")
store = {}
for s in ["REE", "SAM", "HAP", "VNM", "FPT", "HPG", "MWG", "VNINDEX", "HNXIndex", "HNXUpcomIndex"]:
    df = bars(s); store[s] = df
    if df.empty: print(f"{s}: rong"); continue
    y = pd.Series([d.year for d in df["date"]]).value_counts().sort_index()
    print(f"{s}: {len(df)} nen, {df['date'].min()} -> {df['date'].max()}, trung ngay={df['date'].duplicated().sum()}, "
          f"gio UTC cua t: {sorted(set((df['t'] % 86400 // 3600).tolist()))}, thu: {sorted(set(d.weekday() for d in df['date']))}")
    print("    so nen theo nam:", {int(k): int(v) for k, v in y.items()})
print("\nPhan trang: gui to = nen som nhat - 1 giay, xem co lui them duoc khong")
for s in ["REE", "SAM", "HAP", "VNM", "FPT"]:
    df = store[s]
    if df.empty: continue
    e = int(df["t"].min())
    for label, to in [("to = som nhat - 1s", e - 1), ("to = 2005-12-31", 1135987200)]:
        d2 = bars(s, 10000, to)
        print(f"   {s} {label}: {len(d2)} nen" + (f", {d2['date'].min()} -> {d2['date'].max()}" if len(d2) else ""))
print("\nTran countBack: FPT voi 100, 1000, 5000, 10000, 20000")
for c in [100, 1000, 5000, 10000, 20000]:
    d2 = bars("FPT", c); print(f"   {c}: {len(d2)} nen")

# ---------------------------------------------------------------- b
head("b. NHIEU MA MOT LAN GOI")
syms_all = call("GET", f"{BASE}/price/symbols/getAll").json()
allsym = pd.DataFrame(syms_all)
stocks = allsym[(allsym["type"] == "STOCK") & allsym["board"].isin(["HSX", "HNX", "UPCOM"])]["symbol"].tolist()
for n in [1, 2, 3, 10, 50, 100]:
    r = raw(stocks[:n], 5); j = r.json()
    got = [d.get("symbol") for d in j] if isinstance(j, list) else j
    print(f"   gui {n} ma: HTTP {r.status_code}, nhan {len(j)} ma, co truong symbol: {bool(got) and all(got)}, dung thu tu: {got == stocks[:n]}")
for pair in (["HPG", "VNM"], ["VNM", "HPG"]):
    r = raw(pair, 5); print(f"   gui {pair}: {r.text[:120]}")
r = raw(["HPG", "VNM"], 1); print("   thu 2 ma, countBack=1:", r.text[:120])

# ---------------------------------------------------------------- c
head("c. GIA DA DIEU CHINH CHUA")
print("Bang quanh ngay su kien. ret = thay doi gia dong cua so voi phien truoc.")
import datetime as dt
EV = [("MWG", "2022-06-16", "chia co phieu 1:1, ngay tren bao 24hMoney"),
      ("HPG", "2022-06-17", "co tuc 5% tien + 30% co phieu, chot danh sach 20/6/2022 (ngay GDKHQ suy ra)"),
      ("FPT", "2025-07-21", "thuong 20:3, chot danh sach 22/7/2025 (ngay GDKHQ suy ra)"),
      ("MWG", "2021-09-01", "doi chieu: khong phai su kien")]
for s, d, note in EV:
    df = store[s].copy(); df["ret"] = df["c"].pct_change()
    c = dt.date.fromisoformat(d)
    w = df[(df["date"] >= c - dt.timedelta(days=8)) & (df["date"] <= c + dt.timedelta(days=6))]
    print(f"\n{s} {d} | {note}")
    print(w[["date", "o", "h", "l", "c", "v", "val", "ret"]].to_string(index=False))
for s in ["HPG", "FPT", "MWG", "VNM", "REE"]:
    df = store[s].copy(); df["ret"] = df["c"].pct_change()
    b = df[df["ret"].abs() > 0.075]
    print(f"\n{s}: {len(b)} phien co |ret| > 7,5% tren {len(df)} phien")
    print(b[["date", "c", "ret"]].to_string(index=False) if len(b) else "   khong co")
    nt = (df["c"] % 1 != 0).mean(); print(f"   gia dong cua co phan thap phan: {nt:.1%} so phien")

# ---------------------------------------------------------------- d
head("d. DON VI KHOI LUONG")
df = store["HPG"].copy()
df["turnover_ty"] = df["c"] * df["v"] / 1e9
print("HPG 8 phien gan nhat (val = accumulatedValue):")
print(df.tail(8)[["date", "o", "h", "l", "c", "v", "val", "turnover_ty"]].to_string(index=False))
d52 = df[df["date"] >= dt.date(2025, 12, 4)]
hi, lo = d52.loc[d52["v"].idxmax()], d52.loc[d52["v"].idxmin()]
print(f"52 tuan: khoi luong lon nhat {hi['v']:.0f} ngay {hi['date']}; nho nhat {lo['v']:.0f} ngay {lo['date']}")
print(f"52 tuan: gia dong cua cao nhat {d52['c'].max()} ngay {d52.loc[d52['c'].idxmax(), 'date']}; thap nhat {d52['l'].min()} (theo gia thap nhat)")
print("trung binh 5 phien tinh tu 1-4 phien truoc:", [round(df["v"].iloc[-n-5:-n].mean()) for n in (1, 2, 3, 4)])
print("trung binh 5 phien cuoi (gom hom nay):", round(df["v"].tail(5).mean()))
for y in [2008, 2012, 2016, 2020, 2022, 2024, 2025]:
    w = df[[d.year == y for d in df["date"]]]
    print(f"   nam {y}: ty le v le lo 100 (v % 100 != 0) = {(w['v'] % 100 != 0).mean():.1%}; trung vi val / (c*v/1e6) = {(w['val'].astype(float) / (w['c']*w['v']/1e6)).median():.3g}")

# ---------------------------------------------------------------- e
head("e. MA DA HUY NIEM YET")
print(allsym[allsym["board"] == "DELISTED"]["type"].value_counts().to_string())
for s in ["FLC", "ROS", "HAI", "AMD", "GAB", "KLF", "POM"]:
    row = allsym[allsym["symbol"] == s][["symbol", "type", "board"]].to_dict("records")
    d2 = bars(s)
    print(f"   {s}: getAll={row} | " + (f"{len(d2)} nen, {d2['date'].min()} -> {d2['date'].max()}, gia cuoi {d2['c'].iloc[-1]}, "
          f"phien cuoi co v>0: {d2[d2['v'] > 0]['date'].max()}" if len(d2) else "rong"))
dl = allsym[(allsym["board"] == "DELISTED") & (allsym["type"] == "STOCK")]["symbol"].tolist()
rnd = pd.Series(dl).sample(25, random_state=1).tolist()
ok = 0
for s in rnd:
    d2 = bars(s); ok += len(d2) > 0
    print(f"   DELISTED {s}: " + (f"{len(d2)} nen, {d2['date'].min()} -> {d2['date'].max()}" if len(d2) else "rong"))
print(f"   {ok}/{len(rnd)} ma DELISTED (chon ngau nhien) co lich su")
print("cot getAll:", list(allsym.columns))
print("mau DELISTED:", json.dumps(allsym[allsym["board"] == "DELISTED"].iloc[0].to_dict(), ensure_ascii=False, default=str)[:600])

# ---------------------------------------------------------------- f
head("f. ENDPOINT KHAC (chi tren trading.vietcap.com.vn)")
def show(name, r, n=700):
    print(f"\n[{name}] HTTP {r.status_code} | {r.headers.get('Content-Type')} | {len(r.content)} byte\n   {r.text[:n]}")

show("getByGroup VN30", call("GET", f"{BASE}/price/symbols/getByGroup", params={"group": "VN30"}), 300)
r = call("POST", f"{BASE}/price/symbols/getList", json={"symbols": ["HPG", "FPT"]}); show("getList (bang gia + khoi ngoai trong ngay)", r, 2500)
try:
    j = r.json(); print("   khoa con:", {k: list(v.keys()) for k, v in j[0].items() if isinstance(v, dict)})
except Exception as e: print("   loi doc:", e)
r = call("POST", f"{BASE}/price/symbols/getList", json={"symbols": stocks[:100]})
print("   getList 100 ma: HTTP", r.status_code, "nhan", len(r.json()) if r.ok else r.text[:100])
show("LEData/getAll (khop lenh trong ngay)", call("POST", f"{BASE}/market-watch/LEData/getAll", json={"symbol": "HPG", "limit": 3, "truncTime": None}), 600)

GQL = "https://trading.vietcap.com.vn/data-mt/graphql"
def gql(name, q, v, n=500):
    show(name, call("POST", GQL, json={"query": q, "variables": v}), n)
gql("graphql ratio Q", "query Query($ticker: String!, $period: String!) { CompanyFinancialRatio(ticker: $ticker, period: $period) { ratio { ticker yearReport lengthReport updateDate revenue netProfit } period } }", {"ticker": "HPG", "period": "Q"})
gql("graphql su kien", "query Query($ticker: String!, $lang: String!) { OrganizationEvents(ticker: $ticker) { id ticker eventTitle publicDate exrightDate recordDate } }", {"ticker": "HPG", "lang": "vi"})
gql("graphql khoi ngoai", "query Query($ticker: String!) { TickerPriceInfo(ticker: $ticker) { ticker foreignTotalVolume foreignTotalRoom foreignHoldingRoom } }", {"ticker": "HPG"})
gql("graphql gioi thieu", "query { __typename }", {})
