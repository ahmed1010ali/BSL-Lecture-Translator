"""Fail-closed publication of measured, immutable synthetic avatar artefacts."""

import json
import shutil

from .calibration import SEQUENCES
from .glb_validation import inspect_glb
from .pipeline import digest_json
from .rig_validation import validate_rig
from .storage import atomic_json, digest, private_path

MPFB_SHA = "b50c69cea33cce250ca49d838079904da7fb84a21943f3cb7fc5a9bb3e0165f8"
PACK_SHA = "b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107"


def freeze_avatar(*, require_all_videos=True):
    source = json.loads(private_path("phase31/avatar/rig-source.json").read_text())
    validation = validate_rig(source)
    if not validation["valid"]:
        raise ValueError("Cannot publish an invalid rig")
    receipt = source.get("download_receipt", {})
    hashes = {entry["sha256"] for entry in receipt.get("downloads", [])}
    if not {MPFB_SHA, PACK_SHA} <= hashes or "CC0" not in source.get("asset_licence", {}).get(
        "text", ""
    ):
        raise ValueError("Audited avatar source licence evidence is missing")
    files = {"avatar/rig-source.json": digest(private_path("phase31/avatar/rig-source.json"))}
    quality = {}
    for name in SEQUENCES:
        directory = private_path(f"phase31/clips/{name}")
        report = json.loads((directory / "motion-report.json").read_text())
        if (
            not report["rig_validation"]["valid"]
            or report["hands_outside_safe_frame_count"]
            or report["duration_seconds"] != SEQUENCES[name]
            or report["linguistic_validation"]
        ):
            raise ValueError(f"Incomplete measured calibration: {name}")
        if any(
            not 0.24 <= point[0] <= 0.76
            for frame in report["frames"]
            for point in frame["projected_hand_points"]
        ):
            raise ValueError("Motion enters the transparent margins used by compositing")
        quality[name] = {
            key: report[key]
            for key in (
                "duration_seconds",
                "fps",
                "hands_outside_safe_frame_count",
                "collision_warning_count",
                "limits",
            )
        }
        quality[name]["glb"] = inspect_glb(
            directory / "exercise.glb", source["bone_mapping"].values()
        )
        required = [
            "exercise.glb",
            "motion-report.json",
            "rig-validation.json",
        ]
        required += (
            ["calibration-metrics.json"]
            if (directory / "calibration-metrics.json").exists()
            else ["render-metrics.json"]
        )
        offline_required = name in ("idle", "upper-body", "hands", "face", "combined")
        offline_present = (directory / "encoding-metrics.json").exists()
        state_path = directory / "render-state.json"
        state_complete = not state_path.exists() or json.loads(state_path.read_text())["complete"]
        offline_present = offline_present and state_complete
        if offline_required and (require_all_videos or name == "upper-body" or offline_present):
            if not state_complete:
                raise ValueError(f"Offline frames are still rendering: {name}")
            required += ["alpha.mov", "avatar.mp4", "encoding-metrics.json", "render-metrics.json"]
            encoded = json.loads((directory / "encoding-metrics.json").read_text())
            rendered = json.loads((directory / "render-metrics.json").read_text())
            if (
                encoded["output_sha256"] != digest(directory / "avatar.mp4")
                or encoded.get("motion_report_sha256") != digest(directory / "motion-report.json")
                or encoded.get("glb_sha256") != digest(directory / "exercise.glb")
                or encoded.get("alpha_sha256") != digest(directory / "alpha.mov")
                or rendered["avatar_source_sha256"]
                != digest(private_path("phase31/avatar/educator-source.blend"))
            ):
                raise ValueError("Offline render integrity/source evidence changed")
        for filename in required:
            path = directory / filename
            files[f"clips/{name}/{filename}"] = digest(path)
    expected_fingers = {
        bone
        for canonical, bone in source["bone_mapping"].items()
        if any(
            f"_{finger}_" in canonical for finger in ("thumb", "index", "middle", "ring", "pinky")
        )
    }
    if not expected_fingers <= set(quality["individual-fingers"]["glb"]["animated_rotation_bones"]):
        raise ValueError("Independent finger calibration is not actually animated")
    if not set(source["facial_controls"]) <= set(quality["face"]["glb"]["animated_morphs"]):
        raise ValueError("Facial controls are present but not actually animated")
    version = digest_json(files)
    base = f"phase31/versions/{version}"
    for relative, expected in files.items():
        destination = private_path(f"{base}/{relative}")
        if destination.exists():
            if digest(destination) != expected:
                raise ValueError("Immutable avatar version changed")
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(private_path(f"phase31/{relative}"), destination)
    exercises = {}
    for name in SEQUENCES:
        entry = {
            "path": f"{base}/clips/{name}/exercise.glb",
            "sha256": files[f"clips/{name}/exercise.glb"],
            "document_path": f"{base}/clips/{name}/motion-report.json",
            "document_sha256": files[f"clips/{name}/motion-report.json"],
            "duration_seconds": SEQUENCES[name],
            "fps": quality[name]["fps"],
        }
        if f"clips/{name}/avatar.mp4" in files:
            entry.update(
                preview_path=f"{base}/clips/{name}/avatar.mp4",
                preview_sha256=files[f"clips/{name}/avatar.mp4"],
            )
        exercises[name] = entry
    primary = "clips/upper-body"
    manifest = {
        "profile_version": "phase31",
        "compositing_crop": [0.23, 0, 0.54, 1],
        "acceptance_videos_complete": all(
            f"clips/{n}/avatar.mp4" in files
            for n in ("idle", "upper-body", "hands", "face", "combined")
        ),
        "source_manifest": receipt,
        "rig_source": source,
        "rig_validation": validation,
        "motion_quality": quality,
        "gltf_control_axes": {
            canonical: quality["individual-fingers"]["glb"]["measured_local_delta_axes"][bone]
            for canonical, bone in source["bone_mapping"].items()
            if any(
                f"_{finger}_" in canonical
                for finger in ("thumb", "index", "middle", "ring", "pinky")
            )
        },
        "joint_exercises": exercises,
        "alpha_clip_sha256": files[f"{primary}/alpha.mov"],
        "preview_sha256": files[f"{primary}/avatar.mp4"],
        "cache_key": version,
        "rig": {"resolution": [1920, 1080], "fps": quality["upper-body"]["fps"]},
    }
    atomic_json(private_path(f"{base}/manifest.json"), manifest)
    return base, manifest, files[f"{primary}/exercise.glb"]
