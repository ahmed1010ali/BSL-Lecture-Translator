"""Isolated professional avatar generation/rendering utilities; no network or model downloads."""

import argparse
import json
import os
import re
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from .pipeline import FONT, MediaRunner, probe
from .storage import atomic_json, digest, root


def verify_sources(document, assets):
    assets = Path(assets).resolve()
    entries = document.get("source_files", [])
    if not entries:
        raise ValueError("Avatar source file inventory is missing")
    verified = set()
    for entry in entries:
        path = (assets / entry["path"]).resolve()
        if not path.is_relative_to(assets) or not path.is_file() or digest(path) != entry["sha256"]:
            raise ValueError("Avatar source dependency changed or escaped its asset root")
        verified.add(path)
    return len(verified)


def build():
    directory = root() / "phase31/avatar"
    runner = MediaRunner(directory)
    runner.run(
        [
            os.environ.get("BLENDER_PHASE31", "/opt/blender/blender"),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            "/quality-tools/build_avatar.py",
            "--",
            "--output",
            str(directory),
        ]
    )
    atomic_json(directory / "build-metrics.json", runner.metrics)


def render(sequence, fps=24, samples=16, still=False, no_render=False):
    from .calibration import SEQUENCES

    if sequence not in SEQUENCES or not 12 <= fps <= 30 or not 4 <= samples <= 128:
        raise ValueError("Invalid quality render configuration")
    source = root() / "phase31/avatar/educator-source.blend"
    source_document = json.loads((source.parent / "rig-source.json").read_text())
    verified_sources = verify_sources(source_document, "/assets")
    output = root() / f"phase31/clips/{sequence}"
    output.mkdir(parents=True, exist_ok=True)
    specification = {
        "sequence": sequence,
        "fps": fps,
        "samples": samples,
        "source_sha256": digest(source),
        "rig_source_sha256": digest(source.parent / "rig-source.json"),
        "math_kernel_sha256": digest(Path(__file__).with_name("rig.py")),
        "renderer_sha256": digest(Path("/quality-tools/animate_avatar.py")),
        "calibration_sha256": digest(Path(__file__).with_name("calibration.py")),
        "engine": os.environ.get("PHASE31_RENDER_ENGINE", "CYCLES"),
    }
    if not still and not no_render:
        atomic_json(
            output / "render-state.json", {"complete": False, "specification": specification}
        )
    runner = MediaRunner(output)
    args = [
        os.environ.get("BLENDER_PHASE31", "/opt/blender/blender"),
        "--background",
        "--disable-autoexec",
        str(source),
        "--python-exit-code",
        "1",
        "--threads",
        "8",
        "--python",
        "/quality-tools/animate_avatar.py",
        "--",
        "--output",
        str(output),
        "--sequence",
        sequence,
        "--fps",
        str(fps),
        "--samples",
        str(samples),
    ]
    if os.environ.get("PHASE31_RENDER_ENGINE") == "BLENDER_EEVEE_NEXT":
        args = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24"] + args
    if still:
        args += ["--still"]
    if no_render:
        args += ["--no-render"]
    runner.run(args)
    atomic_json(
        output
        / (
            "still-metrics.json"
            if still
            else "calibration-metrics.json"
            if no_render
            else "render-metrics.json"
        ),
        {
            **runner.metrics,
            "avatar_source_sha256": digest(source),
            "sequence": sequence,
            "fps": fps,
            "samples": samples,
            "verified_source_files": verified_sources,
            "specification": specification,
        },
    )
    if not still and not no_render:
        atomic_json(
            output / "render-state.json", {"complete": True, "specification": specification}
        )


def encode(sequence, background="#303845"):
    from .calibration import SEQUENCES, WARNING

    if sequence not in SEQUENCES or not re.fullmatch(r"#[0-9a-fA-F]{6}", background):
        raise ValueError("Invalid sequence or background colour")
    folder = root() / f"phase31/clips/{sequence}"
    manifest = json.loads((folder / "motion-report.json").read_text())
    fps = manifest["fps"]
    expected = fps * SEQUENCES[sequence]
    state_path = folder / "render-state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if not state["complete"] or state["specification"]["fps"] != fps:
            raise ValueError("Frame render is incomplete or its configuration changed")
        specification = state["specification"]
        for field, path in (
            ("rig_source_sha256", root() / "phase31/avatar/rig-source.json"),
            ("math_kernel_sha256", Path(__file__).with_name("rig.py")),
        ):
            if specification.get(field) and specification[field] != digest(path):
                raise ValueError("Rig calibration changed; render again before encoding")
        if (
            specification["source_sha256"]
            != digest(root() / "phase31/avatar/educator-source.blend")
            or specification["renderer_sha256"] != digest(Path("/quality-tools/animate_avatar.py"))
            or specification["calibration_sha256"]
            != digest(Path(__file__).with_name("calibration.py"))
        ):
            raise ValueError("Frame source or calibration changed; render again before encoding")
    if not all((folder / f"frames/frame-{i:04d}.png").is_file() for i in range(1, expected + 1)):
        raise ValueError("Actual frame sequence is incomplete")
    label = folder / "warning.txt"
    label.write_text(WARNING, encoding="utf-8")
    runner = MediaRunner(folder)
    runner.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            str(fps),
            "-start_number",
            "1",
            "-i",
            str(folder / "frames/frame-%04d.png"),
            "-frames:v",
            str(expected),
            "-c:v",
            "qtrle",
            "-pix_fmt",
            "argb",
            str(folder / "alpha.mov"),
        ]
    )
    runner.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(folder / "alpha.mov"),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            f"color=c=0x{background[1:]}:s=1920x1080:r={fps}:d={SEQUENCES[sequence]}[bg];"
            f"[bg][0:v]overlay=shortest=1,drawtext=fontfile={FONT}:textfile={label}:fontsize=30:"
            "fontcolor=white:box=1:boxcolor=black@0.6:x=24:y=24[out]",
            "-map",
            "[out]",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(folder / "avatar.mp4"),
        ]
    )
    runner.run(["ffmpeg", "-v", "error", "-i", str(folder / "avatar.mp4"), "-f", "null", "-"])
    atomic_json(
        folder / "encoding-metrics.json",
        {
            **runner.metrics,
            "probe": probe(folder / "avatar.mp4"),
            "output_sha256": digest(folder / "avatar.mp4"),
            "motion_report_sha256": digest(folder / "motion-report.json"),
            "glb_sha256": digest(folder / "exercise.glb"),
            "alpha_sha256": digest(folder / "alpha.mov"),
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("build", "render", "encode"))
    parser.add_argument("--sequence", default="idle")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--background", default="#303845")
    parser.add_argument("--still", action="store_true")
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args()
    if args.action == "build":
        build()
    elif args.action == "render":
        render(args.sequence, args.fps, args.samples, args.still, args.no_render)
    else:
        encode(args.sequence, args.background)
    print(json.dumps({"action": args.action, "sequence": args.sequence, "complete": True}))


if __name__ == "__main__":
    main()
