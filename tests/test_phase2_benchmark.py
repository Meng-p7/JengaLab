from __future__ import annotations

import json
from dataclasses import replace

import numpy as np

from jengalab.phase2.actions import AbortAction, ExtractAction, ProbeAction
from jengalab.phase2.benchmark import (
    Phase2Runner,
    Phase2Scenario,
    generate_phase2_scenarios,
    run_phase2_episode,
)
from jengalab.phase2.observations import BlockObservation, Observation, ProbeResult
from jengalab.phase2.policies import Phase2Policy


def observation() -> Observation:
    blocks = []
    for layer in range(18):
        for slot in range(3):
            offset = (slot - 1) * 0.0252
            position = np.array([0.0, offset, 0.0075 + layer * 0.0151])
            quaternion = np.array([1.0, 0.0, 0.0, 0.0])
            if layer % 2:
                position = np.array([offset, 0.0, 0.0075 + layer * 0.0151])
                quaternion = np.array([np.sqrt(0.5), 0.0, 0.0, np.sqrt(0.5)])
            blocks.append(
                BlockObservation(
                    layer * 3 + slot,
                    layer,
                    slot,
                    position,
                    quaternion,
                    np.zeros(3),
                    np.zeros(3),
                )
            )
    return Observation(
        0.5,
        tuple(blocks),
        (),
        None,
        (),
        False,
        {"nominal_mass_kg": 0.020, "friction_range": [0.1, 0.9]},
    )


class FakeEnv:
    def __init__(self):
        self.obs = observation()

    def reset(self, seed):
        del seed
        self.obs = replace(observation(), time_s=0.5)
        return self.obs

    def observe(self):
        return self.obs

    def settle(self, seconds):
        self.obs = replace(self.obs, time_s=self.obs.time_s + seconds)
        return self.obs

    def execute_probe(self, action: ProbeAction, max_target_displacement=0.010):
        del max_target_displacement
        result = ProbeResult(
            action.block_id,
            action.direction,
            action.peak_force,
            action.duration,
            0.08,
            0.01,
            0.5,
            False,
            False,
        )
        self.obs = replace(self.obs, last_probe=result, time_s=self.obs.time_s + action.duration)
        return result

    def execute_extraction(self, action: ExtractAction, max_seconds, safety_displacement):
        del action, max_seconds, safety_displacement
        self.obs = replace(self.obs, done=True, extracted=(53,))
        return {
            "success": True,
            "collapse": False,
            "safety_violation": False,
            "structural_collapse": False,
            "target_extracted": True,
            "target_clearance": 0.09,
            "final_target_clearance": 0.08,
            "non_target_max_displacement": 0.001,
            "tower_height_loss": 0.0,
            "max_tilt_deg": 0.1,
            "extraction_time": 1.0,
            "sim_time": 1.0,
            "failure_reason": "",
            "peak_force": 1.0,
            "peak_friction_ratio": 0.5,
        }


class InspectingPolicy(Phase2Policy):
    name = "inspecting"

    def reset(self, obs):
        assert not hasattr(obs, "model")
        assert not hasattr(obs, "data")
        assert not hasattr(obs, "env")

    def act(self, obs, rng):
        del rng
        return ExtractAction(53, 1, 0.02, 0.35, 3.0)


def scenario() -> Phase2Scenario:
    return Phase2Scenario("dev-mid-000-r0", 1, 2, "dev", "mid", 0.5, 0.08, 0.0, 0.001)


def test_scenario_generation_is_domain_separated_and_deterministic():
    first = generate_phase2_scenarios("dev", 6, 123)
    second = generate_phase2_scenarios("dev", 6, 123)
    assert first == second
    assert len({item.seed for item in first}) == 6
    assert len({item.policy_seed for item in first}) == 6
    assert all(item.seed != item.policy_seed for item in first)
    assert {item.tier for item in first} == {"low", "mid", "high"}


def test_episode_policy_only_receives_observation():
    row = run_phase2_episode(FakeEnv(), scenario(), InspectingPolicy())
    assert row["success"] is True
    assert row["probe_count"] == 0
    assert json.loads(row["actions"])[0]["type"] == "extract"


class AbortPolicy(Phase2Policy):
    name = "abort"

    def act(self, obs, rng):
        del obs, rng
        return AbortAction()


def test_abort_action_is_recorded_as_risk_abstention():
    row = run_phase2_episode(FakeEnv(), scenario(), AbortPolicy())
    assert row["success"] is False
    assert row["safety_violation"] is False
    assert row["structural_collapse"] is False
    assert row["failure_reason"] == "risk_abstention"


def test_runner_writes_raw_jsonl(tmp_path, monkeypatch):
    from jengalab.phase2.policies import PHASE2_POLICIES

    monkeypatch.setitem(PHASE2_POLICIES, "inspecting", InspectingPolicy)
    runner = Phase2Runner(tmp_path / "episodes.jsonl", env_factory=lambda _: FakeEnv())
    rows = runner.run([scenario()], ["inspecting"])
    assert len(rows) == 1
    saved = json.loads((tmp_path / "episodes.jsonl").read_text(encoding="utf-8"))
    assert saved["algorithm"] == "inspecting"
