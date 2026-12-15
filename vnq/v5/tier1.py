"""Tầng 1 khối D (v5 giai đoạn 4): dự báo biên gộp và doanh thu theo quý từ giá đầu vào, đầu ra.

python -m vnq.v5.tier1        -> results/v5/tier1_*.csv, tier1_*.json; ghi một lần thử (tier1_v5) vào experiments.jsonl

Theo Spec D1–D3 của docs/PLAN_v5.md, IO_MAP bản chốt (vnq/v5/iomap.py) và docs/PREREG_v5.md.
- Ngày dự báo của quý q: t_q = min(cuối quý + 20 ngày, known_date(q) - 1 ngày). Chỉ dùng:
  giá tháng m từ ngày 10 tháng m+1 (Pink Sheet, tỷ giá GEM); σ nguyên vật liệu của báo cáo năm có
  publicDate < t_q (thiếu: trung vị nhóm con cùng thời điểm, bật cờ); BCTC quý có known_date <= t_q.
- D1: Δc_{i,q} = σ_i · Σ_m w_{g,m} Δln P^VND_{m,q-lag}; Δ là so với cùng quý năm trước, P là trung bình quý.
- D2: ΔGM_{i,q} = b_s · x_{i,q} + ρ ΔGM_{i,q-4} + v, x = −(COGS/Rev)_{i,q-4} · Δc_{i,q}, b_s = 1 − π_s.
  π_s ~ N(π, τ²), π ~ N(0,5; 0,25²), τ ~ Half-Normal(0,2); Gibbs, ước lượng lại mỗi quý chỉ trên các
  quý có known_date <= t_q (mở rộng dần).
- D3: g^R_{i,q} = α_s + ψ_s Δln p^out_{s,q} + ρ_g g^R_{i,q-4} + u (không có chỉ báo cầu: Cục Thống kê dừng);
  ψ ~ N(+0,5; 0,5²), α_s và ρ_g gần như phẳng; ước lượng mở rộng dần như D2.
- Đánh giá trên các quý có known_date <= 2022-12-31 (khóa holdout): tương quan hạng trong từng quý,
  tỷ lệ đúng chiều ΔGM, sai số tuyệt đối trung vị của Ê so với mốc cùng quý năm trước. Cổng Q13.
"""
from __future__ import annotations

import gzip
import json
import math
import sys

import numpy as np
import pandas as pd
from scipy import stats

from ..config import PARQUET, RESULTS, ROOT, now_vn
from ..model import lock
from . import iomap

RAW = ROOT / "data" / "raw" / "v5"
OUT = RESULTS / "v5"
Q_FIRST, Q_LAST = "2019Q1", "2022Q4"
SEED = 0


# ------------------------------------------------------------------ giá đầu vào
def monthly_prices() -> pd.DataFrame:
    """Giá tháng (USD) các hàng hóa dùng trong IO_MAP và tỷ giá VND/USD; index = tháng (Period M)."""
    pk = pd.read_csv(RAW / "worldbank" / "pink_monthly.csv")
    pk.columns = [c.strip() for c in pk.columns]
    pk["month"] = pd.PeriodIndex(pk["month"].str.replace("M", "-"), freq="M")
    pk = pk.set_index("month")
    need = sorted({m for g in iomap.GROUPS.values() for m in g["w"]} | {g["out"] for g in iomap.GROUPS.values() if g["out"]})
    px = pk[need].apply(pd.to_numeric, errors="coerce")
    fx = json.load(open(RAW / "worldbank" / "gem_DPANUSSPB_VNM.json", encoding="utf-8"))[1]
    e = pd.Series({pd.Period(r["date"].replace("M", "-"), "M"): r["value"] for r in fx if r["value"]}).sort_index()
    px["FX"] = e
    return px


def known_month(t: pd.Timestamp) -> pd.Period:
    """Tháng gần nhất đã công bố tại ngày t: tháng m dùng từ ngày 10 tháng m+1."""
    p = pd.Period(t, "M")
    return p - 1 if t.day >= 10 else p - 2


def quarter_logp(px: pd.DataFrame, minn: int = 3) -> pd.DataFrame:
    """log giá trung bình quý theo VND (hàng hóa) và log tỷ giá; index Period Q. minn: số tháng tối thiểu."""
    q = px.groupby(px.index.asfreq("Q")).mean()
    n = px.groupby(px.index.asfreq("Q")).count()
    q = q.where(n >= minn)
    lp = np.log(q)
    out = lp.copy()
    if iomap.FX_CONVERT:
        for c in lp.columns:
            if c != "FX":
                out[c] = lp[c] + lp["FX"]
    return out


# ------------------------------------------------------------------ BCTC và σ
def fs_table() -> pd.DataFrame:
    mem = iomap.members()
    fs = pd.read_parquet(PARQUET / "fs_quarterly_pit.parquet",
                         columns=["symbol", "yearReport", "lengthReport", "known_date", "isa3_is", "isa4_is", "isa5_is",
                                  "isa9_is", "isa10_is", "publicDate_is"])
    fs = fs[fs.symbol.isin(mem) & fs.lengthReport.between(1, 4)].copy()
    fs["q"] = pd.PeriodIndex.from_fields(year=fs.yearReport.astype(int), quarter=fs.lengthReport.astype(int), freq="Q")
    num = lambda c: pd.to_numeric(fs[c], errors="coerce")
    fs["rev"], fs["cogs"], fs["gp"] = num("isa3_is"), -num("isa4_is"), num("isa5_is")
    fs["sga"] = -(num("isa9_is").fillna(0) + num("isa10_is").fillna(0))
    fs["kd"] = pd.to_datetime(fs["known_date"]).astype("datetime64[ns]")
    fs["pub"] = pd.to_datetime(fs["publicDate_is"], errors="coerce")
    fs = fs[fs.rev > 0].drop_duplicates(["symbol", "q"], keep="last")
    fs["gm"] = fs["gp"] / fs["rev"]
    fs["cr"] = fs["cogs"] / fs["rev"]
    fs["e"] = fs["gp"] - fs["sga"]
    fs["group"] = fs.symbol.map(mem)
    return fs[["symbol", "group", "q", "kd", "pub", "rev", "cogs", "gp", "sga", "gm", "cr", "e"]].reset_index(drop=True)


def sigma_table() -> pd.DataFrame:
    """σ nguyên vật liệu = noc141 / noc140 của báo cáo năm, với publicDate."""
    rows = []
    for s in iomap.members():
        f = RAW / "vci_note" / f"{s}.json.gz"
        if not f.exists():
            continue
        d = json.load(gzip.open(f, "rt", encoding="utf-8"))
        data = (d.get("body") or {}).get("data") or {} if isinstance(d.get("body"), dict) else {}
        for x in data.get("years") or []:
            tot, mat = x.get("noc140") or 0, x.get("noc141") or 0
            if tot and tot > 0 and mat and mat > 0 and x.get("publicDate"):
                rows.append({"symbol": s, "year": x.get("yearReport"), "pub": pd.Timestamp(x["publicDate"][:10]),
                             "sigma": min(mat / tot, 1.0)})
    return pd.DataFrame(rows, columns=["symbol", "year", "pub", "sigma"])


# ------------------------------------------------------------------ dựng mẫu đúng thời điểm
def build(px: pd.DataFrame | None = None) -> pd.DataFrame:
    px = monthly_prices() if px is None else px
    fs, sg = fs_table(), sigma_table()
    by = {(r.symbol, r.q): r for r in fs.itertuples()}
    rows = []
    for r in fs.itertuples():
        if not (pd.Period(Q_FIRST, "Q") <= r.q <= pd.Period(Q_LAST, "Q")):
            continue
        qend = r.q.end_time.normalize()
        t = min(qend + pd.Timedelta(days=20), r.kd - pd.Timedelta(days=1))
        g = iomap.GROUPS[r.group]
        # giá: chỉ tháng đã công bố tại t
        lp = quarter_logp(px[px.index <= known_month(t)])
        qc = r.q - g["lag"]
        dc = 0.0
        for m, w in g["w"].items():
            a, b = lp[m].get(qc, np.nan), lp[m].get(qc - 4, np.nan)
            dc += w * (a - b) if np.isfinite(a - b) else np.nan
        dout = np.nan
        if g["out"]:
            a, b = lp[g["out"]].get(r.q, np.nan), lp[g["out"]].get(r.q - 4, np.nan)
            dout = a - b
        dfx = lp["FX"].get(r.q, np.nan) - lp["FX"].get(r.q - 4, np.nan)
        # σ: báo cáo năm đã công bố trước t
        s_i = sg[(sg.symbol == r.symbol) & (sg.pub < t)]
        sig, sig_miss = (float(s_i.sort_values("pub").sigma.iloc[-1]), 0) if len(s_i) else (np.nan, 1)
        if sig_miss:
            peers = sg[sg.symbol.isin(g["members"]) & (sg.pub < t)].sort_values("pub").groupby("symbol").tail(1)
            sig = float(peers.sigma.median()) if len(peers) else np.nan
        # BCTC đã biết tại t
        def kn(k):
            x = by.get((r.symbol, r.q - k))
            return x if (x is not None and x.kd <= t) else None
        l4, l8, l5 = kn(4), kn(8), kn(5)
        rows.append({
            "symbol": r.symbol, "group": r.group, "sector": g["sector"], "q": str(r.q), "t": t, "kd": r.kd,
            "dc": sig * dc if g["w"] else 0.0, "dc_raw": dc if g["w"] else 0.0, "sigma": sig, "sigma_miss": sig_miss,
            "dout": dout, "dfx": dfx,
            "cr_l4": l4.cr if l4 else np.nan, "gm_l4": l4.gm if l4 else np.nan, "rev_l4": l4.rev if l4 else np.nan,
            "sga_l4": l4.sga if l4 else np.nan, "e_l4": l4.e if l4 else np.nan,
            "dgm_l4": (l4.gm - l8.gm) if (l4 and l8) else np.nan,
            "gr_l4": (l4.rev / l8.rev - 1) if (l4 and l8 and l8.rev > 0) else np.nan,
            "gm": r.gm, "rev": r.rev, "e": r.e,
        })
    d = pd.DataFrame(rows)
    d["dgm"] = d["gm"] - d["gm_l4"]
    d["gr"] = d["rev"] / d["rev_l4"] - 1
    d["x"] = -d["cr_l4"] * d["dc"]
    # cắt ngoại lai của biến kết quả và trễ (biên gộp nhảy > 50 điểm % thường do đổi cách ghi)
    for c in ("dgm", "dgm_l4"):
        d.loc[d[c].abs() > 0.5, c] = np.nan
    for c in ("gr", "gr_l4"):
        d.loc[(d[c] > 3) | (d[c] < -0.9), c] = np.nan
    return d


# ------------------------------------------------------------------ ước lượng
def gibbs_d2(tr: pd.DataFrame, sectors: list[str], n_iter=3000, burn=1000, seed=SEED) -> dict:
    """Hậu nghiệm b_s = 1 − π_s (mỗi ngành), ρ chung, σ²; π ~ N(0,5; 0,25²), τ ~ Half-Normal(0,2)."""
    rng = np.random.default_rng(seed)
    y = tr["dgm"].to_numpy()
    x = tr["x"].to_numpy()
    z = tr["dgm_l4"].fillna(0).to_numpy()
    si = tr["sector"].map({s: k for k, s in enumerate(sectors)}).to_numpy().astype(int)
    S = len(sectors)
    b, mu_b, tau, rho, s2 = np.full(S, 0.5), 0.5, 0.2, 0.0, max(np.var(y), 1e-4) if len(y) else 1e-3
    taus = np.linspace(0.005, 0.8, 160)
    lp_tau = stats.halfnorm.logpdf(taus, scale=0.2)
    keep_b, keep_mu, keep_rho = [], [], []
    for it in range(n_iter):
        r = y - rho * z
        for k in range(S):
            m = si == k
            xx = x[m] @ x[m] if m.any() else 0.0
            prec = xx / s2 + 1 / tau ** 2
            mean = (x[m] @ r[m] / s2 + mu_b / tau ** 2) / prec
            b[k] = rng.normal(mean, 1 / math.sqrt(prec))
        # μ_b = 1 − π, π ~ N(0,5; 0,25²)  =>  μ_b ~ N(0,5; 0,25²)
        prec = S / tau ** 2 + 1 / 0.25 ** 2
        mu_b = rng.normal((b.sum() / tau ** 2 + 0.5 / 0.25 ** 2) / prec, 1 / math.sqrt(prec))
        ll = -S * np.log(taus) - ((b - mu_b) ** 2).sum() / (2 * taus ** 2) + lp_tau
        p = np.exp(ll - ll.max())
        tau = rng.choice(taus, p=p / p.sum())
        e = y - b[si] * x
        zz = z @ z
        if zz > 0:
            prec = zz / s2 + 1 / 1.0
            rho = rng.normal((z @ e / s2) / prec, 1 / math.sqrt(prec))
        res = y - b[si] * x - rho * z
        s2 = 1 / rng.gamma(1 + len(y) / 2, 1 / (1e-4 + res @ res / 2)) if len(y) else s2
        if it >= burn:
            keep_b.append(b.copy()); keep_mu.append(mu_b); keep_rho.append(rho)
    B = np.array(keep_b)
    return {"b": B.mean(0), "b_lo": np.quantile(B, 0.05, 0), "b_hi": np.quantile(B, 0.95, 0),
            "pi_all": 1 - float(np.mean(keep_mu)), "rho": float(np.mean(keep_rho)), "n": len(y)}


def fit_d3(tr: pd.DataFrame, groups_out: list[str], sectors: list[str]) -> dict:
    """Bayes tuyến tính (ước lượng MAP = trung bình hậu nghiệm với σ² cố định bằng phần dư OLS):
    α_s ~ N(0, 1), ψ_g ~ N(0,5; 0,5²) cho nhóm có giá đầu ra, ρ_g ~ N(0, 1)."""
    cols = [f"a_{s}" for s in sectors] + [f"psi_{g}" for g in groups_out] + ["rho"]
    X = np.zeros((len(tr), len(cols)))
    for k, s in enumerate(sectors):
        X[:, k] = (tr["sector"] == s).to_numpy()
    for k, g in enumerate(groups_out):
        X[:, len(sectors) + k] = np.where(tr["group"] == g, tr["dout"].fillna(0), 0)
    X[:, -1] = tr["gr_l4"].fillna(0).to_numpy()
    y = tr["gr"].to_numpy()
    m0 = np.array([0.0] * len(sectors) + [0.5] * len(groups_out) + [0.0])
    v0 = np.array([1.0] * len(sectors) + [0.25] * len(groups_out) + [1.0])
    s2 = max(float(np.var(y)), 1e-4) if len(y) else 0.1
    P = X.T @ X / s2 + np.diag(1 / v0)
    beta = np.linalg.solve(P, X.T @ y / s2 + m0 / v0)
    return dict(zip(cols, beta))


def predict(d: pd.DataFrame) -> pd.DataFrame:
    """Mở rộng dần: dự báo quý q chỉ dùng các quan sát có known_date <= t_q của quý đó."""
    sectors = sorted(d["sector"].unique())
    gout = sorted(g for g, v in iomap.GROUPS.items() if v["out"])
    out = []
    for t, grp in d.groupby("t"):
        pass
    # gom theo quý: ngày dự báo khác nhau theo mã, ước lượng theo ngày sớm nhất của quý (thận trọng)
    d = d.copy()
    for q, grp in d.groupby("q"):
        t0 = grp["t"].min()
        tr = d[(d["kd"] <= t0)]
        tr2 = tr.dropna(subset=["dgm", "x"])
        p2 = gibbs_d2(tr2, sectors, seed=SEED)
        tr3 = tr.dropna(subset=["gr"])
        p3 = fit_d3(tr3, gout, sectors)
        si = grp["sector"].map({s: k for k, s in enumerate(sectors)}).to_numpy()
        dgm_hat = p2["b"][si] * grp["x"].fillna(0).to_numpy() + p2["rho"] * grp["dgm_l4"].fillna(0).to_numpy()
        gr_hat = (grp["sector"].map(lambda s: p3[f"a_{s}"]).to_numpy()
                  + np.array([p3.get(f"psi_{g}", 0.0) for g in grp["group"]]) * grp["dout"].fillna(0).to_numpy()
                  + p3["rho"] * grp["gr_l4"].fillna(0).to_numpy())
        out.append(grp.assign(dgm_hat=dgm_hat, gr_hat=gr_hat, n_train=p2["n"]))
    r = pd.concat(out).sort_values(["q", "symbol"]).reset_index(drop=True)
    r["e_hat"] = r["rev_l4"] * (1 + r["gr_hat"]) * (r["gm_l4"] + r["dgm_hat"]) - r["sga_l4"]
    return r


# ------------------------------------------------------------------ đánh giá và cổng
def _qmean(s: pd.Series, null: float = 0.0) -> dict:
    s = s.dropna()
    n = len(s)
    m = float(s.mean()) if n else np.nan
    se = float(s.std(ddof=1) / math.sqrt(n)) if n > 1 else np.nan
    df = n - 1
    tcrit = stats.t.ppf(0.95, df) if df > 0 else np.nan
    return {"mean": m, "t": (m - null) / se if se and se > 0 else np.nan, "null": null, "df": df, "lo90": m - tcrit * se if n > 1 else np.nan,
            "hi90": m + tcrit * se if n > 1 else np.nan, "n_q": n}


def evaluate(r: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    ev = r[(r["kd"] <= lock.VALID_END)].dropna(subset=["dgm"]).copy()
    ev = ev[ev["dgm_hat"].notna()]
    # mỗi quý: tương quan hạng (gộp các ngành) và tỷ lệ đúng chiều
    per_q = []
    for q, g in ev.groupby("q"):
        g2 = g.dropna(subset=["gr"])
        per_q.append({"q": q, "n": len(g),
                      "rho_dgm": stats.spearmanr(g["dgm_hat"], g["dgm"]).statistic if len(g) >= 5 else np.nan,
                      "hit_dgm": float((np.sign(g["dgm_hat"]) == np.sign(g["dgm"])).mean()),
                      "rho_gr": stats.spearmanr(g2["gr_hat"], g2["gr"]).statistic if len(g2) >= 5 else np.nan})
    pq = pd.DataFrame(per_q)
    rho, hit, rg = _qmean(pq["rho_dgm"]), _qmean(pq["hit_dgm"], null=0.5), _qmean(pq["rho_gr"])
    # theo ngành: gộp các quý (tương quan hạng sau khi trừ trung vị quý), tỷ lệ đúng chiều, π_s
    rows = []
    for s, g in ev.groupby("sector"):
        a = g["dgm_hat"] - g.groupby("q")["dgm_hat"].transform("median")
        b = g["dgm"] - g.groupby("q")["dgm"].transform("median")
        g2 = g.dropna(subset=["gr", "gr_hat"])
        e = g.dropna(subset=["e", "e_hat", "e_l4"])
        rows.append({"sector": s, "n_obs": len(g), "n_firms": g["symbol"].nunique(),
                     "rho_dgm": stats.spearmanr(a, b).statistic if len(g) >= 8 else np.nan,
                     "rho_dgm_raw": stats.spearmanr(g["dgm_hat"], g["dgm"]).statistic if len(g) >= 8 else np.nan,
                     "hit_dgm": float((np.sign(g["dgm_hat"]) == np.sign(g["dgm"])).mean()),
                     "rho_gr": stats.spearmanr(g2["gr_hat"], g2["gr"]).statistic if len(g2) >= 8 else np.nan,
                     "mae_e_model": float((e["e_hat"] - e["e"]).abs().median()) if len(e) else np.nan,
                     "mae_e_naive": float((e["e_l4"] - e["e"]).abs().median()) if len(e) else np.nan,
                     "sigma_miss_share": float(g["sigma_miss"].mean())})
    bs = pd.DataFrame(rows)
    n_pos = int((bs["rho_dgm"] > 0).sum())
    gate = {
        "rho_dgm": rho, "hit_dgm": hit, "rho_gr": rg,
        "n_sectors": len(bs), "n_sectors_pos": n_pos,
        "pass_rho": bool(rho["mean"] >= 0.15 and rho["t"] >= 2),
        "pass_hit": bool(hit["mean"] >= 0.55 and hit["lo90"] > 0.5),
        "pass_sectors": bool(n_pos >= len(bs) / 2),
    }
    gate["pass"] = gate["pass_rho"] and gate["pass_hit"] and gate["pass_sectors"]
    return pq, bs, gate


def final_pi(d: pd.DataFrame) -> pd.DataFrame:
    """π_s kèm dải 90% trên mọi quý có known_date <= 2022-12-31 (để hiển thị)."""
    sectors = sorted(d["sector"].unique())
    tr = d[d["kd"] <= lock.VALID_END].dropna(subset=["dgm", "x"])
    p = gibbs_d2(tr, sectors, n_iter=6000, burn=2000)
    return pd.DataFrame({"sector": sectors, "pi": 1 - p["b"], "pi_lo90": 1 - p["b_hi"], "pi_hi90": 1 - p["b_lo"],
                         "n": [int((tr["sector"] == s).sum()) for s in sectors],
                         "identified": [bool((tr.loc[tr["sector"] == s, "x"].abs() > 0).any()) for s in sectors]})


def sector_series(d: pd.DataFrame, px: pd.DataFrame) -> pd.DataFrame:
    """Chỉ số chi phí đầu vào (VND, 2019 = 100, theo quý, đến quý mới nhất có giá) và biên gộp trung vị
    của ngành (chỉ đến 2022Q4, các quý có known_date <= 2022-12-31)."""
    lp = quarter_logp(px)
    rows = []
    for s in iomap.SECTORS:
        gs = [g for g, v in iomap.GROUPS.items() if v["sector"] == s and v["w"]]
        if gs:
            tot = sum(sum(iomap.GROUPS[g]["w"].values()) for g in gs)
            idx = sum(sum(w * lp[m] for m, w in iomap.GROUPS[g]["w"].items()) for g in gs) / tot
            base = idx[(idx.index.year == 2019)].mean()
            ci = np.exp(idx - base) * 100
        else:
            ci = pd.Series(np.nan, index=lp.index)
        gm = d[(d["sector"] == s) & (d["kd"] <= lock.VALID_END)].groupby("q")["gm"].median()
        for q in ci.index:
            if q.year < 2016:
                continue
            rows.append({"sector": s, "q": str(q), "cost_index": float(ci.get(q, np.nan)),
                         "gm_median": float(gm.get(str(q), np.nan))})
    return pd.DataFrame(rows)


def build_live(today: pd.Timestamp | None = None) -> pd.DataFrame:
    """Cú sốc chi phí của quý hiện tại (chưa báo cáo) cho trang: giá các tháng đã công bố của quý
    (ít nhất 2 tháng, nếu không thì quý trước), σ của báo cáo năm mới nhất đã công bố. Chỉ là đầu vào,
    không phải kết quả kinh doanh."""
    t = today or pd.Timestamp(now_vn().date())
    px = monthly_prices()
    px = px[px.index <= known_month(t)]
    q = pd.Period(t, "Q")
    if (px.index.asfreq("Q") == q).sum() < 2:
        q = q - 1
    lp = quarter_logp(px, minn=2)
    sg = sigma_table()
    def _dc(v, qc):
        return sum(w * (lp[m].get(qc, np.nan) - lp[m].get(qc - 4, np.nan)) for m, w in v["w"].items()) if v["w"] else 0.0

    # GEM FX is published with a lag of about three months, so the converted prices of the latest quarters can be
    # missing: fall back, group by group, to the latest quarter whose inputs are all known (the row says which).
    fxq = max((k for k, x in lp["FX"].items() if x == x and (lp["FX"].get(k - 4, np.nan) == lp["FX"].get(k - 4, np.nan))), default=q)
    rows = []
    for g, v in iomap.GROUPS.items():
        qc = q - v["lag"]
        back = 0
        while back < 4 and not np.isfinite(_dc(v, qc)):
            qc, back = qc - 1, back + 1
        if not np.isfinite(_dc(v, qc)):   # an input series has ended (barley for beer stops in 2020): no live shock
            qc = q - v["lag"]
        for s in v["members"]:
            dc = _dc(v, qc)
            si = sg[(sg.symbol == s) & (sg.pub < t)].sort_values("pub")
            miss = int(si.empty)
            if miss:
                peers = sg[sg.symbol.isin(v["members"]) & (sg.pub < t)].sort_values("pub").groupby("symbol").tail(1)
                sig = float(peers.sigma.median()) if len(peers) else np.nan
            else:
                sig = float(si.sigma.iloc[-1])
            fq = min(q, fxq)
            rows.append({"symbol": s, "group": g, "q": str(q), "q_cost": str(qc + v["lag"]), "q_in": str(qc), "dc": sig * dc,
                         "dc_raw": dc, "sigma": sig, "sigma_miss": miss, "q_fx": str(fq),
                         "dfx": lp["FX"].get(fq, np.nan) - lp["FX"].get(fq - 4, np.nan)})
    return pd.DataFrame(rows)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    px = monthly_prices()
    d = build(px)
    d.to_csv(OUT / "tier1_panel.csv", index=False)
    r = predict(d)
    r.to_csv(OUT / "tier1_pred.csv", index=False)
    pq, bs, gate = evaluate(r)
    pq.to_csv(OUT / "tier1_quarters.csv", index=False)
    pi = final_pi(d)
    bs = bs.merge(pi, on="sector", how="left")
    bs.to_csv(OUT / "tier1_sectors.csv", index=False)
    sector_series(d, px).to_csv(OUT / "tier1_series.csv", index=False)
    gate["frozen"] = iomap.FROZEN
    gate["window"] = [str(r["q"].min()), str(r[r["kd"] <= lock.VALID_END]["q"].max())]
    gate["n_firms"] = int(r["symbol"].nunique())
    gate["coverage"] = {s: int(len(v["members"])) for s, v in iomap.GROUPS.items()}
    (OUT / "tier1_gate.json").write_text(json.dumps(gate, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    if "--no-log" not in (argv or sys.argv[1:]):
        with (RESULTS / "experiments.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now_vn().isoformat(timespec="seconds"), "horizon": "quarter", "stage": "tier1_v5",
                                "trial": True, "rho_dgm": gate["rho_dgm"]["mean"], "rho_t": gate["rho_dgm"]["t"],
                                "hit_dgm": gate["hit_dgm"]["mean"], "pass": gate["pass"], "iomap": iomap.FROZEN},
                               ensure_ascii=False, default=float) + "\n")
    print(json.dumps(gate, ensure_ascii=False, indent=1, default=float))
    print(bs.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
