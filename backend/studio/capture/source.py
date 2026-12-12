"""Bounded local MP4/WebM validation for capture, independent of lecture packet-copy rules."""

import json
import math
import subprocess
from pathlib import Path

from django.conf import settings


def probe_capture(source):
    source = Path(source)
    if source.suffix.lower() not in {".mp4", ".webm"}:
        raise ValueError("Capture source must be a local MP4 or WebM")
    if not 0 < source.stat().st_size <= settings.CAPTURE_MAX_UPLOAD_BYTES:
        raise ValueError("Capture source exceeds the bounded file size")
    with source.open("rb") as stream:
        header = stream.read(12)
    if not (header[:4] == b"\x1aE\xdf\xa3" or header[4:8] == b"ftyp"):
        raise ValueError("Capture source container header mismatch")
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(source),
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    data = json.loads(result.stdout)
    videos = [s for s in data["streams"] if s["codec_type"] == "video"]
    duration = float(data["format"]["duration"])
    if (
        len(videos) != 1
        or not math.isfinite(duration)
        or not 0 < duration <= 60
        or not 0 < videos[0]["width"] <= 3840
        or not 0 < videos[0]["height"] <= 2160
    ):
        raise ValueError("Capture requires one bounded <=60-second video")
    if not any(
        v in data["format"]["format_name"].split(",") for v in ["mp4", "mov", "webm", "matroska"]
    ):
        raise ValueError("Unsupported capture container")
    return data
