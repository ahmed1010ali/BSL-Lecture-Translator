"""One bounded pipeline for real capture and explicitly synthetic calibration inputs."""

import json
from pathlib import Path

from studio.pipeline import MediaRunner, probe
from studio.storage import atomic_json, digest, private_path

from .encoding import preview_command
from .filters import filter_motion
from .modes import processing_mode
from .providers import provider
from .schema import LABEL, config, validate

APPROVED_NATIVE_SHA = "e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e"


def process(
    source,
    directory,
    options,
    *,
    cancelled=lambda: False,
    heartbeat=lambda: None,
    raw_fixture=None,
    render=True,
    expected_rig=None,
    mode="avatar",
    context=None,
    normalise_motion=False,
):
    mode = processing_mode(mode)
    if normalise_motion and mode == "avatar":
        raise ValueError("Normalised observations are independent of avatar reproduction")
    if mode != "avatar":
        from .independent import process_independent

        return process_independent(
            source,
            directory,
            options,
            mode=mode,
            context=context,
            cancelled=cancelled,
            heartbeat=heartbeat,
            raw_fixture=raw_fixture,
            normalise_motion=normalise_motion,
        )
    # The historical avatar path and defaults remain explicit, including render=False GLBs.
    from studio.phase31_cli import verify_sources

    from .quality import diagnostics
    from .retarget import constraints

    options = config(options)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    runner = MediaRunner(directory, cancelled=cancelled, heartbeat=heartbeat)
    rig_path = private_path("phase31/avatar/rig-source.json")
    native = rig_path.parent / "educator-source.blend"
    if digest(native) != APPROVED_NATIVE_SHA:
        raise ValueError("Approved avatar source changed")
    rig = json.loads(rig_path.read_text())
    if expected_rig is not None and rig != expected_rig:
        raise ValueError("Selected avatar rig does not match calibrated native source")
    verify_sources(rig, "/assets")
    if raw_fixture is None:
        data = probe(source)
        video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
        duration = float(data["format"]["duration"])
        if not video or not 0 < duration <= 60 or video["width"] > 3840 or video["height"] > 2160:
            raise ValueError("Capture requires a video <=60 seconds and <=3840x2160")
        runner.run(provider("mediapipe_tasks").extract(source, directory / "raw.json"))
        raw = validate(json.loads((directory / "raw.json").read_text()))
        if raw["origin"] != "authorised_recording" or raw["source_sha256"] != digest(source):
            raise ValueError("Capture provenance mismatch")
    else:
        raw = validate(raw_fixture)
        if raw["origin"] != "synthetic_test":
            raise ValueError("Only original synthetic fixtures may bypass inference")
        atomic_json(directory / "raw.json", raw)
    filtered = filter_motion(raw, options)
    atomic_json(directory / "filtered.json", filtered)
    quality = {
        "raw": diagnostics(raw),
        "filtered": diagnostics(filtered),
        "label": LABEL,
        "validated_bsl": False,
        "avatar_native_sha256": digest(native),
        "human_acceptance": "pending"
        if raw["origin"] == "synthetic_test"
        else "needs human review",
    }
    atomic_json(directory / "diagnostics.json", quality)
    try:
        for name, doc in (("raw", raw), ("filtered", filtered)):
            atomic_json(directory / f"{name}-constraints.json", constraints(doc, rig, options))
    except ValueError as error:
        quality["retargeting_status"] = "needs_review"
        quality["retargeting_warning"] = str(error)
        atomic_json(directory / "diagnostics.json", quality)
        manifest = {
            name: {
                "path": str(
                    (directory / f"{name}.json").relative_to(private_path("phase32").parent)
                ).replace("\\", "/"),
                "sha256": digest(directory / f"{name}.json"),
                "mime": "application/json",
            }
            for name in ("raw", "filtered", "diagnostics")
        }
        atomic_json(directory / "output-manifest.json", manifest)
        atomic_json(directory / "benchmark.json", runner.metrics)
        return manifest, quality
    for name in ("raw", "filtered"):
        output = directory / name
        command = [
            "/opt/blender/blender",
            "--background",
            "--disable-autoexec",
            str(native),
            "--python-exit-code",
            "1",
            "--threads",
            "8",
            "--python",
            "/capture-tools/render_capture.py",
            "--",
            "--constraints",
            str(directory / f"{name}-constraints.json"),
            "--rig",
            str(rig_path),
            "--output",
            str(output),
        ]
        if not render:
            command.append("--no-render")
        runner.run(command)
        if render:
            runner.run(preview_command(output, synthetic=raw["origin"] == "synthetic_test"))
            runner.run(
                ["ffmpeg", "-v", "error", "-i", str(output / "avatar.mp4"), "-f", "null", "-"]
            )
    runner.run(
        [
            "python",
            "/capture-tools/comparisons.py",
            "--directory",
            str(directory),
            *(["--source", str(source)] if raw_fixture is None else []),
            *([] if render else ["--no-avatar-video"]),
        ]
    )
    quality["retargeting"] = json.loads((directory / "quality-benchmark.json").read_text())
    atomic_json(directory / "diagnostics.json", quality)
    atomic_json(directory / "benchmark.json", runner.metrics)
    files = {
        "raw": ("raw.json", "application/json"),
        "filtered": ("filtered.json", "application/json"),
        "constraints": ("filtered-constraints.json", "application/json"),
        "diagnostics": ("diagnostics.json", "application/json"),
        "avatar": ("filtered/avatar.glb", "model/gltf-binary"),
        "raw-avatar": ("raw/avatar.glb", "model/gltf-binary"),
        "measurements": ("filtered/measurements.json", "application/json"),
    }
    if render:
        files.update(
            {
                "preview": ("filtered/avatar.mp4", "video/mp4"),
                "unsmoothed": ("raw/avatar.mp4", "video/mp4"),
                **{
                    k: (f"{k}.mp4", "video/mp4")
                    for k in ("overlay", "skeleton", "comparison", "smoothing", "hands", "face")
                },
            }
        )
    manifest = {
        name: {
            "path": str((directory / path).relative_to(private_path("phase32").parent)).replace(
                "\\", "/"
            ),
            "sha256": digest(directory / path),
            "mime": mime,
        }
        for name, (path, mime) in files.items()
    }
    atomic_json(directory / "output-manifest.json", manifest)
    return manifest, quality
