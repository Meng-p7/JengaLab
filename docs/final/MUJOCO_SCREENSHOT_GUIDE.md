# MuJoCo screenshot guide

The manuscript reserves **exactly one** slot for a real MuJoCo screenshot:
**Figure 2, panel (c)**.

No generated, simulated or AI-produced imagery is used anywhere in this figure
set. The slot is currently rendered as an empty dashed frame carrying the
required camera specification, so the figure is complete and readable without
it. Supplying the screenshot replaces that frame.

---

## What to capture

| Item | Requirement |
|---|---|
| Subject | The full 54-block Jenga tower from `jengalab/simulation.py`, in its settled initial state |
| Blocks visible | All 18 layers; the two top layers (16 and 17) must be clearly resolved |
| Target block | Block **51** (top layer, slot 0) — highlight it if the viewer allows a colour override |
| Anchor block | Block **48** (layer 16, slot 0) — must be visible, not hidden behind layer 17 |
| Probe | If the run includes the probe, show the applied force arrow along block 51's long axis |
| Camera | Elevated three-quarter view, roughly 30–40° above horizontal, azimuth about 35–45° off the tower's long axis, so both the top face of layer 17 and the side faces of layers 16–17 are visible |
| Framing | Tower fills about 80 % of the frame height; leave a small margin so no block is cropped |
| Lighting | Default viewer lighting; no post-processing, no colour grading, no sharpening |
| Background | Default viewer background; do not replace it with a gradient or a studio backdrop |

## What not to do

- Do **not** composite annotations, arrows, scale bars or labels into the image.
  The figure already carries those as editable vector objects.
- Do **not** upscale, denoise, sharpen or resample the screenshot.
- Do **not** capture a mid-collapse or mid-extraction frame and present it as the
  initial state. The figure caption describes the settled initial configuration.
- Do **not** use a different tower geometry, mass or friction setting. The figure
  states 75 × 25 × 15 mm blocks, 18 layers of three, 20 g each.

## File to produce

```text
docs/final/figures/mujoco_tower.png
```

- PNG, RGB, no alpha channel
- At least 1600 px on the long edge (the manuscript column is 174 mm wide, so
  1600 px gives about 233 dpi at print width; 2400 px or more is better)
- sRGB

## How it is picked up

`docs/final/render_paper_pdf.py` resolves the image path from the Markdown
source. Figure 2 panel (c) is currently a placeholder drawn by
`docs/final/figures/src/fig02_simulation_environment.py`.

Two ways to install the screenshot:

1. **Keep the schematic panel.** Leave Figure 2 as it is. The dashed frame
   documents the intended view and the manuscript remains internally consistent.
   This is the safe default.
2. **Replace the panel.** Drop the PNG at the path above, then in
   `fig02_simulation_environment.py` replace the body of `draw_screenshot_slot`
   with an image placement at the same rectangle
   (`SHOT_X0, SHOT_Y0, SHOT_W, SHOT_H` = 126, 48, 43, 60 mm), rebuild with
   `build_all_figures.py`, and re-render the PDF.

If you choose option 2, also update the Figure 2 caption in `paper.md` to say
that panel (c) is a MuJoCo viewer screenshot of the settled initial state, and
record the capture date and viewer version in `CHANGES.md`.

## Other figures

No other figure needs a screenshot. Figures 3, 5, 9 and 10 use real recorded
contact traces and analysis tables, not rendered simulation frames. Figure 4 is
a vector pipeline diagram. Figures 6, 7, 8, 11 and 12 are pure data plots.
