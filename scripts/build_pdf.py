"""Build the shareable briefing PDF from the decision memo and report pages."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "outputs" / "screenshots"
OUT = ROOT / "memo" / "ireland-goods-trade-briefing.pdf"

PAGE = landscape(A4)
WIDTH, HEIGHT = PAGE
MARGIN = 16 * mm

INK = (0.12, 0.16, 0.18)
MUTED = (0.35, 0.40, 0.42)
TEAL = (0.16, 0.38, 0.36)
RULE = (0.78, 0.80, 0.80)
CARD = (0.95, 0.96, 0.96)

PAGES = [
    ("overview-page.png", "Overview", "October 2026 headlines and the monthly path."),
    ("products-page.png", "Products", "Pharmaceutical products, office machines and organic chemicals."),
    ("destinations-page.png", "Destinations", "October destinations, including pharmaceutical partners."),
    ("methods-page.png", "Methods", "Sources, the year-to-date definition and the limits of the customs figures."),
]


def register_fonts() -> tuple[str, str]:
    regular = Path(r"C:\Windows\Fonts\calibri.ttf")
    bold = Path(r"C:\Windows\Fonts\calibrib.ttf")
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Body", str(regular)))
        pdfmetrics.registerFont(TTFont("Body-Bold", str(bold)))
        return "Body", "Body-Bold"
    return "Times-Roman", "Times-Bold"


FONT, FONT_BOLD = register_fonts()


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else f"{current} {word}"
        if pdfmetrics.stringWidth(trial, font, size) <= width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_footer(c: canvas.Canvas, page: int, total: int) -> None:
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 8)
    c.drawString(MARGIN, 8 * mm, "Ireland Goods Trade and Pharma Export Monitor  |  Anissa Tri Lahitani")
    c.drawRightString(WIDTH - MARGIN, 8 * mm, f"{page} / {total}")


def draw_heading(c: canvas.Canvas, title: str, subtitle: str) -> float:
    c.setFillColorRGB(*TEAL)
    c.rect(0, HEIGHT - 8 * mm, WIDTH, 8 * mm, fill=1, stroke=0)
    c.setFillColorRGB(*INK)
    c.setFont(FONT_BOLD, 18)
    c.drawString(MARGIN, HEIGHT - 22 * mm, title)
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 10)
    c.drawString(MARGIN, HEIGHT - 28 * mm, subtitle)
    c.setStrokeColorRGB(*RULE)
    c.setLineWidth(0.4)
    c.line(MARGIN, HEIGHT - 31 * mm, WIDTH - MARGIN, HEIGHT - 31 * mm)
    return HEIGHT - 38 * mm


def draw_paragraph(c: canvas.Canvas, text: str, x: float, y: float, width: float, size: float = 10, leading: float = 13.5) -> float:
    c.setFillColorRGB(*INK)
    c.setFont(FONT, size)
    for line in wrap(text, FONT, size, width):
        c.drawString(x, y, line)
        y -= leading
    return y


def cover(c: canvas.Canvas, page: int, total: int) -> None:
    c.setFillColorRGB(*TEAL)
    c.rect(0, 0, 18 * mm, HEIGHT, fill=1, stroke=0)
    c.setFillColorRGB(*INK)
    c.setFont(FONT, 11)
    c.drawString(MARGIN + 8 * mm, HEIGHT - 28 * mm, "Data analyst briefing  |  January 2027")
    c.setFont(FONT_BOLD, 26)
    y = HEIGHT - 48 * mm
    for line in ["Ireland Goods Trade and", "Pharma Export Monitor"]:
        c.drawString(MARGIN + 8 * mm, y, line)
        y -= 12 * mm
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 12)
    c.drawString(MARGIN + 8 * mm, y - 2 * mm, "CSO merchandise trade, October 2026")
    c.setFillColorRGB(*INK)
    c.setFont(FONT, 11)
    c.drawString(MARGIN + 8 * mm, 42 * mm, "Anissa Tri Lahitani")
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 10)
    c.drawString(MARGIN + 8 * mm, 36 * mm, "MSc Data & Computational Science, University College Dublin")
    c.drawString(MARGIN + 8 * mm, 30 * mm, "Power BI report, SQL cleaning and a decision memo")

    cards = [
        ("€18.84bn", "October exports"),
        ("16.2%", "Change on Oct 2025"),
        ("€6.99bn", "Pharma exports"),
        ("37.1%", "Pharma share"),
        ("-22.7%", "Jan-Oct exports"),
        ("-56.7%", "Jan-Oct US exports"),
    ]
    card_w = 42 * mm
    card_h = 28 * mm
    gap = 4 * mm
    start_x = WIDTH - MARGIN - (3 * card_w + 2 * gap)
    start_y = HEIGHT - 78 * mm
    for i, (value, label) in enumerate(cards):
        col = i % 3
        row = i // 3
        x = start_x + col * (card_w + gap)
        y = start_y - row * (card_h + gap)
        c.setFillColorRGB(*CARD)
        c.roundRect(x, y - card_h, card_w, card_h, 3, fill=1, stroke=0)
        c.setFillColorRGB(*TEAL)
        c.setFont(FONT_BOLD, 14)
        c.drawString(x + 4 * mm, y - 12 * mm, value)
        c.setFillColorRGB(*MUTED)
        c.setFont(FONT, 8)
        c.drawString(x + 4 * mm, y - 19 * mm, label)
    c.setFillColorRGB(*MUTED)
    c.setFont(FONT, 8)
    c.drawString(MARGIN + 8 * mm, 8 * mm, "Ireland Goods Trade and Pharma Export Monitor  |  Anissa Tri Lahitani")
    c.drawRightString(WIDTH - MARGIN, 8 * mm, f"{page} / {total}")
    c.showPage()


def findings(c: canvas.Canvas, page: int, total: int) -> None:
    y = draw_heading(
        c,
        "What the October goods-trade figures show",
        "Read October on its own, then read January to October. These are customs values for goods.",
    )
    width = WIDTH - 2 * MARGIN
    paragraphs = [
        "In October 2026 Ireland exported €18.84 billion of goods and imported €16.33 billion. The trade balance was €2.51 billion. Exports were 16.2% higher than in October 2025. That monthly rise does not describe 2026 as a whole.",
        "From January to October 2026, goods exports were €174.18 billion, against €225.36 billion in the same months of 2025, a fall of 22.7%. Pharmaceutical exports fell from €125.09 billion to €64.48 billion, down 48.5%. Exports to the United States fell from €104.14 billion to €45.13 billion, down 56.7%.",
        "Pharmaceutical products still dominate the latest month. October pharma exports were €6.99 billion, 37.1% of world goods exports. Office machines were the second product, at €3.29 billion. Organic chemicals were €0.59 billion. Chemicals as a group were €8.70 billion. Machinery and transport equipment were €5.80 billion.",
        "The United States was the largest destination in October, at €4.73 billion. The European Union took €7.41 billion. The United Kingdom area took €2.90 billion, matching Great Britain plus Northern Ireland. The Netherlands was the second country destination, at €2.54 billion, and the second pharmaceutical destination, at €1.37 billion.",
        "Office machines moved the other way. January to October exports of that group were €17.83 billion, against €6.63 billion a year earlier, up 169.0%. That rise is large, and it does not offset the fall in pharmaceutical exports.",
        "October headlines match the published CSO release after rounding: exports €18.8 billion, imports €16.3 billion, United States €4.7 billion, European Union €7.4 billion and United Kingdom €2.9 billion.",
    ]
    for text in paragraphs:
        y = draw_paragraph(c, text, MARGIN, y, width)
        y -= 4 * mm
    draw_footer(c, page, total)
    c.showPage()


def memo(c: canvas.Canvas, page: int, total: int) -> None:
    y = draw_heading(
        c,
        "Decision memo",
        "To a trade, finance or policy reader. From Anissa Tri Lahitani.",
    )
    width = WIDTH - 2 * MARGIN
    c.setFillColorRGB(*TEAL)
    c.setFont(FONT_BOLD, 11)
    c.drawString(MARGIN, y, "Question")
    y -= 6 * mm
    y = draw_paragraph(
        c,
        "Which products and countries drive Ireland's goods exports, and how large is the 2026 fall in pharmaceutical exports and exports to the United States?",
        MARGIN,
        y,
        width,
    )
    y -= 5 * mm
    c.setFillColorRGB(*TEAL)
    c.setFont(FONT_BOLD, 11)
    c.drawString(MARGIN, y, "How to read the figures")
    y -= 6 * mm
    points = [
        "Read October on its own, then read January to October. The monthly rise does not describe 2026 as a whole.",
        "Treat pharmaceutical exports and exports to the United States as the main reason the year-to-date total is lower.",
        "Keep the United Kingdom area apart from Great Britain and Northern Ireland. TSM09 combines them. TSM10 and TSM13 list them separately.",
        "Use the current CSO tables after the 16 December 2026 release. Earlier vintages can differ.",
        "Read a rise in export value as a customs value, not as a rise in the quantity shipped.",
    ]
    for point in points:
        y = draw_paragraph(c, f"-  {point}", MARGIN, y, width)
        y -= 2.5 * mm
    y -= 3 * mm
    c.setFillColorRGB(*TEAL)
    c.setFont(FONT_BOLD, 11)
    c.drawString(MARGIN, y, "Limits")
    y -= 6 * mm
    limits = [
        "These are customs values for goods. They do not include services, royalties or intellectual-property flows.",
        "CSO revises recent months. A figure in an earlier release can differ from the current table.",
        "The United Kingdom area in TSM09 is Great Britain plus Northern Ireland.",
        "A rise in export value is not the same thing as a rise in the quantity shipped.",
        "Country totals start in 2020. The partner table covers 49 partners, including Other countries.",
    ]
    for item in limits:
        y = draw_paragraph(c, f"-  {item}", MARGIN, y, width)
        y -= 2.5 * mm
    y -= 3 * mm
    c.setFillColorRGB(*TEAL)
    c.setFont(FONT_BOLD, 11)
    c.drawString(MARGIN, y, "Sources")
    y -= 6 * mm
    sources = [
        "CSO TSM09, goods exports and imports by commodity and area",
        "CSO TSM10, goods exports and imports by commodity and partner country",
        "CSO TSM13, goods exports and imports by country",
        "CSO Goods Exports and Imports, October 2026, published 16 December 2026",
    ]
    for item in sources:
        y = draw_paragraph(c, f"-  {item}", MARGIN, y, width)
        y -= 2 * mm
    draw_footer(c, page, total)
    c.showPage()


def report_page(c: canvas.Canvas, image_name: str, title: str, caption: str, page: int, total: int) -> None:
    path = SHOTS / image_name
    if not path.exists():
        raise FileNotFoundError(path)
    y = draw_heading(c, title, caption)
    image = ImageReader(str(path))
    iw, ih = image.getSize()
    max_w = WIDTH - 2 * MARGIN
    max_h = y - 16 * mm
    scale = min(max_w / iw, max_h / ih)
    draw_w = iw * scale
    draw_h = ih * scale
    x = (WIDTH - draw_w) / 2
    c.drawImage(image, x, 14 * mm, width=draw_w, height=draw_h, preserveAspectRatio=True, mask="auto")
    draw_footer(c, page, total)
    c.showPage()


def main() -> None:
    missing = [name for name, _, _ in PAGES if not (SHOTS / name).exists()]
    if missing:
        raise SystemExit(f"Missing report page images: {', '.join(missing)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = 3 + len(PAGES)
    c = canvas.Canvas(str(OUT), pagesize=PAGE)
    c.setTitle("Ireland Goods Trade and Pharma Export Monitor")
    c.setAuthor("Anissa Tri Lahitani")
    c.setSubject("Briefing on Ireland goods trade and pharmaceutical exports, October 2026")
    cover(c, 1, total)
    findings(c, 2, total)
    memo(c, 3, total)
    for index, (name, title, caption) in enumerate(PAGES, start=4):
        report_page(c, name, title, caption, index, total)
    c.save()
    print(OUT)


if __name__ == "__main__":
    main()
