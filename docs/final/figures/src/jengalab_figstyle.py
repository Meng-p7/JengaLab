"""Shared visual language for the JengaLab final-manuscript figure set.

Every figure in ``docs/final/figures`` imports this module so that palette,
typography, line weights, panel lettering and export behaviour are identical
across the whole manuscript.

Design authority
----------------
* K-Dense AI Scientific Visualization -- honest encoding, named uncertainty,
  redundant colour encoding, labelled log axes, explicit export.
* Academic Diagram Skill -- restrained colour (one hue per role), concise
  labels, arrows anchored on real object boundaries, shared geometry
  parameters, mandatory render/inspect/revise loop.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------

SRC_DIR = Path(__file__).resolve().parent
FIGURE_DIR = SRC_DIR.parent
DATA_DIR = FIGURE_DIR / "data"
REPO_ROOT = FIGURE_DIR.parents[2]

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

INK = "#1B2A38"
INK_MUTED = "#5A6B7C"
HAIRLINE = "#C9D3DD"
PANEL_FILL = "#F5F7F9"
PAPER = "#FFFFFF"

BLUE = "#0072B2"
GREEN = "#009E73"
VERMILLION = "#D55E00"
AMBER = "#E69F00"
PURPLE = "#CC79A7"

TINT_BLUE = "#E4EEF6"
TINT_GREEN = "#DDF0E8"
TINT_VERMILLION = "#FAE7DC"
TINT_AMBER = "#FBF0DC"
TINT_PURPLE = "#F4E4EE"
TINT_GREY = "#EEF1F4"

#: Mixing-rule roles.  Used by Figures 3, 6 and 7.
RULE_COLOR = {"max": BLUE, "geometric": GREEN, "min": VERMILLION}
RULE_LABEL = {"max": "max", "geometric": "geometric", "min": "min"}

#: Temporal-aggregator roles.  Used by Figure 11 (and the summary in Figure 5c).
AGG_COLOR = {
    "max": BLUE,
    "q95": GREEN,
    "top3_mean": AMBER,
    "top5_median": PURPLE,
    "stable5_max": VERMILLION,
}
AGG_LABEL = {
    "max": "max",
    "q95": "q95",
    "top3_mean": "top-3 mean",
    "top5_median": "top-5 median",
    "stable5_max": "stable5-max",
}
AGG_MARKER = {"max": "o", "q95": "s", "top3_mean": "^", "top5_median": "D", "stable5_max": "v"}
AGG_STYLE = {"max": "-", "q95": "-", "top3_mean": "--", "top5_median": "-.", "stable5_max": ":"}

#: Online-detector roles.  Used by Figure 10 (and the summary in Figure 5d).
DET_COLOR = {"speed": BLUE, "stable5": AMBER, "stable10": PURPLE, "plateau5": GREEN}
DET_LABEL = {
    "speed": "slip speed",
    "stable5": "stable5",
    "stable10": "stable10",
    "plateau5": "plateau5",
}

#: Semantic verdict colours for the framework / decision figures.
VERDICT_SUPPORTED = GREEN
VERDICT_REJECTED = VERMILLION
VERDICT_UNRESOLVED = INK_MUTED
VERDICT_PARTIAL = AMBER

# --------------------------------------------------------------------------
# Typography and geometry
# --------------------------------------------------------------------------

FONT_FAMILY = "Arial"

#: Target print width of a full-width manuscript figure, millimetres.
FULL_WIDTH_MM = 170.0
MM_PER_INCH = 25.4

PT_PANEL_LETTER = 8.0
PT_PANEL_TITLE = 8.0
PT_AXIS_LABEL = 7.5
PT_TICK = 7.0
PT_ANNOT = 6.5
PT_LEGEND = 7.0

LW_AXIS = 0.6
LW_DATA = 1.2
LW_CONNECTOR = 0.8
LW_HAIRLINE = 0.5

MS_DATA = 3.6
MS_SMALL = 2.6


def mm(value: float) -> float:
    """Convert millimetres to inches for ``figsize``."""
    return value / MM_PER_INCH


def apply_style() -> None:
    """Install the manuscript-wide Matplotlib style."""
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "figure.facecolor": PAPER,
            "figure.edgecolor": PAPER,
            "savefig.facecolor": PAPER,
            "savefig.edgecolor": PAPER,
            "savefig.transparent": False,
            "font.family": "sans-serif",
            "font.sans-serif": [FONT_FAMILY, "Helvetica", "DejaVu Sans"],
            "font.size": PT_TICK,
            "mathtext.fontset": "dejavusans",
            "axes.linewidth": LW_AXIS,
            "axes.labelsize": PT_AXIS_LABEL,
            "axes.labelcolor": INK,
            "axes.titlesize": PT_PANEL_TITLE,
            "axes.titlecolor": INK,
            "axes.edgecolor": INK,
            "axes.axisbelow": True,
            "axes.grid": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.unicode_minus": True,
            "xtick.labelsize": PT_TICK,
            "ytick.labelsize": PT_TICK,
            "xtick.color": INK_MUTED,
            "ytick.color": INK_MUTED,
            "xtick.major.size": 2.6,
            "ytick.major.size": 2.6,
            "xtick.major.width": LW_AXIS,
            "ytick.major.width": LW_AXIS,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "lines.linewidth": LW_DATA,
            "lines.markersize": MS_DATA,
            "lines.markeredgewidth": 0.5,
            "lines.solid_capstyle": "round",
            "legend.fontsize": PT_LEGEND,
            "legend.frameon": False,
            "legend.handlelength": 1.6,
            "legend.handletextpad": 0.5,
            "legend.borderaxespad": 0.3,
            "legend.labelcolor": INK,
            "grid.color": HAIRLINE,
            "grid.linewidth": LW_HAIRLINE,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "svg.hashsalt": "jengalab-final",
        }
    )


# --------------------------------------------------------------------------
# Panel helpers
# --------------------------------------------------------------------------

def panel_letter(ax, letter: str, dx: float = -0.085, dy: float = 1.045) -> None:
    """Draw a bold panel letter just outside the top-left corner of ``ax``."""
    ax.text(
        dx,
        dy,
        f"({letter})",
        transform=ax.transAxes,
        fontsize=PT_PANEL_LETTER,
        fontweight="bold",
        color=INK,
        ha="left",
        va="bottom",
    )


def panel_title(ax, text: str, pad: float = 4.0) -> None:
    """Draw a panel title in the manuscript style."""
    ax.set_title(text, fontsize=PT_PANEL_TITLE, color=INK, pad=pad, loc="left")


def tidy(ax, grid_axis: str | None = "y") -> None:
    """Apply the standard axis treatment: hairline grid, ink spines."""
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, color=HAIRLINE, linewidth=LW_HAIRLINE, zorder=0)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK)
        ax.spines[side].set_linewidth(LW_AXIS)
    ax.tick_params(length=2.6, width=LW_AXIS, colors=INK_MUTED, labelcolor=INK_MUTED)


def annotate(ax, x, y, text, *, dx=0.0, dy=0.0, ha="left", va="center", color=INK_MUTED, size=PT_ANNOT, weight="normal"):
    """Place a small annotation in data coordinates with a fixed offset in points."""
    ax.annotate(
        text,
        xy=(x, y),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=size,
        color=color,
        ha=ha,
        va=va,
        fontweight=weight,
        annotation_clip=False,
    )


def hairline(ax, orientation: str = "h", value: float = 0.0, *, color=HAIRLINE, lw=LW_HAIRLINE, ls="-", zorder=1):
    """Draw a reference line across the full axis extent."""
    if orientation == "h":
        ax.axhline(value, color=color, linewidth=lw, linestyle=ls, zorder=zorder)
    else:
        ax.axvline(value, color=color, linewidth=lw, linestyle=ls, zorder=zorder)


def threshold(ax, value: float, label: str, *, orientation: str = "h", color=INK_MUTED, side: str = "right"):
    """Draw a labelled criterion line (used for the preregistered 95 % level)."""
    if orientation == "h":
        ax.axhline(value, color=color, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
        x = 0.985 if side == "right" else 0.015
        ha = "right" if side == "right" else "left"
        ax.text(
            x,
            value,
            f" {label}",
            transform=ax.get_yaxis_transform(),
            fontsize=PT_ANNOT,
            color=color,
            ha=ha,
            va="bottom",
        )
    else:
        ax.axvline(value, color=color, linewidth=0.8, linestyle=(0, (4, 2.5)), zorder=2)
        y = 0.985 if side == "top" else 0.015
        va = "top" if side == "top" else "bottom"
        ax.text(
            value,
            y,
            f"{label} ",
            transform=ax.get_xaxis_transform(),
            fontsize=PT_ANNOT,
            color=color,
            ha="right",
            va=va,
            rotation=90,
        )


def style_legend(ax, **kwargs):
    """Create a legend with the manuscript defaults."""
    defaults = dict(
        loc="best",
        frameon=False,
        fontsize=PT_LEGEND,
        handlelength=1.8,
        borderaxespad=0.2,
        labelspacing=0.32,
    )
    defaults.update(kwargs)
    return ax.legend(**defaults)


# --------------------------------------------------------------------------
# Vector-diagram primitives (concept figures)
# --------------------------------------------------------------------------

def blank_canvas(fig_width_mm: float, fig_height_mm: float):
    """Return ``(fig, ax)`` with a unit-less canvas in millimetre coordinates.

    The axes span ``0..fig_width_mm`` horizontally and ``0..fig_height_mm``
    vertically, so every diagram element can be positioned in physical
    millimetres.  This keeps spacing, alignment and margins explicit.
    """
    fig = plt.figure(figsize=(mm(fig_width_mm), mm(fig_height_mm)))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, fig_width_mm)
    ax.set_ylim(0, fig_height_mm)
    ax.set_axis_off()
    ax.set_aspect("equal", adjustable="box")
    return fig, ax


def box(ax, x, y, w, h, *, facecolor=PANEL_FILL, edgecolor=INK, lw=0.7, radius=1.6, alpha=1.0, zorder=2, linestyle="-"):
    """Draw a rounded module box with its lower-left corner at ``(x, y)`` mm."""
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder,
        linestyle=linestyle,
        mutation_aspect=1.0,
    )
    ax.add_patch(patch)
    return patch


def label(ax, x, y, text, *, size=PT_ANNOT, color=INK, weight="normal", ha="center", va="center", zorder=4, rotation=0):
    """Place a text label at millimetre coordinates."""
    return ax.text(
        x,
        y,
        text,
        fontsize=size,
        color=color,
        fontweight=weight,
        ha=ha,
        va=va,
        zorder=zorder,
        rotation=rotation,
        linespacing=1.35,
    )


def arrow(ax, start, end, *, color=INK, lw=LW_CONNECTOR, style="-|>", mutation=6.0, zorder=3, linestyle="-", shrink_a=0.0, shrink_b=0.0, connectionstyle="arc3,rad=0"):
    """Draw a connector arrow between two millimetre points."""
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle=style,
        mutation_scale=mutation,
        color=color,
        linewidth=lw,
        zorder=zorder,
        linestyle=linestyle,
        shrinkA=shrink_a,
        shrinkB=shrink_b,
        connectionstyle=connectionstyle,
        joinstyle="miter",
    )
    ax.add_patch(patch)
    return patch


def line(ax, start, end, *, color=HAIRLINE, lw=LW_HAIRLINE, zorder=1, linestyle="-", capstyle="butt"):
    """Draw a plain straight connector."""
    ax.plot(
        [start[0], end[0]],
        [start[1], end[1]],
        color=color,
        linewidth=lw,
        zorder=zorder,
        linestyle=linestyle,
        solid_capstyle=capstyle,
    )


def chip(ax, x, y, w, h, text, *, facecolor, edgecolor, textcolor=INK, size=PT_ANNOT, weight="bold", radius=1.2, zorder=3):
    """Draw a small pill-shaped verdict chip with centred text."""
    box(ax, x, y, w, h, facecolor=facecolor, edgecolor=edgecolor, lw=0.6, radius=radius, zorder=zorder)
    label(ax, x + w / 2, y + h / 2, text, size=size, color=textcolor, weight=weight, zorder=zorder + 1)


def dashed_frame(ax, x, y, w, h, *, color=INK_MUTED, lw=0.8, radius=1.6, zorder=2):
    """Draw a dashed placeholder frame (used for the reserved MuJoCo screenshot)."""
    return box(ax, x, y, w, h, facecolor="#FBFCFD", edgecolor=color, lw=lw, radius=radius, zorder=zorder, linestyle=(0, (3.2, 2.0)))


def hairline_h(ax, y, x0, x1, *, color=HAIRLINE, lw=LW_HAIRLINE, zorder=1, linestyle="-"):
    line(ax, (x0, y), (x1, y), color=color, lw=lw, zorder=zorder, linestyle=linestyle)


def hairline_v(ax, x, y0, y1, *, color=HAIRLINE, lw=LW_HAIRLINE, zorder=1, linestyle="-"):
    line(ax, (x, y0), (x, y1), color=color, lw=lw, zorder=zorder, linestyle=linestyle)


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------

def export(fig, stem: str, *, dpi: int = 300) -> list[Path]:
    """Write ``<stem>.svg``, ``<stem>.pdf`` and ``<stem>.png`` into ``figures/``.

    SVG keeps text as text (``svg.fonttype='none'``) so the figure stays
    editable; PDF embeds Type 42 TrueType fonts; PNG is the raster the
    manuscript renderer consumes.
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for suffix in ("svg", "pdf", "png"):
        path = FIGURE_DIR / f"{stem}.{suffix}"
        fig.savefig(path, format=suffix, dpi=dpi, facecolor=PAPER, edgecolor=PAPER)
        written.append(path)
    plt.close(fig)
    return written


def figure_note(lines: list[str]) -> str:
    """Format a provenance footer (used in the change notes, not drawn in the figure)."""
    return "\n".join(lines)
