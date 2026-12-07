"""Render ``docs/final/paper.md`` to a publication-style PDF.

This is the **manuscript-specific** renderer.  It exists because the shared
``scripts/render_final_pdf.py`` silently dropped every figure: Python-Markdown
wraps ``![alt](src)`` in ``<p><img ...></p>``, and that script only looked for
*top-level* ``<img>`` elements while its ``<p>`` branch discarded any paragraph
whose text was empty.  The result was a 12-page PDF with zero embedded images.

This renderer:

* handles ``<p><img></p>`` as well as bare ``<img>``;
* keeps each figure together with its caption (``KeepTogether``);
* understands display math, inline math, superscripts, subscripts and fractions;
* sizes figures to the text column while respecting an explicit height budget;
* renders a visible placeholder box for the reserved MuJoCo screenshot;
* prints a build report with the number of images actually embedded, and fails
  loudly if a referenced image is missing.

It reads ``docs/final/paper.md`` and writes ``docs/final/paper.pdf``.  It never
writes anywhere else.

Run::

    .\\.venv\\Scripts\\python.exe docs/final/render_paper_pdf.py
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

FINAL_DIR = Path(__file__).resolve().parent
SOURCE = FINAL_DIR / "paper.md"
OUTPUT = FINAL_DIR / "paper.pdf"

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 18 * mm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
MAX_FIGURE_HEIGHT = 118 * mm

FONT_DIR = Path("C:/Windows/Fonts")
_REGISTERED = False

# --------------------------------------------------------------------------
# Colours (matched to the figure palette in figures/src/jengalab_figstyle.py)
# --------------------------------------------------------------------------

INK = colors.HexColor("#1B2A38")
INK_MUTED = colors.HexColor("#5A6B7C")
HAIRLINE = colors.HexColor("#C9D3DD")
PANEL_FILL = colors.HexColor("#F5F7F9")
ACCENT = colors.HexColor("#0072B2")


def register_fonts() -> None:
    global _REGISTERED
    if _REGISTERED:
        return
    pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONT_DIR / "ariali.ttf")))
    pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONT_DIR / "arialbi.ttf")))
    pdfmetrics.registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )
    _REGISTERED = True


# --------------------------------------------------------------------------
# Inline markup and math
# --------------------------------------------------------------------------

_GREEK = {
    r"\mu": "μ",
    r"\nu": "ν",
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ε",
    r"\sigma": "σ",
    r"\theta": "θ",
    r"\lambda": "λ",
    r"\tau": "τ",
    r"\phi": "φ",
    r"\psi": "ψ",
    r"\omega": "ω",
    r"\Delta": "Δ",
    r"\Sigma": "Σ",
    r"\Omega": "Ω",
}

_OPERATORS = {
    r"\times": "×",
    r"\cdot": "·",
    r"\pm": "±",
    r"\le": "≤",
    r"\ge": "≥",
    r"\ne": "≠",
    r"\approx": "≈",
    r"\equiv": "≡",
    r"\infty": "∞",
    r"\partial": "∂",
    r"\nabla": "∇",
    r"\rightarrow": "→",
    r"\leftarrow": "←",
    r"\in": "∈",
    r"\subset": "⊂",
    r"\ldots": "…",
    r"\cdots": "…",
    r"\log": "log",
    r"\max": "max",
    r"\min": "min",
    r"\sqrt": "√",
}


def _split_braced(text: str, start: int) -> tuple[str, int] | None:
    """Return the content of the ``{...}`` group starting at ``start`` and its end index."""
    if start >= len(text) or text[start] != "{":
        return None
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : index], index + 1
    return None


def _replace_command(text: str, command: str, template: str) -> str:
    """Replace ``\\command{...}`` with ``template`` applied to the group content.

    Handles nested braces, which the simple regex used previously did not.
    """
    marker = "\\" + command
    while marker in text:
        position = text.index(marker)
        cursor = position + len(marker)
        first = _split_braced(text, cursor)
        if first is None:
            break
        content, cursor = first
        if template.count("{}") == 2:
            second = _split_braced(text, cursor)
            if second is None:
                break
            content2, cursor = second
            text = text[:position] + template.format(content, content2) + text[cursor:]
        else:
            text = text[:position] + template.format(content) + text[cursor:]
    return text


def latex_to_rich(text: str) -> str:
    """Convert a LaTeX fragment to ReportLab inline markup.

    ReportLab's ``<sub>``/``<super>`` tags are used for scripts, so ``mu_{ij}``
    renders as a real subscript rather than as literal braces.
    """
    if not text:
        return ""

    # \frac{a}{b} -> (a)/(b) and \sqrt{...} -> √(...), brace-aware
    text = _replace_command(text, "frac", "({})/({})")
    text = _replace_command(text, "sqrt", "√({})")

    # \mathrm{...}, \text{...}, \operatorname{...} -> plain
    for command in ("mathrm", "text", "operatorname", "mathit", "mathbf"):
        text = _replace_command(text, command, "{}")

    # Superscripts and subscripts, including braced and single-character forms
    text = re.sub(r"\^\{([^{}]*)\}", r"<super>\1</super>", text)
    text = re.sub(r"\^([0-9a-zA-Z+\-])", r"<super>\1</super>", text)
    text = re.sub(r"_\{([^{}]*)\}", r"<sub>\1</sub>", text)
    text = re.sub(r"_([0-9a-zA-Z])", r"<sub>\1</sub>", text)

    for source, target in {**_GREEK, **_OPERATORS}.items():
        text = text.replace(source, target)

    text = text.replace(r"\,", " ").replace(r"\;", " ").replace(r"\!", "").replace(r"\quad", "  ")
    text = text.replace(r"\{", "{").replace(r"\}", "}")
    text = re.sub(r"\\([a-zA-Z]+)", r"\1", text)
    text = text.replace("$", "")
    return text


def inline_markup(node: Tag) -> str:
    """Convert a BeautifulSoup node's children to ReportLab inline markup."""
    pieces: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            pieces.append(latex_to_rich(str(child)))
        elif isinstance(child, Tag):
            inner = inline_markup(child)
            if child.name in ("strong", "b"):
                pieces.append(f"<b>{inner}</b>")
            elif child.name in ("em", "i"):
                pieces.append(f"<i>{inner}</i>")
            elif child.name == "code":
                # Verbatim: latex_to_rich would turn the underscores of
                # ``mj_forward`` into subscripts.
                pieces.append(
                    f'<font name="Courier" size="8.2">{html.escape(child.get_text())}</font>'
                )
            elif child.name == "a":
                href = html.escape(child.get("href", ""), quote=True)
                pieces.append(f'<link href="{href}" color="#0072B2">{inner}</link>')
            elif child.name == "br":
                pieces.append("<br/>")
            elif child.name in ("sub", "sup"):
                tag = "sub" if child.name == "sub" else "super"
                pieces.append(f"<{tag}>{inner}</{tag}>")
            else:
                pieces.append(inner)
    return "".join(pieces)


# --------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------

def make_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="PaperTitle",
            fontName="Arial-Bold",
            fontSize=17,
            leading=21,
            alignment=TA_CENTER,
            spaceAfter=8,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DraftLine",
            fontName="Arial-Italic",
            fontSize=8.6,
            leading=11.5,
            alignment=TA_CENTER,
            spaceAfter=3,
            textColor=INK_MUTED,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Section",
            fontName="Arial-Bold",
            fontSize=12,
            leading=15,
            spaceBefore=12,
            spaceAfter=5,
            textColor=INK,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Subsection",
            fontName="Arial-Bold",
            fontSize=10.2,
            leading=13,
            spaceBefore=8,
            spaceAfter=3,
            textColor=INK,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            fontName="Arial",
            fontSize=9.3,
            leading=12.8,
            alignment=TA_JUSTIFY,
            spaceAfter=5.5,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Quote",
            fontName="Arial-Italic",
            fontSize=9.3,
            leading=12.6,
            alignment=TA_JUSTIFY,
            leftIndent=11,
            rightIndent=8,
            spaceBefore=4,
            spaceAfter=7,
            textColor=INK,
            borderPadding=(4, 4, 4, 6),
            backColor=PANEL_FILL,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DisplayMath",
            fontName="Arial",
            fontSize=9.6,
            leading=14,
            alignment=TA_CENTER,
            spaceBefore=4,
            spaceAfter=7,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Caption",
            fontName="Arial",
            fontSize=8.1,
            leading=10.8,
            alignment=TA_JUSTIFY,
            spaceBefore=3,
            spaceAfter=11,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableCaption",
            fontName="Arial-Bold",
            fontSize=8.3,
            leading=11,
            spaceBefore=6,
            spaceAfter=3,
            textColor=INK,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Reference",
            fontName="Arial",
            fontSize=8.0,
            leading=10.4,
            alignment=TA_LEFT,
            leftIndent=13,
            firstLineIndent=-13,
            spaceAfter=2.2,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableBody",
            fontName="Arial",
            fontSize=7.6,
            leading=9.8,
            textColor=INK,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableHead",
            fontName="Arial-Bold",
            fontSize=7.6,
            leading=9.8,
            textColor=colors.white,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Placeholder",
            fontName="Arial-Italic",
            fontSize=8.0,
            leading=11,
            alignment=TA_CENTER,
            textColor=INK_MUTED,
        )
    )
    return styles


# --------------------------------------------------------------------------
# Flowables
# --------------------------------------------------------------------------

class FigurePlaceholder(Table):
    """A visible dashed box standing in for a screenshot the author must supply."""


def placeholder_flowable(caption: str, height: float = 62 * mm) -> FigurePlaceholder:
    inner = Paragraph(
        f"<b>{caption}</b><br/><br/>"
        "Reserved for a real MuJoCo screenshot.<br/>"
        "No generated or simulated imagery is used in this manuscript.",
        make_styles()["Placeholder"],
    )
    table = Table([[inner]], colWidths=[CONTENT_WIDTH], rowHeights=[height], hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, INK_MUTED),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FBFCFD")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    return table


def image_flowable(src: str, alt: str = "") -> Image | FigurePlaceholder:
    """Build a scaled image flowable, or a placeholder when the file is absent."""
    path = (FINAL_DIR / src).resolve()
    if not path.exists():
        if "mujoco" in src.lower() or "screenshot" in src.lower():
            return placeholder_flowable(alt or "MuJoCo screenshot")
        raise FileNotFoundError(f"figure referenced by paper.md does not exist: {path}")
    with PILImage.open(path) as image:
        width, height = image.size
    scale = min(CONTENT_WIDTH / width, MAX_FIGURE_HEIGHT / height)
    return Image(str(path), width=width * scale, height=height * scale, hAlign="CENTER")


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
    flow.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.3, HAIRLINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PANEL_FILL]),
            ]
        )
    )
    return flow


def list_flowable(node: Tag, styles, *, references: bool = False) -> ListFlowable:
    items = []
    # The reference list is authored as ``1. ... 2. ...`` in Markdown, so it
    # arrives here as an ordered list rather than as paragraphs.  It still has
    # to use the hanging-indent Reference style, not the justified body style.
    item_style = styles["Reference"] if references else styles["Body"]
    for li in node.find_all("li", recursive=False):
        items.append(ListItem(Paragraph(inline_markup(li), item_style), leftIndent=11))
    ordered = node.name == "ol"
    # Passing ``start`` alongside ``bulletType='bullet'`` makes ReportLab fall
    # back to numeric markers, so only ordered lists receive a start value.
    kwargs = dict(
        bulletType="1" if ordered else "bullet",
        leftIndent=15,
        bulletFontName="Arial",
        bulletFontSize=7.6 if references else 8,
        spaceAfter=4,
    )
    if ordered:
        kwargs["start"] = "1"
    return ListFlowable(items, **kwargs)


# --------------------------------------------------------------------------
# Story construction
# --------------------------------------------------------------------------

def build_story(soup: BeautifulSoup, styles) -> tuple[list, list[str]]:
    """Return ``(story, image_sources)``.

    ``image_sources`` records every image the renderer actually placed, which
    the build report uses to prove that figures reached the PDF.
    """
    story: list = []
    placed: list[str] = []
    references = False
    pending_figure: list = []

    def flush_figure() -> None:
        """Attach a caption to the figure that precedes it, keeping them together."""
        if not pending_figure:
            return
        # ``KeepTogether`` keeps a reference to the list it is given, so hand it
        # a copy before clearing the accumulator.
        story.append(KeepTogether(list(pending_figure)))
        pending_figure.clear()

    for node in soup.children:
        if not isinstance(node, Tag):
            continue

        if node.name == "h1":
            flush_figure()
            story.append(Paragraph(inline_markup(node), styles["PaperTitle"]))
        elif node.name == "h2":
            flush_figure()
            title = inline_markup(node)
            if title.strip() == "References":
                references = True
                story.append(PageBreak())
            story.append(Paragraph(title, styles["Section"]))
        elif node.name == "h3":
            flush_figure()
            story.append(Paragraph(inline_markup(node), styles["Subsection"]))
        elif node.name == "p":
            # A paragraph that contains only an image is a figure, not text.
            images = node.find_all("img")
            if images and not node.get_text(strip=True):
                for img in images:
                    src = img.get("src", "")
                    alt = img.get("alt", "")
                    pending_figure.append(image_flowable(src, alt))
                    placed.append(src)
                continue

            text = inline_markup(node).strip()
            if not text:
                continue

            # A paragraph that is only display math is centred, not justified.
            raw = node.get_text().strip()
            if raw.startswith("$$") and raw.endswith("$$") and len(raw) > 4:
                story.append(Paragraph(latex_to_rich(raw[2:-2].strip()), styles["DisplayMath"]))
                continue

            if text.startswith("<b>Figure") or text.startswith("<b>Table"):
                # Caption: bind it to the figure that came before it.
                style = styles["Caption"] if text.startswith("<b>Figure") else styles["TableCaption"]
                pending_figure.append(Paragraph(text, style))
                flush_figure()
                continue

            if text.startswith("<b>Manuscript draft") or text.startswith("<b>Scope"):
                story.append(Paragraph(text, styles["DraftLine"]))
                continue

            if references:
                story.append(Paragraph(text, styles["Reference"]))
            else:
                story.append(Paragraph(text, styles["Body"]))
        elif node.name == "img":
            flush_figure()
            src = node.get("src", "")
            story.append(image_flowable(src, node.get("alt", "")))
            placed.append(src)
            story.append(Spacer(1, 3))
        elif node.name == "blockquote":
            flush_figure()
            for para in node.find_all("p"):
                story.append(Paragraph(inline_markup(para).strip(), styles["Quote"]))
        elif node.name == "table":
            flush_figure()
            story.append(table_flowable(node, styles))
            story.append(Spacer(1, 7))
        elif node.name in ("ul", "ol"):
            flush_figure()
            story.append(list_flowable(node, styles, references=references))
        elif node.name == "hr":
            flush_figure()
            story.append(Spacer(1, 5))

    flush_figure()
    return story, placed


def page_decorator(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(HAIRLINE)
    canvas.setLineWidth(0.4)
    canvas.line(MARGIN, PAGE_HEIGHT - 12 * mm, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 12 * mm)
    canvas.setFont("Arial", 7.2)
    canvas.setFillColor(INK_MUTED)
    canvas.drawString(MARGIN, PAGE_HEIGHT - 9.5 * mm, "JengaLab — Measurement-Validity Audit of Contact-Rich Simulation")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 9 * mm, f"{doc.page}")
    canvas.restoreState()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--report", action="store_true", help="print the embedded-image report")
    args = parser.parse_args()

    register_fonts()
    text = args.source.read_text(encoding="utf-8")
    soup = BeautifulSoup(
        markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"]),
        "html.parser",
    )
    styles = make_styles()

    doc = BaseDocTemplate(
        str(args.output),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="What Does a Friction Probe Identify? A Measurement-Validity Audit of Contact-Rich Simulation",
        author="JengaLab",
        subject="Measurement-validity audit of friction probes in contact-rich simulation",
    )
    frame = Frame(MARGIN, 16 * mm, CONTENT_WIDTH, PAGE_HEIGHT - 32 * mm, id="normal")
    doc.addPageTemplates([PageTemplate(id="paper", frames=frame, onPage=page_decorator)])

    story, placed = build_story(soup, styles)
    doc.build(story)

    print(f"wrote {args.output}")
    if args.report or True:
        print(f"images placed in the story: {len(placed)}")
        for src in placed:
            print(f"  - {src}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
