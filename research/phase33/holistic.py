"""Actual alternate graph on the exact authorised project CG control, no user-video importer."""

import argparse
import json
import sys
from pathlib import Path

import cv2
import mediapipe as mp

sys.path[:0] = ["/app", "/capture-tools"]
from extract import channel, visibility  # noqa: E402
from studio.capture.schema import validate  # noqa: E402
from studio.storage import digest  # noqa: E402

CONTROL_SHA = "5e79d0583c37b13b344ac883499c67c039fad531aa83029f36153bc6337a6fe5"
LABEL = "LOCAL TECHNICAL EXPERIMENT — NOT VALIDATED BSL"


def extract_control(source, reference):
    if digest(source) != CONTROL_SHA or reference["source_sha256"] != CONTROL_SHA:
        raise ValueError("Only the separately authorised original CG control is permitted")
    pin = json.loads(Path("/experiment-model-pins.json").read_text())["models"]["holistic"]
    model = Path("/alternative-models") / pin["file"]
    if digest(model) != pin["sha256"]:
        raise ValueError("Missing or changed audited Holistic bundle")
    options = mp.tasks.vision.HolisticLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(model), delegate=mp.tasks.BaseOptions.Delegate.CPU
        ),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        output_face_blendshapes=True,
    )
    frames = []
    video = cv2.VideoCapture(str(source))
    try:
        with mp.tasks.vision.HolisticLandmarker.create_from_options(options) as detector:
            for old in reference["frames"]:
                ok, image = video.read()
                if not ok:
                    raise ValueError("Control video ended before expected source timestamps")
                h, w = image.shape[:2]
                if w > 1280:
                    image = cv2.resize(image, (1280, round(h * 1280 / w)))
                rgb = mp.Image(
                    image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                )
                result = detector.detect_for_video(rgb, old["time_ms"])
                frame = {
                    "time_ms": old["time_ms"],
                    "source_pts_ms": old["source_pts_ms"],
                    "body": None,
                    "left_hand": None,
                    "right_hand": None,
                    "face": None,
                    "face_matrix": None,
                    "blendshapes": {},
                    "identity_warnings": [],
                    "hand_detections": [],
                }
                if result.pose_landmarks:
                    frame["body"] = channel(
                        result.pose_landmarks,
                        result.pose_world_landmarks,
                        [visibility(p) for p in result.pose_landmarks],
                    )
                for side in ("left", "right"):
                    image_points = getattr(result, f"{side}_hand_landmarks")
                    world = getattr(result, f"{side}_hand_world_landmarks")
                    if image_points:
                        frame[f"{side}_hand"] = channel(
                            image_points,
                            world,
                            identity={"association": "holistic_graph_side", "verified": False},
                        )
                if result.face_landmarks:
                    frame["face"] = channel(result.face_landmarks)
                frame["blendshapes"] = {
                    c.category_name: float(c.score) for c in result.face_blendshapes or []
                }
                frames.append(frame)
    finally:
        video.release()
    return validate(
        {
            **reference,
            "experiment_label": LABEL,
            "frames": frames,
            "provider": {"name": "mediapipe_holistic", "version": mp.__version__, "model": pin},
            "experiment_scope": "Licensed CG control only; no HandTalk or human source processed",
        }
    )


if __name__ == "__main__":
    from studio.storage import atomic_json, private_path

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = private_path("phase33_handtalk/authorised_control")
    document = extract_control(
        private_path("phase31/clips/upper-body/avatar.mp4"),
        json.loads((root / "raw.json").read_text()),
    )
    atomic_json(args.output, document)
