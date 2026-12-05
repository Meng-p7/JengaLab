from __future__ import annotations

import numpy as np

from jengalab.phase4.contact_trace import ContactTracePoint
from jengalab.phase5.online_saturation import detect_saturation


def _point(time_s: float, neighbor: int, ratio: float, slip: float = 1.0) -> ContactTracePoint:
    frame = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    return ContactTracePoint(
        time_s=time_s,
        other_block=neighbor,
        ratio=ratio,
        tangent_l1_ratio=ratio,
        tangent_norm_ratio=ratio,
        tangent_max_component_ratio=ratio,
        cone_ratio=ratio,
        cone_type="pyramidal",
        condim=3,
        contact_id=0,
        contact_pos=(0.0, 0.0, 0.0),
        contact_frame=frame,
        effective_friction=ratio,
        slip_speed=slip,
        normal_force=1.0,
        tangent_1=ratio,
        tangent_2=0.0,
    )


def test_speed_detector_uses_only_slip_threshold():
    traces = [_point(0.0, 48, 0.4, slip=0.0), _point(1.0, 48, 0.5, slip=1e-5)]
    result = detect_saturation(traces)
    assert result["speed"].selected_max == {48: 0.5}
    assert result["speed"].selected_count == {48: 1}


def test_stable_detectors_require_full_window():
    traces = [_point(float(i), 48, 0.5) for i in range(10)]
    result = detect_saturation(traces)
    assert result["stable5"].selected_count[48] == 6
    assert result["stable10"].selected_count[48] == 1
    assert np.isclose(result["stable10"].selected_max[48], 0.5)


def test_plateau_detector_rejects_large_jump():
    traces = [_point(float(i), 48, 0.5) for i in range(5)] + [_point(5.0, 48, 0.9)]
    result = detect_saturation(traces)
    assert result["plateau5"].selected_count[48] == 1
    assert np.isclose(result["plateau5"].selected_max[48], 0.5)


def test_five_point_windows_ignore_older_samples():
    traces = [
        _point(0.0, 48, 0.1),
        _point(1.0, 48, 0.9),
        _point(2.0, 48, 0.2),
        _point(3.0, 48, 0.8),
        _point(4.0, 48, 0.3),
    ] + [_point(float(i), 48, 0.5) for i in range(5, 10)]
    result = detect_saturation(traces)
    assert result["stable5"].selected_count.get(48, 0) == 1
    assert result["plateau5"].selected_count.get(48, 0) == 1
    assert result["stable10"].selected_count.get(48, 0) == 0


def test_detectors_use_cone_ratio_field():
    point = _point(0.0, 48, 0.5)
    object.__setattr__(point, "tangent_norm_ratio", 0.35)
    result = detect_saturation([point])
    assert result["speed"].selected_max[48] == 0.5
