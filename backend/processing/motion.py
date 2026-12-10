"""Lossless-coordinate motion interchange and quality checks, with no ML dependencies."""

import math

FORMATS = {
    "dwpose": (".npz", ".json"),
    "mediapipe": (".json",),
    "openpose": (".json",),
    "bvh": (".bvh",),
    "fbx": (".fbx",),
    "gltf": (".gltf", ".glb"),
    "smplx": (".npz", ".pkl", ".json"),
    "hamnosys": (".txt",),
    "sigml": (".sigml", ".xml"),
}
CHANNELS = ("body", "left_hand", "right_hand", "face")


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def ratio(value):
    return isinstance(value, dict) and all(
        type(value.get(k)) is int and 0 < value[k] <= 1000000000 for k in ("num", "den")
    )


def validate_motion_document(doc):
    if not isinstance(doc, dict) or doc.get("schema") != "bsl-motion/1":
        raise ValueError("Expected bsl-motion/1 document")
    if (
        doc.get("is_bsl_translation") is not False
        or doc.get("linguistic_status") != "not_validated"
    ):
        raise ValueError("Motion inspection cannot confer linguistic approval")
    if doc.get("signed_language") != "bfi" and not (
        doc.get("signed_language") == "und" and doc.get("kind") == "synthetic_test"
    ):
        raise ValueError("BSL required; synthetic fixtures use und, never ASL as BSL")
    if (
        doc.get("source_format") not in FORMATS
        or not isinstance(doc.get("provenance"), dict)
        or not doc["provenance"].get("source_id")
    ):
        raise ValueError("Source format and provenance required")
    if doc.get("kind") == "native_reference":
        if (
            doc.get("frames")
            or len(doc.get("native_sha256", "")) != 64
            or any(c not in "0123456789abcdef" for c in doc["native_sha256"])
        ):
            raise ValueError("Native references must not invent decoded frames")
        return doc
    if doc.get("kind") not in {"landmarks", "synthetic_test"}:
        raise ValueError("Unsupported motion document kind")
    if not ratio(doc.get("timebase")) or (doc.get("fps") is not None and not ratio(doc["fps"])):
        raise ValueError("Explicit rational timing required")
    coords = doc.get("coordinates", {})
    if coords.get("dimensions") not in {2, 3} or any(
        not coords.get(key) for key in ("space", "units", "axes", "handedness", "origin")
    ):
        raise ValueError("Original coordinate system, units, axes and origin required")
    if (
        len(coords["axes"]) != coords["dimensions"]
        or doc["source_format"] == "dwpose"
        and coords["dimensions"] != 2
    ):
        raise ValueError("DWPose is 2D; confidence is not a third spatial coordinate")
    if doc.get("tracking") not in {"frame_local", "persistent", "unknown"}:
        raise ValueError("Explicit tracking semantics required")
    channels = doc.get("channels", {})
    if not channels or set(channels) - set(CHANNELS):
        raise ValueError("Unknown landmark channel")
    for definition in channels.values():
        names = definition.get("names", [])
        if not names or len(names) > 500 or len(set(names)) != len(names):
            raise ValueError("Unique bounded landmark names required")
        for edge in definition.get("edges", []):
            if len(edge) != 2 or any(type(i) is not int or not 0 <= i < len(names) for i in edge):
                raise ValueError("Invalid skeleton edge")
    frames = doc.get("frames")
    if not isinstance(frames, list) or not 1 <= len(frames) <= 10000:
        raise ValueError("Expected 1–10000 inspection frames")
    previous = -1
    for frame in frames:
        ticks = frame.get("ticks")
        if type(ticks) is not int or ticks <= previous:
            raise ValueError("Frame ticks must strictly increase and remain nonnegative")
        previous = ticks
        people = frame.get("people", [])
        if not isinstance(people, list) or len(people) > 8:
            raise ValueError("Inspection limit is eight people per frame")
        identifiers = [p.get("detection_id") for p in people]
        if any(not i for i in identifiers) or len(set(identifiers)) != len(identifiers):
            raise ValueError("Unique frame-local detection IDs required")
        for person in people:
            if doc["tracking"] != "persistent" and person.get("track_id") is not None:
                raise ValueError("Frame-local detections are not persistent signer identities")
            if doc["tracking"] == "persistent" and not person.get("track_id"):
                raise ValueError("Persistent tracking requires an actual track identifier")
            values = person.get("landmarks", {})
            if set(values) != set(channels):
                raise ValueError(
                    "All declared channels must be present; missing points are explicit"
                )
            for channel, points in values.items():
                if len(points) != len(channels[channel]["names"]):
                    raise ValueError("Landmark channel length mismatch")
                for point in points:
                    xyz, confidence = point.get("position"), point.get("confidence")
                    if xyz is not None and (
                        len(xyz) != coords["dimensions"] or not all(map(number, xyz))
                    ):
                        raise ValueError("Invalid/nonfinite landmark coordinate")
                    if confidence is not None and (
                        not number(confidence) or not 0 <= confidence <= 1
                    ):
                        raise ValueError("Landmark confidence must be in [0,1] or null")
                    if xyz is None and not point.get("missing_reason"):
                        raise ValueError(
                            "Missing landmarks need a reason, not invented coordinates"
                        )
    if previous * doc["timebase"]["num"] / doc["timebase"]["den"] > 10800:
        raise ValueError("Inspection timeline exceeds three hours")
    return doc


def motion_quality(doc, threshold=0.2):
    validate_motion_document(doc)
    if doc["kind"] == "native_reference":
        return {
            "warnings": ["Native format preserved; no verified landmark decoder"],
            "missing": None,
        }
    missing = low = multiple = 0
    for frame in doc["frames"]:
        multiple += len(frame["people"]) > 1
        for person in frame["people"]:
            for points in person["landmarks"].values():
                for point in points:
                    missing += point["position"] is None
                    low += point["confidence"] is not None and point["confidence"] < threshold
    warnings = [
        "Hand labels are source anatomical labels; human handedness verification is required"
    ]
    absent = set(CHANNELS) - set(doc["channels"])
    if absent:
        warnings.append("Channels absent: " + ", ".join(sorted(absent)))
    if doc["tracking"] != "persistent":
        warnings.append("Detection order is not a stable signer track")
    if missing or low:
        warnings.append("Missing or low-confidence landmarks; no interpolation applied")
    if multiple:
        warnings.append("Multiple detections: primary signer is not verified")
    if doc["coordinates"]["dimensions"] == 2:
        warnings.append("2D image coordinates cannot directly establish 3D avatar motion")
    return {
        "missing": missing,
        "low_confidence": low,
        "multiple_person_frames": multiple,
        "confidence_threshold": threshold,
        "warnings": warnings,
    }
