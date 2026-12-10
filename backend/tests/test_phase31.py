import math

import pytest
from studio.calibration import SEQUENCES, clamp_reach, finger_limit, sample, smoothstep
from studio.rig import retarget_rotations
from studio.rig_validation import MAKEHUMAN_MAPPING, forward_kinematics, validate_rig


def rig_document():
    from studio.rig_validation import FINGERS

    mapping = dict(MAKEHUMAN_MAPPING)
    parents = {"spine": None, "chest": "spine", "neck": "chest", "head": "neck"}
    for side in ("left", "right"):
        parents[f"{side}_clavicle"] = "chest"
        for parent, child in (("clavicle", "shoulder"), ("shoulder", "elbow"), ("elbow", "wrist")):
            parents[f"{side}_{child}"] = f"{side}_{parent}"
        for finger in FINGERS:
            for joint in (1, 2, 3):
                parents[f"{side}_{finger}_{joint}"] = (
                    f"{side}_wrist" if joint == 1 else f"{side}_{finger}_{joint - 1}"
                )
    bones = [
        {
            "name": name,
            "parent": mapping[parents[key]] if parents[key] else None,
            "length": 0.1,
            "rest_local": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0.1], [0, 0, 0, 1]],
        }
        for key, name in mapping.items()
    ]
    return {
        "bones": bones,
        "bone_mapping": mapping,
        "control_axes": {n: [1, 0, 0] for n in mapping},
        "facial_controls": ["smile", "blink"],
        "units": "metres",
        "coordinate_system": "Blender Z-up right-handed",
    }


def test_complete_rig_validates_and_custom_mapping_is_honoured():
    document = rig_document()
    assert validate_rig(document)["valid"]
    assert not validate_rig(document, {})["valid"]
    result = retarget_rotations({"head": (0, 0, 0, 1)}, joint_map={"head": "different_model_head"})
    assert result == {"different_model_head": (0, 0, 0, 1)}


@pytest.mark.parametrize("change", ["shear", "reflection", "perspective", "nonfinite_axis"])
def test_rig_requires_normalised_right_handed_affine_coordinates(change):
    document = rig_document()
    matrix = document["bones"][0]["rest_local"]
    if change == "shear":
        matrix[0][1] = 0.3
    elif change == "reflection":
        matrix[0][0] = -1
    elif change == "perspective":
        matrix[3][2] = 0.2
    else:
        document["control_axes"]["head"] = [math.nan, 0, 0]
    assert not validate_rig(document)["valid"]


@pytest.mark.parametrize(
    "change", ["missing", "cyclic", "wrong_parent", "nan", "duplicate", "face", "axis"]
)
def test_invalid_rig_fails_loudly(change):
    document = rig_document()
    if change == "missing":
        document["bones"] = document["bones"][:-1]
    elif change == "cyclic":
        document["bones"][0]["parent"] = document["bones"][1]["name"]
    elif change == "wrong_parent":
        document["bones"][-1]["parent"] = None
    elif change == "nan":
        document["bones"][0]["rest_local"][0][0] = math.nan
    elif change == "duplicate":
        document["bone_mapping"]["head"] = document["bone_mapping"]["neck"]
    elif change == "face":
        document["facial_controls"] = []
    else:
        document["control_axes"]["head"] = [0, 0, 0]
    assert not validate_rig(document)["valid"]


def test_local_to_global_hierarchy_respects_parent_rotations():
    document = rig_document()
    bones = document["bones"][:2]
    original = forward_kinematics(bones)
    rotated = forward_kinematics(bones, {bones[0]["name"]: (math.sqrt(0.5), 0, 0, math.sqrt(0.5))})
    assert original[bones[1]["name"]][2][3] == pytest.approx(0.2)
    assert rotated[bones[1]["name"]][1][3] == pytest.approx(-0.1)


@pytest.mark.parametrize("sequence", list(SEQUENCES))
def test_calibration_sequences_are_finite_original_and_return_to_neutral(sequence):
    duration = SEQUENCES[sequence]
    start = sample(sequence, 0)
    end = sample(sequence, duration)
    assert start["left_wrist"] == end["left_wrist"]
    assert start["finger_flexion"] == end["finger_flexion"]
    for frame in (sample(sequence, i * duration / 100) for i in range(101)):
        assert frame["kind"] == "synthetic_calibration" and frame["signed_language"] == "und"
        assert "NOT BSL" in frame["label"]
        assert all(
            0 <= angle <= finger_limit(name) for name, angle in frame["finger_flexion"].items()
        )
        assert all(
            math.isfinite(v) for key in ("left_wrist", "right_wrist", "head") for v in frame[key]
        )


def test_ease_curve_has_zero_endpoint_velocity_and_reach_is_anatomically_bounded():
    assert smoothstep(0) == 0 and smoothstep(1) == 1
    assert smoothstep(1e-4) / 1e-4 < 1e-5
    point, changed = clamp_reach([0, 0, 0], [4, 0, 0], 0.3, 0.25)
    assert changed and 0.2 < math.dist(point, [0, 0, 0]) < 0.55
    with pytest.raises(ValueError):
        clamp_reach([0, 0, 0], [0, 0, 0], 0.3, 0.3)


def test_all_modes_share_the_same_relaxed_boundary_and_combined_transitions_are_continuous():
    baseline = sample("idle", 0)
    for mode in SEQUENCES:
        for time in (0, SEQUENCES[mode]):
            actual = sample(mode, time)
            for key in (
                "left_wrist",
                "right_wrist",
                "finger_flexion",
                "head",
                "face",
                "thumb_opposition",
            ):
                assert actual[key] == baseline[key]
    for boundary in range(2, 30, 2):
        before, after = sample("combined", boundary - 1e-5), sample("combined", boundary + 1e-5)
        assert math.dist(before["left_wrist"], after["left_wrist"]) < 1e-6
        assert (
            max(
                abs(before["finger_flexion"][k] - after["finger_flexion"][k])
                for k in before["finger_flexion"]
            )
            < 1e-6
        )


@pytest.mark.parametrize("layout", ["bottom-right", "bottom-left", "side-by-side"])
def test_caption_band_is_clear_and_avatar_fits_for_all_layouts(layout):
    from studio.pipeline import validated_config
    from studio.placement import placement

    config = validated_config({"layout": layout, "caption_safe": True, "avatar_size": 0.42})
    window = placement(config, 1920, 1080)
    assert window["y"] + window["height"] <= 1080 - window["caption_band"]
    if layout == "side-by-side":
        assert window["x"] >= 960


def test_measured_transparent_margins_allow_a_larger_caption_safe_studio_avatar():
    from studio.pipeline import validated_config
    from studio.placement import placement

    config = validated_config(
        {
            "layout": "side-by-side",
            "avatar_size": 0.42,
            "caption_safe": True,
            "avatar_crop": [0.23, 0, 0.54, 1],
            "protected_regions": [[0, 0, 0.5, 0.8]],
        }
    )
    window = placement(config, 1920, 1080)
    assert window["height"] > 800
    assert window["y"] + window["height"] <= 1080 - window["caption_band"]


@pytest.mark.parametrize(
    "config",
    [
        {"protected_regions": [[0, 0, 1, 1]]},
        {"protected_regions": [[0, 0, float("nan"), 1]]},
        {"protected_regions": [[0.9, 0, 0.2, 0.2]]},
        {"protected_regions": "auto"},
        {"avatar_scale": 1.01},
        {"avatar_scale": float("nan")},
        {"caption_safe": "yes"},
        {"layout": "side-by-side", "avatar_size": 0.6},
    ],
)
def test_unsafe_placement_is_rejected(config):
    from studio.pipeline import validated_config

    with pytest.raises(ValueError):
        validated_config(config)


def test_invalid_glb_and_missing_audited_source_evidence_cannot_be_published(tmp_path, settings):
    import json

    from studio.glb_validation import inspect_glb
    from studio.phase31 import freeze_avatar

    invalid = tmp_path / "invalid.glb"
    invalid.write_bytes(b"not a binary glTF asset")
    with pytest.raises(ValueError):
        inspect_glb(invalid, [])
    settings.STUDIO_ROOT = tmp_path
    directory = tmp_path / "phase31/avatar"
    directory.mkdir(parents=True)
    (directory / "rig-source.json").write_text(json.dumps(rig_document()))
    with pytest.raises(ValueError, match="licence evidence"):
        freeze_avatar()


def test_encoder_rejects_filter_injection_before_opening_files_or_starting_media_processes():
    from studio.phase31_cli import encode

    with pytest.raises(ValueError, match="background"):
        encode("idle", "red;movie=https://example.org/file")


def test_individual_finger_pulses_have_visible_amplitude_and_leave_other_fingers_relaxed():
    values = [sample("individual-fingers", n / 100) for n in range(501)]
    assert max(f["finger_flexion"]["left_index_1"] for f in values) > 0.6
    frame = max(values, key=lambda f: f["finger_flexion"]["left_index_1"])
    assert frame["finger_flexion"]["left_middle_1"] == pytest.approx(0.07)


def test_review_encoding_preserves_draft_defaults_and_rejects_unknown_profiles():
    from studio.pipeline import validated_config

    assert validated_config({})["video_quality"] == "draft"
    assert validated_config({"video_quality": "review"})["video_quality"] == "review"
    with pytest.raises(ValueError):
        validated_config({"video_quality": "unknown"})


def test_browser_axes_are_measured_relative_to_the_loaded_neutral_quaternion():
    from studio.glb_validation import delta_axis
    from studio.rig import multiply

    neutral = (0, math.sin(0.1), 0, math.cos(0.1))
    target = multiply(neutral, (math.sin(0.3), 0, 0, math.cos(0.3)))
    assert delta_axis(neutral, target) == pytest.approx([1, 0, 0])
    assert delta_axis(neutral, tuple(-v for v in target)) == pytest.approx([1, 0, 0])
    with pytest.raises(ValueError):
        delta_axis(neutral, neutral)


def test_interrupted_clip_cannot_encode_stale_frames(tmp_path, settings):
    import json

    from studio.phase31_cli import encode

    settings.STUDIO_ROOT = tmp_path
    folder = tmp_path / "phase31/clips/idle"
    folder.mkdir(parents=True)
    (folder / "motion-report.json").write_text(json.dumps({"fps": 24}))
    (folder / "render-state.json").write_text(
        json.dumps({"complete": False, "specification": {"fps": 24}})
    )
    with pytest.raises(ValueError, match="render is incomplete"):
        encode("idle")


def test_hinge_flexion_preserves_neutral_and_uses_distinct_phalange_limits():
    from studio.calibration import flexion_quaternion, hinge_axis

    source = [0.86, -0.37, 0.34]
    length = math.sqrt(sum(x * x for x in source))
    source = [x / length for x in source]
    hinge = hinge_axis(source)
    assert hinge[1] == 0 and math.sqrt(sum(x * x for x in hinge)) == pytest.approx(1)
    neutral = flexion_quaternion("left_index_1", 0.07, source, hinge)
    assert neutral[:3] == pytest.approx([x * math.sin(0.07 / 2) for x in source])
    assert sum(
        x * x for x in flexion_quaternion("left_index_2", 100, source, hinge)
    ) == pytest.approx(1)
    with pytest.raises(ValueError):
        hinge_axis([0, 1, 0])
    closed = sample("hands", 3.375)
    assert closed["finger_flexion"]["left_index_2"] > 1.5
    assert closed["thumb_opposition_by_hand"]["left"] > 0.7
    assert closed["palm_presentation"] == 1


def test_incomplete_hinge_calibration_is_rejected_instead_of_silently_falling_back():
    document = rig_document()
    document["hinge_axes"] = {"left_index_1": [0, 1, 0]}
    assert not validate_rig(document)["valid"]


def test_external_texture_dependencies_are_hash_checked_and_root_confined(tmp_path):
    from studio.phase31_cli import verify_sources
    from studio.storage import digest

    assets = tmp_path / "assets"
    assets.mkdir()
    texture = assets / "fixture.png"
    texture.write_bytes(b"synthetic texture fixture")
    document = {"source_files": [{"path": "fixture.png", "sha256": digest(texture)}]}
    assert verify_sources(document, assets) == 1
    texture.write_bytes(b"changed")
    with pytest.raises(ValueError):
        verify_sources(document, assets)
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"synthetic")
    document["source_files"] = [{"path": "../outside.png", "sha256": digest(outside)}]
    with pytest.raises(ValueError):
        verify_sources(document, assets)
