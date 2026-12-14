"""Sổ ghi: đóng băng, chọn rổ, chấm kết quả, lũy kế, tiêu chí H, trên dữ liệu giả có đáp án tính tay."""
import json

import numpy as np
import pandas as pd
import pytest

from vnq import ledger as L

D = pd.bdate_range("2026-01-05", periods=10)  # phiên 0..9


def prices(close: dict, open_: dict | None = None, cap: dict | None = None, can_buy=None, can_sell=None, present=None,
           delisted=()):
    vc = pd.DataFrame(close, index=D, dtype=float)
    vo = pd.DataFrame(open_ or close, index=D, dtype=float)
    cols = vc.columns
    t = lambda x: pd.DataFrame(True, index=D, columns=cols) if x is None else x
    cp = pd.DataFrame({c: [(cap or {}).get(c, 1.0)] * len(D) for c in cols}, index=D)
    return L.Prices(D, vc, vo, t(can_buy), t(can_sell), t(present), cp, pd.DataFrame(True, index=D, columns=cols),
                    frozenset(delisted))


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
    px = prices(c, o, can_buy=cb, can_sell=cs, present=pr, delisted={"D"})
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


# ------------------------------------------------------------------ v3: các mục treo của Reviewer Bước 2
def test_suspended_without_delisting_waits_not_delisted():
    # (7) D thiếu dòng từ phiên 3 nhưng không có trong DELISTED: không coi là hủy niêm yết, chờ bán
    o = {"D": [1, 1, 1.1] + [1.1] * 7}
    pr = pd.DataFrame(True, index=D, columns=["D"]); pr.loc[D[3]:D[5], "D"] = False
    px = prices(o, o, present=pr)
    r = L.basket_score(px, D[0], 2, ["D"], pd.Series(dtype=object))
    assert r["delisted"] == [] and r["waited_sells"] == ["D"]
    sc = L.stock_scores(px, D[0], 2, ["D"], pd.Series(dtype=object))
    assert not bool(sc.at[0, "delisted"])


def test_prices_gap_uses_last_traded_close():
    # (6) phiên 1 không khớp (close_adj của phiên đó là giá tham chiếu 0.5, sai), phiên 2 mở cửa 1.1 so với đóng cửa có khớp 1.0
    class PN:
        pass
    pn = PN()
    idx = D[:4]
    pn.dates = idx
    pn.ret = pd.DataFrame({"A": [0.0, 0.0, 0.1, 0.0]}, index=idx)
    pn.no_trade = pd.DataFrame({"A": [False, True, False, False]}, index=idx)
    pn.close_adj = pd.DataFrame({"A": [1.0, 0.5, 1.1, 1.1]}, index=idx)
    pn.open_adj = pd.DataFrame({"A": [1.0, 0.5, 1.1, 1.1]}, index=idx)
    pn.present = pd.DataFrame(True, index=idx, columns=["A"])
    for k in ("ceiling", "floor", "open"):
        setattr(pn, k, pd.DataFrame(np.nan, index=idx, columns=["A"]))
    pn.cap = pd.DataFrame(1.0, index=idx, columns=["A"]); pn.liquid = pn.present
    px = L.Prices.from_panel(pn)
    assert px.v_open.at[idx[2], "A"] == pytest.approx(1.1)       # 1.0 × (1.1/1.0), không phải 1.0 × (1.1/0.5)


def test_targets_and_backtest_gap_use_last_traded_close():
    from vnq.model import backtest, targets
    class PN:
        pass
    pn = PN()
    idx = pd.bdate_range("2026-01-05", periods=5)
    pn.dates = idx
    pn.ret = pd.DataFrame({"A": [0.0, 0.0, 0.1, 0.0, 0.0]}, index=idx)
    pn.no_trade = pd.DataFrame({"A": [False, True, False, False, False]}, index=idx)
    pn.close_adj = pd.DataFrame({"A": [1.0, 0.5, 1.1, 1.1, 1.1]}, index=idx)
    pn.open_adj = pd.DataFrame({"A": [1.0, 0.5, 1.1, 1.1, 1.1]}, index=idx)
    R, _ = targets.forward_returns(pn, 2)
    # lập dự báo sau phiên 1 (không khớp): mở cửa phiên 2 = 1.1 so với đóng cửa có khớp 1.0 -> gap 10%, lợi nhuận tới đóng cửa phiên 3 = 0
    assert R.at[idx[1], "A"] == pytest.approx(0.0, abs=1e-12)
    oo = backtest.open_to_open(pn, idx[[1, 2]])
    assert oo.at[idx[1], "A"] == pytest.approx(0.0, abs=1e-12)


def test_formation_session_holiday_and_freeze_window():
    # (3) thứ Sáu cuối tháng 12/2026 là 25/12
    assert L.formation_session(pd.Timestamp("2026-12-10")) == pd.Timestamp("2026-12-25")
    assert L.is_formation(pd.Timestamp("2026-12-25"), pd.Timestamp("2026-12-25"))
    # thứ Sáu nghỉ: dữ liệu dừng thứ Năm 24/12, chạy tối 25/12 -> vẫn là phiên hình thành
    assert L.is_formation(pd.Timestamp("2026-12-24"), pd.Timestamp("2026-12-25"))
    assert not L.is_formation(pd.Timestamp("2026-12-24"), pd.Timestamp("2026-12-24"))
    assert not L.is_formation(pd.Timestamp("2026-12-18"), pd.Timestamp("2026-12-18"))
    # (8) đóng băng bị chặn từ 09:00 ngày làm việc kế tiếp
    L.check_freeze_window(pd.Timestamp("2026-12-25"), pd.Timestamp("2026-12-28 08:59"))
    with pytest.raises(RuntimeError):
        L.check_freeze_window(pd.Timestamp("2026-12-25"), pd.Timestamp("2026-12-28 09:00"))


def test_missing_months_listed():
    ids = ["2026-12", "2027-02", "2027-02-t10"]
    assert L.missing_months(ids, pd.Timestamp("2027-03-10")) == ["2027-01"]
    assert L.missing_months(ids, pd.Timestamp("2027-03-31")) == ["2027-01", "2027-03"]


def test_baskets_from_manifest_modified_missing_unregistered(tmp_path, capsys):
    # (4) danh sách từ manifest; file bị sửa và file mất vẫn có dòng; file ngoài manifest bị bỏ qua
    root = tmp_path
    L.freeze(root / "frozen" / "baskets" / "2027-01.json", {"id": "2027-01", "formed_on": "2027-01-29"}, root / "manifest.jsonl")
    L.freeze(root / "frozen" / "baskets" / "2027-02.json", {"id": "2027-02", "formed_on": "2027-02-26"}, root / "manifest.jsonl")
    (root / "frozen" / "baskets" / "2027-01.json").write_text('{"id": "2027-01", "formed_on": "2027-01-29", "x": 1}\n', encoding="utf-8")
    (root / "frozen" / "baskets" / "2027-02.json").unlink()
    (root / "frozen" / "baskets" / "2027-03.json").write_text('{"id": "2027-03", "formed_on": "2027-03-26"}\n', encoding="utf-8")
    bs = L._baskets(root)
    st = {b["id"]: b["_integrity"] for _, b in bs}
    assert st == {"2027-01": "modified", "2027-02": "missing"}
    assert all(b.get("missing") for _, b in bs)          # ngoài repo git: không có bản gốc để chấm
    assert "2027-03.json" in capsys.readouterr().out


def test_commit_failure_raises(monkeypatch):
    # (10) commit lỗi làm lệnh thất bại
    class R:
        returncode, stdout, stderr = 128, "", "fatal: boom"
    monkeypatch.setattr(L.subprocess, "run", lambda *a, **k: R())
    monkeypatch.setattr(L, "_git", lambda *a: "")
    with pytest.raises(RuntimeError):
        L._commit([L.ROOT / "ledger" / "x.json"], "msg")


def test_corrections_hash_chain(tmp_path):
    res = lambda v: {"top": {"exc": v}, "bottom": {"exc": 0.0}, "spread": {"exc": v}}
    L._final(tmp_path, "2027-01", "month", res(0.01))
    L._final(tmp_path, "2027-01", "month", res(0.02))
    L._final(tmp_path, "2027-01", "month", res(0.03))
    assert L.verify_corrections(tmp_path) == []
    p = tmp_path / "corrections.jsonl"
    lines = p.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    p.write_text(lines[0].replace("0.02", "0.025") + "\n" + lines[1] + "\n", encoding="utf-8")
    assert L.verify_corrections(tmp_path) == [2]
