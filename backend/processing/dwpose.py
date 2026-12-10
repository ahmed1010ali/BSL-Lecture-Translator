"""Numeric JSON bridge for the inspected flat SignVerse writer; never opens NPZ/pickle."""

from fractions import Fraction

from .motion import validate_motion_document


def adapt_flat_dwpose(data, *, source_id, coordinates, provenance):
    if not isinstance(data, dict) or "frame_payloads" not in data:
        raise ValueError("Expected numeric export of flat frame_payloads, not the card pseudocode")
    if (
        not isinstance(data.get("fps"), (int, float))
        or isinstance(data["fps"], bool)
        or data["fps"] <= 0
    ):
        raise ValueError("Original positive FPS is required")
    fps = Fraction(str(data["fps"]))
    frames, indices = data["frame_payloads"], data.get("frame_indices", [])
    if not isinstance(frames, list) or len(frames) != len(indices) or not 1 <= len(frames) <= 10000:
        raise ValueError("Numeric frame payloads and source indices must align")
    counts = {"body": 18, "left_hand": 21, "right_hand": 21, "face": 68}
    channels = {
        key: {"names": [f"{key}_{i}" for i in range(n)], "edges": []} for key, n in counts.items()
    }
    output = []
    for index, raw in zip(indices, frames, strict=True):
        count = raw.get("num_persons")
        if type(count) is not int or not 0 <= count <= 8:
            raise ValueError("Explicit bounded per-frame detection count required")
        people = []
        for person in range(count):
            prefix = f"person_{person:03d}"
            landmarks = {}
            for key, length in counts.items():
                xy, confidence = (
                    raw.get(f"{prefix}_{key}_keypoints"),
                    raw.get(f"{prefix}_{key}_scores"),
                )
                if xy is not None and len(xy) != length:
                    raise ValueError("DWPose source channel length mismatch")
                if confidence is not None and len(confidence) != length:
                    raise ValueError("DWPose confidence length mismatch")
                landmarks[key] = [
                    {
                        "position": xy[j] if xy is not None else None,
                        "confidence": confidence[j] if confidence is not None else None,
                        "missing_reason": "source_channel_absent" if xy is None else None,
                    }
                    for j in range(length)
                ]
            people.append({"detection_id": prefix, "track_id": None, "landmarks": landmarks})
        output.append(
            {
                "ticks": index,
                "source_frame_id": index,
                "people": people,
                "source_width": raw.get("frame_width"),
                "source_height": raw.get("frame_height"),
            }
        )
    return validate_motion_document(
        {
            "schema": "bsl-motion/1",
            "kind": "landmarks",
            "signed_language": "bfi",
            "is_bsl_translation": False,
            "linguistic_status": "not_validated",
            "source_format": "dwpose",
            "fps": {"num": fps.numerator, "den": fps.denominator},
            "timebase": {"num": fps.denominator, "den": fps.numerator},
            "coordinates": coordinates,
            "tracking": "frame_local",
            "channels": channels,
            "frames": output,
            "provenance": {
                **provenance,
                "source_id": source_id,
                "adapter": "numeric_flat_frame_payloads/1",
                "source_fps": data["fps"],
            },
        }
    )
