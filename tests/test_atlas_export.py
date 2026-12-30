"""Stock atlas export (v6): the published data on the personal site pass the legal, holdout, number and size checks,
and the page carries no hand-typed numbers. Skipped when the personal-site copy is not on this machine."""
import json
import os
import re
from pathlib import Path

import pytest

from vnq import atlas_export as ax

CANDS = [Path(os.environ.get("VNQ_ATLAS_DATA", "")), Path("D:/pa-stocks/data/stocks"), Path("D:/buiducthinh4869.github.io/data/stocks")]
DATA = next((p for p in CANDS if str(p) not in ("", ".") and (p / "meta.json").exists()), None)
pytestmark = pytest.mark.skipif(DATA is None, reason="no exported atlas data on this machine")


def test_no_prices_or_ratings():
    assert ax.check_forbidden(DATA) == []


def test_holdout_rules():
    """Per-stock outcomes stay out after 2022; the opened holdout appears only as aggregates without stock codes."""
    assert ax.check_holdout(DATA) == []
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    assert meta["holdout"]["from"] == ax.HOLD
    if meta["holdout"]["opened"]:
        assert meta["holdout"]["to"] == ax.HOLD_END
        h = json.loads((DATA / "holdout.json").read_text(encoding="utf-8"))
        feats = {r[0] for v in h["features"].values() for r in v}
        codes = {f.stem for f in (DATA / "stock").glob("*.json")} - feats
        txt = json.dumps(h)
        assert not [c for c in codes if f'"{c}"' in txt]
        assert h["window"] == [ax.HOLD, ax.HOLD_END]
    else:
        assert not (DATA / "holdout.json").exists()


def test_hero_outcomes_before_holdout():
    h = json.loads((DATA / "hero.json").read_text(encoding="utf-8"))
    assert all(r["d"] < ax.HOLD for r in h["past"])
    assert all("y" not in r for r in h["past_live"]["dates"])


def test_numbers_match_results():
    assert ax.check_numbers(DATA, k=30, seed=1) == []


def test_first_load_under_3mb():
    n, errs = ax.check_size(DATA)
    assert errs == [] and n < 3_000_000


def test_tier1_not_passed_is_flagged():
    t = json.loads((DATA / "tier1.json").read_text(encoding="utf-8"))
    g = json.loads((Path(__file__).resolve().parents[1] / "results/v5/tier1_gate.json").read_text(encoding="utf-8"))
    assert t["gate"]["pass"] is False and g["pass"] is False
    assert abs(t["gate"]["hit_dgm"]["mean"] - g["hit_dgm"]["mean"]) < 1e-9


def test_page_has_no_hand_typed_numbers():
    page = DATA.parent.parent / "stocks.html"
    if not page.exists():
        pytest.skip("no stocks.html next to the data")
    from html.parser import HTMLParser

    class P(HTMLParser):
        SKIP = {"script", "style", "nav", "footer", "head"}

        def __init__(self):
            super().__init__(); self.st = []; self.bad = []

        def handle_starttag(self, t, a):
            if t in ("br", "img", "meta", "link", "input", "hr", "source"):
                return
            d = dict(a); c = d.get("class") or ""
            self.st.append((t, "data-num-ok" in d or t in self.SKIP or any(k in c for k in ("sa-legal", "sa-eq", "cp-version"))))

        def handle_endtag(self, t):
            for i in range(len(self.st) - 1, -1, -1):
                if self.st[i][0] == t:
                    del self.st[i:]; break

        def handle_data(self, x):
            if not any(ok for _, ok in self.st) and re.search(r"\d", re.sub(r"fm-0\.9|struct-1\.0|github\.com/\S+", "", x)):
                self.bad.append(x.strip()[:60])

    p = P(); p.feed(page.read_text(encoding="utf-8"))
    assert p.bad == []


def test_forbidden_check_catches_nested_price_keys(tmp_path):
    import json
    from vnq import atlas_export as a
    (tmp_path / "screener.json").write_text(json.dumps({"columns": ["s", "pe"], "rows": []}), encoding="utf8")
    (tmp_path / "x.json").write_text(json.dumps({"stocks": [{"s": "A"}] * 5 + [{"s": "B", "closePrice": 1, "vol_20d": 2, "adv": 3}]}), encoding="utf8")
    bad = a.check_forbidden(tmp_path)
    assert any("closePrice" in b for b in bad) and any("vol_20d" in b for b in bad) and any(".adv" in b for b in bad)
