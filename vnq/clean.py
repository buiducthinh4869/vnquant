"""Làm sạch theo spec 1.3 (đã chốt). Hàm thuần trên DataFrame, có test trong tests/test_clean.py.

1. Mã DELISTED: cắt mọi dòng sau phiên khớp lệnh cuối cùng (match_vol > 0).
2. Mã đang niêm yết, ngày không khớp lệnh: giữ dòng, no_trade = 1, ret = 0, không dùng cho ILLIQ.
   Phiên khớp kế tiếp tính lợi nhuận so với giá điều chỉnh của phiên khớp trước đó,
   nên tích lũy lợi nhuận không bị mất.
3. ret từ close_adj. Gắn cờ (không xóa) ngày |ret| vượt biên độ tại thời điểm đó mà không có
   sự kiện DIV/ISS trong ±3 phiên. Ngày quyền mua gắn cờ riêng.
4. Lợi nhuận kỳ cuối của mã hủy niêm yết dùng giá khớp cuối: tự động đúng vì dòng sau đó đã bị cắt.
5. Không dùng accumulatedValue của gap-chart, không dùng averagePrice (normalize không giữ hai cột này).
6. BCTC: known_date = ngày muộn nhất trong (publicDate, createDate, updateDate) + 1 phiên.
   Đây là quy tắc thận trọng. Số lấy về là bản hiện tại, có thể đã sửa sau ngày công bố.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Biên độ hiện hành theo sàn (nguồn: dnse.com.vn/hoc/bien-do-dao-dong-gia-co-phieu, topi.vn/san-upcom.html;
# UPCoM 15% từ 01/07/2015). Lịch sử trước đó lấy từ chính dữ liệu: (giá trần − giá tham chiếu) / giá tham chiếu.
CURRENT_LIMIT = {"HSX": 0.07, "HNX": 0.10, "UPCOM": 0.15}
LIMIT_TOL = 0.005      # sai số do làm tròn bước giá
EVENT_WINDOW = 3       # ± số phiên quanh ngày GDKHQ


def trading_calendar(prices: pd.DataFrame, index: pd.DataFrame | None = None, min_symbols: int = 2) -> pd.DatetimeIndex:
    """Ngày giao dịch: ngày thường (thứ Hai đến thứ Sáu) có ít nhất `min_symbols` mã khớp lệnh,
    hợp với ngày có nến VNINDEX. Loại thứ Bảy, Chủ nhật (VNINDEX có một nến thứ Bảy 16/08/2008)."""
    traded = prices.loc[prices["match_vol"].fillna(0) > 0]
    cnt = traded.groupby("date")["symbol"].nunique()
    days = set(cnt[cnt >= min_symbols].index)
    if index is not None and len(index):
        days |= set(index.loc[index["index"] == "VNINDEX", "date"])
    days = pd.DatetimeIndex(sorted(days))
    return days[days.day_of_week < 5]


def cut_delisted(prices: pd.DataFrame, delisted: set[str]) -> pd.DataFrame:
    """Bỏ các dòng sau phiên khớp lệnh cuối cùng của mã DELISTED. Mã không có phiên khớp nào thì bỏ hết."""
    p = prices
    is_dl = p["symbol"].isin(delisted)
    last = p.loc[is_dl & (p["match_vol"].fillna(0) > 0)].groupby("symbol")["date"].max().to_dict()
    lim = pd.to_datetime(p["symbol"].map(lambda s: last.get(s, pd.NaT)))
    keep = ~is_dl | (lim.notna() & (p["date"] <= lim))
    return p.loc[keep].copy()


GAP_SESSIONS = 250    # khoảng trống dài hơn 1 năm giữa hai phiên khớp: coi như mã mới (dùng lại mã chứng khoán)


def add_returns(prices: pd.DataFrame, calendar: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    """no_trade, ret, ret_src, flag_gap. Sắp theo (symbol, date).

    - Ngày không khớp: ret = 0.
    - Ngày khớp: ret = close_adj / close_adj của phiên khớp liền trước - 1 (ret_src = "adj").
    - Nguồn thiếu giá điều chỉnh (ACB trước 30/11/2017 trả 0): ret = close / ref - 1 (ret_src = "ref").
      Sở giao dịch đã hạ giá tham chiếu ở ngày GDKHQ, nên cách này vẫn tính tới chia tách, cổ tức.
    - Khoảng trống > 250 phiên từ phiên khớp trước: ret = NaN, flag_gap = 1.
    """
    p = prices.sort_values(["symbol", "date"]).copy()
    p["no_trade"] = (p["match_vol"].fillna(0) <= 0).astype("int8")
    tr = p["no_trade"] == 0
    t = p.loc[tr, ["symbol", "date", "close_adj", "close", "ref"]].copy()
    g = t.groupby("symbol")
    prev_adj = g["close_adj"].shift(1)
    ret_adj = t["close_adj"] / prev_adj - 1
    ret_ref = (t["close"] / t["ref"] - 1).where(t["ref"] > 0)
    ret = ret_adj.where(ret_adj.notna(), ret_ref)
    src = np.where(ret_adj.notna(), "adj", np.where(ret_ref.notna(), "ref", ""))
    first = g.cumcount() == 0
    if calendar is not None and len(calendar):
        pos = pd.Series(np.arange(len(calendar)), index=calendar)
        sess = t["date"].map(pos)
        gap = (sess - sess.groupby(t["symbol"]).shift(1)) > GAP_SESSIONS
    else:
        gap = (t["date"] - g["date"].shift(1)).dt.days > 365
    ret = ret.where(~first & ~gap)
    p["ret"] = 0.0
    p.loc[tr, "ret"] = ret
    p["ret_src"] = ""
    p.loc[tr, "ret_src"] = np.where(first | gap | ret.isna(), "", src)
    p["flag_gap"] = 0
    p.loc[tr, "flag_gap"] = gap.astype("int8").values
    return p


def observed_limit(p: pd.DataFrame) -> pd.Series:
    """Biên độ danh nghĩa của ngày đó, làm tròn tới 1%.
    Giá trần làm tròn xuống, giá sàn làm tròn lên theo bước giá, nên mỗi phía riêng lẻ thấp hơn
    biên độ thật (FPT 26/03/2008: trần cho 4,04%, sàn cho 4,55%, biên độ thật 5%). Lấy phía lớn hơn."""
    up = (p["ceiling"] - p["ref"]) / p["ref"]
    dn = (p["ref"] - p["floor"]) / p["ref"]
    lim = np.fmax(up, dn).round(2)
    return lim.where((p["ref"] > 0) & (lim >= 0.01) & (lim <= 0.6))


def _mode(s: pd.Series) -> float:
    s = s.dropna()
    return float(s.mode().iloc[0]) if len(s) else np.nan


def limit_table(p: pd.DataFrame, boards: pd.Series) -> pd.DataFrame:
    """Biên độ phổ biến nhất theo (sàn hiện tại, ngày), suy từ giá trần, sàn, tham chiếu của nguồn."""
    t = pd.DataFrame({"board": p["symbol"].map(boards).values, "date": p["date"].values,
                      "lim": observed_limit(p).values})
    return t.dropna().groupby(["board", "date"])["lim"].agg(_mode).rename("limit").reset_index()


def add_limit_flags(p: pd.DataFrame, boards: pd.Series, events: pd.DataFrame | None,
                    calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """limit, limit_src, at_ceiling, at_floor, near_event, flag_limit_breach, flag_rights.

    Biên độ của mã i ngày t = max(biên độ của chính mã đó ngày t, biên độ phổ biến của sàn ngày t).
    - Theo ngày nên bắt đúng ngày đổi biên độ (HOSE 2008 đổi giữa tháng).
    - Lấy max nên một ngày giá trần nhập sai (thường cho biên độ quá nhỏ) không tạo cờ giả.
    - Mã đã chuyển sàn vẫn dùng được biên độ của chính nó.
    Thiếu cả hai thì dùng biên độ hiện hành của sàn (CURRENT_LIMIT).
    boards: Series symbol -> sàn hiện tại (HSX/HNX/UPCOM/DELISTED)."""
    p = p.copy()
    own = observed_limit(p).to_numpy(dtype=float)
    tab = limit_table(p, boards)
    key = pd.DataFrame({"board": p["symbol"].map(boards).values, "date": p["date"].values})
    brd = key.merge(tab, on=["board", "date"], how="left")["limit"].to_numpy(dtype=float)
    cur = p["symbol"].map(boards).map(CURRENT_LIMIT).to_numpy(dtype=float)
    best = np.fmax(own, brd)
    p["limit"] = np.where(~np.isnan(best), best, cur)
    p["limit_src"] = np.where(~np.isnan(own) & (np.isnan(brd) | (own >= brd)), "own_day",
                              np.where(~np.isnan(brd), "board_day", "current"))
    traded = p["no_trade"] == 0
    p["at_ceiling"] = (traded & (p["close"] >= p["ceiling"]) & (p["ceiling"] > 0)).astype("int8")
    p["at_floor"] = (traded & (p["close"] <= p["floor"]) & (p["floor"] > 0)).astype("int8")
    # vi phạm biên độ: cả lợi suất điều chỉnh lẫn biến động thô close/ref phải vượt biên độ.
    # Chỉ dùng lợi suất điều chỉnh thì làm tròn giá điều chỉnh (mã giá thấp) và giá tham chiếu UPCoM
    # (bình quân phiên trước) tạo cờ giả.
    raw = (p["close"] / p["ref"] - 1).where(p["ref"] > 0)
    breach = (p["ret"].abs() > p["limit"] + LIMIT_TOL) & (raw.abs() > p["limit"] + LIMIT_TOL)
    near_event = pd.Series(False, index=p.index)
    rights = pd.Series(False, index=p.index)
    if events is not None and len(events):
        pos = pd.Series(np.arange(len(calendar)), index=calendar)
        ev = events.dropna(subset=["exright_date"]).copy()
        # ngày GDKHQ có thể rơi vào ngày nghỉ (lỗi nhập): đẩy tới phiên kế tiếp
        idx = calendar.searchsorted(ev["exright_date"].values)
        ev = ev.loc[idx < len(calendar)]
        ev["sess"] = idx[idx < len(calendar)]
        row_sess = p["date"].map(pos)
        for sym, g in ev.groupby("symbol"):
            m = (p["symbol"] == sym).values
            if not m.any():
                continue
            rs = row_sess[m].to_numpy(dtype=float)
            dist = np.abs(rs[:, None] - g["sess"].to_numpy(dtype=float)[None, :])
            near_event.loc[m] = (dist <= EVENT_WINDOW).any(axis=1)
            s_r = g.loc[g["is_rights"].astype(bool), "sess"].to_numpy(dtype=float)
            if len(s_r):
                rights.loc[m] = np.isin(rs, s_r)
    p["near_event"] = near_event.astype("int8")
    p["flag_limit_breach"] = (breach & ~near_event).astype("int8")
    p["flag_rights"] = rights.astype("int8")
    return p


def clean_prices(prices: pd.DataFrame, instruments: pd.DataFrame, events: pd.DataFrame | None,
                 index: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    boards = instruments.set_index("symbol")["board"]
    delisted = set(boards[boards == "DELISTED"].index)
    p = prices.copy()
    for c in ("open", "high", "low", "close", "open_adj", "high_adj", "low_adj", "close_adj", "ref", "ref_adj"):
        if c in p:
            p[c] = p[c].where(p[c] > 0)  # giá <= 0 là lỗi nguồn: coi như thiếu (QA đếm riêng)
    p = cut_delisted(p, delisted)
    cal = trading_calendar(p, index)
    p = p[p["date"].isin(cal) | (p["match_vol"].fillna(0) > 0)]
    p = add_returns(p, cal)
    p = add_limit_flags(p, boards, events, cal)
    p["board_now"] = p["symbol"].map(boards)
    return p.reset_index(drop=True), cal


def next_session(dates: pd.Series, calendar: pd.DatetimeIndex) -> pd.Series:
    """Phiên giao dịch đầu tiên SAU ngày cho trước (ngày đó + 1 phiên)."""
    d = pd.to_datetime(dates).dt.normalize()
    idx = calendar.searchsorted(d.values, side="right")
    out = pd.Series(pd.NaT, index=dates.index, dtype="datetime64[ns]")
    ok = idx < len(calendar)
    out[ok] = calendar[idx[ok]]
    return out


def fs_known_date(fs: pd.DataFrame, calendar: pd.DatetimeIndex, suffixes=("is", "bs", "cf")) -> pd.Series:
    """known_date = max(publicDate, createDate, updateDate) trên các phần có mặt, + 1 phiên."""
    cols = [f"{d}_{s}" for s in suffixes for d in ("publicDate", "createDate", "updateDate") if f"{d}_{s}" in fs]
    latest = fs[cols].apply(pd.to_datetime, errors="coerce").max(axis=1)
    return next_session(latest, calendar)
