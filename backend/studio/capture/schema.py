"""Numeric-only capture contract; distinct coordinate origins are never conflated."""

import math

LABEL = "HUMAN MOTION RETARGETING TEST — NOT VALIDATED BSL"
COUNTS = {"body": 33, "left_hand": 21, "right_hand": 21, "face": 478}
HAND_EDGES = [(0, n) for n in (1, 5, 9, 13, 17)] + [
    (n + k, n + k + 1) for n in (1, 5, 9, 13, 17) for k in range(3)
]
BODY_EDGES = [(11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24)]


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(document):
    if (
        document.get("schema") != "local-capture/1"
        or document.get("origin") not in ("authorised_recording", "synthetic_test")
        or document.get("validated_bsl") is not False
        or document.get("label") != LABEL
        or document.get("coordinates")
        != "image-normalised; separate camera-world metres; unmirrored"
    ):
        raise ValueError("Invalid capture provenance or coordinate contract")
    frames = document.get("frames")
    if not isinstance(frames, list) or not 2 <= len(frames) <= 1801:
        raise ValueError("Capture requires 2-1801 samples")
    previous = -1
    duration = document.get("duration_ms", frames[-1].get("time_ms", 0))
    if not finite(duration) or not 0 < duration <= 60000:
        raise ValueError("Invalid capture duration")
    for frame in frames:
        time = frame.get("time_ms")
        if not finite(time) or not previous < time <= duration:
            raise ValueError("Timestamps must increase within sixty seconds")
        previous = time
        matrix = frame.get("face_matrix")
        if matrix is not None and (
            not isinstance(matrix, list)
            or len(matrix) != 4
            or any(
                not isinstance(row, list) or len(row) != 4 or any(not finite(v) for v in row)
                for row in matrix
            )
        ):
            raise ValueError("Invalid source face matrix")
        for channel, count in COUNTS.items():
            entry = frame.get(channel)
            if entry is None:
                continue
            if set(entry) - {"image", "world", "confidence", "identity_source"}:
                raise ValueError("Unknown channel fields")
            for space in ("image", "world"):
                points = entry.get(space)
                if points is None:
                    continue
                if len(points) != count or any(
                    p is not None and (len(p) != 3 or any(not finite(v) or abs(v) > 100 for v in p))
                    for p in points
                ):
                    raise ValueError("Invalid landmark count or numeric coordinate")
            confidence = entry.get("confidence")
            if confidence is not None and (
                len(confidence) != count
                or any(v is not None and (not finite(v) or not 0 <= v <= 1) for v in confidence)
            ):
                raise ValueError("Invalid per-landmark confidence")
        blend = frame.get("blendshapes", {})
        if (
            not isinstance(blend, dict)
            or len(blend) > 60
            or any(
                not isinstance(k, str) or not finite(v) or not 0 <= v <= 1 for k, v in blend.items()
            )
        ):
            raise ValueError("Invalid facial coefficients")
    return document


def config(value):
    defaults = {
        "filter": "one_euro",
        "min_cutoff": 2.5,
        "beta": 0.4,
        "confidence_threshold": 0.5,
        "max_gap_ms": 100,
        "blend_ms": 180,
        "boundary_mode": "neutral",
        "joint_filter": "none",
    }
    if not isinstance(value, dict) or set(value) - set(defaults):
        raise ValueError("Unknown capture option")
    result = {**defaults, **value}
    if result["filter"] not in ("none", "one_euro"):
        raise ValueError("Unsupported temporal filter")
    if result["boundary_mode"] not in ("neutral", "preserve"):
        raise ValueError("Unsupported boundary mode")
    if result["joint_filter"] not in ("none", "one_euro"):
        raise ValueError("Unsupported joint filter")
    for key, bounds in {
        "min_cutoff": (0.5, 20),
        "beta": (0, 5),
        "confidence_threshold": (0.1, 0.95),
        "max_gap_ms": (0, 200),
        "blend_ms": (0, 500),
    }.items():
        if not finite(result[key]) or not bounds[0] <= result[key] <= bounds[1]:
            raise ValueError(f"Invalid {key}")
    return result
