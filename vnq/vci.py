"""Client cho các endpoint đọc dữ liệu công khai của trading.vietcap.com.vn.

Quy tắc:
- Mọi request đi qua `VciClient.request`, cách nhau ít nhất `min_interval` giây (mặc định 1,0).
- Lỗi mạng, HTTP 5xx, JSON hỏng: thử lại với backoff lũy thừa (2, 4, 8... giây, tối đa 60).
- HTTP 401/403/429: ném `Blocked` ngay, không thử lại. Job phải dừng toàn bộ và báo người dùng.
- Lỗi nằm trong HTTP 200: phong bì IQ có `status`/`code`; `status != 200` hoặc `code != 0` là lỗi.
  Lỗi 5xx trong thân thì thử lại; lỗi 4xx trong thân (ví dụ thiếu tham số) ném `BodyError`.
- Không đăng nhập, không gửi thông tin cá nhân.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

import requests

BASE = "https://trading.vietcap.com.vn"
IQ = "/api/iq-insight-service/v1"
HEADERS = {
    "Accept": "application/json", "Content-Type": "application/json",
    "Referer": "https://trading.vietcap.com.vn/", "Origin": "https://trading.vietcap.com.vn",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
}


class VciError(RuntimeError):
    """Lỗi không thử lại được cho một request."""


class Blocked(VciError):
    """Máy chủ chặn (401/403/429). Phải dừng job."""


class NotFound(VciError):
    pass


class BodyError(VciError):
    pass


class ServerError(VciError):
    """Lỗi phía máy chủ (HTTP 5xx, mạng, thân không phải JSON) vẫn còn sau khi đã thử lại.
    Không phải lỗi theo dòng: job ghi lỗi, không ghi file, lần resume sau tải lại."""


class BodyServerError(ServerError):
    """HTTP 200 nhưng thân JSON có status >= 500: thường do một dòng dữ liệu hỏng trong trang.
    Chỉ lỗi này mới được `pages` chia nhỏ trang để bỏ đúng dòng hỏng."""


@dataclass
class Response:
    """Một phản hồi đã kiểm tra. `body` là JSON nguyên vẹn; `data` là phần dữ liệu."""
    method: str
    path: str
    params: dict | None
    payload: dict | None
    http_status: int
    fetched_at: float
    body: Any
    data: Any

    def record(self) -> dict:
        return {"fetched_at": self.fetched_at, "method": self.method, "path": self.path,
                "params": self.params, "payload": self.payload,
                "http_status": self.http_status, "body": self.body}


def check_body(body: Any, envelope: bool = False) -> tuple[bool, Any, str]:
    """Trả (ok, data, lý do). Phong bì IQ: {"status": 200, "code": 0, "data": ...}.
    envelope=True (đường dẫn IQ): bắt buộc có phong bì. Ngoài ra: status có mặt mà khác 200,
    hoặc successful = false, đều là lỗi dù HTTP 200."""
    if isinstance(body, dict):
        if body.get("successful") is False:
            return False, None, f"successful=false status={body.get('status')} msg={body.get('msg') or body.get('message')!r}"
        if "status" in body and "code" in body:
            st, code = body.get("status"), body.get("code")
            if st != 200 or code != 0:
                return False, None, f"body status={st} code={code} msg={body.get('msg')!r}"
            return True, body.get("data"), ""
        if "status" in body and body.get("status") not in (200, "200", "OK", "ok", "SUCCESS", "success"):
            return False, None, f"body status={body.get('status')!r} msg={(body.get('msg') or body.get('error') or body.get('message'))!r}"
    if envelope:
        return False, None, f"thiếu phong bì status/code: {str(body)[:120]!r}"
    if body == {}:  # kiểu GraphQL đã tắt: HTTP 200, thân rỗng
        return False, None, "empty body {}"
    return True, body, ""


@dataclass
class VciClient:
    min_interval: float = 1.0
    max_retries: int = 5
    body_5xx_retries: int = 1  # lỗi 500 trong thân thường cố định theo dòng dữ liệu: thử lại ít
    timeout: float = 30.0
    session: Any = None
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.time
    _last: float = field(default=0.0, init=False)
    n_requests: int = field(default=0, init=False)
    skipped: list = field(default_factory=list, init=False)
    gate: Any = None  # tệp dùng chung giữa các tiến trình: tổng nhịp mọi tiến trình <= 1 request/giây

    def __post_init__(self):
        if self.session is None:
            self.session = requests.Session()
            self.session.headers.update(HEADERS)
            if self.gate is None:
                from .config import LOGS
                LOGS.mkdir(parents=True, exist_ok=True)
                self.gate = LOGS / ".vci_gate"

    # ------------------------------------------------------------------ core
    def _wait(self):
        gap = self.min_interval - (self.clock() - self._last)
        if gap > 0:
            self.sleep(gap)
        if self.gate is not None:
            self._shared_wait()
        self._last = self.clock()

    def _shared_wait(self):
        import os
        lock = str(self.gate) + ".lock"
        t0 = time.time()
        while True:
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(lock) > 30:
                        os.remove(lock)
                except OSError:
                    pass
                if time.time() - t0 > 120:
                    raise VciError("không lấy được khóa nhịp chung " + lock)
                time.sleep(0.05)
        try:
            try:
                txt = open(self.gate, encoding="ascii").read() if os.path.exists(self.gate) else "0"
                last = float(txt or 0)
            except ValueError:
                last = time.time()          # tệp hỏng: chờ đủ một nhịp cho an toàn
            except OSError as e:
                raise VciError(f"không đọc được tệp nhịp chung {self.gate}: {e!r}") from e
            # cộng 0,05 giây bù sai lệch thời điểm gửi giữa các tiến trình; tối đa một nhịp (đồng hồ lùi)
            gap = min(self.min_interval + 0.05 - (time.time() - last), self.min_interval + 0.05)
            if gap > 0:
                time.sleep(gap)
            try:
                with open(self.gate, "w", encoding="ascii") as f:
                    f.write(repr(time.time()))
            except OSError as e:
                raise VciError(f"không ghi được tệp nhịp chung {self.gate}: {e!r}") from e
        finally:
            os.close(fd)
            try:
                os.remove(lock)
            except OSError:
                pass

    def request(self, method: str, path: str, params: dict | None = None,
                payload: dict | None = None) -> Response:
        last_err, body5xx = "", 0
        for attempt in range(self.max_retries + 1):
            self._wait()
            self.n_requests += 1
            try:
                r = self.session.request(method, BASE + path, params=params, json=payload,
                                         timeout=self.timeout)
            except requests.RequestException as e:  # mạng, timeout, phản hồi bị cắt giữa chừng
                last_err = f"network: {e!r}"[:300]
                self._backoff(attempt)
                continue
            fetched = self.clock()
            if r.status_code in (401, 403, 429):
                raise Blocked(f"HTTP {r.status_code} {method} {path} {params}: {r.text[:200]!r}")
            if r.status_code == 404:
                raise NotFound(f"HTTP 404 {method} {path} {params}")
            if r.status_code >= 500:
                last_err = f"HTTP {r.status_code}"
                self._backoff(attempt)
                continue
            try:
                body = r.json()
            except ValueError:
                last_err = f"HTTP {r.status_code} non-JSON: {r.text[:120]!r}"
                self._backoff(attempt)
                continue
            if r.status_code >= 400:
                raise VciError(f"HTTP {r.status_code} {method} {path} {params}: {str(body)[:200]}")
            ok, data, why = check_body(body, envelope=path.startswith(IQ))
            if not ok:
                st = body.get("status") if isinstance(body, dict) else None
                if isinstance(st, int) and st in (401, 403, 429):
                    raise Blocked(f"{why} {method} {path}")
                if isinstance(st, int) and st >= 500:
                    last_err = why
                    body5xx += 1
                    if body5xx > self.body_5xx_retries:
                        raise BodyServerError(f"{why} {method} {path} {params}")
                    self._backoff(attempt)
                    continue
                raise BodyError(f"{why} {method} {path} {params}")
            return Response(method, path, params, payload, r.status_code, fetched, body, data)
        raise ServerError(f"gave up after {self.max_retries + 1} tries: {method} {path} {params}: {last_err}")

    def _backoff(self, attempt: int):
        if attempt < self.max_retries:
            self.sleep(min(60.0, 2.0 ** (attempt + 1)))

    def get(self, path, **params) -> Response:
        return self.request("GET", path, params=params or None)

    def post(self, path, payload) -> Response:
        return self.request("POST", path, payload=payload)

    def pages(self, path: str, size: int = 1000, max_pages: int = 500, **params) -> Iterator[Response]:
        """Phân trang kiểu Spring (content, last, totalPages).

        Máy chủ trả lỗi 500 cho cả trang nếu trang chứa một dòng hỏng. Khi đó trang được chia
        thành 10 trang nhỏ hơn (1000 -> 100 -> 10 -> 1) để chỉ bỏ đúng dòng hỏng. Các dòng bỏ
        được ghi vào `self.skipped` dưới dạng (path, chỉ số dòng).
        """
        page, total_pages = 0, None
        while page < max_pages:
            try:
                resp = self.get(path, **params, page=page, size=size)
            except BodyServerError:
                got = list(self._split(path, params, page, size))
                yield from got
                if total_pages is None and got and isinstance(got[0].data, dict):
                    tot = got[0].data.get("totalElements") or 0
                    total_pages = -(-tot // size)
                page += 1
                if total_pages is not None and page >= total_pages:
                    return
                continue
            d = resp.data
            yield resp
            if not isinstance(d, dict):
                return
            total_pages = d.get("totalPages") or 0
            content = d.get("content") or []
            if d.get("last", True) or not content or page + 1 >= total_pages:
                return
            page += 1
        raise VciError(f"more than {max_pages} pages: {path}")

    def _split(self, path, params, page, size) -> Iterator[Response]:
        if size == 1:
            self.skipped.append((path, page))
            return
        sub = size // 10
        for q in range(page * 10, page * 10 + 10):
            try:
                r = self.get(path, **params, page=q, size=sub)
            except BodyServerError:
                yield from self._split(path, params, q, sub)
                continue
            content = (r.data or {}).get("content") if isinstance(r.data, dict) else None
            if not content:
                return
            yield r
            if r.data.get("last"):
                return

    # ------------------------------------------------------------- endpoints
    def symbols(self) -> Response:
        return self.get("/api/price/symbols/getAll")

    def group(self, group: str) -> Response:
        return self.get("/api/price/symbols/getByGroup", group=group)

    def get_list(self, symbols: list[str]) -> Response:
        if len(symbols) > 100:
            raise ValueError("getList: tối đa 100 mã mỗi lần")
        return self.post("/api/price/symbols/getList", {"symbols": symbols})

    def gap_chart(self, symbol: str, to: int, count_back: int = 10000) -> Response:
        """Một mã mỗi request: gửi từ 2 mã trở lên máy chủ trả [] kèm HTTP 200."""
        return self.post("/api/chart/OHLCChart/gap-chart",
                         {"timeFrame": "ONE_DAY", "symbols": [symbol], "to": int(to), "countBack": count_back})

    def price_history(self, symbol: str, size: int = 1000, max_pages: int = 500) -> Iterator[Response]:
        return self.pages(f"{IQ}/company/{symbol}/price-history", size=size, max_pages=max_pages,
                          timeFrame="ONE_DAY")

    def price_history_page(self, symbol: str, size: int = 30) -> Response:
        return self.get(f"{IQ}/company/{symbol}/price-history", timeFrame="ONE_DAY", page=0, size=size)

    def proprietary(self, symbol: str) -> Iterator[Response]:
        return self.pages(f"{IQ}/company/{symbol}/proprietary-history", timeFrame="ONE_DAY")

    def insider(self, symbol: str) -> Iterator[Response]:
        return self.pages(f"{IQ}/company/{symbol}/insider-transaction")

    def financial_statement(self, symbol: str, section: str) -> Response:
        assert section in ("INCOME_STATEMENT", "BALANCE_SHEET", "CASH_FLOW")
        return self.get(f"{IQ}/company/{symbol}/financial-statement", section=section)

    def fs_metrics(self, symbol: str) -> Response:
        """Tên các trường của BCTC (bsa53 = Tổng tài sản...). Khác nhau theo loại doanh nghiệp."""
        return self.get(f"{IQ}/company/{symbol}/financial-statement/metrics")

    def statistics_financial(self, symbol: str) -> Response:
        return self.get(f"{IQ}/company/{symbol}/statistics-financial")

    def events(self, symbol: str, from_date: str = "20000101", to_date: str = "20301231") -> Iterator[Response]:
        return self.pages(f"{IQ}/events", ticker=symbol, fromDate=from_date, toDate=to_date,
                          eventCode="DIV,ISS")

    def company(self, symbol: str) -> Response:
        return self.get(f"{IQ}/company/{symbol}")


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
