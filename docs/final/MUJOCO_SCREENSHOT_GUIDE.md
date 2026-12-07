# MuJoCo screenshot slot — now filled

**Status: filled on 2026-12-07.** Figure 4, panel (c) now carries a real MuJoCo
render of the settled initial state. Nothing in this figure set is generated,
simulated-for-display or AI-produced imagery: the panel is the simulator's own
render of the repository's own model.

| Item | Value |
|---|---|
| Panel | Figure 4, panel (c) |
| Installed file | `docs/final/figures/mujoco_tower.png` |
| Untinted alternative | `docs/final/figures/mujoco_tower_plain.png` |
| Produced by | `docs/final/figures/src/capture_mujoco_tower.py` |
| Rendered with | MuJoCo 4.1.0 offscreen renderer, 1720 x 2400 px, RGB |
| Captured from | `jengalab.simulation.JengaEnvironment`, seed 0, settled 1.0 s |

## What was captured

| Item | Requirement | Actual |
|---|---|---|
| Subject | 54-block tower from `jengalab/simulation.py`, settled initial state | same |
| Blocks visible | all 18 layers; layers 16 and 17 clearly resolved | yes |
| Target block | 51 (top layer, slot 0) highlighted | tinted blue |
| Anchor block | 48 (layer 16, slot 0) visible, not hidden behind layer 17 | visible on both side faces, tinted green |
| Probe | force arrow shown if the run includes the probe | not shown; the frame is the settled initial state, as the caption states. The probe action is panel (d). |
| Camera | elevated three-quarter, 30–40° above horizontal, azimuth 35–45° off axis | azimuth 40°, elevation 35° |
| Framing | tower fills about 80 % of frame height, small margin | 80 %, solved numerically in `frame_camera` |
| Lighting | default viewer lighting, no post-processing | default render flags; headlight raised, see below |
| Background | default viewer background | model default (the MJCF ships no skybox asset) |

## The one lighting deviation

The MJCF declares a single downward light at `z = 0.8`. With MuJoCo's default
headlight (diffuse 0.4, ambient 0.1) every vertical face renders almost black
and the 18 layer boundaries cannot be read at print size. The capture therefore
sets:

```text
model.vis.headlight.diffuse = 0.90
model.vis.headlight.ambient = 0.15
```

`vis.headlight` is a `<visual>` rendering setting. Body geometry, mass, inertia,
friction, contact parameters, solver settings and integrator are untouched, and
the physics is identical with or without the change. No image is resized,
denoised, sharpened, recoloured in post or composited with annotations.

## The colour override

The installed panel tints exactly two geoms — `g_b051` blue and `g_b048` green —
to match the colour key already used by Figure 4a. This is a geom material
override applied before rendering, not an overlay. `mujoco_tower_plain.png` is
the identical frame with the model's own wood colours, in case you prefer an
untinted panel; swap the two filenames and rebuild.

## Re-running the capture

```powershell
.\.venv\Scripts\python.exe docs\final\figures\src\capture_mujoco_tower.py
.\.venv\Scripts\python.exe docs\final\figures\src\build_all_figures.py
.\.venv\Scripts\python.exe docs\final\render_paper_pdf.py
```

The capture script settles the tower with the same 1.0 s default that
`scripts/run_benchmark.py` uses, and refuses to write a frame if the tower is
not at rest. It reads no result file and writes nothing outside
`docs/final/figures/`.

## If you want to replace it with your own viewer screenshot

Drop a PNG at `docs/final/figures/mujoco_tower.png`, keep the same aspect ratio
(43 x 60 mm, so about 0.717 width/height), then rebuild the figures and the
PDF. Nothing else changes: `fig04_simulation_environment.py` places whatever is
at that path into panel (c), and falls back to the dashed placeholder if the
file is absent.

## Other figures

No other figure needs a screenshot. Figures 3, 5, 9 and 10 use real recorded
contact traces and analysis tables, not rendered simulation frames. Figure 5 is
a vector pipeline diagram. Figures 6, 7, 8, 11 and 12 are pure data plots.
