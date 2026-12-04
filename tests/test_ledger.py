"""Sổ ghi: đóng băng, chọn rổ, chấm kết quả, lũy kế, tiêu chí H, trên dữ liệu giả có đáp án tính tay."""
import json

import numpy as np
import pandas as pd
import pytest

from vnq import ledger as L

D = pd.bdate_range("2026-01-05", periods=10)  # phiên 0..9


def prices(close: dict, open_: dict | None = None, cap: dict | None = None, can_buy=None, can_sell=None, present=None):
    vc = pd.DataFrame(close, index=D, dtype=float)
    vo = pd.DataFrame(open_ or close, index=D, dtype=float)
    cols = vc.columns
    t = lambda x: pd.DataFrame(True, index=D, columns=cols) if x is None else x
    cp = pd.DataFrame({c: [(cap or {}).get(c, 1.0)] * len(D) for c in cols}, index=D)
    return L.Prices(D, vc, vo, t(can_buy), t(can_sell), t(present), cp, pd.DataFrame(True, index=D, columns=cols))


def flat(v=1.0):
    return [v] * len(D)


# ------------------------------------------------------------------ đóng băng
def test_freeze_never_overwrites_and_verify_detects_change(tmp_path):
    p = tmp_path / "frozen" / "baskets" / "2026-01.json"
    h = L.freeze(p, {"a": 1}, tmp_path / "manifest.jsonl")
    assert h == L.sha256_file(p)
    with pytest.raises(FileExistsError):
        L.freeze(p, {"a": 2}, tmp_path / "manifest.jsonl")
    assert json.loads(p.read_text(encoding="utf-8")) == {"a": 1}
    assert L.verify(tmp_path) == []
    p.write_text('{"a": 3}\n', encoding="utf-8")       # ai đó sửa tay: phát hiện được
    assert L.verify(tmp_path) == ["frozen/baskets/2026-01.json"]


# ------------------------------------------------------------------ chọn rổ
def test_select_baskets_hold_zone_both_sides():
    mu = pd.Series({f"S{i:02d}": -float(i) for i in range(100)})       # S00 cao nhất, S99 thấp nhất
    b = L.select_baskets(mu, None, n=3, m=5)
    assert b["top"] == ["S00", "S01", "S02"] and b["bottom"] == ["S99", "S98", "S97"]
    mu2 = mu.copy()
    mu2["S02"] = -3.5        # S02 tụt xuống hạng 4: còn trong vùng giữ 5
    mu2["S01"] = -50         # S01 rơi khỏi vùng giữ
    mu2["S97"] = -96.5       # đáy: S97 lên hạng 4 từ dưới: còn trong vùng giữ
    b2 = L.select_baskets(mu2, b, n=3, m=5)
    assert b2["top"] == ["S00", "S03", "S02"] and b2["top_kept"] == ["S00", "S02"] and b2["top_new"] == ["S03"]
    assert b2["top_out"] == ["S01"]
    assert set(b2["bottom"]) == {"S99", "S98", "S97"} and b2["bottom_new"] == []


# ------------------------------------------------------------------ chấm từng mã
def test_stock_scores_market_sector_excluding_self_and_provisional():
    # t = phiên 0, H = 3: mở cửa phiên 1 -> đóng cửa phiên 3
    close = {"A": [1, 1, 1.1, 1.2] + flat(1.2)[4:], "B": [1, 1, 1, 0.9] + flat(0.9)[4:], "C": [1, 1, 1, 1.5] + flat(1.5)[4:]}
    px = prices(close, cap={"A": 1, "B": 3, "C": 4})
    sec = pd.Series({"A": "x", "B": "x", "C": "y"})
    sc = L.stock_scores(px, D[0], 3, ["A", "B", "C"], sec).set_index("symbol")
    mkt = (1 * 0.2 + 3 * -0.1 + 4 * 0.5) / 8
    assert sc.at["A", "abs"] == pytest.approx(0.2)
    assert sc.at["A", "exc"] == pytest.approx(0.2 - mkt)
    assert sc.at["A", "exc_sec"] == pytest.approx(0.2 - (-0.1))   # cùng ngành chỉ còn B, không tính A
    assert np.isnan(sc.at["C", "exc_sec"])                       # ngành y không có mã khác
    assert bool(sc.at["A", "due"])
    sc2 = L.stock_scores(px, D[5], 21, ["A"], sec)                  # chưa đủ 21 phiên: tạm tính
    assert not bool(sc2.at[0, "due"])


# ------------------------------------------------------------------ chấm rổ
def test_basket_costs_blocked_buy_floor_wait_and_delisting():
    # t = phiên 0, H = 2: mua mở cửa phiên 1, bán mở cửa phiên 3
    o = {"A": [1, 1, 1, 1.21, 1.3, 1.3, 1.3, 1.3, 1.3, 1.3],     # +21%
         "B": [1, 1, 1, 0.8, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],       # phiên 3 ở giá sàn, bán phiên 4 ở 0.9
         "C": flat(),                                              # phiên 1 ở giá trần: không mua được
         "D": [1, 1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1]}      # hủy niêm yết sau phiên 2, giá cuối 1.05
    c = {k: v[:] for k, v in o.items()}
    c["D"] = [1, 1, 1.05] + [1.05] * 7
    cb = pd.DataFrame(True, index=D, columns=list(o)); cb.loc[D[1], "C"] = False
    cs = pd.DataFrame(True, index=D, columns=list(o)); cs.loc[D[3], "B"] = False
    pr = pd.DataFrame(True, index=D, columns=list(o)); pr.loc[D[3]:, "D"] = False
    px = prices(c, o, can_buy=cb, can_sell=cs, present=pr)
    r = L.basket_score(px, D[0], 2, ["A", "B", "C", "D"], pd.Series(dtype=object))
    k = lambda x: (1 - L.FEE) * (1 + x) * (1 - L.FEE - L.SELL_TAX) - 1
    assert r["status"] == "due"
    assert r["net"] == pytest.approx(np.mean([k(0.21), k(-0.1), 0.0, k(0.05)]))
    assert r["blocked_buys"] == ["C"] and r["waited_sells"] == ["B"] and r["delisted"] == ["D"]


def test_verdicts():
    assert L.verdict("top", 0.01) is True and L.verdict("top", -0.01) is False
    assert L.verdict("bottom", -0.01) is True and L.verdict("bottom", 0.01) is False
    assert L.verdict("spread", 0.0) is False and L.verdict("top", float("nan")) is None


def test_stock_checks_direction_and_band():
    sc = pd.DataFrame({"symbol": ["A", "B"], "exc": [-0.2, 0.05]})
    est = {"A": {"lo": -0.1, "hi": 0.1}, "B": {"lo": -0.1, "hi": 0.1}}
    top = L.stock_checks("top", sc, est).set_index("symbol")
    assert not top.at["A", "right_dir"] and top.at["A", "outside80"] and top.at["A", "miss"]
    bot = L.stock_checks("bottom", sc, est).set_index("symbol")
    assert bot.at["A", "right_dir"] and not bot.at["A", "miss"]   # đáy: chỉ vượt trên cận trên mới là sai lệch


# ------------------------------------------------------------------ lũy kế
def test_chain_links_monthly_baskets_with_costs():
    o = {"A": [1, 1, 1.1, 1.1, 1.21, 1.21, 1.21, 1.21, 1.21, 1.21], "B": flat(), "C": [1, 1, 1, 1, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5]}
    px = prices(o, o, cap={"A": 1, "B": 1, "C": 2})
    bs = [{"formed_on": f"{D[0]:%Y-%m-%d}", "top": ["A"], "bottom": ["B"]},
          {"formed_on": f"{D[2]:%Y-%m-%d}", "top": ["A"], "bottom": ["C"]}]
    ch = L.chain(px, bs).set_index("date")
    # rổ 1: phiên 1 -> mở cửa phiên 3: đỉnh A +10%, phí mua 0.15%; đáy B 0%, phí mua
    v1_top = 100 * (1 - L.FEE) * 1.1
    assert ch.at[D[3], "top"] == pytest.approx(v1_top)
    # rổ 2: A giữ nguyên (không phí), mở cửa 3 -> cuối: 1.21/1.1
    assert ch["top"].iloc[-1] == pytest.approx(v1_top * 1.1)
    # đáy rổ 2: bán B (phí + thuế), mua C (phí), C giảm 50%
    v1_bot = 100 * (1 - L.FEE)
    assert ch["bottom"].iloc[-1] == pytest.approx(v1_bot * (1 - L.FEE) * (1 - L.FEE - L.SELL_TAX) * 0.5)
    assert ch["spread"].iloc[-1] > 100


def test_binomial_and_criteria():
    assert L.binom_p(12, 24) == pytest.approx(1.0)
    assert L.binom_p(20, 24) < 0.01
    c = L.criteria([True] * 35 + [False] * 65, (0.6, -2.5, 500), [0.01, -0.01, -0.02, -0.01, -0.03, -0.01, -0.02],
                   {"MOM": (1, -0.01, -2.4), "SIZE": (-1, 0.002, 0.5)})
    st = {x["id"]: x["status"] for x in c}
    assert st == {1: "violation", 2: "violation", 3: "violation", 4: "violation"}
    c = L.criteria([True] * 10 + [False] * 10, (0.9, -0.5, 500), [-0.01, -0.01, -0.01, 0.02], {"MOM": (1, 0.01, 1.0)})
    st = {x["id"]: x["status"] for x in c}
    assert st == {1: "warning", 2: "warning", 3: "pass", 4: "pass"}
    assert {x["id"]: x["status"] for x in L.criteria([], None, [], {})} == {1: "insufficient", 2: "insufficient", 3: "insufficient", 4: "insufficient"}


def test_decompose_adds_up():
    row = {"mu": 0.02, "z": {"MOM": 0.4, "SIZE": -0.3}, "miss": ["ROE"]}
    used = {"const": 0.001, "z_MOM": 0.02, "z_SIZE": -0.01, "miss_ROE": 0.003}
    act = {"const": -0.004, "z_MOM": -0.05, "z_SIZE": 0.01, "miss_ROE": 0.0}
    slope = 0.8
    mu_cal = slope * (0.001 + 0.02 * 0.4 + 0.01 * 0.3 + 0.003)
    row["mu"] = mu_cal
    d = L.decompose(row, used, act, slope, exc=-0.12, basket_exc=-0.125)
    assert d["mispricing"] + d["idio"] == pytest.approx(-0.12 - mu_cal)
    assert d["execution"] == pytest.approx(-0.005)
    assert d["top_mechanisms"][0][0] == "MOM"


def test_basket_slot_exc_matches_net_minus_market():
    o = {"A": [1, 1, 1, 1.1] + flat(1.1)[4:], "B": flat()}
    px = prices(o, o)
    r = L.basket_score(px, D[0], 2, ["A", "B"], pd.Series(dtype=object))
    assert np.mean(list(r["slot_exc"].values())) == pytest.approx(r["exc"])


def test_official_only_for_plain_versions():
    assert L.is_official("1.0") and L.is_official("1.2")
    assert not L.is_official("1.0-offcycle") and not L.is_official("0.9-dev") and not L.is_official("sim")
    assert L.last_friday_of_month(pd.Timestamp("2026-12-25")) and not L.last_friday_of_month(pd.Timestamp("2026-12-04"))
