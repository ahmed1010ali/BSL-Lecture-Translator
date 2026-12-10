"""Independent row-Rot6D mathematics and a calibration-gated MakeHuman adapter.

Inspected SignSparK uses body[66:] and MANO 15-joint hands. No SMPL-X
software, body model, real motion or third-party pickle is loaded here.
"""

import math

from studio.rig import change_basis, multiply, normalize
from studio.rig_validation import MAKEHUMAN_MAPPING

BODY = (
    "neck",
    "left_clavicle",
    "right_clavicle",
    "head",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
)
HANDS = tuple(
    f"{side}_{finger}_{joint}"
    for side in ("left", "right")
    for finger in ("index", "middle", "pinky", "ring", "thumb")
    for joint in (1, 2, 3)
)
CHANNELS = BODY + HANDS


def numeric(values, count):
    if (
        not isinstance(values, (list, tuple))
        or len(values) != count
        or any(type(v) not in (int, float) or not math.isfinite(v) for v in values)
    ):
        raise ValueError("Finite numeric channel with exact dimensions required")
    return values


def unit(v):
    length = math.sqrt(sum(x * x for x in v))
    if not math.isfinite(length) or length < 1e-8:
        raise ValueError("Degenerate rotation; no identity replacement is invented")
    return [x / length for x in v]


def rot6d_matrix(values):
    numeric(values, 6)
    first = unit(values[:3])
    projection = sum(x * y for x, y in zip(first, values[3:], strict=True))
    second = unit([x - projection * y for x, y in zip(values[3:], first, strict=True)])
    a, b, c = first
    x, y, z = second
    return [first, second, [b * z - c * y, c * x - a * z, a * y - b * x]]


def matrix_quaternion(m):
    # Proper rotations constructed above; return the existing XYZW convention.
    if not isinstance(m, (list, tuple)) or len(m) != 3:
        raise ValueError("A proper 3x3 rotation matrix is required")
    for row in m:
        numeric(row, 3)
    for i in range(3):
        for j in range(3):
            if abs(sum(m[i][k] * m[j][k] for k in range(3)) - (1 if i == j else 0)) > 1e-5:
                raise ValueError("Nonorthonormal rotation matrix")
    determinant = sum(
        m[0][i] * (m[1][(i + 1) % 3] * m[2][(i + 2) % 3] - m[1][(i + 2) % 3] * m[2][(i + 1) % 3])
        for i in range(3)
    )
    if abs(determinant - 1) > 1e-5:
        raise ValueError("Reflected rotation matrix")
    trace = m[0][0] + m[1][1] + m[2][2]
    if trace > 0:
        s = math.sqrt(trace + 1) * 2
        return normalize(
            ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
        )
    i = max(range(3), key=lambda n: m[n][n])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1 + m[i][i] - m[j][j] - m[k][k]) * 2
    q = [0.0] * 4
    q[i], q[j], q[k], q[3] = (
        s / 4,
        (m[i][j] + m[j][i]) / s,
        (m[i][k] + m[k][i]) / s,
        (m[k][j] - m[j][k]) / s,
    )
    return normalize(q)


def decode_features(document):
    if (
        document.get("schema") != "signspark-features/1"
        or document.get("origin") not in ("model_generated", "synthetic_test")
        or document.get("normalisation") != "raw_rot6d"
        or document.get("body_joint_order") != list(BODY)
    ):
        raise ValueError("Explicit feature origin, raw normalisation and body joint order required")
    fps = document.get("fps")
    if type(fps) not in (int, float) or not math.isfinite(fps) or not 0 < fps <= 120:
        raise ValueError(
            "Verified positive FPS required; visualiser default is not source evidence"
        )
    if document.get("left_hand_convention") not in ("smplx_left", "right_frame"):
        raise ValueError("Explicit left-hand convention required")
    rows = document.get("frames")
    if not isinstance(rows, list) or not 1 <= len(rows) <= min(7200, fps * 60):
        raise ValueError("Bounded feature sequence required")
    frames = []
    for index, row in enumerate(rows):
        for key, size in (("body", 60), ("left_hand", 90), ("right_hand", 90), ("face", 56)):
            numeric(row.get(key), size)
        rotations = {}
        for names, values in (
            (BODY, row["body"]),
            (HANDS[:15], row["left_hand"]),
            (HANDS[15:], row["right_hand"]),
        ):
            for n, name in enumerate(names):
                m = rot6d_matrix(values[n * 6 : n * 6 + 6])
                if (
                    name.startswith("left_")
                    and name in HANDS
                    and document["left_hand_convention"] == "right_frame"
                ):
                    signs = (1, -1, -1)
                    m = [[m[i][j] * signs[i] * signs[j] for j in range(3)] for i in range(3)]
                rotations[name] = matrix_quaternion(m)
        frames.append(
            {
                "time_ms": index * 1000 / fps,
                "rotations": rotations,
                "jaw_rotation_xyzw": matrix_quaternion(rot6d_matrix(row["face"][:6])),
                "expression_coefficients": list(row["face"][6:]),
            }
        )
    return {
        "origin": document["origin"],
        "fps": fps,
        "frame_count": len(rows),
        "duration_ms": len(rows) * 1000 / fps,
        "frames": frames,
        "expression_mapping": None,
        "review_status": "needs_qualified_bsl_review",
    }


def retarget(decoded, profile, *, target_native_sha256):
    if (
        profile.get("verified") is not True
        or not profile.get("source_rig_sha256")
        or profile.get("target_native_sha256") != target_native_sha256
        or not profile.get("evidence")
        or set(profile.get("joints", {})) != set(CHANNELS)
        or (decoded["origin"] != "synthetic_test" and profile.get("synthetic_test_only") is True)
    ):
        raise ValueError("Source-specific verified rest/bone-axis calibration is required")
    calibrated = {}
    for name in CHANNELS:
        item = profile["joints"][name]
        if item.get("target_bone") != MAKEHUMAN_MAPPING[name]:
            raise ValueError("Joint mapping does not match the existing MakeHuman rig")
        calibrated[name] = {
            key: normalize(numeric(item.get(key), 4))
            for key in ("source_rest_xyzw", "source_to_target_local_xyzw", "target_offset_xyzw")
        }
    frames = []
    previous = {}
    for frame in decoded["frames"]:
        output = {}
        for name, q in frame["rotations"].items():
            item = calibrated[name]
            rest = item["source_rest_xyzw"]
            delta = multiply((-rest[0], -rest[1], -rest[2], rest[3]), q)
            target = normalize(
                multiply(
                    item["target_offset_xyzw"],
                    change_basis(delta, item["source_to_target_local_xyzw"]),
                )
            )
            bone = MAKEHUMAN_MAPPING[name]
            if (
                bone in previous
                and sum(a * b for a, b in zip(target, previous[bone], strict=True)) < 0
            ):
                target = tuple(-x for x in target)
            output[bone] = target
        previous = output
        frames.append({"time_ms": frame["time_ms"], "rotations": output})
    return {
        "schema": "calibrated-local-rotations/1",
        "origin": decoded["origin"],
        "quaternion_convention": "xyzw",
        "fps": decoded["fps"],
        "duration_ms": decoded["duration_ms"],
        "frames": frames,
        "unmapped_channels": ["jaw_rotation", "expression_50", "root_translation", "lower_body"],
        "linguistic_review_status": "needs_qualified_bsl_review",
        "animation_eligible": False,
    }
