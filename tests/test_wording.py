"""Mục A (docs/PLAN_v2.md): không từ cấm nào trên trang và trong dữ liệu hiển thị (site/ và site/data/)."""
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
BANNED_VI = ["nên mua", "nên bán", "khuyến nghị", "cơ hội", "tiềm năng", "hấp dẫn", "mã tốt", "mua ngay", "đột phá", "vượt trội",
             # prompt v3
             "đáng mua", "giá mua", "giá mục tiêu", "giá hợp lý", "nên nắm giữ"]
BANNED_EN = ["buy", "sell", "recommend", "recommendation", "recommends", "recommended", "opportunity", "opportunities",
             "potential", "attractive",
             # prompt v3
             "target price", "fair value", "entry price", "worth buying"]
# câu bắt buộc ở chân trang có chữ "khuyến nghị" ("không phải khuyến nghị đầu tư") và "not investment advice"
ALLOWED = ["không phải khuyến nghị đầu tư"]


def files():
    for p in SITE.rglob("*"):
        if p.is_file() and p.suffix in (".html", ".js", ".json", ".css", ".csv") and "_old" not in p.parts and "_shots" not in p.parts:
            yield p


def hits(text: str) -> list[str]:
    t = text.lower()
    for a in ALLOWED:
        t = t.replace(a, "")
    out = [w for w in BANNED_VI if w in t]
    out += [w for w in BANNED_EN if re.search(rf"\b{w}\b", t)]
    return out


def test_no_banned_words_on_site_or_in_data():
    bad = {}
    for p in files():
        h = hits(p.read_text(encoding="utf-8", errors="ignore"))
        if h:
            bad[str(p.relative_to(SITE))] = h
    assert not bad, bad


def test_detector_catches_banned_words():
    assert hits("Mô hình khuyến nghị mua") == ["khuyến nghị"]
    assert hits("a strong Buy signal") == ["buy"]
    assert hits("Foreign net buying; Nội dung không phải khuyến nghị đầu tư.") == []


def test_detector_catches_v3_words():
    assert hits("giá mục tiêu 30.000") == ["giá mục tiêu"]
    assert hits("its fair value is") == ["fair value"]


def test_v4_section_wording():
    """PLAN_v4: mục #top không dùng "tốt", "tăng mạnh", "giảm mạnh" (mô hình dự báo so với thị trường, không dự báo giá)."""
    # v6: the page moved to the personal site (stocks.html); site/index.html is a redirect stub. Check the atlas
    # page and its scripts when the worktree is on this machine, else the old top-section script only.
    from pathlib import Path
    texts = [(SITE / "assets" / "vnq_top.js").read_text(encoding="utf-8")]
    atlas = next((p for p in (Path("D:/pa-stocks"), Path("D:/buiducthinh4869.github.io")) if (p / "stocks.html").exists()), None)
    if atlas:
        texts.append((atlas / "stocks.html").read_text(encoding="utf-8"))
        texts += [f.read_text(encoding="utf-8") for f in sorted((atlas / "assets").glob("stocks_*.js"))]
    for t in texts:
        low = t.lower()
        assert not hits(t)
        for w in ("tốt", "tăng mạnh", "giảm mạnh", "strong gain", "strong fall"):
            assert w not in low, w
