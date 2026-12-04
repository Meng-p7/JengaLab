"""Minimal MuJoCo CPU and optional Viewer smoke test.

Run headless:
    .venv/Scripts/python.exe scripts/mujoco_precheck.py
Run the separate graphical smoke test:
    .venv/Scripts/python.exe scripts/mujoco_precheck.py --viewer
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import mujoco
import numpy as np


XML = """
<mujoco model="precheck">
  <option timestep="0.002" integrator="implicitfast" solver="Newton" iterations="100"/>
  <visual><headlight diffuse="0.6 0.6 0.6" ambient="0.2 0.2 0.2"/></visual>
  <worldbody>
    <light pos="0 0 3" dir="0 0 -1"/>
    <geom name="floor" type="plane" size="2 2 0.1" rgba="0.7 0.7 0.7 1"/>
    <body name="ball" pos="0 0 1">
      <freejoint/>
      <geom type="sphere" size="0.1" mass="0.2" rgba="0.2 0.5 0.9 1"/>
    </body>
  </worldbody>
</mujoco>
"""


def build() -> tuple[mujoco.MjModel, mujoco.MjData]:
    model = mujoco.MjModel.from_xml_string(XML)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def headless(steps: int = 1000) -> dict:
    model, data = build()
    mujoco.mj_resetData(model, data)
    start = time.perf_counter()
    for _ in range(steps):
        mujoco.mj_step(model, data)
    elapsed = time.perf_counter() - start
    finite = bool(
        np.isfinite(data.qpos).all()
        and np.isfinite(data.qvel).all()
        and np.isfinite(data.qacc).all()
    )
    ball_z = float(data.qpos[2])
    result = {
        "mujoco_version": mujoco.__version__,
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "mode": "cpu-headless",
        "steps": steps,
        "simulated_seconds": steps * float(model.opt.timestep),
        "elapsed_seconds": elapsed,
        "steps_per_second": steps / elapsed,
        "finite_state": finite,
        "max_abs_qvel": float(np.max(np.abs(data.qvel))),
        "final_ball_z": ball_z,
        "model_nq": int(model.nq),
        "model_nv": int(model.nv),
        "model_nbody": int(model.nbody),
    }
    if not finite:
        raise RuntimeError("Non-finite MuJoCo state after headless stepping")
    return result


def viewer_smoke(frames: int = 30) -> dict:
    import mujoco.viewer as viewer

    model, data = build()
    start = time.perf_counter()
    with viewer.launch_passive(model, data, show_left_ui=False, show_right_ui=False) as handle:
        for _ in range(frames):
            mujoco.mj_step(model, data)
            handle.sync()
            time.sleep(1.0 / 60.0)
    return {
        "mode": "viewer-glfw",
        "frames": frames,
        "elapsed_seconds": time.perf_counter() - start,
        "viewer_ok": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--viewer", action="store_true", help="run the separate graphical smoke test")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--output", type=Path, default=Path("artifacts/mujoco_precheck.json"))
    args = parser.parse_args()

    result = viewer_smoke() if args.viewer else headless(args.steps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
