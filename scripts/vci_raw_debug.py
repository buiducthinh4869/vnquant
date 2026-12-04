"""Xem phản hồi thô của endpoint nến: đổi từng tham số một để tìm vì sao trả về rỗng."""
import time, json, requests
BASE = "https://trading.vietcap.com.vn/api"
H = {"Accept": "application/json", "Content-Type": "application/json",
     "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn",
     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
now = int(time.time())
print("now epoch", now, time.strftime("%Y-%m-%d %H:%M:%S %z"))
cases = {
 "goc: 3 ma, 10000": dict(timeFrame="ONE_DAY", symbols=["HPG","VNM","DSE"], to=now, countBack=10000),
 "1 ma, 10000": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=now, countBack=10000),
 "1 ma, 1000": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=now, countBack=1000),
 "1 ma, 5": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=now, countBack=5),
 "3 ma, 5": dict(timeFrame="ONE_DAY", symbols=["HPG","VNM","DSE"], to=now, countBack=5),
 "1 ma, 5, to=ngay mai": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=now+86400, countBack=5),
 "1 ma, 5, to=2024-06-03": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=1717400000, countBack=5),
 "1 ma, 5, to mili giay": dict(timeFrame="ONE_DAY", symbols=["HPG"], to=now*1000, countBack=5),
 "1 ma, 5, ONE_HOUR": dict(timeFrame="ONE_HOUR", symbols=["HPG"], to=now, countBack=5),
 "VNINDEX, 5": dict(timeFrame="ONE_DAY", symbols=["VNINDEX"], to=now, countBack=5),
}
for name, body in cases.items():
    try:
        r = requests.post(f"{BASE}/chart/OHLCChart/gap-chart", headers=H, json=body, timeout=30)
        print(f"\n[{name}] HTTP {r.status_code} | {r.headers.get('Content-Type')} | {len(r.content)} byte\n   {r.text[:500]!r}")
    except Exception as e:
        print(f"\n[{name}] LOI {e!r}")
    time.sleep(0.5)
