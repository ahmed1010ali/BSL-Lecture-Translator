"""Actual alternate-graph observations to the preserved rig; CG-only GLB/still smoke test."""

import json
import sys

import cv2
import numpy as np

sys.path[:0] = ["/app", "/experiment", "/capture-tools"]
from comparisons import label  # noqa: E402
from holistic import CONTROL_SHA, LABEL  # noqa: E402
from run_control import NATIVE, RIG, ROOT, SOURCE  # noqa: E402
from studio.capture.filters import filter_motion  # noqa: E402
from studio.capture.motion_metrics import rotation_events  # noqa: E402
from studio.capture.retarget import constraints  # noqa: E402
from studio.capture.schema import config  # noqa: E402
from studio.pipeline import MediaRunner  # noqa: E402
from studio.storage import atomic_json, digest  # noqa: E402


def label_still():
    measured = json.loads((ROOT / "holistic-retarget/measurements.json").read_text())
    index = max(1, round(measured["duration_seconds"] * 24) // 2) - 1
    time = measured["frames"][index]["time_ms"] / 1000
    rgba = cv2.imread(str(ROOT / "holistic-retarget/frame.png"), cv2.IMREAD_UNCHANGED)
    alpha = rgba[:, :, 3:4] / 255
    frame = (rgba[:, :, :3] * alpha + np.array((69, 56, 48)) * (1 - alpha)).astype("uint8")
    cv2.imwrite(
        str(ROOT / "holistic-retarget-still.png"),
        label(frame, f"{LABEL} | HOLISTIC CG REPLAY | {time:.3f}s; expression fidelity unverified"),
    )


def main():
    if digest(SOURCE) != CONTROL_SHA:
        raise ValueError("Only the authorised CG source is permitted")
    if digest(NATIVE) != "e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e":
        raise ValueError("Approved avatar changed")
    raw = json.loads((ROOT / "alternative.json").read_text())
    if raw["source_sha256"] != CONTROL_SHA:
        raise ValueError("Alternate observations belong to another source")
    options = config({"boundary_mode": "preserve", "joint_filter": "one_euro"})
    doc = constraints(filter_motion(raw, options), json.loads(RIG.read_text()), options)
    doc["label"] = LABEL
    atomic_json(ROOT / "holistic-constraints.json", doc)
    runner = MediaRunner(ROOT / "logs-holistic-retarget")
    runner.run(
        [
            "/opt/blender/blender",
            "--background",
            "--disable-autoexec",
            str(NATIVE),
            "--python-exit-code",
            "1",
            "--threads",
            "8",
            "--python",
            "/capture-tools/render_capture.py",
            "--",
            "--constraints",
            str(ROOT / "holistic-constraints.json"),
            "--rig",
            str(RIG),
            "--output",
            str(ROOT / "holistic-retarget"),
            "--still",
        ]
    )
    label_still()
    measured = json.loads((ROOT / "holistic-retarget/measurements.json").read_text())
    atomic_json(
        ROOT / "holistic-retarget-results.json",
        {
            "label": LABEL,
            "domain": "Authorised CG only",
            "handtalk_processed": False,
            "full_video_rendered": False,
            "glb_sha256": digest(ROOT / "holistic-retarget/avatar.glb"),
            "motion": rotation_events(measured),
            "metrics": runner.metrics,
            "supported_face_controls": {
                key: {
                    "mean": sum(f["face"][key] for f in doc["frames"]) / len(doc["frames"]),
                    "max": max(f["face"][key] for f in doc["frames"]),
                }
                for key in doc["frames"][0]["face"]
            },
            "face_reference": "The selected CG source commands zero facial expressions; "
            "nonzero inferred controls can be false actuation. "
            "Face coverage is not expression accuracy.",
        },
    )


if __name__ == "__main__":
    main()
