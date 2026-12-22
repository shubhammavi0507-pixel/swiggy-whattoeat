"""Check slide packages and the recorded examples. Pass the short PDF as argv[1]."""

import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

import fitz
from PIL import Image
from pptx import Presentation

P = Path(__file__).resolve().parents[1]
pics = list((P / "assets/screenshots").glob("*.png"))
assert len(pics) == 16
for f in pics:
    Image.open(f).verify()
for f in P.glob("*.pptx"):
    n = 9 if "3_Minute" in f.name else 23
    deck = Presentation(f)
    assert len(deck.slides) == n
    assert deck.slide_width * 9 == deck.slide_height * 16
    with ZipFile(f) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if name.endswith((".xml", ".rels")):
                assert not re.search(
                    rb"(?:AIza[\w-]{35}|AQ\.[\w-]{40}|ghp_[A-Za-z0-9]{30}|Bearer [a-zA-Z0-9._-]{24})",
                    z.read(name),
                )
    for i, slide in enumerate(deck.slides, 1):
        assert (
            slide.has_notes_slide and len(slide.notes_slide.notes_text_frame.text) > 40
        )
        for s in slide.shapes:
            assert (
                min(s.left, s.top) >= 0
                and s.left + s.width <= deck.slide_width
                and s.top + s.height <= deck.slide_height
            ), (i, s.name)
    if n == 9 and len(sys.argv) < 2:
        continue
    pdf = fitz.open(f.with_suffix(".pdf") if n == 23 else sys.argv[1])
    assert len(pdf) == n
    for i, page in enumerate(pdf, 1):
        assert "�" not in page.get_text()
        for x, y, r, b, *_ in page.get_text("words"):
            assert min(x, y) >= 0 and r <= page.rect.width and b <= page.rect.height, (
                i,
                x,
                y,
                r,
                b,
            )
        if (1 < i < n or i == 23) and not (n == 23 and i == 18):
            assert str(i).zfill(2) in page.get_text()
    if n == 23:
        assert (
            pdf[16].get_links()[0]["uri"]
            == "https://github.com/shubhammavi0507-pixel/swiggy-whattoeat"
        )
    print(f.name, n, "slides and notes OK")
g = json.loads((P / "assets/charts/group.json").read_text())
assert sum(m["total"] for m in g["meals"]) == 21725 == g["separate"] - g["savings"]
assert all(
    m["total"] <= cap
    for m, cap in zip(g["meals"], [10000, 15000, 12000, 8000], strict=True)
)
assert g["savings"] == 5400 and sum(m["score"] for m in g["meals"]) == 228
solo = json.loads((P / "assets/charts/solo.json").read_text())
assert [m["score"] for m in solo["picks"]] == [60, 59, 57]
for m in solo["picks"]:
    q = m["quote"]
    assert sum(m["points"].values()) == m["score"]
    assert (
        q["total_paise"]
        == sum(
            q[k + "_paise"]
            for k in ["subtotal", "packaging", "delivery", "platform", "tax"]
        )
        - q["discount_paise"]
        <= 10000
    )
assert (3000 * 25 // 100 - 3000 * 20 // 100) * 180 == 27000
assert len(re.findall("^## ", (P / "JUDGE_QA.md").read_text(), re.MULTILINE)) >= 20
print("Catalogue, group and scenario arithmetic OK")
