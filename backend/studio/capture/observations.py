"""Observation masks and technical coverage; no avatar geometry or accuracy claims."""

import copy
import math

from .schema import COUNTS, validate


def missing_masks(frame):
    return {
        name: [
            not entry or not entry.get("image") or entry["image"][i] is None for i in range(count)
        ]
        for name, count in COUNTS.items()
        for entry in [frame[name]]
    }


def with_masks(document, original=None):
    result = copy.deepcopy(validate(document))
    for i, frame in enumerate(result["frames"]):
        frame["missing_masks"] = missing_masks(original["frames"][i] if original else frame)
        frame["value_missing_masks"] = missing_masks(frame)
    return result


def observation_report(document):
    validate(document)
    frames = document["frames"]
    channels = {}
    for name, count in COUNTS.items():
        missing = [f.get("missing_masks", missing_masks(f))[name] for f in frames]
        present = [not all(row) for row in missing]
        steps, speeds = [], []
        for a, b in zip(frames, frames[1:], strict=False):
            dt = (b["time_ms"] - a["time_ms"]) / 1000
            if dt <= 0 or not a[name] or not b[name]:
                continue
            pa, pb = a[name].get("image"), b[name].get("image")
            if not pa or not pb:
                continue
            for x, y in zip(pa, pb, strict=True):
                if x is not None and y is not None:
                    step = math.hypot(y[0] - x[0], y[1] - x[1])
                    steps.append(step)
                    speeds.append(step / dt)
        channels[name] = {
            "observed_landmarks": sum(not v for row in missing for v in row),
            "possible_landmarks": len(frames) * count,
            "frame_coverage": sum(present) / len(frames),
            "missing_frames": present.count(False),
            "missing_landmarks": sum(sum(row) for row in missing),
            "tracking_interruptions": sum(
                a and not b for a, b in zip(present, present[1:], strict=False)
            ),
            "confidence_values_available": sum(
                v is not None for f in frames if f[name] for v in f[name].get("confidence") or []
            ),
            "max_image_xy_step": max(steps) if steps else None,
            "max_image_xy_speed_per_second": max(speeds) if speeds else None,
        }
    gaps = [b["time_ms"] - a["time_ms"] for a, b in zip(frames, frames[1:], strict=False)]
    return {
        "frames": len(frames),
        "channels": channels,
        "source_intervals_ms": {"min": min(gaps), "max": max(gaps)},
        "non_increasing_timestamps": sum(g <= 0 for g in gaps),
        "anatomical_accuracy": None,
        "validated_bsl": False,
        "note": (
            "Coverage and timing/coordinate-change proxies, not anatomical or linguistic accuracy"
        ),
    }
