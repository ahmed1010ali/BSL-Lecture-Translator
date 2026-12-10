"""Real model execution on an original blank clip; explicitly not human tracking evidence."""

import importlib.metadata
import json
import sys

import cv2
import mediapipe as mp
import numpy as np

sys.path.insert(0, "/app")
sys.path.insert(0, "/capture-tools")
from extract import extract  # noqa: E402
from studio.capture.quality import diagnostics  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402

root = private_path("phase32/runtime-probe")
root.mkdir(parents=True, exist_ok=True)
video = cv2.VideoWriter(str(root / "blank.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (640, 360))
for _ in range(48):
    video.write(np.full((360, 640, 3), 48, dtype=np.uint8))
video.release()
doc = extract(root / "blank.mp4")
# This was an SDK-only blank test, never promote its origin to a human recording.
doc["origin"] = "synthetic_test"
doc["provider"]["probe_input"] = "original blank clip, no human subject"
atomic_json(root / "observations.json", doc)
atomic_json(
    root / "result.json",
    {
        "models_executed": True,
        "human_motion_test": False,
        "mediapipe_version": mp.__version__,
        "holistic_task_available": hasattr(mp.tasks.vision, "HolisticLandmarker"),
        "packages": {
            n: importlib.metadata.version(n)
            for n in ("mediapipe", "numpy", "opencv-contrib-python", "Django")
        },
        "quality": diagnostics(doc),
        "local_only": True,
    },
)
print(
    json.dumps(
        {
            "model_execution": "passed",
            "sample_count": len(doc["frames"]),
            "human_test": "pending authorised recording",
        }
    )
)
