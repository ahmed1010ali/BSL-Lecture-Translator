"""Original geometric fixture: body/hand/face channels, explicitly not a sign language."""

import math

from .motion import validate_motion_document


def fixture_motion():
    channels = {
        name: {
            "names": [f"test_{name}_{i}" for i in range(count)],
            "edges": [[i, i + 1] for i in range(count - 1)],
        }
        for name, count in (("body", 18), ("left_hand", 21), ("right_hand", 21), ("face", 68))
    }
    frames = []
    for frame in range(48):
        values = {}
        for name, definition in channels.items():
            center = {
                "body": (0.5, 0.55),
                "left_hand": (0.72, 0.5),
                "right_hand": (0.28, 0.5),
                "face": (0.5, 0.22),
            }[name]
            points = []
            for index in range(len(definition["names"])):
                angle = index * math.tau / len(definition["names"])
                radius = 0.12 if name == "body" else 0.045
                x = center[0] + radius * math.cos(angle) + 0.015 * math.sin(frame / 6)
                y = center[1] + radius * math.sin(angle)
                points.append({"position": [x, y], "confidence": 1.0, "missing_reason": None})
            values[name] = points
        if 12 <= frame < 18:
            values["left_hand"][8] = {
                "position": None,
                "confidence": 0.0,
                "missing_reason": "synthetic_occlusion_test",
            }
        frames.append(
            {
                "ticks": frame,
                "source_frame_id": frame,
                "people": [
                    {
                        "detection_id": "synthetic_0",
                        "track_id": "generated_track",
                        "landmarks": values,
                    }
                ],
            }
        )
    return validate_motion_document(
        {
            "schema": "bsl-motion/1",
            "kind": "synthetic_test",
            "signed_language": "und",
            "is_bsl_translation": False,
            "linguistic_status": "not_validated",
            "source_format": "dwpose",
            "fps": {"num": 24, "den": 1},
            "timebase": {"num": 1, "den": 24},
            "coordinates": {
                "dimensions": 2,
                "space": "synthetic_normalized_image",
                "units": "unit_interval",
                "axes": ["x_right", "y_down"],
                "handedness": "source_anatomical_labels",
                "origin": "top_left",
                "projection": "front",
                "mirrored": False,
            },
            "tracking": "persistent",
            "channels": channels,
            "frames": frames,
            "provenance": {
                "source_id": "original-geometric-test",
                "generator": "processing.synthetic_motion",
                "notice": "SYNTHETIC TECHNICAL TEST — NOT BSL; no human motion captured",
            },
        }
    )
