"""Render docs/final/paper.md to a publication-style PDF with ReportLab."""

from __future__ import annotations

import html
import re
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    ListFlowable,
    ListItem,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "final" / "paper.md"
OUTPUT = ROOT / "docs" / "final" / "paper.pdf"
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 0.72 * inch
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN

FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONT_DIR / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONT_DIR / "arialbi.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")


def latex_to_text(text: str) -> str:
    text = text.replace("$", "")
    replacements = {
        r"\mu": "μ", r"\sqrt": "√", r"\times": "×", r"\le": "≤", r"\ge": "≥",
        r"\pm": "±", r"\approx": "≈", r"\infty": "∞", r"\log": "log",
        r"\alpha": "α", r"\beta": "β", r"\gamma": "γ", r"\delta": "δ",
        r"\cdot": "·", r"\partial": "∂", r"\nabla": "∇", r"\rightarrow": "→",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    text = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = re.sub(r"\\(?:mathrm|text|operatorname)\{([^{}]+)\}", r"\1", text)
    text = text.replace(r"\{", "").replace(r"\}", "").replace("{", "").replace("}", "")
    text = text.replace(r"\,", " ").replace(r"\;", " ").replace(r"\!", "")
    text = re.sub(r"\\([a-zA-Z]+)", r"\1", text)
    text = text.replace("^2", "²").replace("^3", "³").replace("_", "_")
    return text


def inline_markup(node: Tag) -> str:
    pieces: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            pieces.append(latex_to_text(str(child)))
        elif isinstance(child, Tag):
            inner = inline_markup(child)
            if child.name in ("strong", "b"):
                pieces.append(f"<b>{inner}</b>")
            elif child.name in ("em", "i"):
                pieces.append(f"<i>{inner}</i>")
            elif child.name == "code":
                pieces.append(f'<font name="Courier" size="8.5">{inner}</font>')
            elif child.name == "a":
                href = html.escape(child.get("href", ""), quote=True)
                pieces.append(f'<link href="{href}" color="#1f4e79">{inner}</link>')
            elif child.name == "br":
                pieces.append("<br/>")
            else:
                pieces.append(inner)
    return "".join(pieces)


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="PaperTitle", fontName="Arial-Bold", fontSize=19, leading=23, alignment=TA_CENTER, spaceAfter=10, textColor=colors.HexColor("#102a43")))
    styles.add(ParagraphStyle(name="DraftLine", fontName="Arial-Italic", fontSize=9, leading=12, alignment=TA_CENTER, spaceAfter=14, textColor=colors.HexColor("#52606d")))
    styles.add(ParagraphStyle(name="Section", fontName="Arial-Bold", fontSize=13, leading=16, spaceBefore=13, spaceAfter=6, textColor=colors.HexColor("#102a43"), keepWithNext=True))
    styles.add(ParagraphStyle(name="Subsection", fontName="Arial-Bold", fontSize=11, leading=14, spaceBefore=9, spaceAfter=4, textColor=colors.HexColor("#243b53"), keepWithNext=True))
    styles.add(ParagraphStyle(name="Body", fontName="Arial", fontSize=9.6, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=6))
    styles.add(ParagraphStyle(name="Caption", fontName="Arial", fontSize=8.4, leading=11, alignment=TA_LEFT, spaceBefore=2, spaceAfter=9, textColor=colors.HexColor("#334e68")))
    styles.add(ParagraphStyle(name="Reference", fontName="Arial", fontSize=8.2, leading=10.8, leftIndent=12, firstLineIndent=-12, spaceAfter=3))
    styles.add(ParagraphStyle(name="TableBody", fontName="Arial", fontSize=7.8, leading=10))
    styles.add(ParagraphStyle(name="TableHead", fontName="Arial-Bold", fontSize=7.8, leading=10, textColor=colors.white))
    return styles


def table_flowable(table: Tag, styles) -> Table:
    rows = []
    for tr in table.find_all("tr"):
        cells = []
        for cell in tr.find_all(["th", "td"], recursive=False):
            text = inline_markup(cell).strip()
            style = styles["TableHead"] if cell.name == "th" else styles["TableBody"]
            cells.append(Paragraph(text, style))
        rows.append(cells)
    if not rows:
        return Table([])
    ncols = max(len(row) for row in rows)
    widths = [CONTENT_WIDTH / ncols] * ncols
    flow = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    flow.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243b53")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#bcccdc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
    ]))
    return flow


def image_flowable(img: Tag) -> Image:
    src = img.get("src", "")
    path = (SOURCE.parent / src).resolve()
    if not path.exists():
        raise FileNotFoundError(path)
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(CONTENT_WIDTH / width, 4.6 * inch / height)
    return Image(str(path), width=width * scale, height=height * scale, hAlign="CENTER")


def list_flowable(node: Tag, styles) -> ListFlowable:
    items = []
    for li in node.find_all("li", recursive=False):
        items.append(ListItem(Paragraph(inline_markup(li), styles["Body"]), leftIndent=12))
    return ListFlowable(items, bulletType="1" if node.name == "ol" else "bullet", start="1", leftIndent=16, bulletFontName="Arial", bulletFontSize=8)


def build_story(soup: BeautifulSoup, styles):
    story = []
    references = False
    for node in soup.children:
        if not isinstance(node, Tag):
            continue
        if node.name == "h1":
            story.append(Paragraph(inline_markup(node), styles["PaperTitle"]))
        elif node.name == "h2":
            title = inline_markup(node)
            if title == "References":
                references = True
                story.append(PageBreak())
            story.append(Paragraph(title, styles["Section"]))
        elif node.name == "h3":
            story.append(Paragraph(inline_markup(node), styles["Subsection"]))
        elif node.name == "p":
            text = inline_markup(node).strip()
            if not text:
                continue
            style = styles["Reference"] if references else styles["Body"]
            if text.startswith("**Manuscript draft"):
                story.append(Paragraph(text.replace("**", ""), styles["DraftLine"]))
            elif text.startswith("**Figure"):
                story.append(Paragraph(text, styles["Caption"]))
            else:
                story.append(Paragraph(text, style))
        elif node.name == "img":
            story.append(image_flowable(node))
            story.append(Spacer(1, 4))
        elif node.name == "table":
            story.append(table_flowable(node, styles))
            story.append(Spacer(1, 8))
        elif node.name in ("ul", "ol"):
            story.append(list_flowable(node, styles))
            story.append(Spacer(1, 4))
        elif node.name == "hr":
            story.append(Spacer(1, 6))
    return story


def page_decorator(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#bcccdc"))
    canvas.setLineWidth(0.4)
    canvas.line(MARGIN, PAGE_HEIGHT - 0.45 * inch, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 0.45 * inch)
    canvas.setFont("Arial", 7.5)
    canvas.setFillColor(colors.HexColor("#52606d"))
    canvas.drawString(MARGIN, PAGE_HEIGHT - 0.34 * inch, "JengaLab - Measurement-Validity Audit")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 0.35 * inch, f"{doc.page}")
    canvas.restoreState()


def main() -> int:
    text = SOURCE.read_text(encoding="utf-8")
    soup = BeautifulSoup(markdown.markdown(text, extensions=["tables", "fenced_code"]), "html.parser")
    styles = make_styles()
    doc = BaseDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=0.62 * inch, bottomMargin=0.62 * inch, title="What Does a Friction Probe Identify?", author="JengaLab")
    frame = Frame(MARGIN, 0.62 * inch, CONTENT_WIDTH, PAGE_HEIGHT - 1.24 * inch, id="normal")
    doc.addPageTemplates([PageTemplate(id="paper", frames=frame, onPage=page_decorator)])
    doc.build(build_story(soup, styles))
    print(OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
