"""Actual frame comparisons and measured pose diagnostics; no synthetic human-video claim."""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)
FONTS={size:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
       for size in (20,24)}

sys.path.insert(0, "/app")
from studio.capture.schema import BODY_EDGES, HAND_EDGES, LABEL  # noqa: E402
from studio.storage import atomic_json  # noqa: E402


def measured(path):
    data = json.loads(path.read_text())
    velocity, acceleration, previous_velocity = [], [], {}
    frames = data["frames"]
    for a, b in zip(frames, frames[1:], strict=False):
        dt = (b["time_ms"] - a["time_ms"]) / 1000
        if dt <= 0:
            continue
        for name, q in b["rotations"].items():
            p = a["rotations"][name]
            v = (
                math.degrees(
                    2 * math.acos(min(1, abs(sum(x * y for x, y in zip(p, q, strict=False)))))
                )
                / dt
            )
            velocity.append(v)
            if name in previous_velocity:
                acceleration.append(abs(v - previous_velocity[name]) / dt)
            previous_velocity[name] = v
    errors = [h["wrist_target_error_m"] for f in frames for h in f["hands"].values()]
    source_errors = [
        h["source_fitted_wrist_error_m"]
        for f in frames
        for h in f["hands"].values()
        if "source_fitted_wrist_error_m" in h
    ]
    return {
        "max_angular_velocity_deg_s": max(velocity, default=0),
        "max_speed_change_deg_s2": max(acceleration, default=0),
        "mean_wrist_target_error_m": sum(errors) / max(1, len(errors)),
        "max_wrist_target_error_m": max(errors, default=0),
        "mean_source_fitted_wrist_error_m": sum(source_errors) / len(source_errors)
        if source_errors
        else None,
        "joint_limit_action_count": sum(len(f["constraint_actions"]) for f in frames),
        "angular_speed_warning_count": sum(v > 720 for v in velocity),
        "fingertip_ground_truth_error_m": None,
        "output_frame_interval_ms": 1000 / 24,
        "original_frame_warning_count": data["original_frame_warning_count"],
        "note": (
            "Target-fit error after scale/IK, not human reconstruction accuracy. "
            "Speed changes are scalar proxies, not vector acceleration."
        ),
    }


def label(image, text, panels=None):
    picture = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(picture)
    draw.rectangle((0, 0, image.shape[1], 64), fill=(24, 16, 10))
    font = FONTS[20 if panels else 24]
    draw.text((20, 4 if panels else 18), text, fill="white", font=font)
    if panels:
        draw.text((20, 35), panels[0], fill="white", font=font)
        draw.text((980, 35), panels[1], fill="white", font=font)
    return cv2.cvtColor(np.asarray(picture), cv2.COLOR_RGB2BGR)


def fit(image, width=1920, height=1080):
    h, w = image.shape[:2]
    factor = min(width / w, height / h)
    resized = cv2.resize(image, (max(1, round(w * factor)), max(1, round(h * factor))))
    canvas = np.full((height, width, 3), (69, 56, 48), dtype=np.uint8)
    y, x = (height - resized.shape[0]) // 2, (width - resized.shape[1]) // 2
    canvas[y : y + resized.shape[0], x : x + resized.shape[1]] = resized
    return canvas


def skeleton(frame, width=1920, height=1080):
    image = np.full((height, width, 3), (45, 36, 28), dtype=np.uint8)
    for channel, colour in (
        ("body", (230, 230, 230)),
        ("left_hand", (130, 240, 90)),
        ("right_hand", (240, 140, 230)),
        ("face", (110, 180, 240)),
    ):
        entry = frame.get(channel)
        if not entry or not entry.get("image"):
            continue
        points = [
            None if p is None else (int(p[0] * width), int(p[1] * height)) for p in entry["image"]
        ]
        edges = BODY_EDGES if channel == "body" else HAND_EDGES if channel.endswith("hand") else []
        for a, b in edges:
            if points[a] and points[b]:
                cv2.line(image, points[a], points[b], colour, 3, cv2.LINE_AA)
        for point in points:
            if point:
                cv2.circle(image, point, 2 if channel == "face" else 4, colour, -1, cv2.LINE_AA)
    return image


def write_video(path, frames):
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "1920x1080",
        "-r",
        "24",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for frame in frames:
            process.stdin.write(np.ascontiguousarray(frame).tobytes())
    finally:
        process.stdin.close()
    if process.wait(timeout=60):
        raise RuntimeError("Comparison encoder failed")


def main(directory, source=None, no_avatar_video=False, kinds=None):
    raw = json.loads((directory / "raw.json").read_text())
    summary = {
        name: measured(directory / name / "measurements.json") for name in ("raw", "filtered")
    }
    summary.update(
        {
            "origin": raw["origin"],
            "label": LABEL,
            "validated_bsl": False,
            "human_acceptance": "pending" if source is None else "requires human review",
            "avatar_source": "preserved approved Phase 3.1 native character",
        }
    )
    atomic_json(directory / "quality-benchmark.json", summary)
    if no_avatar_video:
        return
    duration = raw.get("duration_ms", raw["frames"][-1]["time_ms"]) / 1000
    count = round(duration * 24)
    source_video = cv2.VideoCapture(str(source)) if source else None
    measurements = json.loads((directory / "filtered/measurements.json").read_text())["frames"]

    all_hand_points = [p for f in measurements for p in f["hand_points"]]
    left = max(0, int(min(0.23, min(p[0] for p in all_hand_points) - 0.04) * 1920))
    right = min(1920, int(max(0.77, max(p[0] for p in all_hand_points) + 0.04) * 1920))

    def stream(kind):
        index = 0
        filtered_video = cv2.VideoCapture(str(directory / "filtered/avatar.mp4"))
        raw_video = cv2.VideoCapture(str(directory / "raw/avatar.mp4"))
        if source_video:
            source_video.set(cv2.CAP_PROP_POS_MSEC, 0)
        screenshot_index = count // 2
        if kind == "face":
            expressions = (
                "jawOpen",
                "mouthSmileLeft",
                "mouthSmileRight",
                "browInnerUp",
                "eyeBlinkLeft",
                "eyeBlinkRight",
            )
            expressive = max(
                raw["frames"],
                key=lambda f: sum(f.get("blendshapes", {}).get(k, 0) for k in expressions),
            )
            if sum(expressive.get("blendshapes", {}).values()) > 0:
                screenshot_index = min(count - 1, round(expressive["time_ms"] / 1000 * 24))
        try:
            for n in range(count):
                time = n / 24 * 1000
                while (
                    index + 1 < len(raw["frames"]) and raw["frames"][index + 1]["time_ms"] <= time
                ):
                    index += 1
                frame = raw["frames"][index]
                skel = skeleton(frame)
                ok, avatar = filtered_video.read()
                ok2, unfiltered = raw_video.read()
                if not ok or not ok2:
                    raise ValueError("Avatar video ended early")
                # Replace only the previous technical banner before fitting the target panel.
                # Every final frame receives a fresh full-width warning below.
                avatar[:64] = (69, 56, 48)
                unfiltered[:64] = (69, 56, 48)
                original = skel.copy()
                if source_video:
                    # Seek by time for VFR; original bytes remain separately preserved.
                    source_video.set(cv2.CAP_PROP_POS_MSEC, time)
                    valid, original = source_video.read()
                    if not valid:
                        raise ValueError("Original video timestamp unavailable")
                    native_skel = skeleton(frame, original.shape[1], original.shape[0])
                    overlay = cv2.addWeighted(original, 0.8, native_skel, 0.2, 0)
                    original, overlay = fit(original), fit(overlay)
                if kind == "skeleton":
                    result = skel
                elif kind == "overlay":
                    result = overlay if source else skel
                elif kind == "smoothing":
                    result = np.hstack(
                        [
                            fit(unfiltered[:, left:right], 960, 1080),
                            fit(avatar[:, left:right], 960, 1080),
                        ]
                    )
                elif kind in ("hands", "face"):
                    # Actual rendered crop. Follow measured fingertips, preserving both hands.
                    if kind == "hands":
                        ps = measurements[min(n, len(measurements) - 1)]["hand_points"]
                        x0 = max(0, int(min(p[0] for p in ps) * 1920) - 90)
                        x1 = min(1920, int(max(p[0] for p in ps) * 1920) + 90)
                        y0 = max(64, int(min(p[1] for p in ps) * 1080) - 90)
                        y1 = min(1080, int(max(p[1] for p in ps) * 1080) + 90)
                        # Camera projection y is bottom-up; decoded image y is top-down.
                        region = avatar[1080 - y1 : 1080 - y0, x0:x1]
                    else:
                        region = avatar[120:530, 700:1220]
                    result = fit(region)
                else:
                    result = np.hstack(
                        [fit(original, 960, 1080), fit(avatar[:, left:right], 960, 1080)]
                    )
                qualifier = "SYNTHETIC INPUT" if source is None else "AUTHORISED LOCAL INPUT"
                panels = None
                if kind == "comparison":
                    panels = (
                        "ORIGINAL AUTHORISED VIDEO" if source else "ORIGINAL SYNTHETIC FIXTURE",
                        "RETARGETED EDUCATOR",
                    )
                elif kind == "smoothing":
                    panels = ("UNFILTERED TARGET", "FILTERED TARGET")
                result = label(
                    result, f"{LABEL} | {qualifier} | {kind} | {time / 1000:.3f}s", panels
                )
                if n == screenshot_index:
                    cv2.imwrite(str(directory / f"{kind}-frame.png"), result)
                yield result
        finally:
            filtered_video.release()
            raw_video.release()

    for name in kinds or ("overlay", "skeleton", "comparison", "smoothing", "hands", "face"):
        write_video(directory / f"{name}.mp4", stream(name))
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "4",
                "-i",
                str(directory / f"{name}.mp4"),
                "-f",
                "null",
                "-",
            ],
            check=True,
            timeout=90,
        )
    if source_video:
        source_video.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--no-avatar-video", action="store_true")
    parser.add_argument(
        "--kinds",
        nargs="+",
        choices=("overlay", "skeleton", "comparison", "smoothing", "hands", "face"),
    )
    args = parser.parse_args()
    main(args.directory, args.source, args.no_avatar_video, args.kinds)
