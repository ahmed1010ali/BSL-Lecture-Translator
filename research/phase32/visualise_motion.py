"""Private original-frame overlays and skeletons only; no avatar/Blender dependencies."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, "/app")
from comparisons import skeleton  # noqa: E402
from studio.capture.schema import BODY_EDGES, HAND_EDGES, validate  # noqa: E402
from studio.storage import atomic_json  # noqa: E402

TITLE = "TECHNICAL MOTION - NOT VALIDATED BSL"


def caption(image, text=TITLE):
    height, width = image.shape[:2]
    canvas = np.zeros((height + 64, width, 3), dtype=np.uint8)
    canvas[64:] = image
    cv2.putText(
        canvas,
        text,
        (12, 36),
        cv2.FONT_HERSHEY_SIMPLEX,
        max(0.2, min(0.8, width / 700)),
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )
    return canvas


def normalised_picture(frame, width, height):
    """Canonical geometry only; no source face mesh or signer appearance."""
    image = np.full((height, width, 3), (45, 36, 28), dtype=np.uint8)
    scale = min(width, height) * 0.23
    origin = np.array([width * 0.5, height * 0.3])
    displacement = frame["body"]["root_displacement_world_axes"]
    if displacement is not None:
        origin += np.array(displacement[:2]) * scale

    def draw(points, edges, colour, anchor=None):
        xy = [
            None
            if p is None
            else tuple(
                np.rint(
                    origin
                    + (np.array(p[:2]) + (np.array(anchor[:2]) if anchor is not None else 0))
                    * scale
                ).astype(int)
            )
            for p in points
        ]
        for a, b in edges:
            if xy[a] is not None and xy[b] is not None:
                cv2.line(image, xy[a], xy[b], colour, 2, cv2.LINE_AA)
        for point in xy:
            if point is not None:
                cv2.circle(image, point, 2, colour, -1)

    body = frame["body"]
    draw(
        body["shoulder_relative_world_axes"],
        BODY_EDGES + [(23, 25), (25, 27), (24, 26), (26, 28)],
        (230, 230, 230),
    )
    for side, colour in (("left", (80, 240, 90)), ("right", (240, 130, 220))):
        anchor = body["signing_wrist_targets"].get(side)
        if anchor is not None:
            draw(frame[f"{side}_hand"]["wrist_relative_world_axes"], HAND_EDGES, colour, anchor)
    # Orientation triad is an observation; it does not recreate a face or estimate missing data.
    axes = frame["head_rotation_axes"]
    head_anchor = body["head_anchor_world_axes"]
    if axes is not None and head_anchor is not None:
        centre = tuple(np.rint(origin + np.array(head_anchor[:2]) * scale).astype(int))
        for axis, colour in zip(axes, ((80, 80, 255), (80, 255, 80), (255, 80, 80)), strict=True):
            end = tuple(np.rint(np.array(centre) + np.array(axis[:2]) * scale * 0.3).astype(int))
            cv2.arrowedLine(image, centre, end, colour, 2)
    for index, name in enumerate(
        ("jawOpen", "mouthPucker", "mouthSmileLeft", "browInnerUp", "eyeBlinkLeft")
    ):
        value = frame["expressions"].get(name)
        y = 22 + index * 21
        cv2.putText(
            image,
            name + (" n/a" if value is None else f" {value:.2f}"),
            (8, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.35,
            (235, 235, 235),
            1,
        )
    return caption(image, "NORMALISED - NOT ANONYMOUS / NOT VALIDATED BSL")


def overlay(image, frame):
    image = image.copy()
    height, width = image.shape[:2]
    for name, colour in [
        ("body", (230, 230, 230)),
        ("left_hand", (80, 240, 90)),
        ("right_hand", (240, 130, 220)),
        ("face", (100, 180, 240)),
    ]:
        channel = frame[name]
        if not channel or not channel.get("image"):
            continue
        points = [
            None if p is None else (round(p[0] * width), round(p[1] * height))
            for p in channel["image"]
        ]
        for a, b in BODY_EDGES if name == "body" else HAND_EDGES if name.endswith("hand") else []:
            if points[a] is not None and points[b] is not None:
                cv2.line(image, points[a], points[b], colour, 2, cv2.LINE_AA)
        for point in points:
            if point is not None:
                cv2.circle(image, point, 1 if name == "face" else 3, colour, -1)
    return caption(image)


def encode(directory, kind, frames, duration_ms):
    listing = directory / f"{kind}.ffconcat"
    lines = ["ffconcat version 1.0"]
    for i, frame in enumerate(frames):
        stop = frames[i + 1]["time_ms"] if i + 1 < len(frames) else duration_ms
        lines += [
            f"file 'visual-frames/{kind}-{i:04}.png'",
            "option framerate 1000",
            f"duration {(stop - frame['time_ms']) / 1000:.9f}",
        ]
    lines += [f"file 'visual-frames/{kind}-{len(frames) - 1:04}.png'", "option framerate 1000"]
    listing.write_text("\n".join(lines) + "\n")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file,pipe",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-t",
            str(duration_ms / 1000),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-fps_mode",
            "vfr",
            "-video_track_timescale",
            "1000000",
            "-pix_fmt",
            "yuv420p",
            str(directory / f"{kind}.mp4"),
        ],
        check=True,
        timeout=120,
    )


def main(directory, source, *, normalised=False):
    raw = validate(json.loads((directory / "raw.json").read_text()))
    reduced = json.loads((directory / "normalised.json").read_text()) if normalised else None
    if reduced is not None and (
        reduced["schema"] != "normalised-motion/1"
        or reduced["source_sha256"] != raw.get("source_sha256")
        or [f["time_ms"] for f in reduced["frames"]] != [f["time_ms"] for f in raw["frames"]]
    ):
        raise ValueError("Normalised preview must match source and exact observation clock")
    target = directory / "visual-frames"
    target.mkdir(exist_ok=True)
    video, cursor = cv2.VideoCapture(str(source)), -1
    try:
        for i, frame in enumerate(raw["frames"]):
            index = frame.get("source_frame_index", i)
            if not isinstance(index, int) or index <= cursor:
                raise ValueError("Preview source indices must increase")
            while cursor < index:
                ok, image = video.read()
                if not ok:
                    raise ValueError("Preview source ended before observation")
                cursor += 1
            h, w = image.shape[:2]
            if w > 1280:
                image = cv2.resize(image, (1280, round(h * 1280 / w)))
            h, w = image.shape[:2]
            even_size = (w - w % 2, h - h % 2)
            if min(even_size) < 2:
                raise ValueError("Preview dimensions too small")
            if even_size != (w, h):
                image = cv2.resize(image, even_size)
            h, w = image.shape[:2]
            for kind, picture in [
                ("overlay", overlay(image, frame)),
                ("skeleton", caption(skeleton(frame, w, h))),
            ]:
                if not cv2.imwrite(
                    str(target / f"{kind}-{i:04}.png"), np.ascontiguousarray(picture)
                ):
                    raise ValueError("Could not write preview frame")
            if reduced is not None:
                normal = normalised_picture(reduced["frames"][i], w, h)
                # Four equal panels, no stretched aspect ratios or covered source features.
                original = caption(image, "ORIGINAL - PRIVATE TECHNICAL REVIEW")
                comparison = np.vstack(
                    (
                        np.hstack((original, overlay(image, frame))),
                        np.hstack(
                            (
                                caption(skeleton(frame, w, h), "RAW LANDMARKS - NOT VALIDATED BSL"),
                                normal,
                            )
                        ),
                    )
                )
                for kind, picture in (
                    ("normalised-skeleton", normal),
                    ("motion-comparison", comparison),
                ):
                    if not cv2.imwrite(
                        str(target / f"{kind}-{i:04}.png"), np.ascontiguousarray(picture)
                    ):
                        raise ValueError("Could not write normalised preview")
    finally:
        video.release()
    kinds = ["overlay", "skeleton"] + (
        ["normalised-skeleton", "motion-comparison"] if normalised else []
    )
    for kind in kinds:
        encode(directory, kind, raw["frames"], raw["duration_ms"])
    atomic_json(
        directory / "preview-timing.json",
        {
            "source_sha256": raw["source_sha256"],
            "duration_ms": raw["duration_ms"],
            "source_pts_ms": [f.get("source_pts_ms") for f in raw["frames"]],
            "relative_pts_ms": [f["time_ms"] for f in raw["frames"]],
            "preview_clock": (
                "Variable-frame-rate PNG concat, 1 ms image timebase; source clock retained in raw"
            ),
            "validated_bsl": False,
            "normalised": normalised,
            "anonymisation_guaranteed": False,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--normalised", action="store_true")
    args = parser.parse_args()
    main(args.directory, args.source, normalised=args.normalised)
