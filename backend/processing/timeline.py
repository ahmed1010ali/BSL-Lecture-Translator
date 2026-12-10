"""Technical time mapping and synthetic motion contract; no BSL generation."""

import math


def active_cues(cues, position_ms):
    if not isinstance(position_ms, int) or position_ms < 0:
        raise ValueError("Expected nonnegative integer milliseconds")
    return [
        cue
        for cue in cues
        if cue["start_ms"] is not None and cue["start_ms"] <= position_ms < cue["end_ms"]
    ]


def validate_timeline(cues, duration_ms):
    if not isinstance(duration_ms, int) or not 0 < duration_ms <= 3 * 60 * 60 * 1000:
        raise ValueError("Lecture duration must be within three hours")
    issues = []
    previous = 0
    for cue in cues:
        if cue["start_ms"] is None:
            issues.append({"id": cue["id"], "issue": "untimed"})
            continue
        if cue["start_ms"] < previous:
            issues.append({"id": cue["id"], "issue": "overlap_or_out_of_order"})
        if cue["end_ms"] > duration_ms:
            issues.append({"id": cue["id"], "issue": "beyond_lecture"})
        previous = max(previous, cue["end_ms"])
    return issues


def validate_motion(document):
    if document.get("schema_version") != 1 or document.get("kind") != "synthetic_test":
        raise ValueError("Only explicitly synthetic technical-test motion accepted")
    if document.get("is_bsl_translation") is not False:
        raise ValueError("Synthetic motion must never be presented as BSL")
    if document.get("coordinates") not in {"normalized_2d", "meters_3d"}:
        raise ValueError("Motion coordinates must be explicit")
    if not document.get("provenance") or not document.get("joint_names"):
        raise ValueError("Motion provenance/joint schema required")
    dimensions = 2 if document["coordinates"] == "normalized_2d" else 3
    last = -1
    frames = document.get("frames", [])
    if not frames or len(frames) > 10000:
        raise ValueError("Expected bounded motion frames")
    for frame in frames:
        time = frame.get("time_ms")
        if not isinstance(time, int) or time <= last:
            raise ValueError("Motion times must strictly increase")
        last = time
        if len(frame.get("joints", [])) != len(document["joint_names"]):
            raise ValueError("Joint count mismatch")
        for point in frame["joints"]:
            if len(point) != dimensions or any(
                not isinstance(x, (int, float)) or not math.isfinite(x) for x in point
            ):
                raise ValueError("Invalid motion coordinates")
    return document
