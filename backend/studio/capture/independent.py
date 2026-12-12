"""Permission-controlled extraction/visualisation, with no avatar imports or asset access."""

import json
import time
from pathlib import Path

from studio.pipeline import InterruptedRender, MediaRunner
from studio.storage import atomic_json, digest, private_path

from .filters import filter_motion
from .normalisation import benchmark as normalisation_benchmark
from .normalisation import normalise
from .observations import observation_report, with_masks
from .providers import provider
from .rights import require_capture
from .schema import config, validate
from .source import probe_capture


def process_independent(
    source,
    directory,
    options,
    *,
    mode,
    context,
    cancelled,
    heartbeat,
    raw_fixture=None,
    normalise_motion=False,
):
    if context is None:
        raise ValueError("Independent capture requires a file-specific authorisation context")

    def guard(verify=False):
        if cancelled():
            raise InterruptedRender("cancelled")
        if hasattr(context, "refresh"):
            context.refresh()
        require_capture(context, extracting=True, verify_file=verify, mode=mode)
        heartbeat()

    guard(verify=True)
    source = Path(source).resolve()
    if source != private_path(context.source_path):
        raise ValueError("Source does not match authorised private reference")
    options = config({"max_gap_ms": 0, **options})
    directory = Path(directory)
    runner = MediaRunner(directory, cancelled=cancelled, heartbeat=guard)
    if raw_fixture is None:
        source_probe = probe_capture(source)
        runner.run(["ffmpeg", "-v", "error", "-i", str(source), "-map", "0:v:0", "-f", "null", "-"])
        before = dict(runner.metrics)
        runner.run(provider("mediapipe_tasks").extract(source, directory / "detector.json"))
        raw = validate(json.loads((directory / "detector.json").read_text()))
        if raw["origin"] != "authorised_recording" or raw["source_sha256"] != context.source_sha256:
            raise ValueError("Detector output source mismatch")
        wall = runner.metrics["wall_seconds"] - before["wall_seconds"]
        cpu = runner.metrics["cpu_seconds"] - before["cpu_seconds"]
        inference = {
            "wall_seconds": wall,
            "sampled_cpu_seconds": cpu,
            "cpu_percent_of_one_core": 100 * cpu / wall if wall else None,
            "sampled_peak_rss_bytes": runner.metrics["peak_rss_bytes"],
            "frames_per_second": len(raw["frames"]) / wall if wall else None,
        }
    else:
        raw = validate(raw_fixture)
        if raw["origin"] != "synthetic_test":
            raise ValueError("Only internal synthetic fixtures may bypass inference")
        source_probe, inference = None, None
    raw = with_masks(raw)
    raw["processing_mode"] = mode
    raw["avatar_generated"] = False
    atomic_json(directory / "raw.json", raw)
    processed = with_masks(filter_motion(raw, options), original=raw)
    atomic_json(directory / "processed.json", processed)
    quality = {
        "processing_mode": mode,
        "raw": observation_report(raw),
        "processed": observation_report(processed),
        "validated_bsl": False,
        "human_acceptance": "pending",
        "avatar_generated": False,
    }
    atomic_json(directory / "diagnostics.json", quality)
    files = {
        "raw": ("raw.json", "application/json"),
        "processed": ("processed.json", "application/json"),
        "diagnostics": ("diagnostics.json", "application/json"),
    }
    if raw_fixture is None:
        files["detector"] = ("detector.json", "application/json")
    if normalise_motion:
        guard(verify=True)
        if source_probe is not None:
            video = next(s for s in source_probe["streams"] if s["codec_type"] == "video")
            aspect = video["width"] / video["height"]
        else:
            # Internal fixtures must declare geometry; a human input never takes this path.
            aspect = raw.get("image_aspect_ratio")
        started, cpu_started = time.perf_counter(), time.process_time()
        normalised = normalise(raw, image_aspect_ratio=aspect)
        measures = normalisation_benchmark(raw, normalised)
        measures.update(
            wall_seconds=time.perf_counter() - started,
            cpu_seconds=time.process_time() - cpu_started,
        )
        guard(verify=True)
        atomic_json(directory / "normalised.json", normalised)
        atomic_json(directory / "normalisation-benchmark.json", measures)
        files.update(
            {
                "normalised": ("normalised.json", "application/json"),
                "normalisation_benchmark": ("normalisation-benchmark.json", "application/json"),
            }
        )
        quality["normalisation"] = measures
        atomic_json(directory / "diagnostics.json", quality)
    if mode == "visualise":
        guard(verify=True)
        runner.run(
            [
                "python",
                "/capture-tools/visualise_motion.py",
                "--directory",
                str(directory),
                "--source",
                str(source),
            ]
            + (["--normalised"] if normalise_motion else [])
        )
        if normalise_motion:
            files.update(
                {
                    "normalised_skeleton": ("normalised-skeleton.mp4", "video/mp4"),
                    "motion_comparison": ("motion-comparison.mp4", "video/mp4"),
                }
            )
        files.update(
            {
                "overlay": ("overlay.mp4", "video/mp4"),
                "skeleton": ("skeleton.mp4", "video/mp4"),
                "visual_timing": ("preview-timing.json", "application/json"),
            }
        )
    guard(verify=True)
    benchmark = {
        "processing_mode": mode,
        "source_sha256": context.source_sha256,
        "inference": inference,
        "resource_sampling_note": (
            "Process-tree CPU/RSS sampled at 200 ms; not an exact hardware maximum"
        ),
        "processed_frames": len(raw["frames"]),
        "raw_origin": raw["origin"],
        "source_probe": source_probe,
        "provider": raw.get("provider"),
        "runner": runner.metrics,
        "validated_bsl": False,
        "output_bytes": {
            name: (directory / path).stat().st_size for name, (path, _) in files.items()
        },
    }
    atomic_json(directory / "benchmark.json", benchmark)
    files["benchmark"] = ("benchmark.json", "application/json")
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
