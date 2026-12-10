"""Measured event math and opt-in conditioning, independent of linguistic correctness."""

import copy
import math

import pytest
from studio.capture.fixtures import fixture
from studio.capture.jointspace import condition_fingers
from studio.capture.motion_metrics import angular_distance, rotation_events
from studio.capture.retarget import constraints
from studio.capture.schema import config


def test_velocity_events_normalise_quaternions_and_identify_exact_bone_interval():
    half = math.radians(45) / 2
    result = rotation_events(
        {
            "frames": [
                {"time_ms": 0, "rotations": {"finger": [2, 0, 0, 0]}},
                {"time_ms": 50, "rotations": {"finger": [math.cos(half), math.sin(half), 0, 0]}},
            ]
        }
    )
    assert result["angular_warning_threshold_deg_s"] == 720
    assert result["angular_speed_warning_count"] == 1
    event = result["events"][0]
    assert event["bone"] == "finger" and event["previous_time_ms"] == 0
    assert event["angular_velocity_deg_s"] == pytest.approx(900)
    assert result["fingertip_ground_truth_error_m"] is None
    assert result["mean_wrist_target_error_m"] is None


def test_quaternion_sign_and_scale_do_not_create_motion_events():
    assert angular_distance([1, 0, 0, 0], [-2, 0, 0, 0]) == 0


@pytest.mark.parametrize("value", [[0, 0, 0, 0], [float("nan"), 0, 0, 1], [1, 0, 0]])
def test_invalid_quaternions_are_not_reported_as_valid_zero_velocity(value):
    with pytest.raises(ValueError):
        angular_distance(value, [1, 0, 0, 0])


def test_non_increasing_measurement_times_are_rejected():
    with pytest.raises(ValueError, match="increase"):
        rotation_events(
            {
                "frames": [
                    {"time_ms": 0, "rotations": {}},
                    {"time_ms": 0, "rotations": {}},
                ]
            }
        )


def joint_fixture(values):
    return {
        "frames": [
            {
                "time_ms": i * 42,
                "warnings": [],
                "hands": {
                    "left": {"fingers": {"left_index_3": value}, "wrist": [1, 2, 3]},
                },
            }
            for i, value in enumerate(values)
        ]
    }


def test_joint_conditioning_is_immutable_retains_timing_and_does_not_move_wrists():
    data = joint_fixture([0, 0.01, 0.4, 0.1, 0.3])
    original = copy.deepcopy(data)
    result = condition_fingers(data)
    assert data == original
    assert [f["time_ms"] for f in result["frames"]] == [f["time_ms"] for f in data["frames"]]
    assert all(f["hands"]["left"]["wrist"] == [1, 2, 3] for f in result["frames"])
    assert result["joint_conditioning"]["speed_limit"] is None
    assert result["frames"][2]["hands"]["left"]["fingers"]["left_index_3"] < 0.4


def test_fast_joint_change_remains_visible_without_a_hard_speed_cap():
    result = condition_fingers(joint_fixture([0, 0, 1, 1, 1]))
    values = [f["hands"]["left"]["fingers"]["left_index_3"] for f in result["frames"]]
    assert values[2] > 0.5 and values[-1] > 0.95


def test_missing_hand_holds_conditioned_pose_without_filtering_a_fake_observation():
    data = joint_fixture([0, 0.8, 0.8, 0.8])
    data["frames"][2]["warnings"] = ["left_hand_missing"]
    data["frames"][3]["presentation_end_hold"] = True
    result = condition_fingers(data)
    values = [f["hands"]["left"]["fingers"] for f in result["frames"]]
    assert values[1] == values[2] == values[3]
    assert result["frames"][2]["warnings"] == ["left_hand_missing"]


@pytest.mark.parametrize("options", [{"boundary_mode": "magic"}, {"joint_filter": "magic"}])
def test_new_options_remain_allowlisted(options):
    with pytest.raises(ValueError):
        config(options)


def test_preserve_boundary_removes_only_artificial_endpoint_envelope():
    motion = fixture(2, 12)
    motion["duration_ms"] = motion["frames"][-1]["time_ms"]
    motion["frames"].pop()
    rig = {
        "bones": [{"name": "l", "head": [0.18, 0, 1.4]}, {"name": "r", "head": [-0.18, 0, 1.4]}],
        "bone_mapping": {"left_shoulder": "l", "right_shoulder": "r"},
        "finger_limits": {},
    }
    baseline = constraints(motion, rig, config({}))
    result = constraints(motion, rig, config({"boundary_mode": "preserve"}))
    assert (
        baseline["frames"][0]["boundary_weight"] == baseline["frames"][-1]["boundary_weight"] == 0
    )
    assert all(f["boundary_weight"] == 1 for f in result["frames"])
    assert result["frames"][-1]["presentation_end_hold"] is True
    assert result["frames"][-1]["hands"] == result["frames"][-2]["hands"]
    assert [f["hands"]["left"]["wrist"] for f in result["frames"]] == [
        f["hands"]["left"]["wrist"] for f in baseline["frames"]
    ]
