"""Synthetic mathematical/contract tests only: no model or signing data is executed."""

import copy
import math

import pytest
from studio.rig_validation import MAKEHUMAN_MAPPING
from studio.specialised.signspark import Cancelled, ControlledExecution, SignSparKProvider
from studio.specialised.smplx_adapter import BODY, CHANNELS, decode_features, retarget, rot6d_matrix
from studio.specialised.synchronisation import timing_review, transcript_plan

IDENTITY = [1, 0, 0, 0, 1, 0]


def features():
    row = {
        "body": IDENTITY * 10,
        "left_hand": IDENTITY * 15,
        "right_hand": IDENTITY * 15,
        "face": IDENTITY + [0.0] * 50,
    }
    return {
        "schema": "signspark-features/1",
        "origin": "synthetic_test",
        "fps": 20,
        "normalisation": "raw_rot6d",
        "body_joint_order": list(BODY),
        "left_hand_convention": "right_frame",
        "frames": [copy.deepcopy(row), copy.deepcopy(row)],
    }


def calibration():
    return {
        "verified": True,
        "synthetic_test_only": True,
        "source_rig_sha256": "0" * 64,
        "target_native_sha256": "1" * 64,
        "evidence": "Synthetic unit axes only; not SMPL-X calibration",
        "joints": {
            name: {
                "target_bone": MAKEHUMAN_MAPPING[name],
                "source_rest_xyzw": [0, 0, 0, 1],
                "source_to_target_local_xyzw": [0, 0, 0, 1],
                "target_offset_xyzw": [0, 0, 0, 1],
            }
            for name in CHANNELS
        },
    }


def test_live_provider_refuses_unresolved_rights_and_unknown_bsl_token():
    value = SignSparKProvider().generate_motion(
        "Please review the project schedule.", context={"previous": "Original English context"}
    )
    assert value["status"] == "blocked" and value["motion"] is None
    assert value["language_conditioning"]["model_token"] is None
    assert value["processing_seconds"] is None and not value["model_inference_performed"]
    assert not value["animation_eligible"] and not value["learner_distribution_allowed"]
    assert (
        SignSparKProvider().generate_motion("Original English", cancelled=lambda: True)["status"]
        == "cancelled"
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"target_language": "ase"},
        {"duration_hint": float("nan")},
        {"duration_hint": True},
        {"context": {"token": "<BSL>"}},
    ],
)
def test_generation_cannot_guess_language_or_misrepresent_duration(kwargs):
    with pytest.raises(ValueError):
        SignSparKProvider().generate_motion("Original English", **kwargs)


def test_cached_worker_checks_revocation_and_retries_only_transient_errors():
    controller = ControlledExecution()
    calls = []
    allowed = True

    def gate():
        if not allowed:
            raise PermissionError("Revoked synthetic test permission")

    def worker(request, cancelled):
        calls.append(request)
        if len(calls) == 1:
            raise OSError("Synthetic transient error")
        return {"synthetic_contract_test": True}

    assert controller.run({"owner": 1}, authorise=gate, worker=worker, validate=lambda x: None)
    assert controller.run({"owner": 1}, authorise=gate, worker=worker, validate=lambda x: None)
    assert len(calls) == 2
    allowed = False
    with pytest.raises(PermissionError):
        controller.run({"owner": 1}, authorise=gate, worker=worker, validate=lambda x: None)


def test_cancelled_worker_output_is_discarded_before_caching():
    cancelled = False
    controller = ControlledExecution()

    def worker(*args):
        nonlocal cancelled
        cancelled = True
        return {"synthetic_contract_test": True}

    with pytest.raises(Cancelled):
        controller.run(
            {},
            authorise=lambda: None,
            worker=worker,
            validate=lambda x: None,
            cancelled=lambda: cancelled,
        )
    assert not controller.cache


def test_worker_permission_denial_is_not_retried_as_an_io_error():
    calls = []

    def worker(*args):
        calls.append(True)
        raise PermissionError("Synthetic worker permission denial")

    controller = ControlledExecution(retries=2)
    with pytest.raises(PermissionError):
        controller.run({}, authorise=lambda: None, worker=worker, validate=lambda x: None)
    assert len(calls) == 1 and not controller.cache


def test_synthetic_rest_removal_basis_conversion_and_target_offset():
    from studio.rig import multiply

    decoded = decode_features(features())
    profile = calibration()
    half = math.sqrt(0.5)
    rest = (0, 0, half, half)
    delta = (half, 0, 0, half)
    profile["joints"]["neck"].update(
        source_rest_xyzw=rest,
        source_to_target_local_xyzw=(0, 0, half, half),
        target_offset_xyzw=(0, 0, half, half),
    )
    decoded["frames"][0]["rotations"]["neck"] = multiply(rest, delta)
    result = retarget(decoded, profile, target_native_sha256="1" * 64)
    # Rz(90) changes the X rotation axis to Y; the target offset is then left-multiplied.
    assert result["frames"][0]["rotations"]["neck_01"] == pytest.approx(
        multiply((0, 0, half, half), (0, half, 0, half))
    )


@pytest.mark.parametrize(
    "values", [[0] * 6, [1, 0, 0, 2, 0, 0], [True, 0, 0, 0, 1, 0], [1, 0, 0, 0, float("inf"), 0]]
)
def test_invalid_rotations_are_rejected_without_identity_repair(values):
    with pytest.raises(ValueError):
        rot6d_matrix(values)


@pytest.mark.parametrize("joint", CHANNELS)
def test_every_named_joint_maps_independently_with_synthetic_axes(joint):
    doc = features()
    channel = (
        "body" if joint in BODY else "left_hand" if joint.startswith("left_") else "right_hand"
    )
    order = (
        BODY if channel == "body" else CHANNELS[10:25] if channel == "left_hand" else CHANNELS[25:]
    )
    index = order.index(joint)
    angle = math.pi / 3
    doc["frames"][0][channel][index * 6 : index * 6 + 6] = [
        1,
        0,
        0,
        0,
        math.cos(angle),
        -math.sin(angle),
    ]
    value = retarget(decode_features(doc), calibration(), target_native_sha256="1" * 64)
    assert set(value["frames"][0]["rotations"]) == {MAKEHUMAN_MAPPING[n] for n in CHANNELS}
    q = value["frames"][0]["rotations"][MAKEHUMAN_MAPPING[joint]]
    assert q == pytest.approx([math.sin(angle / 2), 0, 0, math.cos(angle / 2)])
    assert sum(abs(q[0]) > 0.001 for q in value["frames"][0]["rotations"].values()) == 1
    assert value["duration_ms"] == 100 and value["frames"][1]["time_ms"] == 50
    assert value["origin"] == "synthetic_test" and not value["animation_eligible"]


def test_left_hand_conjugation_and_unmapped_expression_are_explicit():
    doc = features()
    doc["frames"][0]["left_hand"][:6] = [0, 0, 1, 0, 1, 0]
    doc["frames"][0]["face"][6] = 0.25
    value = decode_features(doc)
    assert value["frames"][0]["rotations"]["left_index_1"][1] == pytest.approx(-math.sqrt(0.5))
    assert value["frames"][0]["expression_coefficients"][0] == 0.25
    assert value["expression_mapping"] is None
    profile = calibration()
    profile["verified"] = False
    with pytest.raises(ValueError, match="calibration"):
        retarget(value, profile, target_native_sha256="1" * 64)
    value["origin"] = "model_generated"
    with pytest.raises(ValueError, match="calibration"):
        retarget(value, calibration(), target_native_sha256="1" * 64)


def test_quaternion_conversion_handles_half_turns_without_trace_instability():
    from studio.specialised.smplx_adapter import matrix_quaternion

    for axis in range(3):
        m = [[0.0] * 3 for _ in range(3)]
        for index in range(3):
            m[index][index] = 1 if index == axis else -1
        q = matrix_quaternion(m)
        assert abs(q[axis]) == pytest.approx(1) and abs(q[3]) < 1e-9


def test_vtt_source_timing_is_preserved_and_missing_motion_is_not_filled():
    vtt = (
        "WEBVTT\n\n1\n00:00.000 --> 00:04.000\n<v Tutor>Original academic fixture.\n\n"
        "2\n00:08.000 --> 00:12.000\n<v Tutor>Review the project risk.\n"
    )
    plan = transcript_plan(vtt, 30000)
    assert len(plan["segments"]) == 2 and plan["cues"][0]["speaker"] == "Tutor"
    original = copy.deepcopy(plan["segments"])
    result = timing_review(plan["segments"], [10000, None], 30000)
    assert plan["segments"] == original
    assert result[0]["end_ms"] == 10000 and result[0]["playback_rate"] == 1
    assert result[0]["issues"] == ["exceeds_source_window", "overlaps_next_segment"]
    assert result[1]["end_ms"] is None and not any(r["render_eligible"] for r in result)


@pytest.mark.parametrize(
    "matrix", [[[1, 0, 0], [0, 1, 0], [0, 0, -1]], [[2, 0, 0], [0, 1, 0], [0, 0, 1]]]
)
def test_matrix_reflections_and_scale_are_not_misread_as_rotations(matrix):
    from studio.specialised.smplx_adapter import matrix_quaternion

    with pytest.raises(ValueError):
        matrix_quaternion(matrix)
