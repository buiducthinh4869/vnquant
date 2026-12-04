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

    @classmethod
    def from_panel(cls, pn) -> "Prices":
        L = np.log1p(pn.ret.fillna(0).clip(lower=-0.99)).cumsum()
        vc = np.exp(L)
        gap = pn.open_adj / pn.close_adj.shift(1) - 1
        ok = np.isfinite(gap) & (pn.open_adj > 0) & ~pn.no_trade
        vo = vc.shift(1) * (1 + gap.where(ok, 0.0))
        vo.iloc[0] = vc.iloc[0]
        traded = ~pn.no_trade & pn.present
        ce, fl, o = pn.ceiling, pn.floor, pn.open
        cb = traded & ~((o >= ce) & (ce > 0))
        cs = traded & ~((o <= fl) & (fl > 0))
        return cls(pn.dates, vc, vo, cb.fillna(False), cs.fillna(False), pn.present, pn.cap, pn.liquid)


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
                     "delisted": bool(last is not None and last < e)})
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
                    if px.present[s].loc[:d].any() and not px.present[s].loc[d:].any():
                        xd, val = d, px.v_close.at[px.present[s][px.present[s]].index.max(), s]  # đã hủy niêm yết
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
    st = stock_scores(px, t, H, members, sector)
    status = "settling" if (due and unsettled) else ("due" if due else "tracking")
    return {"status": status, "unsettled": unsettled, "first_session": f"{s1:%Y-%m-%d}",
            "as_of": f"{(x_target if due else last):%Y-%m-%d}", "net": net, "mkt": mkt, "exc": net - mkt,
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
    fc = RESULTS / "final_config.json"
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
    out = {"status": stt, "version": model_version(), "horizons": {}}
    for hz in HZ_SESSIONS:
        h = P.horizon(hz, cfg, nm, st)
        c = cfg[hz]
        lam = pd.read_parquet(RESULTS / f"lambdas_{hz}.parquet")
        extra = [x for x in lam.columns if x.startswith("miss_")]
        lc = LambdaConfig(h=c["h"], w=c["w"], interact=c["interact"], min_periods=24)
        lu = lambdas_at(h["T"], lam, lc, FEATURES, st, extra) or {}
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
    return _git("rev-parse", "HEAD") if r.returncode == 0 else None


def _baskets(root: Path) -> list[tuple[Path, dict]]:
    d = root / "frozen" / "baskets"
    fs = sorted(d.glob("*.json")) if d.exists() else []
    out = [(p, json.loads(p.read_text(encoding="utf-8"))) for p in fs]
    return sorted(out, key=lambda x: (x[1]["formed_on"], x[1]["id"]))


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


def form_baskets(force: bool = False, commit: bool = True, root: Path = LEDGER) -> Path | None:
    """Rổ đỉnh và rổ đáy (phiên thứ Sáu cuối tháng). --force: lập rổ thử ngoài lịch (mã có hậu tố -t<ngày>)."""
    p = pd.read_parquet(PARQUET / "prices_daily.parquet", columns=["date"])
    T = p["date"].max()
    if not last_friday_of_month(T) and not force:
        print(f"{T:%Y-%m-%d} không phải phiên thứ Sáu cuối tháng: không lập rổ")
        return None
    bid = f"{T:%Y-%m}" if last_friday_of_month(T) else f"{T:%Y-%m}-t{T:%d}"
    path = root / "frozen" / "baskets" / f"{bid}.json"
    if path.exists():
        print(f"{bid} đã đóng băng")
        return path
    sched = [b for _, b in _baskets(root) if "-t" not in b["id"]]
    prev = sched[-1] if sched else None
    est = current_estimates()
    if not last_friday_of_month(T):
        est["version"] = est["version"] if "dev" in est["version"] else est["version"] + "-offcycle"
    body = build_basket(est, T, T, prev, bid)
    h = freeze(path, body, root / "manifest.jsonl")
    print(f"đóng băng {path.name}: {h}")
    if commit and root == LEDGER:
        print("commit", _commit([path, root / "manifest.jsonl"], f"ledger: rổ {bid} (đóng băng)"))
    return path


def rank_weekly(commit: bool = True, root: Path = LEDGER) -> Path | None:
    """Bảng xếp hạng tầm tháng của tuần (tối thứ Sáu): mọi mã được xếp hạng, đóng băng."""
    from . import publish as P
    stt, cfg = P.status()
    st = pd.read_parquet(PARQUET / "state.parquet")
    h = P.horizon("month", cfg, P.names(), st)
    T = h["T"]
    path = root / "frozen" / "weekly" / f"{T:%Y-%m-%d}.json"
    if path.exists():
        print(f"{path.name} đã đóng băng")
        return path
    v = model_version()
    body = {"kind": "weekly", "id": f"W-{T:%Y-%m-%d}", "formed_on": f"{T:%Y-%m-%d}", "data_date": f"{T:%Y-%m-%d}",
            "model_version": v, "status": "official" if (is_official(v) and T.weekday() == 4) else "trial", "horizon": "month",
            "slope": _r(h["cal"].slope, 4), "grade": h["grade"]["grade"],
            "rows": [{"s": r.symbol, "rank": int(r.rank), "mu": _r(r.mu_cal), "lo": _r(r.lo80), "hi": _r(r.hi80), "p": _r(r.p_beat)}
                     for r in h["cur"].itertuples()]}
    hh = freeze(path, body, root / "manifest.jsonl")
    print(f"đóng băng {path.name}: {hh}")
    if commit and root == LEDGER:
        print("commit", _commit([path, root / "manifest.jsonl"], f"ledger: xếp hạng tuần {T:%Y-%m-%d} (đóng băng)"))
    return path


# ------------------------------------------------------------------ chấm toàn sổ
def realized_lambdas(rows: list[dict], exc: pd.Series) -> dict:
    """λ thực tế của kỳ: hồi quy mặt cắt lợi nhuận vượt thực tế lên [1, z, chỉ báo thiếu] của các mã đã đóng băng."""
    from .features import FEATURES
    keys = ["const"] + [f"z_{k}" for k in FEATURES] + [f"miss_{k}" for k in FEATURES]
    X = pd.DataFrame([{**{"const": 1.0}, **{f"z_{k}": (r["z"].get(k) or 0.0) for k in FEATURES},
                       **{f"miss_{k}": float(k in r["miss"]) for k in FEATURES}} for r in rows], index=[r["s"] for r in rows])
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
        c = {"id": bid, "horizon": hz, "at": now_vn().isoformat(timespec="seconds"),
             "reason": "dữ liệu nguồn thay đổi (điều chỉnh giá hồi tố hoặc sửa lỗi dữ liệu)", "old": last, "new": res}
        with cor_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(c, ensure_ascii=False, default=_num) + "\n")
        mine.append(c)
    cur = mine[-1]["new"] if mine else old
    return {**cur, "corrections": [{"at": c["at"], "reason": c["reason"], "old_spread": c["old"]["spread"]["exc"],
                                    "new_spread": c["new"]["spread"]["exc"]} for c in mine]}


def score(root: Path = LEDGER, pn=None, write_site: bool = True) -> dict:
    """Chấm mọi rổ và bảng tuần, lũy kế, Sổ sai lệch, tiêu chí H; ghi ledger.json và ledger.csv (mới nhất trước)."""
    from .features import Panel
    from . import publish as P
    if pn is None:
        p = pd.read_parquet(PARQUET / "prices_daily.parquet")
        prop = pd.read_parquet(PARQUET / "prop.parquet") if (PARQUET / "prop.parquet").exists() else None
        pn = Panel(p, prop)
    px = Prices.from_panel(pn)
    sector = P.names()["sector"]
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
    groups = {"official": [], "trial": []}
    stock_hist: dict[str, list] = {}
    for path, b in _baskets(root):
        t = pd.Timestamp(b["formed_on"])
        rel = path.relative_to(root).as_posix()
        commit = _git("log", "-1", "--format=%H", "--", path.relative_to(ROOT).as_posix()) if root == LEDGER else ""
        rec = {"id": b["id"], "top_id": f"T-{b['id']}", "bottom_id": f"B-{b['id']}", "formed_on": b["formed_on"],
               "model_version": b["model_version"], "status": b["status"], "file": rel, "sha256": man.get(rel),
               "intact": rel not in bad, "commit": commit or None, "top": b["top"], "bottom": b["bottom"],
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
                    stock_hist.setdefault(s["s"], []).append({"id": b["id"], "side": side, "horizon": hz, "status": st_,
                                                              "mu": s["mu"], "exc": s["exc"], "right": s["right"], "out80": s["out80"]})
        groups[b["status"] if b["status"] in groups else "trial"].append(rec)
    out = {"generated_at": now_vn().isoformat(timespec="seconds"), "data_date": f"{px.dates[-1]:%Y-%m-%d}",
           "integrity": {"tampered": bad}, "trial_note": TRIAL_NOTE}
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
        out[g] = {"launch": f"{launch:%Y-%m-%d}" if launch is not None else None,
                  "baskets": sorted(recs, key=lambda r: r["formed_on"], reverse=True),
                  "cumulative": [[f"{r.date:%Y-%m-%d}", round(r.top, 4), round(r.bottom, 4), round(r.spread, 4), round(r.market, 4)]
                                 for r in ch.itertuples()],
                  "counts": counts, "criteria": [{k: _num(v) if not isinstance(v, list) else v for k, v in c.items()} for c in crit]}
    # bảng xếp hạng tuần
    wk = []
    wdir = root / "frozen" / "weekly"
    for path in sorted(wdir.glob("*.json"), reverse=True) if wdir.exists() else []:
        w = json.loads(path.read_text(encoding="utf-8"))
        rel = path.relative_to(root).as_posix()
        t = pd.Timestamp(w["formed_on"])
        sc = stock_scores(px, t, HZ_SESSIONS["month"], [r["s"] for r in w["rows"]], sector)
        due = bool(len(sc) and sc["due"].iloc[0])
        ic = None
        if due:
            mu = pd.Series({r["s"]: r["mu"] for r in w["rows"]})
            ex = sc.set_index("symbol")["exc"]
            ic = _num(mu.rank().corr(ex.reindex(mu.index).rank()))
        wk.append({"id": w["id"], "formed_on": w["formed_on"], "status": w["status"], "model_version": w["model_version"],
                   "file": rel, "sha256": man.get(rel), "intact": rel not in bad, "n": len(w["rows"]),
                   "top5": [r["s"] for r in w["rows"][:5]], "bottom5": [r["s"] for r in w["rows"][-5:]],
                   "due": due, "rank_ic": ic})
    out["weekly"] = wk
    out["stocks"] = stock_hist
    root.mkdir(parents=True, exist_ok=True)
    (root / "ledger.json").write_text(json.dumps(out, ensure_ascii=False, default=_num, allow_nan=False), encoding="utf-8")
    rows = []
    for g in ("official", "trial"):
        for r in out[g]["baskets"]:
            for hz, res in r["horizons"].items():
                for side in ("top", "bottom", "spread"):
                    x = res[side]
                    rows.append({"group": g, "basket": r[f"{side}_id"] if side != "spread" else f"S-{r['id']}", "side": side,
                                 "formed_on": r["formed_on"], "model_version": r["model_version"], "horizon": hz,
                                 "status": res["status"], "abs": x.get("net"), "exc_market": x.get("exc"),
                                 "exc_sector": x.get("exc_sec"), "pass": x.get("pass"), "n_right": x.get("n_right"),
                                 "n_out80": x.get("n_out80"), "sha256": r["sha256"], "commit": r["commit"]})
    pd.DataFrame(rows).to_csv(root / "ledger.csv", index=False, encoding="utf-8")
    print(f"sổ ghi: {sum(len(out[g]['baskets']) for g in groups)} rổ ({len(out['official']['baskets'])} chính thức), "
          f"{len(wk)} bảng tuần, file bị sửa: {bad or 'không'}")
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
        score()
