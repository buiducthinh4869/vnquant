"""Sổ ghi minh bạch (docs/PLAN_v2.md, mục B–H): rổ đỉnh và rổ đáy mỗi tháng, bảng xếp hạng tuần, chấm kết quả,
lũy kế, Sổ sai lệch, tiêu chí kết luận mô hình thất bại.

Đóng băng (mục D). Mỗi rổ hay bảng xếp hạng là một file JSON trong ledger/frozen/, tạo một lần bằng tạo file độc quyền
(os.link, lỗi nếu file đã có), SHA-256 ghi vào ledger/manifest.jsonl, rồi commit git. Không hàm nào trong module này
mở một file đóng băng để ghi. Kết quả đã đến hạn ghi một lần vào ledger/final/; nếu dữ liệu nguồn đổi làm kết quả đổi,
số mới đi vào ledger/corrections.jsonl cùng số cũ, ngày và lý do (mục F), không ghi đè.

Chấm (mục E). Tầm H phiên (tháng 21, quý 63, năm 252), ngày hình thành t (phiên thứ Sáu cuối tháng):
- Từng mã, như biến mục tiêu của mô hình: lợi nhuận từ giá mở cửa phiên t+1 tới giá đóng cửa phiên t+H (giá điều chỉnh).
  (1) tuyệt đối; (2) trừ thị trường: danh mục vốn hóa mua và giữ trên universe đủ thanh khoản tại t, cùng cửa sổ;
  (3) trừ ngành: trung bình theo vốn hóa tại t của các mã cùng ngành ICB cấp 2 trong universe, không tính chính mã đó.
  Đúng hướng: rổ đỉnh vượt > 0, rổ đáy vượt < 0. Ngoài khoảng 80%: vượt ngoài [lo80, hi80] đã đóng băng.
- Rổ: 20 suất bằng nhau; mua ở giá mở cửa phiên t+1, không mua được nếu giá mở cửa ở giá trần hoặc phiên đó không khớp
  (suất đó để tiền mặt, lợi nhuận 0, ghi tên mã); bán ở giá mở cửa phiên t+H+1, không bán được nếu ở giá sàn thì bán ở
  phiên kế tiếp bán được (tối đa 20 phiên); mã hủy niêm yết hoặc ngừng giao dịch giữ giá khớp cuối, không loại khỏi rổ.
  Phí 0,15% mỗi chiều, thuế bán 0,1%. Thị trường của rổ: cùng cửa sổ mở cửa tới mở cửa. Đạt: đỉnh vượt > 0;
  đáy vượt < 0; chênh lệch đỉnh − đáy (sau chi phí) > 0.
- Trạng thái: "tracking" (đang theo dõi; tạm tính đến phiên gần nhất, đã trừ chi phí bán) hoặc "due" (đã đến hạn).

Lũy kế (mục F): từ ngày ra mắt (phiên áp dụng đầu tiên của rổ đầu tiên có trạng thái official), nối các rổ tháng liên
tiếp: mỗi rổ giữ từ phiên áp dụng của nó tới phiên áp dụng của rổ sau, trọng số bằng nhau đặt lại mỗi tháng, chi phí trên
mã vào và ra. Chênh lệch: 100 × tích (1 + r_đỉnh − r_đáy) theo tháng. Rổ trước ngày ra mắt nằm ở mục trial, không cộng.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import PARQUET, RESULTS, ROOT, now_vn

LEDGER = ROOT / "ledger"
FROZEN = LEDGER / "frozen"
FINAL = LEDGER / "final"
HZ_SESSIONS = {"month": 21, "quarter": 63, "year": 252}
N, M = 20, 40
FEE, SELL_TAX = 0.0015, 0.001
MAX_WAIT = 20  # phiên chờ bán khi mã ở giá sàn
TRIAL_NOTE = "Bản thử trước ra mắt, không tính vào kết quả"
LAUNCH = pd.Timestamp("2026-12-25")      # rổ đúng lịch từ ngày này phải là phiên bản chính thức (fm-0.9)
MODELS = ("fm-0.9", "struct-1.0", "fm-1.0")  # mọi mô hình từng có trong sổ (chấm và lũy kế)


def live_models() -> tuple:
    """Mô hình đóng băng rổ và bảng tuần từ nay: fm-1.0 khi có results/live_config.json (struct-1.0 đã nghỉ)."""
    from .model import live
    return (live.model_id(),) if live.cfg() else ("fm-0.9", "struct-1.0")
OPEN_CUTOFF = (9, 0)                     # không đóng băng từ 09:00 giờ Việt Nam của ngày làm việc sau ngày dữ liệu
SIGNS = {"ICC": +1, "B": +1}             # dấu tiên nghiệm của hai khối (struct-1.0), dùng cho tiêu chí H4


# ------------------------------------------------------------------ đóng băng
def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(path: Path, obj: dict, manifest: Path | None = None) -> str:
    """Ghi obj vào path một lần duy nhất. Lỗi FileExistsError nếu path đã có (không bao giờ ghi đè). Trả SHA-256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(f"{path} đã đóng băng; không ghi lại")
    b = (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.part")
    tmp.write_bytes(b)
    try:
        os.link(tmp, path)  # lỗi nếu path đã có, kể cả khi hai tiến trình chạy cùng lúc
    finally:
        os.remove(tmp)
    h = hashlib.sha256(b).hexdigest()
    man = manifest or (LEDGER / "manifest.jsonl")
    with man.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"file": path.relative_to(man.parent).as_posix(), "sha256": h,
                            "at": now_vn().isoformat(timespec="seconds")}) + "\n")
    return h


def verify(root: Path = LEDGER) -> list[str]:
    """Các file đóng băng có hash khác manifest (rỗng nếu mọi file còn nguyên)."""
    man = root / "manifest.jsonl"
    if not man.exists():
        return []
    bad = []
    for line in man.read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        p = root / e["file"]
        if not p.exists() or sha256_file(p) != e["sha256"]:
            bad.append(e["file"])
    return bad


# ------------------------------------------------------------------ chọn rổ (mục B)
def select_baskets(mu: pd.Series, prev: dict | None = None, n: int = N, m: int = M) -> dict:
    """Rổ đỉnh: giữ mã của rổ đỉnh trước còn trong top m, thêm mã hạng cao nhất cho đủ n. Rổ đáy: đối xứng, theo hạng
    từ dưới lên. mu: μ̂ tầm tháng theo mã (mọi mã được xếp hạng)."""
    mu = mu.dropna()
    out = {}
    for side, asc in (("top", False), ("bottom", True)):
        order = mu.sort_values(ascending=asc, kind="mergesort").index.tolist()
        rank = {s: i + 1 for i, s in enumerate(order)}
        old = list((prev or {}).get(side, []))
        kept = [s for s in old if rank.get(s, 10 ** 9) <= m]
        kept = sorted(kept, key=lambda s: rank[s])[:n]
        new = [s for s in order if s not in kept][: n - len(kept)]
        members = sorted(kept + new, key=lambda s: rank[s])
        out[side] = members
        out[f"{side}_kept"] = kept
        out[f"{side}_new"] = new
        out[f"{side}_out"] = [s for s in old if s not in members]
    return out


# ------------------------------------------------------------------ giá trị tương đối (không đăng; chỉ để chấm)
@dataclass
class Prices:
    """Ma trận rộng theo phiên × mã: chỉ số giá đóng cửa và mở cửa điều chỉnh (tương đối), và khả năng giao dịch."""
    dates: pd.DatetimeIndex
    v_close: pd.DataFrame   # exp(tổng log(1 + ret)), ngừng giao dịch: ret = 0 (giữ giá khớp cuối)
    v_open: pd.DataFrame    # v_close phiên trước × (1 + gap mở cửa); phiên không khớp: = v_close phiên trước
    can_buy: pd.DataFrame
    can_sell: pd.DataFrame
    present: pd.DataFrame
    cap: pd.DataFrame
    liquid: pd.DataFrame
    delisted: frozenset = frozenset()   # mã có tên trong danh sách DELISTED của nguồn

    @classmethod
    def from_panel(cls, pn, delisted=None) -> "Prices":
        L = np.log1p(pn.ret.fillna(0).clip(lower=-0.99)).cumsum()
        vc = np.exp(L)
        # mẫu số: giá đóng cửa điều chỉnh của phiên có khớp gần nhất (không dùng giá của phiên không khớp)
        lastc = pn.close_adj.where(~pn.no_trade & (pn.close_adj > 0)).ffill().shift(1)
        gap = pn.open_adj / lastc - 1
        ok = np.isfinite(gap) & (pn.open_adj > 0) & ~pn.no_trade
        vo = vc.shift(1) * (1 + gap.where(ok, 0.0))
        vo.iloc[0] = vc.iloc[0]
        traded = ~pn.no_trade & pn.present
        ce, fl, o = pn.ceiling, pn.floor, pn.open
        cb = traded & ~((o >= ce) & (ce > 0))
        cs = traded & ~((o <= fl) & (fl > 0))
        return cls(pn.dates, vc, vo, cb.fillna(False), cs.fillna(False), pn.present, pn.cap, pn.liquid,
                   frozenset(delisted or ()))


def _next(dates: pd.DatetimeIndex, t: pd.Timestamp, k: int = 1):
    """Phiên thứ k sau t (t là phiên, hoặc ngày không giao dịch: tính từ phiên gần nhất trước t). None nếu chưa có."""
    j = dates.searchsorted(pd.Timestamp(t), side="right") - 1 + k
    return dates[j] if 0 <= j < len(dates) else None


def stock_scores(px: Prices, t: pd.Timestamp, H: int, syms: list[str], sector: pd.Series) -> pd.DataFrame:
    """(1) tuyệt đối, (2) so với thị trường, (3) so với ngành, theo định nghĩa biến mục tiêu; tạm tính nếu chưa đủ H phiên.
    Trả: symbol, abs, mkt, exc, sec_peer, exc_sec, end, due, delisted."""
    s1 = _next(px.dates, t, 1)
    if s1 is None:
        return pd.DataFrame(columns=["symbol", "abs", "mkt", "exc", "sec_peer", "exc_sec", "end", "due", "delisted"])
    e_full = _next(px.dates, t, H)
    due = e_full is not None
    e = e_full if due else px.dates[-1]
    R = px.v_close.loc[e] / px.v_open.loc[s1] - 1
    w = px.cap.loc[t].where(px.liquid.loc[t]).dropna()
    w = w[R.reindex(w.index).notna()]
    w = w / w.sum()
    mkt = float((w * R.reindex(w.index)).sum())
    sec = sector.reindex(w.index)
    capt = px.cap.loc[t].reindex(w.index)
    rows = []
    for s in syms:
        r = R.get(s, np.nan)
        peers = sec[(sec == sector.get(s)) & (sec.index != s)].index if pd.notna(sector.get(s)) else []
        if len(peers):
            cw = capt.reindex(peers)
            peer = float((cw * R.reindex(peers)).sum() / cw.sum())
        else:
            peer = np.nan
        last = px.present[s][px.present[s]].index.max() if s in px.present else None
        rows.append({"symbol": s, "abs": r, "mkt": mkt, "exc": r - mkt, "sec_peer": peer,
                     "exc_sec": r - peer if np.isfinite(peer) else np.nan, "end": e, "due": due,
                     "delisted": bool(s in px.delisted and last is not None and last < e)})
    return pd.DataFrame(rows)


def basket_score(px: Prices, t: pd.Timestamp, H: int, members: list[str], sector: pd.Series) -> dict:
    """Kết quả một rổ ở tầm H, sau chi phí và quy tắc trần/sàn (xem docstring module)."""
    s1 = _next(px.dates, t, 1)
    if s1 is None or not members:
        return {"status": "pending"}
    x_target = _next(px.dates, t, H + 1)
    due = x_target is not None
    last = px.dates[-1]
    slots, blocked, waited, delisted, unsettled = [], [], [], [], []
    per = {}
    exits = []
    for s in members:
        if s not in px.v_open or not bool(px.can_buy.at[s1, s]):
            blocked.append(s)
            slots.append(0.0)
            per[s] = 0.0
            continue
        entry = px.v_open.at[s1, s]
        if due:
            i0 = px.dates.get_loc(x_target)
            xd, val = None, None
            for i in range(i0, min(i0 + MAX_WAIT + 1, len(px.dates))):
                d = px.dates[i]
                if not bool(px.present.at[d, s]):
                    # hủy niêm yết: chỉ khi mã có trong danh sách DELISTED và không còn phiên nào từ d;
                    # thiếu dòng mà chưa hủy niêm yết (ngừng giao dịch) thì chờ như không bán được
                    if s in px.delisted and not px.present[s].loc[d:].any():
                        xd, val = d, px.v_close.at[px.present[s][px.present[s]].index.max(), s]
                        delisted.append(s)
                        break
                    continue
                if bool(px.can_sell.at[d, s]):
                    xd, val = d, px.v_open.at[d, s]
                    break
            if xd is None:
                iw = i0 + MAX_WAIT
                if iw < len(px.dates):   # hết cửa sổ chờ: chốt theo giá đóng cửa phiên cuối của cửa sổ
                    xd = px.dates[iw]; val = px.v_close.at[xd, s]
                else:                    # còn trong cửa sổ chờ: tạm tính, rổ chưa đến hạn (settling)
                    xd, val = last, px.v_close.at[last, s]
                    unsettled.append(s)
                waited.append(s)
            elif xd != x_target and s not in delisted:
                waited.append(s)
        else:
            xd, val = last, px.v_close.at[last, s]
        exits.append(xd)
        r = val / entry - 1
        slots.append((1 - FEE) * (1 + r) * (1 - FEE - SELL_TAX) - 1)
        per[s] = slots[-1]
    net = float(np.mean(slots))
    # thị trường của rổ: mở cửa s1 tới mở cửa phiên bán theo lịch (hoặc đóng cửa gần nhất nếu chưa đến hạn)
    w = px.cap.loc[t].where(px.liquid.loc[t]).dropna()
    w = w / w.sum()
    endv = px.v_open.loc[x_target] if due else px.v_close.loc[last]
    Rm = (endv / px.v_open.loc[s1] - 1).reindex(w.index)
    mkt = float((w * Rm.fillna(0)).sum())
    ew = float(Rm.mean())   # mốc thứ hai (từ 30/12/2026): bình quân đều cùng universe, cùng cửa sổ
    st = stock_scores(px, t, H, members, sector)
    status = "settling" if (due and unsettled) else ("due" if due else "tracking")
    return {"status": status, "unsettled": unsettled, "first_session": f"{s1:%Y-%m-%d}",
            "as_of": f"{(x_target if due else last):%Y-%m-%d}", "net": net, "mkt": mkt, "exc": net - mkt,
            "ew": ew, "exc_ew": net - ew,
            "exc_sec": float(st["exc_sec"].mean()) if st["exc_sec"].notna().any() else None,
            "blocked_buys": blocked, "waited_sells": waited, "delisted": delisted,
            "slot_exc": {k: v - mkt for k, v in per.items()}}


def verdict(side: str, exc: float | None) -> bool | None:
    """Mục E: đỉnh đạt nếu vượt thị trường > 0; đáy đạt nếu < 0; chênh lệch đạt nếu > 0."""
    if exc is None or not np.isfinite(exc):
        return None
    return bool(exc < 0) if side == "bottom" else bool(exc > 0)


def stock_checks(side: str, sc: pd.DataFrame, est: dict) -> pd.DataFrame:
    """Đúng hướng và ngoài khoảng 80% cho từng mã (est: symbol -> {lo, hi})."""
    out = sc.copy()
    out["right_dir"] = out["exc"].apply(lambda v: verdict(side, v))
    lo = out["symbol"].map(lambda s: est.get(s, {}).get("lo"))
    hi = out["symbol"].map(lambda s: est.get(s, {}).get("hi"))
    out["lo80"], out["hi80"] = lo, hi
    out["outside80"] = [(None if (a is None or b is None or not np.isfinite(v)) else bool(v < a or v > b))
                        for v, a, b in zip(out["exc"], lo, hi)]
    out["miss"] = [(None if o is None else bool((side == "top" and v < a) or (side == "bottom" and v > b)))
                   for o, v, a, b in zip(out["outside80"], out["exc"], lo, hi)]
    return out


def chain(px: Prices, baskets: list[dict]) -> pd.DataFrame:
    """Lũy kế nối các rổ tháng liên tiếp (đã sắp theo ngày hình thành). Mỗi dòng: phiên, đỉnh, đáy, chênh lệch,
    thị trường (100 tại phiên áp dụng đầu tiên). Chi phí: mua trên mã mới vào, bán trên mã ra; rổ cuối tạm tính."""
    if not baskets:
        return pd.DataFrame(columns=["date", "top", "bottom", "spread", "market"])
    V = {"top": 100.0, "bottom": 100.0, "spread": 100.0, "market": 100.0}
    rows, prev = [], {"top": [], "bottom": []}
    for k, b in enumerate(baskets):
        t = pd.Timestamp(b["formed_on"])
        s1 = _next(px.dates, t, 1)
        if s1 is None:
            break
        nxt = _next(px.dates, pd.Timestamp(baskets[k + 1]["formed_on"]), 1) if k + 1 < len(baskets) else None
        end = nxt if nxt is not None else px.dates[-1]
        days = px.dates[(px.dates >= s1) & (px.dates <= end)]
        w = px.cap.loc[t].where(px.liquid.loc[t]).dropna()
        w = w / w.sum()
        start = dict(V)
        legs = {}
        for side in ("top", "bottom"):
            mem = [s for s in b[side] if s in px.v_open]
            new = [s for s in mem if s not in prev[side]]
            out = [s for s in prev[side] if s not in mem]
            n_ = max(len(mem), 1)
            c_in = FEE * len(new) / n_
            c_out = (FEE + SELL_TAX) * len(out) / max(len(prev[side]), 1) if prev[side] else 0.0
            base = px.v_open.loc[s1, mem]
            cash = [m_ for m_ in mem if m_ in new and not bool(px.can_buy.at[s1, m_])]  # không mua được: tiền mặt
            legs[side] = (mem, base, (1 - c_in) * (1 - c_out), cash)
        for d in days:
            val = {}
            for side, (mem, base, cf, cash) in legs.items():
                cur = px.v_open.loc[d, mem] if (d == end and nxt is not None) else px.v_close.loc[d, mem]
                rel = (cur / base).where(~pd.Index(mem).isin(cash), 1.0)
                val[side] = cf * float(rel.mean()) if mem else 1.0
            mk = px.v_open.loc[d] if (d == end and nxt is not None) else px.v_close.loc[d]
            val["market"] = float((w * (mk / px.v_open.loc[s1]).reindex(w.index).fillna(1)).sum())
            V = {"top": start["top"] * val["top"], "bottom": start["bottom"] * val["bottom"], "market": start["market"] * val["market"],
                 "spread": start["spread"] * (1 + (val["top"] - 1) - (val["bottom"] - 1))}
            rows.append({"date": d, **V})
        prev = {"top": legs["top"][0], "bottom": legs["bottom"][0]}
    out = pd.DataFrame(rows).drop_duplicates("date", keep="first")
    return out


def binom_p(k: int, n: int) -> float:
    """Kiểm định nhị thức hai phía so với 50% (chính xác)."""
    if n == 0:
        return float("nan")
    pk = [math.comb(n, i) * 0.5 ** n for i in range(n + 1)]
    obs = pk[k]
    return float(min(1.0, sum(p for p in pk if p <= obs * (1 + 1e-12))))


# ------------------------------------------------------------------ tiêu chí H (ngưỡng ghi trước; cảnh báo: chạm ngưỡng
# nhưng chưa đủ điều kiện số quan sát hoặc thời gian)
def criteria(outside: list[bool], slope: tuple[float, float, int] | None, spread_months: list[float],
             premia: dict[str, tuple[int, float, float]]) -> list[dict]:
    """outside: các quan sát đã đến hạn (mã trong rổ) nằm ngoài khoảng 80% hay không. slope: (hệ số dốc, t của
    (dốc − 1), số quan sát). spread_months: chênh lệch đỉnh − đáy sau chi phí theo tháng, cũ đến mới.
    premia: cơ chế -> (dấu tiên nghiệm, trung bình của dấu × λ̂ trong 12 tháng gần nhất, t của trung bình đó).
    t < −2: phần bù ngược dấu tiên nghiệm rõ (vi phạm); −2 ≤ t < −1: cảnh báo."""
    out = []
    n = len(outside)
    rate = sum(outside) / n if n else None
    st = "pass" if not n else ("violation" if rate > 0.30 and n >= 100 else "warning" if rate > 0.30 else "pass")
    out.append({"id": 1, "status": st if n else "insufficient", "value": rate, "n": n, "threshold": 0.30, "min_n": 100})
    if slope is None or slope[2] < 30:
        out.append({"id": 2, "status": "insufficient", "value": None, "t": None, "n": slope[2] if slope else 0})
    else:
        b, t, nn = slope
        out.append({"id": 2, "status": "violation" if (b < 1 and t < -2) else "warning" if b < 1 else "pass",
                    "value": b, "t": t, "n": nn})
    run = mx = 0
    for v in spread_months:
        run = run + 1 if (v is not None and v < 0) else 0
        mx = max(mx, run)
    out.append({"id": 3, "status": "insufficient" if not spread_months else ("violation" if mx >= 6 else "warning" if run >= 3 else "pass"),
                "value": run, "max_run": mx, "n": len(spread_months), "threshold": 6})
    bad = [k for k, (sg, m, t) in premia.items() if sg != 0 and t < -2]
    warn = [k for k, (sg, m, t) in premia.items() if sg != 0 and -2 <= t < -1]
    out.append({"id": 4, "status": "insufficient" if not premia else ("violation" if bad else "warning" if warn else "pass"),
                "features": bad or warn})
    return out


# ------------------------------------------------------------------ ước lượng hiện tại, đóng băng thật
def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def model_version() -> str:
    """Phiên bản mô hình: results/final_config.json có "version" (1.0 khi chốt và đã mở holdout); trước đó 0.x-dev."""
    from .model import lock
    from .model import live
    fc = RESULTS / "final_config.json"
    if live.cfg() and lock.holdout_opened():
        return str(live.cfg().get("version", "1.0"))
    if fc.exists() and lock.holdout_opened():
        return str(json.loads(fc.read_text(encoding="utf-8")).get("version", "1.0"))
    return "0.9-dev"


def is_official(version: str) -> bool:
    """Chính thức chỉ khi phiên bản là số thuần X.Y >= 1.0 (không hậu tố -dev, -offcycle, sim...)."""
    import re
    return bool(re.fullmatch(r"\d+\.\d+", version or "")) and float(version) >= 1.0


def estimate_rows(h: dict, slope: float, lam_used: dict) -> list[dict]:
    """Toàn bộ ước lượng tại ngày lập (mọi mã được xếp hạng): μ̂ hiệu chỉnh, μ̂ thô, khoảng 80%, xác suất, z, chỉ báo thiếu."""
    from .features import FEATURES
    cur = h["cur"]
    pnl = h["panel"]
    zt = pnl[pnl["date"] == h["T"]].set_index("symbol")
    rows = []
    for r in cur.itertuples():
        z = zt.loc[r.symbol] if r.symbol in zt.index else None
        rows.append({"s": r.symbol, "rank": int(r.rank), "mu": _r(r.mu_cal), "mu_raw": _r(r.mu), "lo": _r(r.lo80), "hi": _r(r.hi80),
                     "p": _r(r.p_beat),
                     "z": {k: _r(z[f"z_{k}"]) for k in FEATURES if z is not None and f"z_{k}" in z and z[f"miss_{k}"] == 0},
                     "miss": [k for k in FEATURES if z is not None and f"miss_{k}" in z and z[f"miss_{k}"] == 1]})
    return rows


def _r(x, d=6):
    return None if x is None or not np.isfinite(float(x)) else round(float(x), d)


def current_estimates() -> dict:
    """Ước lượng ba tầm tại ngày dữ liệu mới nhất, cùng λ đang dùng (để phân rã sai lệch về sau)."""
    from .features import FEATURES
    from .model.fm import LambdaConfig, lambdas_at
    from . import publish as P
    stt, cfg = P.status()
    nm = P.names()
    st = pd.read_parquet(PARQUET / "state.parquet")
    from .model import live
    out = {"status": stt, "version": model_version(), "model_id": live.model_id(), "horizons": {}}
    for hz in HZ_SESSIONS:
        h = P.horizon(hz, cfg, nm, st)
        c = dict(cfg[hz], features=live.features(), calib_months=live.cfg().get("calib_months"))
        lam, lc = h["lam"], h["lc"]
        extra = [x for x in lam.columns if x.startswith("miss_")]
        lu = lambdas_at(h["T"], lam, lc, live.features(), st, extra) or {}
        out["horizons"][hz] = {"forecast_date": f"{h['T']:%Y-%m-%d}", "slope": _r(h["cal"].slope, 4),
                               "grade": h["grade"]["grade"], "config": c,
                               "lambda_used": {k: _r(v, 8) for k, v in lu.items()},
                               "rows": estimate_rows(h, h["cal"].slope, lu)}
    return out


def last_friday_of_month(d: pd.Timestamp) -> bool:
    return d.weekday() == 4 and (d + pd.Timedelta(days=7)).month != d.month


def _commit(paths: list[Path], msg: str) -> str | None:
    rel = [p.relative_to(ROOT).as_posix() for p in paths]
    _git("add", "--", *rel)
    r = subprocess.run(["git", "commit", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
                        "Claude-Session: https://claude.ai/code/session_01LEYdsX478qnchok2mECBf7", "--", *rel],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        if "nothing to commit" in (r.stdout + r.stderr) or "no changes added" in (r.stdout + r.stderr):
            return None
        raise RuntimeError(f"git commit thất bại ({r.returncode}): {r.stderr.strip() or r.stdout.strip()}")
    return _git("rev-parse", "HEAD")


def _git_original(p: Path) -> bytes | None:
    """Nội dung file lúc được commit lần đầu (git show), nếu file nằm trong repo."""
    try:
        rel = p.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return None
    h = _git("log", "--diff-filter=A", "--format=%H", "--", rel).splitlines()
    if not h:
        return None
    r = subprocess.run(["git", "show", f"{h[-1]}:{rel}"], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _baskets(root: Path) -> list[tuple[Path, dict]]:
    """Danh sách rổ dựng từ manifest (không từ việc liệt kê thư mục). Mỗi rổ có _integrity:
    intact (hash khớp); modified (file bị sửa: chấm theo bản commit đầu nếu hash bản đó khớp); missing (file mất:
    giữ một dòng, chấm theo bản commit đầu nếu còn). File có trong thư mục nhưng không có trong manifest bị bỏ qua."""
    man = root / "manifest.jsonl"
    entries = [json.loads(l) for l in man.read_text(encoding="utf-8").splitlines() if l.strip()] if man.exists() else []
    out, seen = [], set()
    for e in entries:
        f = e["file"]
        if not f.startswith("frozen/baskets/") or f in seen:
            continue
        seen.add(f)
        p = root / f
        b, integ = None, "intact"
        if p.exists():
            raw = p.read_bytes()
            if hashlib.sha256(raw).hexdigest() == e["sha256"]:
                b = json.loads(raw)
            else:
                integ = "modified"
        else:
            integ = "missing"
        if b is None:
            raw = _git_original(p)
            if raw is not None and hashlib.sha256(raw).hexdigest() == e["sha256"]:
                b = json.loads(raw)
        if b is None:
            b = {"id": Path(f).name.removesuffix(".json"), "formed_on": None, "missing": True}
        b["_integrity"] = integ
        out.append((p, b))
    d = root / "frozen" / "baskets"
    for p in (sorted(d.glob("*.json")) if d.exists() else []):
        if p.relative_to(root).as_posix() not in seen:
            print(f"cảnh báo: {p.name} không có trong manifest, bỏ qua")
    return sorted(out, key=lambda x: (x[1].get("formed_on") or "", x[1]["id"]))


def formation_session(T: pd.Timestamp) -> pd.Timestamp:
    """Ngày hình thành đúng lịch của tháng chứa T: thứ Sáu cuối tháng; nếu thứ Sáu đó nghỉ thì phiên gần nhất trước nó."""
    end = T + pd.offsets.MonthEnd(0)
    return end - pd.Timedelta(days=(end.weekday() - 4) % 7)


def is_formation(T: pd.Timestamp, today: pd.Timestamp) -> bool:
    """T (phiên dữ liệu mới nhất) là phiên hình thành: T = thứ Sáu cuối tháng, hoặc thứ Sáu đó nghỉ, hôm nay đã qua
    thứ Sáu đó và T là phiên cuối trước nó (trong cùng tuần)."""
    lf = formation_session(T)
    if T == lf:
        return True
    return T < lf and (lf - T).days < 7 and pd.Timestamp(today).normalize() >= lf


def check_freeze_window(T: pd.Timestamp, now=None):
    """Mục (8): không đóng băng từ 09:00 (giờ Việt Nam) của ngày làm việc kế tiếp sau ngày dữ liệu, vì phiên áp dụng
    có thể đã mở cửa. Ngày làm việc kế tiếp lấy theo thứ Hai–Sáu (sớm hơn hoặc bằng phiên thật khi có ngày nghỉ)."""
    now = pd.Timestamp(now or now_vn())
    if now.tzinfo is not None:
        now = now.tz_localize(None)
    nxt = (T + pd.offsets.BDay(1)).normalize() + pd.Timedelta(hours=OPEN_CUTOFF[0], minutes=OPEN_CUTOFF[1])
    if now >= nxt:
        raise RuntimeError(f"Không đóng băng: đã quá {nxt:%Y-%m-%d %H:%M} (phiên sau ngày dữ liệu {T:%Y-%m-%d} có thể đã mở cửa)")


def missing_months(ids: list[str], data_date: pd.Timestamp) -> list[str]:
    """Tháng không có rổ đúng lịch, từ rổ đúng lịch đầu tiên tới tháng có phiên hình thành đã qua."""
    sched = sorted(i for i in ids if "-t" not in i)
    if not sched:
        return []
    first = pd.Period(sched[0][:7], "M")
    last = pd.Period(data_date, "M")
    if data_date < formation_session(data_date):
        last -= 1
    have = {i[:7] for i in sched}
    return [str(p) for p in pd.period_range(first, last, freq="M") if str(p) not in have]


def build_basket(est: dict, formed_on: pd.Timestamp, data_date: pd.Timestamp, prev: dict | None, bid: str) -> dict:
    mrows = est["horizons"]["month"]["rows"]
    sel = select_baskets(pd.Series({r["s"]: r["mu"] for r in mrows}), prev)
    nxt = formed_on + pd.offsets.BDay(1)
    return {"kind": "baskets", "id": bid, "formed_on": f"{formed_on:%Y-%m-%d}", "first_session_expected": f"{nxt:%Y-%m-%d}",
            "data_date": f"{data_date:%Y-%m-%d}", "model_version": est["version"],
            "status": "official" if is_official(est["version"]) else "trial",
            "rule": {"select": "month horizon μ̂, top N and bottom N", "N": N, "hold_zone": M, "weights": "equal",
                     "trade": "open of the next session; a stock at its ceiling is not bought, one at its floor is not sold", "fee": FEE, "sell_tax": SELL_TAX},
            "horizons": est["horizons"], **sel}


def struct_version() -> str:
    """struct-1.0 là chính thức khi results/v3/final_config_v3.json có "confirmed": true và đã commit."""
    fc = RESULTS / "v3" / "final_config_v3.json"
    if fc.exists():
        rel = fc.relative_to(ROOT).as_posix()
        clean = _git("ls-files", rel) == rel and _git("status", "--porcelain", "--", rel) == ""
        if clean and json.loads(fc.read_text(encoding="utf-8")).get("confirmed") is True:
            return "1.0"
    return "1.0-dev"


def struct_estimates(T: pd.Timestamp, hzs=("week", "month", "quarter", "year")) -> dict | None:
    """Ước lượng của struct-1.0 tại ngày T (results/v3/bayes_live_{tầm}.parquet), kèm θ hậu nghiệm và hash của omega.csv.
    None nếu chưa có dự báo cho ngày T ở tầm tháng."""
    v3 = RESULTS / "v3"
    pj = v3 / "posterior_v1.json"
    if not pj.exists():
        return None
    post = json.loads(pj.read_text(encoding="utf-8"))
    out = {"status": {}, "version": struct_version(), "model_id": "struct-1.0",
           "omega_sha256": sha256_file(v3 / "omega.csv") if (v3 / "omega.csv").exists() else None, "horizons": {}}
    for hz in hzs:
        f = v3 / f"bayes_live_{hz}.parquet"
        if not f.exists() or hz not in post:
            continue
        d = pd.read_parquet(f)
        d = d[d["date"] == T].sort_values("mu", ascending=False, kind="mergesort").reset_index(drop=True)
        if d.empty:
            continue
        p = post[hz]
        nm, mean = p["names"], p["mean"]
        g = dict(zip(nm, mean))
        lam = {"const": g["a"], "z_B": g["beta"]}
        if "kappa" in g:
            lam.update({"z_ICC": g["kappa"], "miss_ICC": g["d_miss"]})
        rows = []
        for i, r in enumerate(d.itertuples(), 1):
            miss = bool(getattr(r, "miss", 1.0) >= 0.5) if hz != "week" else False
            z = {"B": _r(r.z_B)}
            if hz != "week" and not miss:
                z["ICC"] = _r(r.z_icc)
            rows.append({"s": r.symbol, "rank": i, "mu": _r(r.mu), "lo": _r(r.lo80), "hi": _r(r.hi80), "p": _r(r.p_beat),
                         "z": z, "miss": ["ICC"] if (hz != "week" and miss) else []})
        out["horizons"][hz] = {"forecast_date": f"{T:%Y-%m-%d}", "slope": 1.0, "lambda_used": lam,
                               "theta": {"names": nm, "mean": mean, "cov": p["cov"], "as_of": p.get("as_of")},
                               "rows": rows}
    return out if "month" in out["horizons"] else None


def _basket_path(root: Path, bid: str, mid: str) -> Path:
    return root / "frozen" / "baskets" / (f"{bid}.json" if mid == "fm-0.9" else f"{bid}.{mid}.json")



def form_baskets(force: bool = False, commit: bool = True, root: Path = LEDGER, today=None, now=None,
                 models=None) -> list[Path]:
    """Rổ đỉnh và rổ đáy của từng mô hình, ngày hình thành đúng lịch (thứ Sáu cuối tháng, hoặc phiên trước đó nếu nghỉ).
    --force: lập rổ thử ngoài lịch (mã có hậu tố -t<ngày>)."""
    p = pd.read_parquet(PARQUET / "prices_daily.parquet", columns=["date"])
    T = p["date"].max()
    today = pd.Timestamp(today or now_vn().date())
    sched = is_formation(T, today)
    if not sched and not force:
        print(f"{T:%Y-%m-%d} không phải phiên hình thành: không lập rổ")
        return []
    check_freeze_window(T, now)
    bid = f"{T:%Y-%m}" if sched else f"{T:%Y-%m}-t{T:%d}"
    models = models or live_models()
    done = []
    for mid in models:
        path = _basket_path(root, bid, mid)
        if path.exists():
            print(f"{path.name} đã đóng băng")
            continue
        mine = [b for _, b in _baskets(root) if b.get("model_id", "fm-0.9") == mid and not b.get("missing")]
        prev = ([b for b in mine if "-t" not in b["id"]] or [None])[-1]
        est = current_estimates() if mid.startswith("fm-") else struct_estimates(T)
        if est is None:
            print(f"{mid}: chưa có dự báo cho {T:%Y-%m-%d}, bỏ qua")
            continue
        if sched and T >= LAUNCH and mid.startswith("fm-") and not is_official(est["version"]):
            raise RuntimeError(f"Rổ đúng lịch {bid} sau ngày ra mắt nhưng phiên bản {est['version']} chưa chính thức")
        if not sched and "dev" not in est["version"]:
            est["version"] += "-offcycle"
        body = build_basket(est, T, T, prev, bid)
        body["model_id"] = mid
        if mid == "struct-1.0":
            body["omega_sha256"] = est.get("omega_sha256")
        h = freeze(path, body, root / "manifest.jsonl")
        print(f"đóng băng {path.name}: {h}")
        done.append(path)
    if done and commit and root == LEDGER:
        print("commit", _commit([*done, root / "manifest.jsonl"], f"ledger: rổ {bid} (đóng băng)"))
    return done


def rank_weekly(commit: bool = True, root: Path = LEDGER) -> list[Path]:
    """Bảng xếp hạng của tuần (tối thứ Sáu), đóng băng: fm-0.9 tầm tháng; struct-1.0 tầm tuần và tầm tháng."""
    from . import publish as P
    stt, cfg = P.status()
    st = pd.read_parquet(PARQUET / "state.parquet")
    h = P.horizon("month", cfg, P.names(), st)
    T = h["T"]
    done = []
    path = root / "frozen" / "weekly" / f"{T:%Y-%m-%d}.json"
    if not path.exists():
        v = model_version()
        body = {"kind": "weekly", "id": f"W-{T:%Y-%m-%d}", "model_id": h["model_id"], "formed_on": f"{T:%Y-%m-%d}",
                "data_date": f"{T:%Y-%m-%d}", "model_version": v,
                "status": "official" if (is_official(v) and T.weekday() == 4) else "trial", "horizon": "month",
                "slope": _r(h["cal"].slope, 4), "grade": h["grade"]["grade"],
                "rows": [{"s": r.symbol, "rank": int(r.rank), "mu": _r(r.mu_cal), "lo": _r(r.lo80), "hi": _r(r.hi80), "p": _r(r.p_beat)}
                         for r in h["cur"].itertuples()]}
        print(f"đóng băng {path.name}: {freeze(path, body, root / 'manifest.jsonl')}")
        done.append(path)
    se = struct_estimates(T, ("week", "month")) if "struct-1.0" in live_models() else None
    for hz in (("week", "month") if se else ()):
        if hz not in se["horizons"]:
            continue
        path = root / "frozen" / "weekly" / f"{T:%Y-%m-%d}.struct-1.0.{hz}.json"
        if path.exists():
            continue
        e = se["horizons"][hz]
        body = {"kind": "weekly", "id": f"W-{T:%Y-%m-%d}-S{hz[0].upper()}", "model_id": "struct-1.0", "formed_on": f"{T:%Y-%m-%d}",
                "data_date": f"{T:%Y-%m-%d}", "model_version": se["version"],
                "status": "official" if (is_official(se["version"]) and T.weekday() == 4) else "trial", "horizon": hz,
                "slope": 1.0, "rows": [{k: r[k] for k in ("s", "rank", "mu", "lo", "hi", "p")} for r in e["rows"]]}
        print(f"đóng băng {path.name}: {freeze(path, body, root / 'manifest.jsonl')}")
        done.append(path)
    if done and commit and root == LEDGER:
        print("commit", _commit([*done, root / "manifest.jsonl"], f"ledger: xếp hạng tuần {T:%Y-%m-%d} (đóng băng)"))
    return done


# ------------------------------------------------------------------ chấm toàn sổ
def realized_lambdas(rows: list[dict], exc: pd.Series) -> dict:
    """λ thực tế của kỳ: hồi quy mặt cắt lợi nhuận vượt thực tế lên [1, z, chỉ báo thiếu] của các mã đã đóng băng."""
    feats = sorted({k for r in rows for k in r["z"]} | {k for r in rows for k in r["miss"]})
    X = pd.DataFrame([{**{"const": 1.0}, **{f"z_{k}": (r["z"].get(k) or 0.0) for k in feats},
                       **{f"miss_{k}": float(k in r["miss"]) for k in feats}} for r in rows], index=[r["s"] for r in rows])
    y = exc.reindex(X.index)
    ok = y.notna()
    X, y = X[ok], y[ok]
    X = X.loc[:, X.std(ddof=0).gt(0) | (X.columns == "const")]
    if len(y) <= X.shape[1] + 5:
        return {}
    b, *_ = np.linalg.lstsq(X.to_numpy(float), y.to_numpy(float), rcond=None)
    return dict(zip(X.columns, b))


def decompose(row: dict, lam_used: dict, lam_act: dict, slope: float, exc: float, basket_exc: float | None) -> dict:
    """Sai lệch = (i) cơ chế định giá sai + (iii) biến động riêng (+ (iv) thực thi nếu có kết quả rổ).
    (i) = (λ thực tế − hệ số dốc × λ đang dùng) · x; (iii) = vượt thực tế − λ thực tế · x; x = [1, z, chỉ báo thiếu].
    Tổng (i) + (iii) = vượt thực tế − μ̂ hiệu chỉnh. (iv) = vượt của suất trong rổ (sau chi phí, trần/sàn) − vượt của mã."""
    x = {"const": 1.0, **{f"z_{k}": v for k, v in row["z"].items()}, **{f"miss_{k}": 1.0 for k in row["miss"]}}
    fit_act = sum(lam_act.get(c, 0.0) * v for c, v in x.items())
    fit_used = sum(slope * lam_used.get(c, 0.0) * v for c, v in x.items())
    by = {c[2:] if c.startswith("z_") else c: (lam_act.get(c, 0.0) - slope * lam_used.get(c, 0.0)) * v
          for c, v in x.items() if c.startswith("z_")}
    top = sorted(by.items(), key=lambda kv: -abs(kv[1]))[:3]
    return {"mispricing": fit_act - fit_used, "idio": exc - fit_act, "execution": (basket_exc - exc) if basket_exc is not None else None,
            "gap": exc - (row["mu"] or 0.0), "top_mechanisms": [[k, v] for k, v in top]}


def events_in(sym: str, a: pd.Timestamp, b: pd.Timestamp, tabs: dict) -> list[dict]:
    """(ii) Sự kiện mô hình không thấy, công bố trong [a, b]: báo cáo tài chính, giao dịch nội bộ (không ghi tên người),
    sự kiện doanh nghiệp."""
    out = []
    fs = tabs.get("fs")
    if fs is not None:
        f = fs[(fs["symbol"] == sym) & fs["known_date"].between(a, b)]
        out += [{"date": f"{d:%Y-%m-%d}", "kind": "FS", "title": f"Q{int(q)}/{int(y)}"} for d, q, y in zip(f["known_date"], f["lengthReport"], f["yearReport"])]
    ins = tabs.get("insider")
    if ins is not None:
        f = ins[(ins["symbol"] == sym) & ins["known_date"].between(a, b)]
        out += [{"date": f"{d:%Y-%m-%d}", "kind": "INSIDER", "title": None} for d in f["known_date"]]
    ev = tabs.get("events")
    if ev is not None:
        f = ev[(ev["symbol"] == sym) & ev["known_date"].between(a, b)]
        out += [{"date": f"{d:%Y-%m-%d}", "kind": str(c), "title": t if isinstance(t, str) else None}
                for d, c, t in zip(f["known_date"], f["event_code"], f.get("eventTitleVi", pd.Series([None] * len(f), index=f.index)))]
    return sorted(out, key=lambda e: e["date"])


def _num(x):
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    try:
        v = float(x)
    except (TypeError, ValueError):
        return x
    return None if not np.isfinite(v) else round(v, 6)


def _final(root: Path, bid: str, hz: str, res: dict) -> dict:
    """Kết quả đến hạn: ghi một lần vào final/; lần sau nếu số khác (dữ liệu nguồn đổi) thì ghi sửa lỗi, giữ cả hai."""
    p = root / "final" / f"{bid}_{hz}.json"
    keys = ("top", "bottom", "spread")
    res = json.loads(json.dumps(res, default=_num, allow_nan=False))
    if not p.exists():
        freeze(p, res, root / "manifest.jsonl")
        return {**res, "corrections": []}
    old = json.loads(p.read_text(encoding="utf-8"))
    cor_path = root / "corrections.jsonl"
    cors = [json.loads(l) for l in cor_path.read_text(encoding="utf-8").splitlines()] if cor_path.exists() else []
    mine = [c for c in cors if c["id"] == bid and c["horizon"] == hz]
    last = mine[-1]["new"] if mine else old
    diff = any(abs((last[k].get("exc") or 0) - (res[k].get("exc") or 0)) > 1e-6 for k in keys if k in last and k in res)
    if diff:
        lines = cor_path.read_text(encoding="utf-8").splitlines() if cor_path.exists() else []
        prev_h = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest() if lines else ""
        c = {"id": bid, "horizon": hz, "at": now_vn().isoformat(timespec="seconds"),
             "reason": "dữ liệu nguồn thay đổi (điều chỉnh giá hồi tố hoặc sửa lỗi dữ liệu)", "old": last, "new": res,
             "prev_sha256": prev_h}
        with cor_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(c, ensure_ascii=False, default=_num) + "\n")
        mine.append(c)
    cur = mine[-1]["new"] if mine else old
    return {**cur, "corrections": [{"at": c["at"], "reason": c["reason"], "old_spread": c["old"]["spread"]["exc"],
                                    "new_spread": c["new"]["spread"]["exc"]} for c in mine]}


def verify_corrections(root: Path = LEDGER) -> list[int]:
    """Số dòng (từ 1) của corrections.jsonl có prev_sha256 không khớp dòng trước (chuỗi hash bị sửa)."""
    p = root / "corrections.jsonl"
    if not p.exists():
        return []
    lines = p.read_text(encoding="utf-8").splitlines()
    bad = []
    for i, l in enumerate(lines):
        want = hashlib.sha256(lines[i - 1].encode("utf-8")).hexdigest() if i else ""
        if json.loads(l).get("prev_sha256", want) != want:
            bad.append(i + 1)
    return bad


def _delisted() -> set:
    f = PARQUET / "instruments.parquet"
    if not f.exists():
        return set()
    ins = pd.read_parquet(f, columns=["symbol", "board"])
    return set(ins.loc[ins["board"] == "DELISTED", "symbol"])


def score(root: Path = LEDGER, pn=None, write_site: bool = True, commit: bool = False) -> dict:
    """Chấm mọi rổ và bảng tuần, lũy kế, Sổ sai lệch, tiêu chí H; ghi ledger.json và ledger.csv (mới nhất trước)."""
    from .features import Panel
    from . import publish as P
    if pn is None:
        p = pd.read_parquet(PARQUET / "prices_daily.parquet")
        prop = pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None
        pn = Panel(p, prop)
    px = Prices.from_panel(pn, _delisted())
    sector = P.names()["sector"]
    fin_dir = root / "final"
    fin_before = {p.name for p in fin_dir.glob("*.json")} if fin_dir.exists() else set()
    tabs = {}
    for k, f in (("events", "events_pit"), ("insider", "insider_pit"), ("fs", "fs_quarterly_pit")):
        fp = PARQUET / f"{f}.parquet"
        if fp.exists():
            d = pd.read_parquet(fp)
            if "symbol" not in d and "ticker" in d:
                d = d.rename(columns={"ticker": "symbol"})
            d["known_date"] = pd.to_datetime(d["known_date"])
            tabs[k] = d
    man = {}
    if (root / "manifest.jsonl").exists():
        for line in (root / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            man[e["file"]] = e["sha256"]
    bad = verify(root)
    models = {m: {"official": [], "trial": []} for m in MODELS}
    stock_hist: dict[str, list] = {}
    missing_files = []
    for path, b in _baskets(root):
        rel = path.relative_to(root).as_posix()
        if b.get("missing"):
            missing_files.append({"id": b["id"], "file": rel, "integrity": b["_integrity"]})
            continue
        t = pd.Timestamp(b["formed_on"])
        mid = b.get("model_id", "fm-0.9")
        gcommit = _git("log", "--diff-filter=A", "--format=%H", "--", path.relative_to(ROOT).as_posix()) if root == LEDGER else ""
        rec = {"id": b["id"], "model_id": mid, "top_id": f"T-{b['id']}", "bottom_id": f"B-{b['id']}", "formed_on": b["formed_on"],
               "model_version": b["model_version"], "status": b["status"], "file": rel, "sha256": man.get(rel),
               "intact": b.get("_integrity", "intact") == "intact", "integrity": b.get("_integrity", "intact"),
               "commit": (gcommit.splitlines() or [None])[-1], "top": b["top"], "bottom": b["bottom"],
               "top_new": b.get("top_new", []), "top_out": b.get("top_out", []), "bottom_new": b.get("bottom_new", []),
               "bottom_out": b.get("bottom_out", []), "horizons": {}}
        for hz, H in HZ_SESSIONS.items():
            e = b["horizons"].get(hz)
            if not e:
                continue
            est = {r["s"]: r for r in e["rows"]}
            res = {}
            for side in ("top", "bottom"):
                bs = basket_score(px, t, H, b[side], sector)
                sc = stock_scores(px, t, H, b[side], sector)
                ck = stock_checks(side, sc, est) if len(sc) else sc
                slot_exc = bs.pop("slot_exc", {})
                res[side] = {**{k: _num(v) if not isinstance(v, list) else v for k, v in bs.items()},
                             "pass": verdict(side, bs.get("exc")),
                             "n_right": int(sum(1 for v in ck.get("right_dir", []) if v is True)),
                             "n_out80": int(sum(1 for v in ck.get("outside80", []) if v is True)), "n": len(b[side]),
                             "stocks": [{"s": r.symbol, "abs": _num(r.abs), "exc": _num(r.exc), "exc_sec": _num(r.exc_sec),
                                         "mu": _num(est.get(r.symbol, {}).get("mu")), "lo": _num(r.lo80), "hi": _num(r.hi80),
                                         "right": r.right_dir, "out80": r.outside80, "miss": r.miss, "delisted": bool(r.delisted),
                                         "slot_exc": _num(slot_exc.get(r.symbol))}
                                        for r in ck.itertuples()] if len(ck) else []}
            sts = {res[k].get("status", "pending") for k in ("top", "bottom")}
            st_ = "settling" if "settling" in sts else res["top"].get("status", "pending")
            sp = (res["top"].get("net") or 0) - (res["bottom"].get("net") or 0) if st_ != "pending" else None
            res["spread"] = {"exc": _num(sp), "pass": verdict("spread", sp), "status": st_}
            res["status"] = st_
            if st_ == "due":
                res = _final(root, b["id"], hz, res)
                # Sổ sai lệch: λ thực tế từ mọi mã đã đóng băng của kỳ
                allsc = stock_scores(px, t, H, list(est), sector).set_index("symbol")["exc"]
                lam_act = realized_lambdas(e["rows"], allsc)
                res["lambda_actual"] = {k: _num(v) for k, v in lam_act.items()}
                for side in ("top", "bottom"):
                    for s in res[side]["stocks"]:
                        if s.get("miss"):
                            s["decomp"] = {k: (_num(v) if not isinstance(v, list) else [[a, _num(c)] for a, c in v])
                                           for k, v in decompose(est[s["s"]], e["lambda_used"], lam_act, e["slope"] or 1.0,
                                                                 s["exc"], s.get("slot_exc")).items()}
                            s["events"] = events_in(s["s"], _next(px.dates, t, 1), _next(px.dates, t, H), tabs)
            rec["horizons"][hz] = res
            for side in ("top", "bottom"):
                for s in res[side]["stocks"]:
                    stock_hist.setdefault(s["s"], []).append({"id": b["id"], "model_id": mid, "side": side, "horizon": hz,
                                                              "status": st_, "mu": s["mu"], "exc": s["exc"], "right": s["right"],
                                                              "out80": s["out80"]})
        grp = models.setdefault(mid, {"official": [], "trial": []})
        grp[b["status"] if b["status"] in grp else "trial"].append(rec)
    out = {"generated_at": now_vn().isoformat(timespec="seconds"), "data_date": f"{px.dates[-1]:%Y-%m-%d}",
           "integrity": {"tampered": bad, "missing": missing_files, "corrections_chain_broken": verify_corrections(root)},
           "trial_note": TRIAL_NOTE, "launch_planned": f"{pd.Timestamp(LAUNCH):%Y-%m-%d}", "models": {}}
    for mid, groups in models.items():
      out["models"][mid] = mo = {}
      ids = [r["id"] for g in groups.values() for r in g]
      mo["missing_months"] = missing_months(ids, px.dates[-1])
      for g, recs in groups.items():
          launch = _next(px.dates, pd.Timestamp(recs[0]["formed_on"]), 1) if recs else None
          ch = chain(px, [{"formed_on": r["formed_on"], "top": r["top"], "bottom": r["bottom"]} for r in recs])
          counts = {}
          for hz in HZ_SESSIONS:
              due = [r["horizons"][hz] for r in recs if hz in r["horizons"] and r["horizons"][hz]["status"] == "due"]
              c = {"due": len(due), **{f"{side}_pass": sum(1 for d in due if d[side]["pass"]) for side in ("top", "bottom", "spread")}}
              if len(due) >= 24:
                  c["binom_p"] = {side: binom_p(c[f"{side}_pass"], len(due)) for side in ("top", "bottom", "spread")}
              obs = [s["out80"] for d in due for side in ("top", "bottom") for s in d[side]["stocks"] if s["out80"] is not None]
              c["outside80"] = {"n": len(obs), "rate": (sum(obs) / len(obs)) if obs else None, "expected": 0.2}
              counts[hz] = c
          # tiêu chí H
          mdue = [r["horizons"]["month"] for r in sorted(recs, key=lambda r: r["formed_on"]) if r["horizons"].get("month", {}).get("status") == "due"]
          outside = [s["out80"] for d in mdue for side in ("top", "bottom") for s in d[side]["stocks"] if s["out80"] is not None]
          pairs = [(s["mu"], s["exc"]) for d in mdue for side in ("top", "bottom") for s in d[side]["stocks"]
                   if s["mu"] is not None and s["exc"] is not None]
          slope = None
          if len(pairs) >= 3:
              x, y = np.array(pairs).T
              xc = x - x.mean()
              b_ = float(xc @ (y - y.mean()) / (xc @ xc)) if xc @ xc > 0 else float("nan")
              res_ = y - y.mean() - b_ * xc
              se = float(np.sqrt(res_ @ res_ / max(len(x) - 2, 1) / (xc @ xc))) if xc @ xc > 0 else float("nan")
              slope = (b_, (b_ - 1) / se if se > 0 else float("nan"), len(x))
          from .features import SPEC
          lam_hist = [d.get("lambda_actual", {}) for d in mdue][-12:]
          premia = {}
          if len(lam_hist) >= 12:
              for k, (_, sg) in SPEC.items():
                  v = np.array([sg * l.get(f"z_{k}", np.nan) for l in lam_hist], float)
                  v = v[np.isfinite(v)]
                  if sg != 0 and len(v) >= 12:
                      premia[k] = (sg, float(v.mean()), float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))) if v.std(ddof=1) > 0 else 0.0)
          crit = criteria(outside, slope, [d["spread"]["exc"] for d in mdue], premia)
          mo[g] = {"launch": f"{launch:%Y-%m-%d}" if launch is not None else None,
                    "baskets": sorted(recs, key=lambda r: r["formed_on"], reverse=True),
                    "cumulative": [[f"{r.date:%Y-%m-%d}", round(r.top, 4), round(r.bottom, 4), round(r.spread, 4), round(r.market, 4)]
                                   for r in ch.itertuples()],
                    "counts": counts, "criteria": [{k: _num(v) if not isinstance(v, list) else v for k, v in c.items()} for c in crit]}
    main = live_models()[0] if live_models()[0] in out["models"] else "fm-0.9"   # dòng chính: mô hình đang sống
    out["main_model"] = main
    out["official"], out["trial"] = out["models"][main]["official"], out["models"][main]["trial"]
    # bảng so hai mô hình (mục Bước 4 của v3): rổ đã đến hạn của nhóm chính thức, và nhóm thử
    cmp = []
    for mid, mo in out["models"].items():
        for g in ("official", "trial"):
            for hz in HZ_SESSIONS:
                due = [r["horizons"][hz] for r in mo[g]["baskets"] if r["horizons"].get(hz, {}).get("status") == "due"]
                sp = [d["spread"]["exc"] for d in due if d["spread"]["exc"] is not None]
                cum = mo[g]["cumulative"]
                cmp.append({"model_id": mid, "group": g, "horizon": hz, "n_baskets": len(mo[g]["baskets"]), "due": len(due),
                            "spread_mean": float(np.mean(sp)) if sp else None, "spread_pass": sum(1 for d in due if d["spread"]["pass"]),
                            "top_pass": sum(1 for d in due if d["top"]["pass"]), "bottom_pass": sum(1 for d in due if d["bottom"]["pass"]),
                            "cum_spread": cum[-1][3] if (cum and hz == "month") else None})
    out["compare"] = cmp
    # bảng xếp hạng tuần
    wk = []
    wdir = root / "frozen" / "weekly"
    for path in sorted(wdir.glob("*.json"), reverse=True) if wdir.exists() else []:
        w = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(root).as_posix()
        t = pd.Timestamp(w["formed_on"])
        whz = w.get("horizon", "month")
        sc = stock_scores(px, t, {"week": 5, **HZ_SESSIONS}[whz], [r["s"] for r in w["rows"]], sector)
        due = bool(len(sc) and sc["due"].iloc[0])
        ic = top_exc = bot_exc = None
        if due:
            mu = pd.Series({r["s"]: r["mu"] for r in w["rows"]})
            ex = sc.set_index("symbol")["exc"]
            ic = _num(mu.rank().corr(ex.reindex(mu.index).rank()))
            order = [r["s"] for r in w["rows"]]
            top_exc, bot_exc = _num(ex.reindex(order[:N]).mean()), _num(ex.reindex(order[-N:]).mean())
        rt = 2 * FEE + SELL_TAX
        wk.append({"id": w["id"], "model_id": w.get("model_id", "fm-0.9"), "horizon": whz, "formed_on": w["formed_on"],
                   "status": w["status"], "model_version": w["model_version"],
                   "file": rel, "sha256": man.get(rel), "intact": rel not in bad, "n": len(w["rows"]),
                   "top5": [r["s"] for r in w["rows"][:5]], "bottom5": [r["s"] for r in w["rows"][-5:]],
                   "due": due, "rank_ic": ic, "top20_exc": top_exc, "bottom20_exc": bot_exc,
                   "top20_exc_net": _num(top_exc - rt) if top_exc is not None else None, "round_trip_cost": rt})
    out["weekly"] = wk
    out["stocks"] = stock_hist
    root.mkdir(parents=True, exist_ok=True)
    (root / "ledger.json").write_text(json.dumps(out, ensure_ascii=False, default=_num, allow_nan=False), encoding="utf-8")
    rows = []
    for mid, mo in out["models"].items():
      for g in ("official", "trial"):
        for r in mo[g]["baskets"]:
            for hz, res in r["horizons"].items():
                for side in ("top", "bottom", "spread"):
                    x = res[side]
                    rows.append({"model_id": mid, "group": g, "basket": r[f"{side}_id"] if side != "spread" else f"S-{r['id']}", "side": side,
                                 "formed_on": r["formed_on"], "model_version": r["model_version"], "horizon": hz,
                                 "status": res["status"], "abs": x.get("net"), "exc_market": x.get("exc"),
                                 "exc_sector": x.get("exc_sec"), "pass": x.get("pass"), "n_right": x.get("n_right"),
                                 "n_out80": x.get("n_out80"), "sha256": r["sha256"], "commit": r["commit"]})
    pd.DataFrame(rows).to_csv(root / "ledger.csv", index=False, encoding="utf-8")
    nb = sum(len(mo[g]["baskets"]) for mo in out["models"].values() for g in ("official", "trial"))
    print(f"sổ ghi: {nb} rổ ({len(out['official']['baskets'])} chính thức của {out['main_model']}), "
          f"{len(wk)} bảng tuần, file bị sửa: {bad or 'không'}, file mất: {[m['id'] for m in missing_files] or 'không'}")
    fin_new = sorted(p for p in fin_dir.glob("*.json") if p.name not in fin_before) if fin_dir.exists() else []
    if commit and root == LEDGER and fin_new:
        extra = [x for x in (root / "corrections.jsonl", root / "manifest.jsonl") if x.exists()]
        print("commit", _commit([*fin_new, *extra], f"ledger: kết quả đến hạn ({len(fin_new)} file)"))
    return out


def cli(cmd: str, argv):
    import argparse
    ap = argparse.ArgumentParser(prog=f"vnq {cmd}")
    ap.add_argument("--force", action="store_true", help="form-baskets: lập rổ thử ngoài lịch")
    ap.add_argument("--no-commit", action="store_true")
    a = ap.parse_args(argv)
    if cmd == "form-baskets":
        form_baskets(a.force, not a.no_commit)
    elif cmd == "rank-weekly":
        rank_weekly(not a.no_commit)
    elif cmd == "score":
        score(commit=not a.no_commit)
