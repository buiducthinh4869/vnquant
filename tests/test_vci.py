"""Client VCI trên phiên HTTP giả: nhịp gọi, retry, lỗi trong HTTP 200, chặn."""
import pytest
import requests

from vnq.vci import Blocked, BodyError, NotFound, VciClient, VciError, check_body


class FakeResp:
    def __init__(self, status, body=None, text=None):
        self.status_code, self._body = status, body
        self.text = text if text is not None else str(body)

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


class FakeSession:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def request(self, method, url, **kw):
        self.calls.append((method, url, kw))
        nxt = self.script.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt


class Clock:
    def __init__(self):
        self.t, self.sleeps = 1000.0, []

    def time(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def make(script, **kw):
    ck = Clock()
    c = VciClient(session=FakeSession(script), sleep=ck.sleep, clock=ck.time, **kw)
    return c, ck


OK = {"status": 200, "code": 0, "msg": "Successful", "data": {"x": 1}}


def test_envelope_ok_and_error():
    assert check_body(OK) == (True, {"x": 1}, "")
    ok, _, why = check_body({"status": 400, "code": 202, "msg": "bad"})
    assert not ok and "code=202" in why
    assert not check_body({})[0]
    assert check_body([1, 2]) == (True, [1, 2], "")


def test_min_interval_between_requests():
    c, ck = make([FakeResp(200, OK)] * 3, min_interval=1.0)
    for _ in range(3):
        c.get("/x")
    # lần đầu không chờ (đồng hồ bắt đầu xa _last=0), hai lần sau chờ đủ 1 giây
    assert ck.sleeps == [1.0, 1.0]


def test_error_inside_http_200_raises_without_retry():
    c, _ = make([FakeResp(200, {"status": 400, "code": 202, "msg": "Bad"})])
    with pytest.raises(BodyError):
        c.get("/x")
    assert len(c.session.calls) == 1


def test_body_5xx_is_retried():
    c, ck = make([FakeResp(200, {"status": 500, "code": 1, "msg": "x"}), FakeResp(200, OK)])
    assert c.get("/x").data == {"x": 1}
    assert 2.0 in ck.sleeps  # backoff


def test_http_5xx_and_network_errors_retry_with_backoff():
    c, ck = make([requests.ConnectionError("boom"), FakeResp(502, None, "bad gw"), FakeResp(200, OK)])
    assert c.get("/x").data == {"x": 1}
    assert [s for s in ck.sleeps if s > 1] == [2.0, 4.0]


def test_gives_up_after_max_retries():
    c, _ = make([FakeResp(503, None, "x")] * 3, max_retries=2)
    with pytest.raises(VciError, match="gave up"):
        c.get("/x")


@pytest.mark.parametrize("code", [401, 403, 429])
def test_blocked_stops_immediately(code):
    c, _ = make([FakeResp(code, None, "no")])
    with pytest.raises(Blocked):
        c.get("/x")
    assert len(c.session.calls) == 1


def test_blocked_inside_body():
    c, _ = make([FakeResp(200, {"status": 429, "code": 429, "msg": "rate"})])
    with pytest.raises(Blocked):
        c.get("/x")


def test_404():
    c, _ = make([FakeResp(404, None, "nf")])
    with pytest.raises(NotFound):
        c.get("/x")


def test_pages_until_last():
    p0 = {"status": 200, "code": 0, "data": {"content": [1, 2], "last": False, "totalPages": 2}}
    p1 = {"status": 200, "code": 0, "data": {"content": [3], "last": True, "totalPages": 2}}
    c, _ = make([FakeResp(200, p0), FakeResp(200, p1)])
    got = [r.data["content"] for r in c.pages("/p", size=2)]
    assert got == [[1, 2], [3]]
    assert [kw["params"]["page"] for _, _, kw in c.session.calls] == [0, 1]


def test_get_list_limit():
    c, _ = make([])
    with pytest.raises(ValueError):
        c.get_list([f"S{i}" for i in range(101)])


def _page(rows, size, page):
    """Mô phỏng API phân trang: dòng có giá trị 'BAD' làm hỏng cả trang chứa nó."""
    chunk = rows[page * size:(page + 1) * size]
    if "BAD" in chunk:
        return FakeResp(200, {"status": 500, "code": 100, "msg": "Error"})
    tp = -(-len(rows) // size)
    return FakeResp(200, {"status": 200, "code": 0, "data": {
        "content": chunk, "last": page + 1 >= tp, "totalPages": tp, "totalElements": len(rows)}})


class PagedSession:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def request(self, method, url, params=None, **kw):
        self.calls.append(params)
        return _page(self.rows, params["size"], params["page"])


def test_pages_split_skips_only_bad_rows():
    rows = list(range(2345))
    rows[1234] = "BAD"; rows[2001] = "BAD"
    ck = Clock()
    c = VciClient(session=PagedSession(rows), sleep=ck.sleep, clock=ck.time)
    got = [x for r in c.pages("/p", size=1000) for x in r.data["content"]]
    want = [x for x in rows if x != "BAD"]
    assert got == want
    assert sorted(i for _, i in c.skipped) == [1234, 2001]


def test_network_outage_in_pages_is_an_error_not_skipped_rows():
    """Mạng mất ở trang 0: không được coi là dòng hỏng, không chia trang, phải báo lỗi."""
    from vnq.vci import ServerError
    script = [requests.ConnectionError("down")] * 6
    c, ck = make(script)
    with pytest.raises(ServerError):
        list(c.pages("/p", size=1000))
    assert c.skipped == []
    assert c.n_requests == 6        # chỉ 6 lần thử của chính trang đó, không chia 1000 -> 100 -> ...


def test_http_503_in_pages_is_an_error_not_skipped_rows():
    from vnq.vci import ServerError
    c, ck = make([FakeResp(503, text="busy")] * 6)
    with pytest.raises(ServerError):
        list(c.pages("/p", size=1000))
    assert c.skipped == []


def test_cut_off_response_is_retried():
    c, ck = make([requests.exceptions.ChunkedEncodingError("cut"), FakeResp(200, OK)])
    assert c.get("/x").data == {"x": 1}


def test_body_errors_without_code_are_caught():
    assert not check_body({"status": 500, "error": "Internal"})[0]
    assert not check_body({"status": "FAILED"})[0]
    assert not check_body({"status": 200, "code": 0, "successful": False, "data": None})[0]
    assert not check_body({"content": []}, envelope=True)[0]       # đường dẫn IQ bắt buộc có phong bì
    assert check_body({"content": []})[0]


def test_shared_gate_spaces_two_clients(tmp_path):
    """Hai client dùng chung tệp nhịp: các lần qua cổng cách nhau >= 1 giây (đồng hồ thật)."""
    import threading
    import time as _t
    g, ts = tmp_path / "gate", []

    class S:
        headers = {}

    def run():
        c = VciClient(session=S(), gate=g, min_interval=0.2)
        for _ in range(3):
            c._wait(); ts.append(_t.time())
    th = [threading.Thread(target=run) for _ in range(2)]
    [t.start() for t in th]; [t.join() for t in th]
    ts.sort()
    assert min(b - a for a, b in zip(ts, ts[1:])) >= 0.2


def test_gate_wait_is_capped_when_clock_went_back(tmp_path):
    import time as _t
    g = tmp_path / "gate"
    g.write_text(repr(_t.time() + 3600), encoding="ascii")    # thời điểm trong tương lai

    class S:
        headers = {}
    c = VciClient(session=S(), gate=g, min_interval=0.1)
    t0 = _t.time(); c._wait()
    assert _t.time() - t0 < 1.0


def test_rawstore_never_overwrites(tmp_path, monkeypatch):
    import vnq.rawstore as rs
    monkeypatch.setattr(rs, "RAW", tmp_path)
    assert rs.write("prices", "run1", "AAA", [{"a": 1}]) == 1
    with pytest.raises(FileExistsError):
        rs.write("prices", "run1", "AAA", [{"a": 2}])
    assert [r["a"] for r in rs.read(rs.raw_path("prices", "run1", "AAA"))] == [1]
    assert not list(tmp_path.rglob("*.part"))
