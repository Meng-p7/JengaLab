"""Render the real MuJoCo Jenga tower for Figure 4, panel (c).

This script builds the environment from the repository's own
``jengalab.simulation.JengaEnvironment`` -- the same model the benchmark runs --
resets it to the canonical seed-0 stack, settles it exactly as
``scripts/run_benchmark.py`` does, and renders the settled initial state with
MuJoCo's offscreen renderer.

Nothing here is generated imagery. The picture is the simulator's own render of
its own model. No experiment is run, no result file is read or written, and
``results/`` is not touched: the only outputs are the two PNG files below.

Usage
-----
    .venv/Scripts/python.exe docs/final/figures/src/capture_mujoco_tower.py

Outputs
-------
``docs/final/figures/mujoco_tower.png``
    The installed panel. The settled initial state with the target block 51
    tinted blue and the layer-16 anchor block 48 tinted green, matching the
    colour key of Figure 4a.
``docs/final/figures/mujoco_tower_plain.png``
    The same frame with the model's own geometry colours, for anyone who
    prefers an untinted view.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image

SRC_DIR = Path(__file__).resolve().parent
REPO_ROOT = SRC_DIR.parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from jengalab.simulation import JengaEnvironment  # noqa: E402

# --------------------------------------------------------------------------
# Capture specification (matches docs/final/MUJOCO_SCREENSHOT_GUIDE.md)
# --------------------------------------------------------------------------

SEED = 0
SETTLE_SECONDS = 1.0          # scripts/run_benchmark.py --settle-seconds default

#: Figure 4c slot is 43 x 60 mm, so the render keeps that aspect ratio.
SLOT_W_MM, SLOT_H_MM = 43.0, 60.0
PIXEL_HEIGHT = 2400
PIXEL_WIDTH = int(round(PIXEL_HEIGHT * SLOT_W_MM / SLOT_H_MM / 2)) * 2

#: Elevated three-quarter view: 35 degrees above horizontal, 40 degrees off axis.
AZIMUTH_DEG = 40.0
ELEVATION_DEG = -35.0

#: The tower should fill this fraction of the frame height.
FILL_FRACTION = 0.80

TARGET_BLOCK = 51             # layer 17, slot 0
ANCHOR_BLOCK = 48             # layer 16, slot 0

#: Figure 4a colour key, from jengalab_figstyle.py.
BLUE = "#0072B2"
GREEN = "#009E73"

#: Headlight override. The model ships one downward light, so with the default
#: headlight (diffuse 0.4, ambient 0.1) every vertical face renders almost black
#: and the layer boundaries cannot be read at print size. Raising the headlight
#: -- a ``<visual>`` rendering setting, not a body, light or contact parameter --
#: makes the 18 layers legible. Geometry, mass, friction, solver and contacts
#: are untouched, and the physics is identical either way.
HEADLIGHT_DIFFUSE = 0.90
HEADLIGHT_AMBIENT = 0.15

OUT_HIGHLIGHT = SRC_DIR.parent / "mujoco_tower.png"
OUT_PLAIN = SRC_DIR.parent / "mujoco_tower_plain.png"


def hex_to_rgba(value: str) -> np.ndarray:
    value = value.lstrip("#")
    return np.array(
        [int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4)] + [1.0], dtype=float
    )


def tower_bbox(env: JengaEnvironment) -> np.ndarray:
    """Eight corners of the axis-aligned box enclosing the settled tower."""
    cfg = env.config.blocks
    length, width, height = cfg.dimensions_m
    half_x = length / 2
    half_y = (cfg.blocks_per_layer * width + (cfg.blocks_per_layer - 1) * cfg.in_layer_gap_m) / 2
    top = cfg.layers * height + (cfg.layers - 1) * cfg.layer_gap_m
    return np.array(
        [
            [sx * half_x, sy * half_y, z]
            for sx in (-1.0, 1.0)
            for sy in (-1.0, 1.0)
            for z in (0.0, top)
        ]
    )


def projected_extent(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    corners: np.ndarray,
    camera: mujoco.MjvCamera,
    aspect: float,
):
    """Normalised vertical extent of ``corners`` for the given camera."""
    gl = mujoco.mjv_camera2GLCamera(model, data, camera)
    forward = np.asarray(gl.forward, dtype=float)
    up = np.asarray(gl.up, dtype=float)
    position = np.asarray(gl.pos, dtype=float)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)

    tan_half = gl.frustum_top / gl.frustum_near
    relative = corners - position
    depth = relative @ forward
    ndc_y = (relative @ up) / (depth * tan_half)
    ndc_x = (relative @ right) / (depth * tan_half * aspect)
    return float(ndc_y.min()), float(ndc_y.max()), float(ndc_x.min()), float(ndc_x.max())


def frame_camera(env: JengaEnvironment, camera: mujoco.MjvCamera, aspect: float) -> None:
    """Solve lookat height and distance so the tower fills FILL_FRACTION of the frame."""
    corners = tower_bbox(env)
    lookat_z = float(corners[:, 2].mean())
    distance = 0.45
    elevation = math.radians(abs(camera.elevation))
    tan_half = math.tan(math.radians(env.model.vis.global_.fovy) / 2.0)

    camera.azimuth = AZIMUTH_DEG
    camera.elevation = ELEVATION_DEG
    for _ in range(40):
        camera.lookat[:] = [0.0, 0.0, lookat_z]
        camera.distance = distance
        y_min, y_max, _, _ = projected_extent(env.model, env.data, corners, camera, aspect)
        span = y_max - y_min
        # centre vertically, then rescale the distance to hit the fill target
        lookat_z += (y_min + y_max) / 2.0 * distance * tan_half / math.cos(elevation)
        distance *= span / (2.0 * FILL_FRACTION)

    camera.lookat[:] = [0.0, 0.0, lookat_z]
    camera.distance = distance
    y_min, y_max, x_min, x_max = projected_extent(env.model, env.data, corners, camera, aspect)
    if x_min < -1.0 or x_max > 1.0:
        raise RuntimeError(f"tower does not fit horizontally: x in [{x_min:.3f}, {x_max:.3f}]")


def main() -> None:
    env = JengaEnvironment()
    initial_metrics = env.reset(seed=SEED)
    initial_qpos = env.data.qpos.copy()

    env.settle(SETTLE_SECONDS)
    drift = float(np.abs(env.data.qpos - initial_qpos).max())
    residual_speed = float(np.abs(env.data.qvel).max())
    metrics = env.get_tower_metrics()

    env.model.vis.global_.offwidth = PIXEL_WIDTH
    env.model.vis.global_.offheight = PIXEL_HEIGHT
    env.model.vis.headlight.diffuse[:] = HEADLIGHT_DIFFUSE
    env.model.vis.headlight.ambient[:] = HEADLIGHT_AMBIENT
    renderer = mujoco.Renderer(env.model, height=PIXEL_HEIGHT, width=PIXEL_WIDTH)

    camera = mujoco.MjvCamera()
    aspect = PIXEL_WIDTH / PIXEL_HEIGHT
    frame_camera(env, camera, aspect)

    renderer.update_scene(env.data, camera=camera)
    Image.fromarray(renderer.render()).save(OUT_PLAIN, format="PNG", optimize=True)

    # highlight variant: tint only the two blocks the manuscript names
    geom_ids = {
        block: mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_GEOM, f"g_b{block:03d}")
        for block in (TARGET_BLOCK, ANCHOR_BLOCK)
    }
    original = {block: env.model.geom_rgba[gid].copy() for block, gid in geom_ids.items()}
    env.model.geom_rgba[geom_ids[TARGET_BLOCK]] = hex_to_rgba(BLUE)
    env.model.geom_rgba[geom_ids[ANCHOR_BLOCK]] = hex_to_rgba(GREEN)
    renderer.update_scene(env.data, camera=camera)
    Image.fromarray(renderer.render()).save(OUT_HIGHLIGHT, format="PNG", optimize=True)
    for block, rgba in original.items():
        env.model.geom_rgba[geom_ids[block]] = rgba

    renderer.close()

    report = {
        "mujoco_version": mujoco.__version__,
        "seed": SEED,
        "settle_seconds": SETTLE_SECONDS,
        "timestep_s": env.model.opt.timestep,
        "steps_run": int(round(SETTLE_SECONDS / env.model.opt.timestep)),
        "max_abs_qpos_drift_m": drift,
        "max_abs_qvel_mps": residual_speed,
        "active_contacts": env.active_contacts,
        "tower_height_m": metrics["tower_height_m"],
        "max_tilt_deg": metrics["max_tilt_deg"],
        "fallen_count": metrics["fallen_count"],
        "camera": {
            "azimuth_deg": camera.azimuth,
            "elevation_deg": camera.elevation,
            "distance_m": camera.distance,
            "lookat": [float(v) for v in camera.lookat],
        },
        "render_px": [PIXEL_WIDTH, PIXEL_HEIGHT],
        "headlight": {"diffuse": HEADLIGHT_DIFFUSE, "ambient": HEADLIGHT_AMBIENT},
        "outputs": [str(OUT_PLAIN), str(OUT_HIGHLIGHT)],
    }
    print(json.dumps(report, indent=2))
    # 1e-4 m/s is 0.1 mm/s: two orders below anything visible in a still frame,
    # and above the solver noise floor of a 54-body stack at rest.
    if residual_speed > 1.0e-4:
        raise RuntimeError("tower is not at rest; refusing to publish a mid-motion frame")


if __name__ == "__main__":
    main()
