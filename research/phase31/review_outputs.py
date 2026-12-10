"""Verify actual short files and extract labelled review PNGs; never synthesise screenshots."""

import argparse
import json
import subprocess
import sys
from fractions import Fraction
from html import escape
from pathlib import Path

sys.path.insert(0, "/app")
from studio.calibration import SEQUENCES  # noqa: E402
from studio.pipeline import MediaRunner, probe  # noqa: E402
from studio.storage import atomic_json, digest, root  # noqa: E402

CLIPS = ("idle", "upper-body", "hands", "face", "combined")
SHOTS = (
    ("neutral", "idle", 0.0),
    ("raised-hands", "upper-body", 4 / 3),
    ("open-hands", "upper-body", 1.0),
    ("closed-hands", "hands", 3.375),
    ("independent-fingers", "combined", 13.0),
    ("wrist-rotation", "upper-body", 5.0),
    ("facial-expression", "face", 4 / 3),
    ("both-hands-near-face", "combined", 21.0),
)


def alpha_sample(path, x, y):
    result = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-vf",
            f"format=rgba,crop=1:1:{x}:{y}",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    if len(result.stdout) != 4:
        raise ValueError("Invalid actual alpha sample")
    return result.stdout[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--available", action="store_true", help="Explicit partial review of completed files only"
    )
    args = parser.parse_args()
    base = root() / "phase31"
    directory = base / "verification"
    runner = MediaRunner(directory)
    verified = {}
    for name in CLIPS:
        folder = base / "clips" / name
        state = folder / "render-state.json"
        ready = (folder / "encoding-metrics.json").exists() and (
            not state.exists() or json.loads(state.read_text())["complete"]
        )
        if not ready:
            if args.available:
                continue
            raise ValueError(f"Acceptance output is not complete: {name}")
        receipt = json.loads((folder / "encoding-metrics.json").read_text())
        report = json.loads((folder / "motion-report.json").read_text())
        for filename, key in (
            ("avatar.mp4", "output_sha256"),
            ("alpha.mov", "alpha_sha256"),
            ("motion-report.json", "motion_report_sha256"),
            ("exercise.glb", "glb_sha256"),
        ):
            if digest(folder / filename) != receipt.get(key):
                raise ValueError(f"Output integrity binding failed: {name}/{filename}")
        data = probe(folder / "avatar.mp4")
        video = next(s for s in data["streams"] if s["codec_type"] == "video")
        expected = SEQUENCES[name] * report["fps"]
        if (
            video["codec_name"] != "h264"
            or [video["width"], video["height"]] != [1920, 1080]
            or int(video["nb_frames"]) != expected
            or Fraction(video["avg_frame_rate"]) != report["fps"]
            or abs(float(video["duration"]) - SEQUENCES[name]) > 0.001
        ):
            raise ValueError(f"Actual video geometry/timing failed: {name}")
        alpha = probe(folder / "alpha.mov")["streams"][0]
        if alpha["codec_name"] != "qtrle" or alpha["pix_fmt"] != "argb":
            raise ValueError("Intermediate lost its alpha format")
        samples = {
            "corner": alpha_sample(folder / "alpha.mov", 0, 0),
            "chest": alpha_sample(folder / "alpha.mov", 960, 540),
        }
        if samples != {"corner": 0, "chest": 255}:
            raise ValueError("Actual alpha pixels failed")
        runner.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "2",
                "-i",
                str(folder / "alpha.mov"),
                "-f",
                "null",
                "-",
            ]
        )
        metrics = json.loads((folder / "render-metrics.json").read_text())
        verified[name] = {
            "duration_seconds": float(video["duration"]),
            "fps": report["fps"],
            "frames": expected,
            "resolution": [1920, 1080],
            "codec": video["codec_name"],
            "alpha_samples": samples,
            "alpha_full_decode": "passed",
            "mp4_full_decode": "passed during encode",
            "output_bytes": (folder / "avatar.mp4").stat().st_size,
            "sha256": receipt["output_sha256"],
            "render_metrics": metrics,
            "hands_outside_safe_frame": report["hands_outside_safe_frame_count"],
        }
    shots = []
    screenshots = base / "screenshots"
    screenshots.mkdir(exist_ok=True)
    for name, sequence, seconds in SHOTS:
        if sequence not in verified:
            continue
        source = base / "clips" / sequence / "avatar.mp4"
        target = screenshots / f"{name}.png"
        runner.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(source),
                "-ss",
                str(seconds),
                "-frames:v",
                "1",
                str(target),
            ]
        )
        shots.append(
            {
                "name": name,
                "source_sequence": sequence,
                "seconds": seconds,
                "source_sha256": digest(source),
                "path": str(target.relative_to(base)),
                "sha256": digest(target),
            }
        )
    atomic_json(
        base / "benchmark-results.json",
        {
            "complete": len(verified) == len(CLIPS),
            "clips": verified,
            "screenshots": shots,
            "verification_metrics": runner.metrics,
            "timing_scope": "Successful final passes; discarded experiments are in separate logs",
            "browser_webgl": "not evaluated",
            "external_player": "not verified",
            "validated_bsl": False,
        },
    )
    if len(verified) == len(CLIPS):
        cards = "".join(
            f"<section><h2>{escape(name)} — {row['duration_seconds']:g}s / {row['fps']}fps</h2>"
            f'<video controls preload="metadata" src="clips/{name}/avatar.mp4"></video></section>'
            for name, row in verified.items()
        )
        images = "".join(
            f'<figure><a href="{shot["path"]}">'
            f'<img src="{shot["path"]}" alt="{escape(shot["name"])}"></a>'
            f"<figcaption>{escape(shot['name'])} — {escape(shot['source_sequence'])} "
            f"at {shot['seconds']:g}s</figcaption></figure>"
            for shot in shots
        )
        lecture = ""
        result_path = base / "lecture/result.json"
        if result_path.exists():
            result = json.loads(result_path.read_text())
            if (
                result["metrics"]["full_decode"] != "passed"
                or not result["metrics"]["audio_packet_copy_verified"]
                or digest(base / "lecture/combined.mp4") != result["sha256"]
            ):
                raise ValueError("Collected lecture evidence does not match its actual output")
            lecture = (
                '<h2>One-minute own synthetic lecture</h2><video controls preload="metadata" '
                'src="lecture/combined.mp4"></video>'
                "<p>Six repeats of the ten-second technical exercise. "
                "Original generated audio retained; this is not translation.</p>"
            )
        template = Path(__file__).with_name("review_template.html").read_text(encoding="utf-8")
        for marker, value in (("LECTURE", lecture), ("CARDS", cards), ("IMAGES", images)):
            template = template.replace("{{" + marker + "}}", value)
        (base / "review.html").write_text(template, encoding="utf-8")
    print(
        json.dumps(
            {
                "verified_clips": len(verified),
                "actual_screenshots": len(shots),
                "complete": len(verified) == len(CLIPS),
            }
        )
    )


if __name__ == "__main__":
    main()
