"""Build native PowerPoint slides from the captured app and speaker scripts."""

import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE as M
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Pt

P = Path(__file__).resolve().parents[1]
S = P / "assets/screenshots"
K = "171717"
W = "FFFFFF"
C = "FFF9F4"
O = "FC8019"
D = "B54000"
G = "13753E"
L = "E85D04"
V = "16A34A"
GRAY = "64748B"
MUT = "495568"
ASH = "C3CCD5"
LINE = "DFDAD6"
PINK = "FFE3CA"
B = "282828"
repo = "https://github.com/shubhammavi0507-pixel/swiggy-whattoeat"
group = json.loads((P / "assets/charts/group.json").read_text())
assert (
    group["savings"] == 5400
    and group["quote"]["total_paise"] == 21725
    and group["lowest"] == 52
)


def u(a):
    return Pt(a * 0.75)


def col(c):
    return RGBColor.from_string(c)


@lru_cache(None)
def font(b):
    return ImageFont.truetype(
        subprocess.check_output(
            ["fc-match", "-f", "%{file}", "Noto Sans" + (":bold" if b else "")]
        ).decode(),
        100,
    )


def tx(x, y, w, t, z=22, b=False, c=None, a="l", url=None):
    t = str(t)
    lines = t.split("\n")
    z = min(z, (w - 2) * 97 / max(1, max(font(b).getlength(l) for l in lines)))
    h = z * (1.29 * len(lines) + 0.24)
    sh = s.shapes.add_textbox(u(x), u(y), u(w), u(h))
    sh.name = t[:60]
    tf = sh.text_frame
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, l in enumerate(lines):
        p = tf.paragraphs[0] if not i else tf.add_paragraph()
        p.alignment = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}[a]
        p.line_spacing = u(z * 1.29)
        p.space_after = p.space_before = Pt(0)
        r = p.add_run()
        r.text = l
        if url:
            sh.click_action.hyperlink.address = url
        f = r.font
        f.name = "Noto Sans"
        f.size = u(z)
        f.bold = bool(b)
        f.color.rgb = col(c or ink)
    return sh


def box(x, y, w, h, c, r=0, kind=None):
    sh = s.shapes.add_shape(
        kind or (M.ROUNDED_RECTANGLE if r else M.RECTANGLE), u(x), u(y), u(w), u(h)
    )
    if r and not kind:
        sh.adjustments[0] = min(0.49, r / min(w, h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = col(c)
    sh.line.fill.background()
    sh.shadow.inherit = False
    for ref in sh._element.xpath(".//a:effectRef"):
        ref.set("idx", "0")
    return sh


def pic(name, x, y, w, h, frame=0, crop=(0, 0, 1, 1)):
    p = S / (name + ".png")
    iw, ih = Image.open(p).size
    l, t, r, b = crop
    ratio = iw * (r - l) / (ih * (b - t))
    pw = min(w, h * ratio)
    ph = pw / ratio
    x += (w - pw) / 2
    y += (h - ph) / 2
    if frame:
        box(
            x - frame,
            y - frame,
            pw + frame * 2,
            ph + frame * 2,
            "373737" if bg == K else K,
            frame * 1.6,
        )
    sh = s.shapes.add_picture(str(p), u(x), u(y), u(pw), u(ph))
    sh.crop_left = l
    sh.crop_top = t
    sh.crop_right = 1 - r
    sh.crop_bottom = 1 - b
    sh.name = "Local prototype • " + name


def num(x, y, i):
    box(x, y, 40, 40, O if bg != O else K, kind=M.OVAL)
    tx(x, y + 5, 40, i, 21, 1, K if bg != O else W, "c")


def start(n, style, lab, title="", src=""):
    global s, bg, ink, mut, accent
    if short:
        lab = re.sub(r"Innovation [0-9]+    •    ", "", lab)
    bg = style
    ink = W if bg == K else K
    mut = ASH if bg == K else (K if bg == O else MUT)
    accent = O if bg == K else (K if bg == O else D)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = col(bg)
    if n not in (1, 18):
        tx(58, 32, 1040, re.sub(r"^\d+    /    ", "", lab.upper()), 16, 1, accent)
        tx(58, 69, 1165, title, 46, 1)
        box(58, 661, 1164, 1, "474747" if bg == K else ("DB6B10" if bg == O else LINE))
        tx(
            58,
            673,
            1095,
            src
            or "Independent hackathon proposal  /  Synthetic catalogue  /  Simulated orders",
            15,
            0,
            mut,
        )
        tx(1150, 670, 70, str(len(prs.slides)).zfill(2), 18, 1, ink, "r")
    s.notes_slide.notes_text_frame.text = notes[n] + (
        "\n\nSource • " + src if src else ""
    )


def flow(labels, y, left=58, width=1164):
    step = width / len(labels)
    for i, label in enumerate(labels):
        x = left + step * i
        box(x, y, step - 26, 60, B if bg == K else (K if bg == O else PINK), 14)
        tx(x + 6, y + 15, step - 38, label, 21, 1, W if bg in [K, O] else K, "c")
        if i + 1 < len(labels):
            tx(x + step - 27, y + 8, 27, "›", 31, 1, accent, "c")


def row(y, vals, widths, b=0, c=None, z=21, x=58, h=61):
    for i, (v, w) in enumerate(zip(vals, widths)):
        tx(x + 6, y, w - 15, v, z, b or i == 0, c or ink)
        x += w
    box(x - sum(widths), y + h - 12, sum(widths), 1, "464646" if bg == K else LINE)


def note(x, y, w, k, v):
    tx(x, y, w, k, 25, 1, accent)
    tx(x, y + 40, w, v, 21, 0, mut)


def build(n):
    if n == 1:
        start(n, O, "")
        tx(55, 38, 750, "UNOFFICIAL HACKATHON PROPOSAL", 17, 1)
        tx(51, 108, 497, "Swiggy\nWhatToEat", 91, 1)
        tx(55, 365, 473, "Less scrolling. More eating.", 34, 1)
        tx(
            55,
            438,
            480,
            "The AI-powered food decision engine\nbuilt for India’s college students.",
            24,
        )
        pic("home", 595, 134, 628, 416, 10)
        box(805, 560, 190, 12, K, 5)
        pic("mobile", 559, 302, 155, 336, 7)
        tx(55, 593, 450, "[Team name]   /   [Team members]", 19, 1)
        tx(55, 632, 461, "[College name]   /   [Hackathon name]", 18)
        tx(762, 644, 458, "Local prototype  •  Synthetic menu", 16, 1, K, "r")
    if n == 2:
        start(
            n,
            K,
            "01    /    An illustrative student story",
            "Hungry. Broke. Confused. Again.",
            "Illustrative scenario  /  The Mushroom Roll quote comes from the Bengaluru synthetic catalogue.",
        )
        tx(52, 150, 600, "9 PM", 125, 1, O)
        tx(60, 330, 570, "₹100 left for dinner.\nAn assignment due at 10.", 37, 1)
        tx(
            60,
            484,
            540,
            "Another night of dal and rice?\nShe opens the menu for a change.",
            25,
            0,
            ASH,
        )
        box(663, 185, 2, 360, "595959")
        for i, (t, v) in enumerate(
            [
                (
                    "9:02   The scroll begins",
                    "She flips between rolls, dosa and chaat.",
                ),
                (
                    "9:12   A ₹90 roll looks safe",
                    "The Mushroom Roll fits the menu budget.",
                ),
                (
                    "9:14   The bill comes to ₹102",
                    "Fees and tax outweigh the coupon.\nShe has to start again.",
                ),
            ]
        ):
            y = 170 + i * 157
            num(644, y, i + 1)
            tx(708, y, 520, t, 26, 1)
            tx(708, y + 49, 495, v, 21, 0, ASH)
    if n == 3:
        start(
            n,
            C,
            "02    /    The unmet need",
            "Ordering food is easy. Deciding what to eat isn't.",
            "Problem hypotheses for campus testing  /  No population estimates",
        )
        for i, (h, v) in enumerate(
            [
                ("Browse", "Dozens of dishes.\nWhere do I start?"),
                ("Filter", "Will it arrive\nbefore class?"),
                ("Ask the group", "Can everyone eat it\nand afford a share?"),
                ("Check the bill", "Does the total still\nfit my budget?"),
            ]
        ):
            x = 58 + i * 294
            y = 194 + i * 39
            box(x, y, 274, 185, K if i == 3 else W, 20)
            tx(
                x + 19,
                y + 15,
                240,
                "0" + str(i + 1) + "    " + h,
                24,
                1,
                O if i == 3 else D,
            )
            tx(x + 19, y + 76, 239, v, 21, 0, W if i == 3 else K)
        tx(
            59,
            542,
            1150,
            "Cuisine filters narrow the menu. The student still has to reconcile",
            28,
            1,
        )
        tx(59, 586, 1150, "time, total cost and everyone’s preferences.", 28, 1, D)
    if n == 4:
        start(
            n,
            W,
            "03    /    Campus validation plan    •    Research pending",
            "Built around real student needs.",
            "Proposed study  /  No completed campus surveys, interviews or usability results in the repository",
        )
        tx(
            58,
            156,
            1145,
            "Which of these needs actually changes a student’s choice?",
            26,
            0,
            MUT,
        )
        note(
            58,
            227,
            524,
            "01   Ask about the last meal",
            "How much could you spend? Did fees\nmake you leave the cart? What went\nwrong in the group chat or at the mess?",
        )
        note(
            58,
            421,
            550,
            "02   Watch two decisions",
            "Recruit hostel residents and day scholars.\nAlternate manual browsing and WhatToEat\nwith matched menus and equal budgets.",
        )
        box(673, 219, 549, 381, C, 22)
        tx(703, 247, 484, "03   Record the evidence", 26, 1, D)
        for i, t in enumerate(
            [
                "Consenting participants     [ n = ___ ]",
                "Median time to pick     [ ___ vs ___ ]",
                "Abandoned over price     [ ___ of ___ ]",
                "Would use AI again     [ ___ of ___ ]",
            ]
        ):
            tx(703, 318 + i * 63, 480, t, 21, 1)
            box(703, 361 + i * 63, 480, 1, LINE)
    if n == 5:
        start(
            n,
            K,
            "04    /    Swiggy WhatToEat",
            "Meet your AI food decision engine.",
            "Local demo  /  Bengaluru  /  Synthetic prices  /  A class deadline needs a specific time before the app can enforce it.",
        )
        tx(
            58,
            177,
            773,
            "“I have ₹100, want something spicy\nand vegetarian, and need it before\nmy next class.”",
            39,
            1,
        )
        tx(58, 377, 735, "Tell us your situation. We’ll find the right meal.", 27, 1, O)
        tx(
            58,
            444,
            744,
            "We tried a Hinglish request for spicy vegetarian food\nwith no time cap. Sev Puri ranked first at ₹66.50.",
            22,
            0,
            ASH,
        )
        pic("pick0", 874, 139, 294, 409, 7)
        flow(
            ["Ask", "Extract needs", "Rank options", "Check total", "Demo checkout"],
            577,
        )
    if n == 6:
        start(
            n,
            C,
            "05    /    Product walkthrough",
            "From confusion to checkout in a few interactions.",
            "Playwright captures  /  Local synthetic catalogue  /  Checkout and delivery are simulated",
        )
        for i, (lab, im, cr, txt) in enumerate(
            [
                (
                    "Ask",
                    "assistant",
                    (0.224, 0.244, 0.776, 0.617),
                    "Enter a request and review\nthe extracted preferences.",
                ),
                (
                    "Compare",
                    "pick0",
                    (0, 0, 1, 0.78),
                    "Compare ranked meals and\nselect a final price.",
                ),
                (
                    "Confirm",
                    "checkout",
                    (0.514, 0.25, 0.926, 0.81),
                    "Review the bill and place\na simulated order.",
                ),
            ]
        ):
            x = 58 + 397 * i
            num(x, 163, i + 1)
            tx(x + 54, 164, 306, lab, 26, 1)
            pic(im, x, 233, 360, 282, 5, cr)
            tx(x, 548, 363, txt, 21, 1)
    if n == 7:
        start(
            n,
            K,
            "06    /    Innovation 01    •    Context",
            "AI that understands the student, not just the search query.",
            "Source  /  POST /v1/intent with local rules  •  Optional Gemini adapter  •  History stays outside the prompt",
        )
        tx(57, 177, 590, "“₹100 tak spicy veg\nkhana chahiye”", 43, 1, O)
        tx(58, 321, 560, "“I want spicy vegetarian food\nfor up to ₹100.”", 27, 0, ASH)
        box(688, 157, 530, 267, B, 22)
        tx(717, 184, 475, "VALIDATED FIELDS   /   LOCAL RUN", 17, 1, O)
        for i, (k, v) in enumerate(
            [
                ("budget_paise", "10000"),
                ("diet", "vegetarian"),
                ("tastes", "[“spicy”]"),
                ("max_delivery_minutes", "null"),
            ]
        ):
            tx(717, 231 + 43 * i, 302, k, 20, 0, ASH)
            tx(995, 231 + 43 * i, 190, v, 21, 1, W, "r")
        note(
            58,
            482,
            540,
            "What the student says",
            "Budget, diet, exclusions and time set limits.\nMood, taste and hunger shape the ranking.",
        )
        note(
            666,
            482,
            562,
            "What the app adds",
            "Campus and recent meals come from the app.\nOnly the catalogue can supply dishes and prices.",
        )
    if n == 8:
        start(
            n,
            W,
            "07    /    Innovation 02    •    Budget",
            "₹100 means ₹100. Including everything.",
            "Bengaluru fixture  /  Sev Puri at Chaat Chapter  /  demo-v2  •  5% synthetic tax on food after discounts",
        )
        tx(58, 163, 660, "SEV PURI   /   RUNNING BILL IN RUPEES", 17, 1, D)
        vals = [50, 8, 3, 3, 2.5, 0, 66.5]
        total = 0
        for i, (lab, val) in enumerate(
            zip(
                ["Food", "Delivery", "Pack", "Platform", "Tax", "Coupon", "Total"], vals
            )
        ):
            x = 58 + i * 100
            bottom = 493 - (0 if i == 6 else total) * 3.7
            top = bottom - val * 3.7
            box(
                x, top, 76, max(3, bottom - top), K if i == 0 else V if i == 6 else O, 2
            )
            if i != 6:
                total += val
                box(x + 76, top, 24, 1, GRAY)
            tx(
                x - 6,
                top - 36,
                88,
                ("+" if 0 < i < 5 else "") + f"{val:g}",
                20,
                1,
                K,
                "c",
            )
            tx(x - 7, 507, 90, lab, 17, 1, MUT, "c")
        box(810, 163, 407, 364, K, 20)
        tx(836, 194, 355, "FINAL PAYABLE", 17, 1, ASH)
        tx(832, 231, 360, "₹66.50", 76, 1, O)
        tx(836, 350, 348, "₹33.50 left", 31, 1, W)
        tx(
            836,
            417,
            350,
            "The ₹50 dish is below the\n₹80 coupon threshold.",
            20,
            0,
            ASH,
        )
        tx(
            58,
            583,
            1155,
            "The ₹90 Mushroom Roll costs ₹102 at checkout. A ₹100 cap rules it out before ranking.",
            23,
            1,
        )
    if n == 9:
        start(
            n,
            C,
            "08    /    Innovation 03    •    Food Match Score",
            "Not the most popular meal. The right meal for you.",
            "Default weights  /  Configurable with MATCH_WEIGHTS  •  Compatibility points, not a probability",
        )
        for i, (k, v) in enumerate(
            zip(
                ["Budget", "Preferences", "Hunger", "Delivery", "Variety", "Rating"],
                [30, 25, 15, 15, 10, 5],
            )
        ):
            y = 191 + i * 51
            tx(58, y, 138, k, 19, 1)
            box(197, y + 6, v * 6.6, 15, O if i < 2 else K, 6)
            tx(402, y - 2, 61, str(v) + "%", 19, 1, D, "r")
        for i in range(3):
            pic("pick" + str(i), 495 + i * 246, 168, 231, 395, 3)
        tx(57, 522, 419, "Hard limits apply first.", 23, 1, D)
        tx(
            58,
            590,
            1155,
            "Score = round half up (Σ weight × normalized fit)     •     Sev Puri earns 60/100 for this request.",
            22,
            1,
        )
    if n == 10:
        start(
            n,
            K,
            "09    /    Innovation 04    •    Group consensus",
            "Four friends. Four cravings. One smart decision.",
            "Computed fixture run  /  Tiffin Telescope, Bengaluru  /  High protein is a preference, not a guaranteed minimum.",
        )
        tx(58, 159, 730, "Tiffin Telescope   /   16 min estimate", 27, 1, O)
        for i, items in enumerate(
            [
                ["Request", "Cap", "Meal", "Share", "Fit"],
                ["A   Vegetarian", "₹100", "Idli Sambar", "₹47.75", "56"],
                ["B   High protein", "₹150", "Idli Sambar", "₹47.75", "56"],
                ["C   Spicy", "₹120", "Ghee Podi Idli", "₹74.00", "64"],
                ["D   No pizza", "₹80", "Idli Sambar", "₹47.75", "52"],
            ]
        ):
            row(
                227 + i * 61,
                items,
                [196, 91, 176, 116, 69],
                i == 0,
                ASH if not i else W,
                19,
            )
        box(770, 156, 449, 352, O, 22)
        tx(798, 184, 377, "SHARED BILL", 18, 1, K)
        tx(795, 220, 396, "₹217.25", 77, 1, K)
        tx(798, 344, 386, "₹271.25 if ordered separately", 22, 1, K)
        tx(798, 407, 397, "₹54 estimated savings", 29, 1, K)
        tx(
            58,
            552,
            1155,
            "Each pays ₹2 delivery. Platform fees and coupons also split equally. Food, packaging and tax vary.",
            22,
            1,
        )
        tx(
            58,
            598,
            1155,
            "The engine maximizes the lowest score, then the sum of scores, then minimizes the bill.",
            20,
            0,
            ASH,
        )
    if n == 11:
        start(
            n,
            C,
            "10    /    Innovation 05    •    Campus mess",
            "Because college food decisions start at the mess.",
            "Synthetic weekly menu  /  Scheduled dishes are not guaranteed available outside their IST service window.",
        )
        pic("mess", 54, 185, 704, 392, 7, (0.055, 0.112, 0.945, 0.834))
        tx(812, 157, 395, "₹0 extra", 64, 1, G)
        tx(813, 260, 397, "If the prepaid main fits", 25, 1)
        tx(
            813,
            310,
            402,
            "Check today’s serving window,\ndiet, taste and portion. When\nthey match, suggest the mess.",
            21,
            0,
            MUT,
        )
        tx(813, 447, 392, "If it falls short", 25, 1)
        tx(
            813,
            490,
            416,
            "Compare alternatives under the\ncap and show the extra spend.",
            21,
            0,
            MUT,
        )
        tx(
            58,
            610,
            1148,
            "A useful answer can be “eat at the mess.” Will that bring students back?",
            23,
            1,
            D,
        )
    if n == 12:
        start(
            n,
            W,
            "11    /    Food memory    •    Opt-in",
            "Every interaction makes the next decision better.",
            "Design goal  /  Rule-based adjustments  •  Improvement in user outcomes has not been measured.",
        )
        flow(
            ["Recommend", "Choose", "Give feedback", "Update scores", "Rank again"], 156
        )
        box(78, 235, 1117, 2, L)
        box(1193, 217, 2, 19, L)
        box(77, 221, 2, 15, L)
        box(70, 216, 16, 10, L, kind=M.UP_ARROW)
        pic("memory", 60, 271, 581, 320, 6, (0.05, 0.536, 0.95, 0.994))
        note(
            697,
            255,
            510,
            "Remember selectively",
            "Use up to ten recent delivered simulations,\nfavourite cuisines, dislikes and dish votes.",
        )
        note(
            697,
            398,
            525,
            "Keep the student in control",
            "Edit or clear memory. Diet stays separate.\nA weekly target tracks spend while the\nstudent sets a cap for each order.",
        )
        tx(697, 576, 517, "Taste adjustments are capped at ±0.5.", 20, 1, G)
    if n == 13:
        start(
            n,
            K,
            "12    /    System architecture",
            "AI understands. Algorithms decide.",
            "Local path verified  /  Gemini, Supabase Auth and PostgreSQL are configurable  •  Hosted integrations not verified here",
        )
        for i, (x, w, h, items) in enumerate(
            [
                (
                    58,
                    261,
                    "Next.js",
                    ["Student request", "Server proxy", "Session cookie"],
                ),
                (
                    374,
                    340,
                    "FastAPI",
                    ["Local intent parser", "Pydantic validation", "Campus catalogue"],
                ),
                (
                    766,
                    456,
                    "Decision engine",
                    [
                        "Filter by diet, stock and ETA",
                        "Quote in paise and apply cap",
                        "Rank meals or optimize group",
                    ],
                ),
            ]
        ):
            box(x, 171, w, 235, B, 20)
            tx(x + 21, 193, w - 38, h, 26, 1, O)
            for j, v in enumerate(items):
                tx(x + 21, 252 + j * 43, w - 35, v, 20, 0, W)
        for x in [323, 717]:
            box(x, 275, 45, 24, O, kind=M.RIGHT_ARROW)
        tx(
            58,
            429,
            1163,
            "The API returns a shortlist, reasons and an itemized quote to Next.js.",
            23,
            1,
        )
        for x, w, h, t in [
            (58, 320, "Identity", "Guest or local account\nOptional Supabase Auth"),
            (
                410,
                343,
                "Language & catalogue",
                "Optional Gemini extraction\nFixtures or PostgreSQL",
            ),
            (
                784,
                438,
                "Storage & analytics",
                "SQLite accounts and events\nGroup storage also supports Postgres",
            ),
        ]:
            box(x, 494, w, 3, O)
            tx(x, 511, w, h, 22, 1, O)
            tx(x, 552, w, t, 19, 0, ASH)
    if n == 14:
        start(
            n,
            O,
            "13    /    Why Swiggy?    •    Proposed integrations",
            "A natural extension of Swiggy's existing ecosystem.",
            "Integration proposal only  /  No Swiggy API access, commercial relationship or live order handoff",
        )
        tx(
            59,
            162,
            1116,
            "Swiggy helps students order food. WhatToEat helps students decide what to order.",
            26,
            1,
        )
        box(59, 272, 330, 195, C, 20)
        box(474, 241, 328, 252, K, 32)
        box(886, 272, 333, 195, C, 20)
        for x in [402, 815]:
            box(x, 353, 60, 30, K, kind=M.RIGHT_ARROW)
        tx(83, 294, 292, "Restaurant discovery", 24, 1)
        tx(
            83,
            344,
            291,
            "Partner menus and stock\nCampus delivery zones\nLoyalty and promotions",
            20,
        )
        tx(496, 287, 284, "WhatToEat", 37, 1, O, "c")
        tx(
            488,
            364,
            299,
            "Campus context\nSolo or group fit\nFinal-price check",
            21,
            1,
            W,
            "c",
        )
        tx(910, 294, 286, "Food Delivery", 24, 1)
        tx(
            910,
            344,
            281,
            "Recheck the quote\nHand off the basket\nUse existing fulfilment",
            20,
        )
        tx(
            58,
            551,
            1161,
            "A campus pilot could start inside discovery, using participating restaurants\nand the delivery network students already know.",
            26,
            1,
        )
    if n == 15:
        start(
            n,
            W,
            "14    /    Business case    •    Illustrative assumptions only",
            "Better decisions. Better conversion. Better business.",
            "Scenario only  /  Gross order value is neither revenue nor profit. No measured conversion lift.",
        )
        box(58, 148, 1163, 51, K, kind=M.TRAPEZOID)
        s.shapes[-1].rotation = 180
        tx(
            78,
            158,
            1120,
            "500 monthly active students   ×   6 sessions each   =   3,000 recommendation sessions",
            22,
            1,
            W,
            "c",
        )
        for i, (label, pct, count) in enumerate(
            [("Baseline", 20, 600), ("Target", 25, 750)]
        ):
            y = 243 + 90 * i
            tx(58, y + 9, 121, label, 22, 1)
            box(194, y, count * 0.52, 54, K if i == 0 else O, 7)
            tx(
                212,
                y + 11,
                276,
                f"{pct}%     /     {count} orders",
                21,
                1,
                W if i == 0 else K,
            )
        tx(58, 421, 560, "150 extra orders × ₹180 assumed AOV", 23, 1)
        box(651, 225, 568, 246, C, 18)
        tx(675, 240, 519, "₹27,000", 67, 1, D)
        tx(677, 341, 514, "incremental monthly gross order value", 22, 1)
        tx(677, 399, 521, "100 identical campuses → ₹27 lakh/month", 21, 1)
        tx(
            58,
            510,
            1161,
            "Contribution per order = partner fees − delivery, discounts, AI and other variable costs",
            22,
            1,
            D,
        )
        tx(
            58,
            567,
            1162,
            "Track time to choose, abandoned carts, repeat orders, retention, basket value and group delivery cost.",
            20,
            0,
            MUT,
        )
    if n == 16:
        start(
            n,
            C,
            "15    /    Proposed pilot    •    Targets to test",
            "Start with one campus. Scale through Swiggy.",
            "Proposed thresholds  /  Require partner consent, privacy review, reliable quotes and durable shared storage.",
        )
        stages = [
            ("1 campus", "Observe students\nusing both flows."),
            ("5–10 partners", "Test authorized\nmenus and quotes."),
            ("5 campuses", "Compare hostels\nand day scholars."),
            ("25 campuses", "Check retention\nand margin."),
            ("Swiggy rollout", "Expand only if the\npilot holds up."),
        ]
        box(77, 206, 938, 4, O)
        for i, (h, v) in enumerate(stages):
            x = 58 + i * 234
            num(x, 188, i + 1)
            tx(x, 250, 224, h, 23, 1)
            tx(x, 298, 222, v, 19, 0, MUT)
        box(58, 399, 1161, 215, K, 21)
        tx(
            85,
            422,
            1096,
            "PILOT TARGETS    /    COMPARE WITH MANUAL BROWSING WHERE APPLICABLE",
            17,
            1,
            O,
        )
        for i, t in enumerate(
            [
                "20% faster median choice\n≥40% select a suggestion",
                "100% within budget\n+5 pp order conversion",
                "≥30% return in 30 days\n≥4/5 satisfaction",
            ]
        ):
            tx(85 + 370 * i, 465, 359, t, 22, 1, W)
        tx(
            85,
            558,
            1108,
            "Scale only with positive contribution per order and zero known hard-constraint violations.",
            20,
            1,
            O,
        )
    if n == 17:
        start(
            n,
            K,
            "16    /    Demo    •    Local run verified",
            "Not just an idea. A working prototype.",
            "Synthetic inputs and analytics  /  Simulated checkout  /  Public demo unverified  •  pnpm test at b767df4",
        )
        for i, (im, lab) in enumerate(
            [
                ("home", "Home"),
                ("assistant", "Assistant"),
                ("results", "Results"),
                ("group", "Preset group"),
                ("mess", "Mess"),
                ("checkout", "Checkout"),
                ("analytics", "Analytics"),
            ]
        ):
            x = 58 + i % 4 * 197
            y = 172 + i // 4 * 177
            pic(
                im,
                x,
                y,
                181,
                121,
                3,
                (0, 0, 0.746, 1) if im == "results" else (0, 0, 1, 1),
            )
            tx(x, y + 130, 181, lab, 17, 1, W, "c")
        tx(861, 164, 346, "167 tests passed", 33, 1, O)
        tx(
            861,
            223,
            354,
            "156 backend  /  11 frontend\n3 database tests skipped",
            20,
            0,
            ASH,
        )
        tx(861, 310, 362, "Run from the repo root", 23, 1)
        tx(
            861,
            361,
            360,
            "pnpm install --frozen-lockfile\nuv sync --project apps/api --locked\npnpm dev",
            18,
            0,
            W,
        )
        tx(861, 461, 350, "localhost:3000\nChoose “Try a private demo”", 20, 1, O)
        tx(
            58,
            545,
            760,
            "Next.js   /   TypeScript   /   FastAPI   /   Python   /   Recharts",
            19,
            1,
            ASH,
        )
        box(58, 588, 1158, 54, C, 12)
        tx(78, 599, 1123, repo, 23, 1, D, url=repo)
    if n == 18:
        start(n, O, "")
        tx(
            57,
            47,
            1000,
            "SWIGGY WHATTOEAT    /    INDEPENDENT HACKATHON PROPOSAL",
            17,
            1,
        )
        tx(49, 158, 927, "Swiggy delivers food.\nWhatToEat delivers clarity.", 68, 1)
        tx(
            58,
            402,
            790,
            "A smarter food decision for every student,\nevery budget and every campus.",
            31,
        )
        pic("mobile", 985, 119, 220, 474, 8)
        tx(57, 607, 885, "Swiggy WhatToEat    /    Less scrolling. More eating.", 25, 1)
        tx(58, 655, 883, "[Team name]", 19)
    if n == 19:
        start(
            n,
            W,
            "Appendix A    /    Recommendation algorithm",
            "How Sev Puri earns 60 points",
            "Source  /  recommendations/engine.py and scoring.py  •  Whole points use largest remainders after half-up rounding.",
        )
        tx(
            58,
            151,
            835,
            "Campus, stock, diet, exclusions, time and price determine eligibility.",
            22,
            1,
        )
        for i, items in enumerate(
            [
                ["Factor", "Normalized fit", "Weight", "Points"],
                ["Budget", "₹33.50 left ÷ ₹100", "30", "10"],
                ["Preference", "Spicy matches", "25", "25"],
                ["Hunger", "Unspecified → 0.5", "15", "8"],
                ["Delivery", "1 − 27/60", "15", "8"],
                ["Variety", "No history → 0.5", "10", "5"],
                ["Rating", "4.5/5", "5", "4"],
            ]
        ):
            row(
                205 + i * 49,
                items,
                [177, 267, 125, 122],
                not i,
                D if not i else K,
                19,
                h=49,
            )
        pic("score", 865, 143, 284, 481, 5)
        tx(
            58,
            555,
            764,
            "Raw total 60.30 → 60. Ties go to lower cost, then faster ETA,\nthen stable dish IDs. Cheapest first puts cost before score.",
            19,
            1,
        )
    if n == 20:
        start(
            n,
            K,
            "Appendix B    /    Group optimization",
            "Protect the least satisfied diner first.",
            "Source  /  groups/optimizer.py and source/group.py  •  One dish per person, 2–6 confirmed diners",
        )
        tx(
            58,
            151,
            1164,
            "Maximize in order     ( min scoreᵢ ,   Σ scoreᵢ ,   −total bill )",
            39,
            1,
            O,
        )
        for i, (h, v) in enumerate(
            [
                (
                    "Feasible choices",
                    "One restaurant, available stock,\neach diet and exclusion, strictest\ndeadline and each share ≤ cap.",
                ),
                (
                    "Allocate charges",
                    "Split delivery, platform and\ncoupon in paise. Allocate any\nremainder in join order.",
                ),
                (
                    "Prune & verify",
                    "Merge equal subtotal, lowest\nscore and scarce-stock states.\nRecheck the winning quote.",
                ),
            ]
        ):
            note(58 + 397 * i, 270, 375, h, v)
        box(58, 467, 1164, 152, B, 18)
        tx(
            83,
            485,
            1115,
            "₹205 food + ₹12 packaging + ₹8 delivery + ₹3 platform + ₹9.25 tax − ₹20 coupon = ₹217.25",
            23,
            1,
        )
        tx(
            83,
            548,
            1115,
            "Tax per diner is the difference between consecutive rounded cumulative taxes. Lowest fit 52, sum 228.",
            19,
            0,
            ASH,
        )
    if n == 21:
        start(
            n,
            C,
            "Appendix C    /    Security, privacy and reliability",
            "What happens when a dependency fails?",
            "Source  /  apps/api/main.py, app/intent, app/accounts, app/groups and docs/ENGINEERING_AUDIT.md",
        )
        for i, (k, v) in enumerate(
            [
                (
                    "Credentials",
                    "Server-only provider keys. The cloud API requires a shared proxy secret.\nA public health check alone cannot verify account access.",
                ),
                (
                    "Identity",
                    "Opaque HttpOnly session cookies and owner checks protect accounts.\nGroup members see their own share. Observed analytics require access.",
                ),
                (
                    "AI failure",
                    "Validate fields and evidence. Fall back to local rules on timeout or bad output.\nRecognized allergy requests are blocked because ingredient safety is unknown.",
                ),
                (
                    "Persistence",
                    "SQLite account files can disappear on restart. Before wider use, move to durable\nshared storage and test Supabase policies, rate limits and recovery.",
                ),
            ]
        ):
            y = 174 + 118 * i
            num(58, y, i + 1)
            tx(119, y, 233, k, 24, 1)
            tx(342, y, 873, v, 21, 0, MUT)
            box(58, y + 89, 1164, 1, LINE)
    if n == 22:
        start(
            n,
            W,
            "Appendix D    /    Differentiation",
            "What does a student still have to work out?",
            "Illustrative workflows only  /  Generic chat assumes no tools. Manual browsing assumes cuisine and price filters.",
        )
        for i, it in enumerate(
            [
                [
                    "Decision",
                    "Manual browsing",
                    "Standalone chat",
                    "WhatToEat prototype",
                ],
                [
                    "Price",
                    "Check final cart",
                    "Needs a current quote",
                    "Quotes fees before ranking",
                ],
                [
                    "Group",
                    "Reconcile by hand",
                    "Can discuss a split",
                    "Checks each cap and stock",
                ],
                [
                    "Campus mess",
                    "Look up separately",
                    "Needs the menu",
                    "Compares the prepaid main",
                ],
                [
                    "Personal fit",
                    "Choose filter values",
                    "Describe preferences",
                    "Scores eligible options",
                ],
                [
                    "Checkout",
                    "Depends on store",
                    "Needs an integration",
                    "Reprices a simulated basket",
                ],
            ]
        ):
            row(
                169 + i * 71,
                it,
                [216, 291, 298, 361],
                not i,
                D if not i else K,
                20,
                h=71,
            )
        tx(
            58,
            607,
            1160,
            "The difference is the connection between student context, catalogue data and a verifiable bill.",
            21,
            1,
            D,
        )
    if n == 23:
        start(
            n,
            K,
            "Appendix E    /    Risks and mitigations",
            "What must be true before a wider rollout?",
            "Release gates  /  Proposed checks and existing safeguards  •  No claim of production readiness",
        )
        for i, (h, v) in enumerate(
            [
                (
                    "Invented answers",
                    "Accept structured intent only. Source all prices and items from the catalogue.",
                ),
                (
                    "Stale prices or stock",
                    "Requote at checkout. Require live partner stock and expiry checks for a pilot.",
                ),
                (
                    "Student privacy",
                    "Limit access and support memory reset. Add retention and deletion audits.",
                ),
                (
                    "API outages",
                    "Use local parsing for Gemini failures. Stop checkout if the quote is unavailable.",
                ),
                (
                    "Cold start",
                    "Use neutral scores until students choose preferences or opt into memory.",
                ),
                (
                    "Campus adoption",
                    "Observe onboarding and test mess recommendations with hostel residents.",
                ),
                (
                    "Operations",
                    "Assign menu owners, test shared storage and rehearse peak-hour incidents.",
                ),
                (
                    "Economics",
                    "Count lost full-price orders and incentives. Stop if contribution stays negative.",
                ),
            ]
        ):
            y = 155 + i * 61
            tx(58, y, 295, h, 21, 1, O)
            tx(363, y, 855, v, 19, 0, W)
            box(58, y + 43, 1164, 1, "373737")


def script(name):
    content = (P / name).read_text()
    return {
        int(n): body.strip()
        for n, body in re.findall(
            r"^## (\d+)[^\n]*\n(.*?)(?=^## |\Z)", content, re.MULTILINE | re.DOTALL
        )
    }


for short in [False, True]:
    notes = script("PITCH_SCRIPT_3_MIN.md" if short else "PITCH_SCRIPT_7_MIN.md")
    slides = list(notes)
    if not short:
        for i, text in enumerate(
            [
                "Demonstrate the six normalized components and the rounding rule.",
                "The group example uses a separate set of preferences from the preset interface.",
                "Keep credentials private and explain the distinction between a health check and session access.",
                "Compare these workflows only under the stated assumptions.",
                "Treat unresolved risks as gates before a paid trial.",
            ],
            19,
        ):
            notes[i] = text
            slides.append(i)
    prs = Presentation()
    prs.slide_width = u(1280)
    prs.slide_height = u(720)
    prs.core_properties.title = "Swiggy WhatToEat  |  Less scrolling. More eating."
    prs.core_properties.author = "WhatToEat • Independent hackathon proposal"
    for n in slides:
        build(n)
    prs.save(
        P
        / (
            "Swiggy_WhatToEat_3_Minute_Pitch.pptx"
            if short
            else "Swiggy_WhatToEat_Hackathon_Pitch.pptx"
        )
    )
