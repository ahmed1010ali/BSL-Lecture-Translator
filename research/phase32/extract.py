"""Offline MediaPipe Tasks capture; no external service, downloads or unsafe deserialization."""

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import cv2
import mediapipe as mp

sys.path.insert(0, "/app")
from studio.capture.schema import LABEL, validate  # noqa: E402
from studio.storage import atomic_json, digest  # noqa: E402


def coords(values):
    return [[float(p.x), float(p.y), float(p.z)] for p in values]


def channel(image, world=None, confidence=None, identity=None):
    return {
        "image": coords(image),
        "world": coords(world) if world else None,
        "confidence": confidence or [None] * len(image),
        "identity_source": identity,
    }


def visibility(point):
    values = [
        float(v)
        for name in ("visibility", "presence")
        if (v := getattr(point, name, None)) is not None
    ]
    return min(values) if values else None


def extract(source):
    models = Path(os.environ.get("CAPTURE_MODEL_ROOT", "/models"))
    pins = json.loads(Path("/model-pins.json").read_text())
    for item in pins["models"].values():
        if digest(models / item["file"]) != item["sha256"]:
            raise ValueError("Missing or changed local capture model")
    timestamps = json.loads(
        subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-select_streams",
                "v:0",
                "-show_entries",
                "frame=best_effort_timestamp_time,pkt_duration_time",
                "-of",
                "json",
                str(source),
            ],
            check=True,
            capture_output=True,
            timeout=60,
        ).stdout
    )["frames"]
    rows = timestamps
    timestamps = [float(f["best_effort_timestamp_time"]) * 1000 for f in rows]
    if not 2 <= len(timestamps) <= 1801 or any(not math.isfinite(t) for t in timestamps):
        raise ValueError("Invalid bounded video timestamps")
    if any(b <= a for a, b in zip(timestamps, timestamps[1:], strict=False)):
        raise ValueError("Source timestamps must increase")
    origin = timestamps[0]
    base, vision = mp.tasks.BaseOptions, mp.tasks.vision
    mode = vision.RunningMode.VIDEO

    def options(key):
        return base(
            model_asset_path=str(models / pins["models"][key]["file"]), delegate=base.Delegate.CPU
        )

    frames, previous = [], -1000
    video = cv2.VideoCapture(str(source))
    try:
        with (
            vision.PoseLandmarker.create_from_options(
                vision.PoseLandmarkerOptions(
                    base_options=options("pose"), running_mode=mode, num_poses=1
                )
            ) as pose,
            vision.HandLandmarker.create_from_options(
                vision.HandLandmarkerOptions(
                    base_options=options("hand"), running_mode=mode, num_hands=2
                )
            ) as hands,
            vision.FaceLandmarker.create_from_options(
                vision.FaceLandmarkerOptions(
                    base_options=options("face"),
                    running_mode=mode,
                    num_faces=1,
                    output_face_blendshapes=True,
                    output_facial_transformation_matrixes=True,
                )
            ) as face,
        ):
            for frame_index, timestamp in enumerate(timestamps):
                ok, image = video.read()
                if not ok:
                    raise ValueError("Video decode ended before recorded PTS list")
                relative = timestamp - origin
                time = round(relative)
                if time <= previous:
                    raise ValueError("Source PTS cannot map to increasing detector milliseconds")
                if relative > 60000 or len(frames) >= 1801:
                    raise ValueError("Video exceeds short capture limit")
                previous = time
                height, width = image.shape[:2]
                if width > 1280:
                    image = cv2.resize(image, (1280, round(height * 1280 / width)))
                rgb = mp.Image(
                    image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                )
                p, h, f = (
                    pose.detect_for_video(rgb, time),
                    hands.detect_for_video(rgb, time),
                    face.detect_for_video(rgb, time),
                )
                frame = {
                    "time_ms": relative,
                    "detector_time_ms": time,
                    "source_frame_index": frame_index,
                    "source_pts_ms": timestamp,
                    "body": None,
                    "left_hand": None,
                    "right_hand": None,
                    "face": None,
                    "blendshapes": {},
                    "identity_warnings": [],
                    "hand_detections": [],
                    "face_matrix": None,
                }
                if p.pose_landmarks:
                    frame["body"] = channel(
                        p.pose_landmarks[0],
                        p.pose_world_landmarks[0],
                        [visibility(v) for v in p.pose_landmarks[0]],
                    )
                # Associate anatomical sides with pose wrists in unmirrored input.
                # Retain classifier labels as evidence; do not assume they are infallible.
                assignments = []
                for i, hand in enumerate(h.hand_landmarks):
                    category = h.handedness[i][0]
                    frame["hand_detections"].append(
                        channel(
                            hand,
                            h.hand_world_landmarks[i],
                            identity={
                                "classifier_label": category.category_name,
                                "classifier_score": float(category.score),
                            },
                        )
                    )
                    if p.pose_landmarks:
                        distances = {
                            s: (hand[0].x - p.pose_landmarks[0][wi].x) ** 2
                            + (hand[0].y - p.pose_landmarks[0][wi].y) ** 2
                            for s, wi in (("left", 15), ("right", 16))
                        }
                        side = min(distances, key=distances.get)
                        if distances[side] > 0.04:
                            frame["identity_warnings"].append(
                                "hand too far from pose wrists; unassigned"
                            )
                            continue
                    else:
                        frame["identity_warnings"].append(
                            "no body wrist association; hand unassigned"
                        )
                        continue
                    if side in assignments:
                        frame["identity_warnings"].append(
                            "ambiguous two-hand assignment; channel removed"
                        )
                        frame[f"{side}_hand"] = None
                        continue
                    assignments.append(side)
                    frame[f"{side}_hand"] = channel(
                        hand,
                        h.hand_world_landmarks[i],
                        identity={
                            "association": "nearest_pose_wrist",
                            "classifier_label": category.category_name,
                            "classifier_score": float(category.score),
                            "per_landmark_confidence": "unavailable",
                        },
                    )
                if f.face_landmarks:
                    frame["face"] = channel(f.face_landmarks[0])
                    frame["blendshapes"] = (
                        {c.category_name: float(c.score) for c in f.face_blendshapes[0]}
                        if f.face_blendshapes
                        else {}
                    )
                    if f.facial_transformation_matrixes:
                        frame["face_matrix"] = f.facial_transformation_matrixes[0].tolist()
                frames.append(frame)
    finally:
        video.release()
    result = {
        "schema": "local-capture/1",
        "origin": "authorised_recording",
        "label": LABEL,
        "validated_bsl": False,
        "coordinates": "image-normalised; separate camera-world metres; unmirrored",
        "source_sha256": digest(source),
        "source_start_pts_ms": origin,
        "source_timestamps_ms": timestamps,
        "source_frame_count": len(timestamps),
        "processed_frame_count": len(frames),
        "input_mirroring": "No pixel flip applied; original camera/producer mirroring not inferred",
        "duration_ms": round(
            timestamps[-1]
            - origin
            + (
                float(rows[-1]["pkt_duration_time"]) * 1000
                if rows[-1].get("pkt_duration_time")
                else (timestamps[-1] - timestamps[-2])
            )
        ),
        "end_duration_method": "last packet duration"
        if rows[-1].get("pkt_duration_time")
        else "last observed frame interval estimate",
        "timestamp_quantisation_max_error_ms": max(
            abs(f["detector_time_ms"] - (f["source_pts_ms"] - origin)) for f in frames
        ),
        "provider": {
            "name": "mediapipe_tasks",
            "version": mp.__version__,
            "models": pins["models"],
        },
        "frames": frames,
        "raw_preserved": True,
    }
    return validate(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    atomic_json(args.output, extract(Path(args.source)))
