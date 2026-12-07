"""Figure 4 -- simulation environment, target block, probe action and contact neighbourhood.

Geometry is drawn to scale from ``configs/physics_default.yaml``
(blocks 75 x 25 x 15 mm, 18 layers of three, 0.1 mm layer gap, 0.2 mm in-layer
gap) and from the recorded action metadata in
``results/phase4_contact_trace_audit.jsonl``.

Panel (a) uses an oblique projection of the top two layers rather than a flat
elevation, because a flat elevation collapses one of the two alternating block
orientations into a single band and would misattribute the anchor block.

Panel (c) is a **real MuJoCo render** of the settled initial state, produced by
``capture_mujoco_tower.py`` from the repository's own environment.  It is the
only rendered simulation frame in this figure set; if the PNG is missing the
panel falls back to a dashed placeholder carrying the required camera view.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon, Rectangle

from jengalab_figstyle import (
    AMBER,
    BLUE,
    DATA_DIR,
    FIGURE_DIR,
    GREEN,
    HAIRLINE,
    INK,
    INK_MUTED,
    TINT_AMBER,
    TINT_BLUE,
    TINT_GREEN,
    TINT_GREY,
    apply_style,
    arrow,
    blank_canvas,
    box,
    dashed_frame,
    export,
    label,
    line,
    tidy,
)

W, H = 172.0, 126.0

BLOCK_L, BLOCK_W, BLOCK_H = 75.0, 25.0, 15.0
LAYER_GAP, IN_LAYER_GAP = 0.1, 0.2
PITCH_W = BLOCK_W + IN_LAYER_GAP

TARGET_BLOCK, ANCHOR_BLOCK = 51, 48

# ---- oblique projection of the top two layers --------------------------------
OBL_X0, OBL_Y0 = 47.0, 52.0
OBL_SCALE = 0.46
OBL_KX, OBL_KY = 0.52, 0.34

# ---- full-tower silhouette ---------------------------------------------------
SIL_X0, SIL_Y0 = 5.0, 52.0
SIL_SCALE = 0.125

# ---- top view ----------------------------------------------------------------
TOP_X0, TOP_Y0 = 80.0, 52.0
TOP_SCALE = 0.55

# ---- screenshot slot ---------------------------------------------------------
SHOT_X0, SHOT_Y0, SHOT_W, SHOT_H = 126.0, 48.0, 43.0, 60.0
#: Real MuJoCo render, written by capture_mujoco_tower.py.
SHOT_PATH = FIGURE_DIR / "mujoco_tower.png"

# ---- ramp panel --------------------------------------------------------------
RAMP_BOX = (3.0, 3.6, W - 6.0, 29.0)


def project(x, y, z):
    """Cabinet-style oblique projection, in millimetres on the canvas."""
    return (
        OBL_X0 + (x + OBL_KX * y) * OBL_SCALE,
        OBL_Y0 + (z + OBL_KY * y) * OBL_SCALE,
    )


def block_faces(cx, cy, cz, hx, hy, hz):
    """Return the three visible faces of an axis-aligned box as polygons."""
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    front = [project(x0, y0, z0), project(x1, y0, z0), project(x1, y0, z1), project(x0, y0, z1)]
    top = [project(x0, y0, z1), project(x1, y0, z1), project(x1, y1, z1), project(x0, y1, z1)]
    right = [project(x1, y0, z0), project(x1, y1, z0), project(x1, y1, z1), project(x1, y0, z1)]
    return front, top, right


def draw_oblique(ax) -> None:
    z16 = BLOCK_H / 2
    z17 = BLOCK_H / 2 + BLOCK_H + LAYER_GAP

    # draw order: layer 16 first (beneath), then layer 17, back to front in y
    blocks = []
    for slot, block in enumerate((48, 49, 50)):
        blocks.append((block, 0.0, (slot - 1) * PITCH_W, z16, BLOCK_L / 2, BLOCK_W / 2, BLOCK_H / 2))
    for slot, block in enumerate((51, 52, 53)):
        blocks.append((block, (slot - 1) * PITCH_W, 0.0, z17, BLOCK_W / 2, BLOCK_L / 2, BLOCK_H / 2))
    blocks.sort(key=lambda item: (item[3], item[2]))

    for block, cx, cy, cz, hx, hy, hz in blocks:
        if block == TARGET_BLOCK:
            base, edge, lw = TINT_BLUE, BLUE, 1.0
        elif block == ANCHOR_BLOCK:
            base, edge, lw = TINT_GREEN, GREEN, 1.0
        else:
            base, edge, lw = TINT_GREY, HAIRLINE, 0.6
        front, top, right = block_faces(cx, cy, cz, hx, hy, hz)
        for face, shade in ((right, 0.88), (front, 0.95), (top, 1.0)):
            polygon = Polygon(face, closed=True, facecolor=base, edgecolor=edge, linewidth=lw, zorder=3)
            polygon.set_alpha(1.0)
            ax.add_patch(polygon)
            if shade < 1.0:
                polygon.set_facecolor(_shade(base, shade))

    # block identifiers: only the target and the anchor, to avoid clutter
    x, y = project(-BLOCK_L / 2 - 2.5, -1 * PITCH_W, z16)
    label(ax, x, y, "48", size=6.0, color=GREEN, weight="bold", ha="right")
    x, y = project(-PITCH_W, -BLOCK_L / 2 - 2.5, z17 - BLOCK_H / 2)
    label(ax, x, y, "51", size=6.0, color=BLUE, weight="bold", ha="center", va="top")

    # probe force arrow along the target's long axis (y)
    x_start, y_start = project(-PITCH_W, -BLOCK_L / 2 - 14.0, z17)
    x_end, y_end = project(-PITCH_W, -BLOCK_L / 2 - 1.5, z17)
    arrow(ax, (x_start, y_start), (x_end, y_end), color=BLUE, lw=1.4, mutation=8.0, zorder=6)
    label(
        ax,
        x_start - 1.4,
        y_start + 5.0,
        "probe force",
        size=5.5,
        color=BLUE,
        ha="center",
        va="bottom",
        weight="bold",
        rotation=90,
    )

    # layer braces
    x_l, y_l = project(-BLOCK_L / 2 - 12.0, -BLOCK_L / 2, z16)
    x_u, y_u = project(-BLOCK_L / 2 - 12.0, -BLOCK_L / 2, z17 + BLOCK_H / 2)
    line(ax, (x_l, y_l), (x_u, y_u), color=INK_MUTED, lw=0.5)
    label(ax, x_l - 1.2, (y_l + y_u) / 2, "layer 16\nlayer 17", size=5.4, color=INK_MUTED, ha="right")


def _shade(hex_color: str, factor: float) -> str:
    value = hex_color.lstrip("#")
    channels = [int(value[i : i + 2], 16) for i in (0, 2, 4)]
    shaded = [max(0, min(255, int(channel * factor))) for channel in channels]
    return "#" + "".join(f"{channel:02X}" for channel in shaded)


def draw_silhouette(ax) -> None:
    """Small full-tower silhouette showing where the detailed layers sit."""
    width = BLOCK_L * SIL_SCALE
    layer_h = BLOCK_H * SIL_SCALE
    for layer in range(18):
        y = SIL_Y0 + layer * (BLOCK_H + LAYER_GAP) * SIL_SCALE
        top = layer >= 16
        face = TINT_BLUE if layer == 17 else (TINT_GREEN if layer == 16 else TINT_GREY)
        edge = BLUE if layer == 17 else (GREEN if layer == 16 else HAIRLINE)
        box(ax, SIL_X0, y, width, layer_h, facecolor=face, edgecolor=edge, lw=0.5 if top else 0.3, radius=0.15, zorder=3)
    top_y = SIL_Y0 + 18 * (BLOCK_H + LAYER_GAP) * SIL_SCALE
    label(ax, SIL_X0 + width / 2, top_y + 3.0, "54 blocks", size=5.5, color=INK_MUTED)
    label(ax, SIL_X0 + width / 2, SIL_Y0 - 3.0, "18 layers", size=5.5, color=INK_MUTED)
    # bracket marking the two detailed layers
    y16 = SIL_Y0 + 16 * (BLOCK_H + LAYER_GAP) * SIL_SCALE
    y17 = SIL_Y0 + 18 * (BLOCK_H + LAYER_GAP) * SIL_SCALE
    bx = SIL_X0 + width + 1.4
    line(ax, (bx, y16), (bx + 1.6, y16), color=INK_MUTED, lw=0.5)
    line(ax, (bx + 1.6, y16), (bx + 1.6, y17), color=INK_MUTED, lw=0.5)
    line(ax, (bx, y17), (bx + 1.6, y17), color=INK_MUTED, lw=0.5)
    label(ax, bx + 2.8, (y16 + y17) / 2, "layers 16-17\nshown in detail", size=5.2, color=INK_MUTED, ha="left")


def draw_top_view(ax) -> None:
    """Top view of layer 17 over layer 16, with the contact patches of block 51."""
    cx = TOP_X0 + 37.7 * TOP_SCALE
    cy = TOP_Y0 + 37.7 * TOP_SCALE

    def rect(centre_x, centre_y, w_mm, h_mm):
        return (
            cx + (centre_x - w_mm / 2) * TOP_SCALE,
            cy + (centre_y - h_mm / 2) * TOP_SCALE,
            w_mm * TOP_SCALE,
            h_mm * TOP_SCALE,
        )

    for slot, block in enumerate((48, 49, 50)):
        x, y, w, h = rect(0.0, (slot - 1) * PITCH_W, BLOCK_L, BLOCK_W)
        if block == ANCHOR_BLOCK:
            face, edge, lw = TINT_GREEN, GREEN, 0.9
        else:
            face, edge, lw = "#FFFFFF", HAIRLINE, 0.6
        box(ax, x, y, w, h, facecolor=face, edgecolor=edge, lw=lw, radius=0.35, zorder=2, linestyle=(0, (2.2, 1.4)))

    for slot, block in enumerate((51, 52, 53)):
        x, y, w, h = rect((slot - 1) * PITCH_W, 0.0, BLOCK_W, BLOCK_L)
        if block == TARGET_BLOCK:
            face, edge, lw = TINT_BLUE, BLUE, 1.0
        else:
            face, edge, lw = TINT_GREY, HAIRLINE, 0.6
        box(ax, x, y, w, h, facecolor=face, edgecolor=edge, lw=lw, radius=0.35, zorder=4)

    for slot in range(3):
        x, y, w, h = rect(-PITCH_W, (slot - 1) * PITCH_W, BLOCK_W, BLOCK_W)
        box(ax, x, y, w, h, facecolor=TINT_AMBER, edgecolor=AMBER, lw=0.6, radius=0.3, zorder=5, alpha=0.9)

    x, y, w, h = rect(-0.5 * PITCH_W, 0.0, 1.0, BLOCK_L)
    box(ax, x, y, w, h, facecolor=TINT_AMBER, edgecolor=AMBER, lw=0.6, radius=0.2, zorder=5, alpha=0.9)

    axis_x = cx - PITCH_W * TOP_SCALE
    arrow(ax, (axis_x, cy - 31 * TOP_SCALE), (axis_x, cy - 9 * TOP_SCALE), color=BLUE, lw=1.4, mutation=8.0, zorder=7)

    label(ax, cx - PITCH_W * TOP_SCALE, cy + 31 * TOP_SCALE, "51", size=6.0, weight="bold", color=BLUE)
    label(ax, cx, cy + 31 * TOP_SCALE, "52", size=5.8, color=INK_MUTED)
    label(ax, cx + PITCH_W * TOP_SCALE, cy + 31 * TOP_SCALE, "53", size=5.8, color=INK_MUTED)
    label(ax, cx - 33 * TOP_SCALE, cy - PITCH_W * TOP_SCALE, "48", size=6.0, weight="bold", color=GREEN, ha="right")
    label(ax, cx - 33 * TOP_SCALE, cy, "49", size=5.8, color=INK_MUTED, ha="right")
    label(ax, cx - 33 * TOP_SCALE, cy + PITCH_W * TOP_SCALE, "50", size=5.8, color=INK_MUTED, ha="right")

    label(ax, cx, cy + 40 * TOP_SCALE, "layer 17 solid, layer 16 dashed", size=5.6, color=INK_MUTED)
    label(ax, cx, cy - 40 * TOP_SCALE, "amber: contact patches of block 51", size=5.6, color=AMBER)


def draw_screenshot_slot(fig, ax) -> None:
    """Place the real MuJoCo render of the settled initial state in panel (c).

    ``mujoco_tower.png`` is produced by ``capture_mujoco_tower.py`` from the
    repository's own environment. If the file is absent the slot falls back to
    the dashed placeholder, so the figure still builds.
    """
    if not SHOT_PATH.exists():
        dashed_frame(ax, SHOT_X0, SHOT_Y0, SHOT_W, SHOT_H)
        label(
            ax,
            SHOT_X0 + SHOT_W / 2,
            SHOT_Y0 + SHOT_H - 8.0,
            "Reserved for a real\nMuJoCo screenshot",
            size=6.6,
            weight="bold",
            color=INK,
        )
        label(
            ax,
            SHOT_X0 + SHOT_W / 2,
            SHOT_Y0 + SHOT_H / 2 - 4.0,
            "Required view\n\n"
            "elevated 3/4 view of the\n"
            "54-block tower;\n"
            "target 51 and layer-16\n"
            "anchor 48 both visible.\n\n"
            "figures/mujoco_tower.png",
            size=5.6,
            color=INK_MUTED,
        )
        return

    ax_img = fig.add_axes(
        [SHOT_X0 / W, SHOT_Y0 / H, SHOT_W / W, SHOT_H / H]
    )
    ax_img.imshow(plt.imread(SHOT_PATH))
    ax_img.set_axis_off()
    ax_img.set_zorder(2)
    # hairline frame, drawn on the canvas so it stays a vector object
    ax.add_patch(
        Rectangle(
            (SHOT_X0, SHOT_Y0),
            SHOT_W,
            SHOT_H,
            fill=False,
            edgecolor=INK,
            linewidth=0.6,
            zorder=6,
        )
    )
    label(
        ax,
        SHOT_X0 + SHOT_W / 2,
        SHOT_Y0 - 2.6,
        "target 51 blue, anchor 48 green",
        size=5.3,
        color=INK_MUTED,
    )


def draw_ramp(fig, ax_canvas) -> None:
    actions = pd.read_csv(DATA_DIR / "fig02_probe_actions.csv")
    peak = float(actions["peak_force_n"].iloc[0])
    nominal = float(actions["nominal_duration_s"].iloc[0])
    realised = actions["realised_duration_s"].to_numpy()

    box(ax_canvas, *RAMP_BOX, facecolor="#FFFFFF", edgecolor=INK, lw=0.7, radius=1.6)

    ax = fig.add_axes([22.0 / W, 12.5 / H, 141.0 / W, 16.0 / H])
    t = np.linspace(0.0, nominal, 200)
    force = peak * t / nominal
    ax.fill_between(t, 0, force, color=TINT_BLUE, zorder=2)
    ax.plot(t, force, color=BLUE, linewidth=1.4, zorder=4)
    ax.axvspan(realised.min(), realised.max(), color=TINT_AMBER, alpha=0.85, zorder=1)

    ax.annotate(
        f"probe stops when the target reaches its 10 mm cap\n"
        f"(recorded {realised.min():.3f}-{realised.max():.3f} s, n = {len(realised)} probes)",
        xy=(realised.min(), peak * 0.95),
        xytext=(0.026, peak * 0.95),
        fontsize=5.8,
        color=INK_MUTED,
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-", color=INK_MUTED, linewidth=0.5, shrinkA=2, shrinkB=2),
    )
    ax.text(
        nominal * 0.995,
        peak * 0.30,
        f"linear ramp to {peak:.2f} N over {nominal:.2f} s",
        fontsize=6.1,
        color=INK,
        ha="right",
        va="center",
    )

    ax.set_xlim(0, nominal)
    ax.set_ylim(0, peak * 1.18)
    ax.set_xlabel("time since probe start (s)", fontsize=6.6, color=INK, labelpad=1.2)
    ax.set_ylabel("applied force (N)", fontsize=6.6, color=INK, labelpad=1.8)
    ax.set_xticks([0.0, 0.15, 0.30, 0.45])
    ax.set_yticks([0.0, 0.11, 0.22])
    tidy(ax, grid_axis="y")


def draw_legend(ax) -> None:
    entries = [
        (TINT_BLUE, BLUE, "target block 51"),
        (TINT_GREEN, GREEN, "anchor block 48"),
        (TINT_AMBER, AMBER, "contact patches of 51"),
        (TINT_GREY, HAIRLINE, "other blocks"),
    ]
    x = 6.0
    y = 41.0
    for face, edge, text in entries:
        box(ax, x, y, 2.8, 2.8, facecolor=face, edgecolor=edge, lw=0.7, radius=0.35)
        label(ax, x + 3.8, y + 1.4, text, size=5.8, color=INK, ha="left")
        x += 6.2 + len(text) * 1.30


def build():
    apply_style()
    fig, ax = blank_canvas(W, H)

    draw_silhouette(ax)
    draw_oblique(ax)
    draw_top_view(ax)
    draw_screenshot_slot(fig, ax)
    draw_legend(ax)
    draw_ramp(fig, ax)

    for letter, x, y in (("a", 3.0, 119.5), ("b", 76.0, 119.5), ("c", 122.0, 119.5), ("d", 3.0, 36.6)):
        label(ax, x, y, f"({letter})", size=8.0, weight="bold", color=INK, ha="left")

    label(ax, 9.6, 119.5, "Tower, target and probe", size=7.4, weight="bold", color=INK, ha="left")
    label(ax, 82.6, 119.5, "Contact neighbourhood", size=7.4, weight="bold", color=INK, ha="left")
    label(ax, 128.6, 119.5, "Real simulation view", size=7.4, weight="bold", color=INK, ha="left")
    label(ax, 9.6, 36.6, "Probe action", size=7.4, weight="bold", color=INK, ha="left")

    return export(fig, "fig04_simulation_environment")


if __name__ == "__main__":
    for path in build():
        print(path.name)
