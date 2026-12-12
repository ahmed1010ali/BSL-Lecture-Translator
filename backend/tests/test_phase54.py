"""Original mathematical fixtures only; no human approval or extraction implied."""

import copy
import json
import math
from unittest.mock import patch

import pytest
from catalogue.models import Decision, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from studio.capture.batch import output_path, run_batch
from studio.capture.fixtures import fixture
from studio.capture.normalisation import (
    HAND_LENGTHS,
    benchmark,
    length,
    normalise,
    segment_rotation,
    sub,
)
from studio.capture.observations import with_masks
from studio.capture.pipeline import process
from studio.storage import atomic_json, digest, private_path
from test_phase532 import batch_input, decision

pytest_plugins = ["test_phase532"]


def analytical():
    document = fixture(1, 12)
    document["image_aspect_ratio"] = 16 / 9
    document["source_sha256"] = "0" * 64
    document["duration_ms"] = 1050
    for i, frame in enumerate(document["frames"]):
        frame["time_ms"] = i * 70.125
        frame["source_pts_ms"] = 500 + frame["time_ms"]
        frame["source_frame_index"] = i
        frame["detector_time_ms"] = round(frame["time_ms"])
        frame["face_matrix"] = [[1, 0, 0, 5], [0, 1, 0, 6], [0, 0, 1, 7], [0, 0, 0, 1]]
    document["source_timestamps_ms"] = [f["source_pts_ms"] for f in document["frames"]]
    return with_masks(document)


def test_normalisation_preserves_clock_masks_expressions_and_input():
    raw = analytical()
    raw["frames"][2]["left_hand"] = None
    raw = with_masks(raw)
    before = copy.deepcopy(raw)
    result = normalise(raw, image_aspect_ratio=16 / 9)
    assert raw == before
    assert result["duration_ms"] == raw["duration_ms"]
    assert result["source_timestamps_ms"] == raw["source_timestamps_ms"]
    for a, b in zip(raw["frames"], result["frames"], strict=True):
        for key in ("time_ms", "source_pts_ms", "source_frame_index", "detector_time_ms"):
            assert a[key] == b[key]
        assert a["blendshapes"] == b["expressions"]
        assert a["missing_masks"] == b["source_missing_masks"]
        assert a["value_missing_masks"] == b["source_value_missing_masks"]
        assert "face" not in b and "face_matrix" not in b
    assert all(result["frames"][2]["left_hand"]["missing"])
    assert not result["privacy"]["anonymisation_guaranteed"]
    assert not result["validated_bsl"]


def test_canonical_lengths_hand_directions_and_attainable_signing_positions():
    raw = analytical()
    result = normalise(raw, image_aspect_ratio=16 / 9)
    report = benchmark(raw, result)
    assert report["max_timestamp_change_ms"] == 0
    assert report["max_canonical_bone_length_error"] < 1e-12
    assert report["max_hand_direction_error_deg"] < 1e-5
    assert report["max_fitted_wrist_target_error"] == 0
    assert report["arm_fit_counts"]["fitted"] > 0
    assert report["anatomical_accuracy"] is None and report["linguistic_accuracy"] is None
    for frame in result["frames"]:
        for name in ("left_hand", "right_hand"):
            points = frame[name]["wrist_relative_world_axes"]
            for (a, b), expected in HAND_LENGTHS.items():
                assert length(sub(points[b], points[a])) == pytest.approx(expected)


def test_removes_absolute_world_scale_translation_and_face_shape():
    raw = analytical()
    transformed = copy.deepcopy(raw)
    for frame in transformed["frames"]:
        for channel in ("body", "left_hand", "right_hand"):
            frame[channel]["world"] = [[v * 1.7 + 2 for v in p] for p in frame[channel]["world"]]
        for i, point in enumerate(frame["face"]["image"]):
            if i not in (33, 263):
                point[:] = [0.2, 0.3, 0.4]
        frame["face_matrix"][0][3] = 9
    a = normalise(raw, image_aspect_ratio=16 / 9)
    b = normalise(transformed, image_aspect_ratio=16 / 9)
    for x, y in zip(a["frames"], b["frames"], strict=True):
        assert x["head_rotation_axes"] == y["head_rotation_axes"]
        assert x["expressions"] == y["expressions"]
        for name in ("left_hand", "right_hand"):
            for p, q in zip(
                x[name]["wrist_relative_world_axes"],
                y[name]["wrist_relative_world_axes"],
                strict=True,
            ):
                assert p == pytest.approx(q, abs=1e-12)
        for p, q in zip(
            x["body"]["shoulder_relative_world_axes"],
            y["body"]["shoulder_relative_world_axes"],
            strict=True,
        ):
            assert p == pytest.approx(q, abs=1e-12) if p is not None else q is None


def test_missing_world_is_not_fabricated_from_image_coordinates():
    raw = analytical()
    for frame in raw["frames"]:
        frame["body"]["world"] = None
        frame["left_hand"]["world"] = None
        frame["right_hand"]["world"] = None
    result = normalise(raw, image_aspect_ratio=16 / 9)
    for frame in result["frames"]:
        assert all(frame["body"]["missing"])
        assert all(frame["left_hand"]["missing"])
        assert frame["left_hand"]["palm_axes_world"] is None
        assert frame["signing_references_2d"] is not None
    report = benchmark(raw, result)
    assert report["max_canonical_bone_length_error"] is None


def test_unreachable_arms_keep_signing_targets_but_do_not_clamp_or_invent_elbows():
    raw = analytical()
    for frame in raw["frames"]:
        frame["body"]["world"][15] = [10, 0, 0]
    result = normalise(raw, image_aspect_ratio=16 / 9)
    for frame in result["frames"]:
        assert frame["body"]["arm_fit"]["left"] == "unreachable_or_degenerate"
        assert frame["body"]["shoulder_relative_world_axes"][13] is None
        assert frame["body"]["shoulder_relative_world_axes"][15] is None
        assert frame["body"]["signing_wrist_targets"]["left"] is not None


def test_degenerate_palm_and_segments_remain_missing_and_rotation_twist_is_not_claimed():
    raw = analytical()
    for frame in raw["frames"]:
        frame["left_hand"]["world"] = [[0, 0, 0]] * 21
    result = normalise(raw, image_aspect_ratio=16 / 9)
    assert result["frames"][0]["left_hand"]["palm_axes_world"] is None
    assert result["frames"][0]["left_hand"]["wrist_relative_world_axes"][1] is None
    assert segment_rotation([0, 0, 0]) is None
    assert segment_rotation([0, -1, 0]) == [0, 1, 0, 0]
    assert length(segment_rotation([1, 0, 0])) == pytest.approx(1)


def test_palm_orientation_tracks_observed_rotation():
    raw = analytical()
    rotated = copy.deepcopy(raw)
    for frame in rotated["frames"]:
        frame["left_hand"]["world"] = [[-p[1], p[0], p[2]] for p in frame["left_hand"]["world"]]
    a, b = [
        normalise(d, image_aspect_ratio=16 / 9)["frames"][0]["left_hand"] for d in (raw, rotated)
    ]
    assert a["palm_axes_world"] is not None
    for p, q in zip(a["palm_axes_world"], b["palm_axes_world"], strict=True):
        assert q == pytest.approx([-p[1], p[0], p[2]])


def test_relative_body_translation_and_head_observations_are_preserved():
    raw = analytical()
    for i, frame in enumerate(raw["frames"]):
        frame["body"]["world"] = [[p[0] + i * 0.01, p[1], p[2]] for p in frame["body"]["world"]]
    normal = normalise(raw, image_aspect_ratio=16 / 9)
    first = normal["frames"][0]["body"]["root_displacement_world_axes"]
    last = normal["frames"][-1]["body"]["root_displacement_world_axes"]
    assert first == pytest.approx([0, 0, 0])
    assert last == pytest.approx([12 * 0.01 / 0.36, 0, 0])
    assert normal["frames"][0]["body"]["head_anchor_world_axes"] is not None


@pytest.mark.parametrize("aspect", [None, True, 0, math.nan, math.inf, 11])
def test_normalisation_requires_explicit_valid_aspect_ratio(aspect):
    with pytest.raises(ValueError, match="aspect"):
        normalise(analytical(), image_aspect_ratio=aspect)


def test_permission_denial_precedes_normalisation(context):
    decision(context, Usage.PRIVACY, Decision.UNKNOWN)
    with patch("studio.capture.independent.normalise") as transform:
        with pytest.raises(PermissionDenied):
            process(
                private_path(context.source_path),
                private_path("not-created"),
                {},
                context=context,
                mode="extract",
                raw_fixture=analytical(),
                normalise_motion=True,
            )
        transform.assert_not_called()
    assert not private_path("not-created").exists()


def test_normalised_outputs_are_guarded_like_motion_and_visuals(context):
    with patch(
        "studio.capture.independent.MediaRunner.run", side_effect=AssertionError("external")
    ):
        outputs, quality = process(
            private_path(context.source_path),
            private_path("phase54/unit"),
            {},
            context=context,
            mode="extract",
            raw_fixture=analytical(),
            normalise_motion=True,
        )
    assert quality["normalisation"]["origin"] == "synthetic_test"
    normal = output_path(context, "extract", outputs, "normalised")
    assert json.loads(normal.read_text())["privacy"]["source_face_mesh_removed"]
    with pytest.raises(PermissionDenied):
        output_path(context, "extract", outputs, "normalised", download=True)
    visual = {
        **outputs,
        "normalised_skeleton": outputs["normalised"],
        "motion_comparison": outputs["normalised"],
    }
    with pytest.raises(ValueError):
        output_path(context, "extract", visual, "normalised_skeleton")
    with pytest.raises(PermissionDenied):
        output_path(context, "visualise", visual, "normalised_skeleton")
    decision(context, Usage.VISUALISATION, Decision.ALLOWED)
    decision(context, Usage.MOTION_REDISTRIBUTION, Decision.ALLOWED)
    assert output_path(context, "visualise", visual, "normalised_skeleton", download=True)
    with pytest.raises(PermissionDenied):
        output_path(context, "visualise", visual, "motion_comparison", download=True)
    decision(context, Usage.REDISTRIBUTION, Decision.ALLOWED)
    assert output_path(context, "visualise", visual, "motion_comparison", download=True)
    decision(context, Usage.PRIVACY, Decision.PROHIBITED)
    with pytest.raises(PermissionDenied):
        output_path(context, "extract", outputs, "normalised")


def test_normalised_batch_is_separate_resumable_and_cli_rejects_avatar(context, tmp_path):
    owner = get_user_model().objects.get(pk=context.owner_id)

    def transform(source, directory, options, **kwargs):
        assert kwargs["normalise_motion"]
        atomic_json(
            directory / "normalised.json", normalise(analytical(), image_aspect_ratio=16 / 9)
        )
        path = directory / "normalised.json"
        return {
            "normalised": {
                "path": str(path.relative_to(private_path("phase32").parent)),
                "sha256": digest(path),
                "mime": "application/json",
            }
        }, {}

    with patch("studio.capture.batch.process", side_effect=transform) as processor:
        result = run_batch(batch_input(context), owner=owner, normalise_motion=True)
        assert result["entries"][0]["status"] == "complete"
        again = run_batch(batch_input(context), owner=owner, normalise_motion=True)
        assert processor.call_count == 1 and again["entries"][0]["reused"]
    assert private_path("phase54/batches/unit-batch/state.json").exists()
    assert not private_path("phase532/batches/unit-batch/state.json").exists()
    manifest = tmp_path / "cli.json"
    manifest.write_text(json.dumps(batch_input(context)), encoding="utf-8")
    with pytest.raises(ValueError, match="independent"):
        call_command(
            "extract_motion", str(manifest), owner=owner.username, mode="avatar", normalise=True
        )
    with pytest.raises(ValueError, match="independent"):
        process(None, None, {}, normalise_motion=True)
