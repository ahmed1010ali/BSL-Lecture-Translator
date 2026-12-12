"""Reduced-geometry technical motion, not anonymisation or linguistic validation.

Camera-world body and hand origins remain separate. Canonical lengths are engineering
constants, not measured signer proportions. Absolute source face geometry is not copied.
"""

import copy
import hashlib
import json
import math
import statistics

from .observations import missing_masks
from .schema import COUNTS, HAND_EDGES, validate

VERSION = "normalised-motion/1"
EPS = 1e-8
ARM_LENGTHS = (0.8, 0.75)
HAND_LENGTHS = {
    (a, b): (0.16 if a == 0 else (0.09, 0.07, 0.055)[(b - 2) % 4]) for a, b in HAND_EDGES
}


def add(a, b):
    return [x + y for x, y in zip(a, b, strict=True)]


def sub(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def mul(a, k):
    return [x * k for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    size = length(a)
    return mul(a, 1 / size) if size > EPS else None


def midpoint(a, b):
    return mul(add(a, b), 0.5)


def points(frame, channel, space):
    entry = frame.get(channel)
    return entry.get(space) if entry and entry.get(space) else [None] * COUNTS[channel]


def basis(x, y):
    """Observed right-handed orthonormal axes; degenerate observations remain missing."""
    x = unit(x)
    if x is None:
        return None
    y = unit(sub(y, mul(x, dot(x, y))))
    return [x, y, cross(x, y)] if y is not None else None


def segment_rotation(direction):
    """Minimal quaternion rotating +Y onto direction; axial twist is unobservable."""
    direction = unit(direction)
    if direction is None:
        return None
    if direction[1] < -1 + EPS:
        return [0.0, 1.0, 0.0, 0.0]
    axis = cross([0, 1, 0], direction)
    q = [1 + direction[1], *axis]
    return mul(q, 1 / length(q))


def arm(shoulder, wrist, observed_elbow):
    """Two-bone IK preserves an attainable signing target without changing lengths.

    Unreachable/degenerate chains are missing, not silently clamped. The exact relative
    signing target is retained independently even when no canonical arm can reach it.
    """
    axis = unit(sub(wrist, shoulder))
    distance = length(sub(wrist, shoulder))
    a, b = ARM_LENGTHS
    if axis is None or not abs(a - b) + EPS < distance < a + b - EPS:
        return None
    offset = sub(observed_elbow, shoulder)
    bend = unit(sub(offset, mul(axis, dot(offset, axis))))
    if bend is None:
        return None
    along = (a * a - b * b + distance * distance) / (2 * distance)
    elbow = add(add(shoulder, mul(axis, along)), mul(bend, math.sqrt(max(0, a * a - along**2))))
    return elbow


def normalise_hand(frame, name):
    source = points(frame, name, "world")
    result = [None] * 21
    rotations = {}
    if source[0] is not None:
        result[0] = [0.0, 0.0, 0.0]
    for a, b in HAND_EDGES:
        direction = unit(sub(source[b], source[a])) if source[a] and source[b] else None
        if direction is not None and result[a] is not None:
            result[b] = add(result[a], mul(direction, HAND_LENGTHS[a, b]))
        rotations[f"{a}:{b}"] = segment_rotation(direction) if direction is not None else None
    palm = None
    if all(source[i] is not None for i in (0, 5, 9, 17)):
        palm = basis(sub(source[5], source[17]), sub(source[9], source[0]))
    entry = frame.get(name)
    return {
        "wrist_relative_world_axes": result,
        "palm_axes_world": palm,
        "segment_rotations_wxyz": rotations,
        "confidence": copy.deepcopy(entry.get("confidence")) if entry else None,
        "missing": [p is None for p in result],
        "rotation_note": "Minimal direction rotation; no estimated axial joint twist",
    }


def normalise_body(frame, scale):
    source = points(frame, "body", "world")
    output = [None] * 33
    targets, status = {}, {}
    axes = None
    if scale is None or not all(source[i] is not None for i in (11, 12, 23, 24)):
        return output, targets, status, axes
    origin = midpoint(source[11], source[12])
    axes = basis(sub(source[12], source[11]), sub(midpoint(source[23], source[24]), origin))
    if axes is None:
        return output, targets, status, axes
    x, y, _ = axes
    output[11], output[12] = mul(x, -0.5), mul(x, 0.5)
    pelvis = mul(y, 1.2)
    output[23], output[24] = sub(pelvis, mul(x, 0.35)), add(pelvis, mul(x, 0.35))
    for side, s, e, w in (("left", 11, 13, 15), ("right", 12, 14, 16)):
        targets[side] = mul(sub(source[w], origin), 1 / scale) if source[w] else None
        status[side] = "missing_observation"
        if source[e] is not None and targets[side] is not None:
            elbow = arm(output[s], targets[side], mul(sub(source[e], origin), 1 / scale))
            status[side] = "fitted" if elbow else "unreachable_or_degenerate"
            if elbow is not None:
                output[e], output[w] = elbow, targets[side]
    # Lower legs use observed directions and standard lengths; no inferred feet or face shape.
    for h, k, a in ((23, 25, 27), (24, 26, 28)):
        for parent, child in ((h, k), (k, a)):
            direction = (
                unit(sub(source[child], source[parent]))
                if source[child] and source[parent]
                else None
            )
            if direction and output[parent] is not None:
                output[child] = add(output[parent], mul(direction, 1.1))
    return output, targets, status, axes


def head_rotation(frame):
    matrix = frame.get("face_matrix")
    if matrix is None:
        return None
    # Retain rotation only. Strip fitted translation, scale and all 478 face vertices.
    return basis([matrix[i][0] for i in range(3)], [matrix[i][1] for i in range(3)])


def signing_references(frame, aspect):
    """Dimensionless 2-D placement references, never conflated with camera-world depth."""
    body, face = points(frame, "body", "image"), points(frame, "face", "image")
    if body[11] is None or body[12] is None:
        return None
    origin = midpoint(body[11], body[12])
    scale = math.hypot((body[12][0] - body[11][0]) * aspect, body[12][1] - body[11][1])
    if scale < EPS:
        return None

    def relative(point):
        return [(point[0] - origin[0]) * aspect / scale, (point[1] - origin[1]) / scale]

    head = midpoint(face[33], face[263]) if face[33] is not None and face[263] is not None else None
    return {
        "head_anchor": relative(head) if head is not None else None,
        "hand_wrists": {
            side: relative(p[0]) if p[0] is not None else None
            for side in ("left_hand", "right_hand")
            for p in [points(frame, side, "image")]
        },
        "space": "image XY, aspect corrected, shoulder-centred/shoulder-width units; no depth",
    }


def normalise(document, *, image_aspect_ratio):
    """Pure transform. Operational callers must use the existing live capture rights gate."""
    validate(document)
    if (
        isinstance(image_aspect_ratio, bool)
        or not isinstance(image_aspect_ratio, (int, float))
        or not math.isfinite(image_aspect_ratio)
        or not 0.1 <= image_aspect_ratio <= 10
    ):
        raise ValueError("A measured image aspect ratio is required")
    widths = []
    for frame in document["frames"]:
        p = points(frame, "body", "world")
        if p[11] is not None and p[12] is not None:
            size = length(sub(p[12], p[11]))
            if size > EPS:
                widths.append(size)
    scale = statistics.median(widths) if widths else None
    first_root = next(
        (
            midpoint(p[11], p[12])
            for f in document["frames"]
            for p in [points(f, "body", "world")]
            if p[11] is not None and p[12] is not None
        ),
        None,
    )
    frames = []
    for frame in document["frames"]:
        body, targets, status, axes = normalise_body(frame, scale)
        entry = frame.get("body")
        world = points(frame, "body", "world")
        centre = (
            midpoint(world[11], world[12]) if all(world[i] is not None for i in (11, 12)) else None
        )
        root_motion = (
            mul(sub(centre, first_root), 1 / scale) if scale and centre is not None else None
        )
        head_anchor = (
            mul(sub(midpoint(world[7], world[8]), centre), 1 / scale)
            if scale and centre is not None and all(world[i] is not None for i in (7, 8))
            else None
        )
        frames.append(
            {
                **{
                    k: frame[k]
                    for k in ("time_ms", "source_pts_ms", "source_frame_index", "detector_time_ms")
                    if k in frame
                },
                "body": {
                    "shoulder_relative_world_axes": body,
                    "torso_axes_world": axes,
                    "root_displacement_world_axes": root_motion,
                    "head_anchor_world_axes": head_anchor,
                    "signing_wrist_targets": targets,
                    "arm_fit": status,
                    "confidence": copy.deepcopy(entry.get("confidence")) if entry else None,
                    "missing": [p is None for p in body],
                },
                **{name: normalise_hand(frame, name) for name in ("left_hand", "right_hand")},
                "head_rotation_axes": head_rotation(frame),
                "expressions": copy.deepcopy(frame.get("blendshapes", {})),
                "signing_references_2d": signing_references(frame, image_aspect_ratio),
                "source_missing_masks": copy.deepcopy(
                    frame.get("missing_masks", missing_masks(frame))
                ),
                "source_value_missing_masks": copy.deepcopy(
                    frame.get("value_missing_masks", missing_masks(frame))
                ),
            }
        )
    return {
        "schema": VERSION,
        "origin": document["origin"],
        "source_sha256": document.get("source_sha256"),
        "input_document_sha256": hashlib.sha256(
            json.dumps(document, sort_keys=True, allow_nan=False).encode()
        ).hexdigest(),
        "duration_ms": document.get("duration_ms", document["frames"][-1]["time_ms"]),
        "source_timestamps_ms": copy.deepcopy(document.get("source_timestamps_ms")),
        "frames": frames,
        "canonical_lengths": {
            "shoulder_width": 1.0,
            "torso": 1.2,
            "hip_width": 0.7,
            "arm": list(ARM_LENGTHS),
            "leg_segment": 1.1,
            "hand": {f"{a}:{b}": v for (a, b), v in HAND_LENGTHS.items()},
        },
        "coordinates": (
            "Unmirrored camera-world axes; body shoulder-relative, hand wrist-relative; "
            "independent 2-D references"
        ),
        "normalisation": (
            "Constant clip scale, canonical lengths, observed directions/palm basis and "
            "two-bone arm IK; no resampling or interpolation"
        ),
        "privacy": {
            "source_face_mesh_removed": True,
            "source_face_matrix_translation_removed": True,
            "source_absolute_body_scale_removed": True,
            "anonymisation_guaranteed": False,
        },
        "limitations": [
            "Detector observations are estimates, not motion-capture ground truth.",
            "Standard proportions can change elbow placement and contacts; unreachable arms "
            "stay missing with signing targets retained.",
            "Facial coefficients preserve available mouth/eyebrow/expression observations, "
            "not every BSL non-manual distinction.",
            "No absolute facial geometry, full axial bone twist or unseen observations "
            "reconstructed.",
            "Normalised motion and expressions may remain identifiable; "
            "access/retention controls still apply.",
        ],
        "validated_bsl": False,
    }


def benchmark(source, result):
    """Measured representation invariants, explicitly separate from linguistic accuracy."""
    lengths, angles, wrist_errors = [], [], []
    fits = {"fitted": 0, "missing_observation": 0, "unreachable_or_degenerate": 0}
    for original, frame in zip(source["frames"], result["frames"], strict=True):
        body = frame["body"]
        for value in body["arm_fit"].values():
            fits[value] += 1
        p = body["shoulder_relative_world_axes"]
        for side, s, e, w in (("left", 11, 13, 15), ("right", 12, 14, 16)):
            if p[e] is not None:
                lengths += [
                    abs(length(sub(p[e], p[s])) - ARM_LENGTHS[0]),
                    abs(length(sub(p[w], p[e])) - ARM_LENGTHS[1]),
                ]
                wrist_errors.append(length(sub(p[w], body["signing_wrist_targets"][side])))
        for name in ("left_hand", "right_hand"):
            raw = points(original, name, "world")
            norm = frame[name]["wrist_relative_world_axes"]
            for a, b in HAND_EDGES:
                if norm[a] is None or norm[b] is None:
                    continue
                delta = sub(norm[b], norm[a])
                lengths.append(abs(length(delta) - HAND_LENGTHS[a, b]))
                direction, target = unit(sub(raw[b], raw[a])), unit(delta)
                angles.append(math.degrees(math.acos(max(-1, min(1, dot(direction, target))))))
    return {
        "origin": source["origin"],
        "frames": len(result["frames"]),
        "max_timestamp_change_ms": max(
            abs(a["time_ms"] - b["time_ms"])
            for a, b in zip(source["frames"], result["frames"], strict=True)
        ),
        "measured_bones": len(lengths),
        "max_canonical_bone_length_error": max(lengths) if lengths else None,
        "max_hand_direction_error_deg": max(angles) if angles else None,
        "max_fitted_wrist_target_error": max(wrist_errors) if wrist_errors else None,
        "arm_fit_counts": fits,
        "expression_coefficients_unchanged": all(
            a.get("blendshapes", {}) == b["expressions"]
            for a, b in zip(source["frames"], result["frames"], strict=True)
        ),
        "anatomical_accuracy": None,
        "linguistic_accuracy": None,
        "anonymisation_guaranteed": False,
        "validated_bsl": False,
    }
