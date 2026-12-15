"""docs/PLAN_v4.md, Bước 1: top_bottom.json khớp forecasts_v3.json và screener.json; không có giá."""
import json
import random
from pathlib import Path

import pytest

from vnq.publish_v4 import HZS, _rank_desc, next_session, top_bottom

DATA = Path(__file__).resolve().parents[1] / "site" / "data"
need = pytest.mark.skipif(not (DATA / "forecasts_v3.json").exists(), reason="chưa có site/data")


@pytest.fixture(scope="module")
def tb():
    return top_bottom(DATA)


@need
def test_thirty_numbers_match_forecasts_v3_and_screener(tb):
    fc = json.loads((DATA / "forecasts_v3.json").read_text(encoding="utf-8"))
    sc = json.loads((DATA / "screener.json").read_text(encoding="utf-8"))
    prof = {r[0]: dict(zip(sc["columns"], r)) for r in sc["rows"]}
    by = {o["s"]: o for o in tb["stocks"]}
    rnd = random.Random(4)
    checked = 0
    for _ in range(6):
        m = tb["model"]
        hz = rnd.choice(HZS)
        k = HZS.index(hz)
        row = rnd.choice(fc["models"][m][hz]["rows"])
        o = by[row[0]]
        assert o["r"][k] == row[1]
        assert o["m"][k] == pytest.approx(row[2] * 100, abs=0.006)
        assert o["lo"][k] == pytest.approx(row[3] * 100, abs=0.06)
        assert o["hi"][k] == pytest.approx(row[4] * 100, abs=0.06)
        assert o["p"][k] == pytest.approx(row[5] * 100, abs=0.06)
        checked += 5
    for _ in range(2):   # mô hình còn lại, trong "alt"
        m = tb["models"][1]
        hz = rnd.choice(HZS)
        k = HZS.index(hz)
        row = rnd.choice(fc["models"][m][hz]["rows"])
        a = by[row[0]]["alt"][m]
        assert a["r"][k] == row[1] and a["m"][k] == pytest.approx(row[2] * 100, abs=0.006)
        checked += 2
    for s in rnd.sample(sorted(by), 4):   # hồ sơ từ screener.json
        p, o = prof[s], by[s]
        if p["pe"] is not None:
            assert o["pe"] == pytest.approx(p["pe"], abs=0.06)
        if p["roe"] is not None:
            assert o["roe"] == pytest.approx(p["roe"] * 100, abs=0.06)
        checked += 1
    assert checked >= 30


@need
def test_default_model_and_top_rank(tb):
    fc = json.loads((DATA / "forecasts_v3.json").read_text(encoding="utf-8"))
    assert tb["model"] == fc["default_model"]
    for k, hz in enumerate(HZS):
        first = fc["models"][tb["model"]][hz]["rows"][0]
        top = min((o for o in tb["stocks"] if o["r"][k]), key=lambda o: o["r"][k])
        assert top["s"] == first[0]


@need
def test_past_ranks_follow_month_estimates(tb):
    p = tb["past"]
    assert p is None or (p["kind"] in ("frozen", "rebuilt") and len(p["dates"]) <= 52)
    if p:
        last_r, last_m = p["r"][-1], p["m"][-1]
        order = sorted((i for i, v in enumerate(last_m) if v is not None), key=lambda i: -last_m[i])
        assert last_r[order[0]] == 1 and len(p["r"]) == len(p["dates"]) == len(p["n"])


@need
def test_no_price_fields(tb):
    text = json.dumps(tb).lower()
    for key in ('"price"', '"close"', '"open"', '"volume"', '"target"', '"adv20"'):
        assert key not in text


def test_helpers():
    assert next_session("2026-12-03") == "2026-12-04"
    assert next_session("2026-12-04") == "2026-12-07"
    assert _rank_desc([0.1, None, 0.3, -0.2]) == [2, None, 1, 3]


def test_no_week_horizon_v5():
    """PLAN_v5: tầm tuần bỏ khỏi trang; mỗi mảng ước lượng có đúng 3 phần tử (tháng, quý, năm)."""
    assert HZS == ("month", "quarter", "year")
    if not (DATA / "forecasts_v3.json").exists():
        pytest.skip("chưa có site/data")
    tb = top_bottom(DATA)
    assert tb["horizons"] == ["month", "quarter", "year"]
    assert all(len(o["m"]) == 3 for o in tb["stocks"])
