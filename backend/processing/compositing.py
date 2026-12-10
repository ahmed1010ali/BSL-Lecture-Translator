"""Synthetic media smoke test only. No human video, avatar or BSL translation inputs."""

import json
import subprocess
from pathlib import Path


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
    if result.returncode:
        raise RuntimeError("Synthetic media command failed: " + result.stderr[-1000:])
    return result.stdout


def synthetic_composite(output_root):
    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    lecture, marker, captions, final = [
        root / name
        for name in (
            "synthetic-lecture.mp4",
            "synthetic-marker.mp4",
            "synthetic-captions.srt",
            "synthetic-composite.mp4",
        )
    ]
    captions.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\nSYNTHETIC TECHNICAL TEST - NOT BSL\n", encoding="utf-8"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=640x360:r=25:d=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(lecture),
        ]
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=yellow:s=120x120:r=25:d=2",
            "-vf",
            "drawbox=x=20+10*t:y=20:w=30:h=30:color=red:t=fill",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(marker),
        ]
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(lecture),
            "-i",
            str(marker),
            "-i",
            str(captions),
            "-filter_complex",
            "[0:v][1:v]overlay=W-w-10:H-h-10,"
            "drawtext=text='SYNTHETIC TEST - NOT BSL':fontcolor=white:fontsize=22:x=10:y=10[v]",
            "-map",
            "[v]",
            "-map",
            "0:a:0",
            "-map",
            "2:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-c:s",
            "mov_text",
            "-t",
            "2",
            "-movflags",
            "+faststart",
            str(final),
        ]
    )
    props = json.loads(
        run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(final)])
    )
    types = {stream["codec_type"] for stream in props["streams"]}
    if (
        not {"video", "audio", "subtitle"} <= types
        or not 1.9 <= float(props["format"]["duration"]) <= 2.2
    ):
        raise RuntimeError("Synthetic compositor failed stream/duration verification")
    # Full decode validates more than an MP4 signature/header.
    run(["ffmpeg", "-v", "error", "-i", str(final), "-f", "null", "-"])
    receipt = {
        "kind": "synthetic_technical_test",
        "is_bsl_translation": False,
        "duration_seconds": float(props["format"]["duration"]),
        "streams": sorted(types),
        "audio_mode": "copied_from_synthetic_lecture",
        "caption_mode": "mov_text",
        "ffmpeg": run(["ffmpeg", "-version"]).splitlines()[0],
    }
    (root / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt
