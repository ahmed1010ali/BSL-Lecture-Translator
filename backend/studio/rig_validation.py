"""Model-independent rig validation and rest/local/global transforms; no human motion decoder."""

import math

from .rig import normalize

FINGERS = ("thumb", "index", "middle", "ring", "pinky")
REQUIRED = (
    ("spine", "chest", "neck", "head")
    + tuple(
        f"{side}_{part}"
        for side in ("left", "right")
        for part in ("clavicle", "shoulder", "elbow", "wrist")
    )
    + tuple(
        f"{side}_{finger}_{joint}"
        for side in ("left", "right")
        for finger in FINGERS
        for joint in (1, 2, 3)
    )
)

MAKEHUMAN_MAPPING = {
    "spine": "spine_01",
    "chest": "spine_03",
    "neck": "neck_01",
    "head": "head",
    **{
        f"{side}_{part}": f"{source}_{suffix}"
        for side, suffix in (("left", "l"), ("right", "r"))
        for part, source in (
            ("clavicle", "clavicle"),
            ("shoulder", "upperarm"),
            ("elbow", "lowerarm"),
            ("wrist", "hand"),
        )
    },
    **{
        f"{side}_{finger}_{joint}": f"{finger}_{joint:02}_{suffix}"
        for side, suffix in (("left", "l"), ("right", "r"))
        for finger in FINGERS
        for joint in (1, 2, 3)
    },
}


def matrix_multiply(a, b):
    return [[sum(a[row][k] * b[k][col] for k in range(4)) for col in range(4)] for row in range(4)]


def quaternion_matrix(q):
    x, y, z, w = normalize(q)
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1],
    ]


def forward_kinematics(bones, rotations=None):
    """Rest-local 4x4 matrices followed by calibrated local XYZW delta rotations."""
    rotations = rotations or {}
    by_name = {bone["name"]: bone for bone in bones}
    result, visiting = {}, set()

    def resolve(name):
        if name in result:
            return result[name]
        if name in visiting or name not in by_name:
            raise ValueError("Invalid or cyclic bone hierarchy")
        visiting.add(name)
        bone = by_name[name]
        local = bone["rest_local"]
        if (
            len(local) != 4
            or any(len(row) != 4 for row in local)
            or any(not math.isfinite(x) for row in local for x in row)
        ):
            raise ValueError("Non-finite or malformed rest matrix")
        if any(abs(local[3][i] - (1 if i == 3 else 0)) > 0.001 for i in range(4)):
            raise ValueError("Rest transform must be affine")
        for i in range(3):
            for j in range(3):
                dot = sum(local[k][i] * local[k][j] for k in range(3))
                if abs(dot - (1 if i == j else 0)) > 0.001:
                    raise ValueError("Rest rotations require scale/shear normalisation")
        determinant = sum(
            local[0][i]
            * (
                local[1][(i + 1) % 3] * local[2][(i + 2) % 3]
                - local[1][(i + 2) % 3] * local[2][(i + 1) % 3]
            )
            for i in range(3)
        )
        if abs(determinant - 1) > 0.001:
            raise ValueError("Rest rotation must preserve handedness")
        local = matrix_multiply(local, quaternion_matrix(rotations.get(name, (0, 0, 0, 1))))
        parent = bone.get("parent")
        result[name] = matrix_multiply(resolve(parent), local) if parent else local
        visiting.remove(name)
        return result[name]

    for name in by_name:
        resolve(name)
    if set(rotations) - set(by_name):
        raise ValueError("Rotation references missing bones")
    return result


def validate_rig(document, mapping=None, require_face=True):
    mapping = document.get("bone_mapping", {}) if mapping is None else mapping
    bones = document.get("bones", [])
    names = [bone.get("name") for bone in bones]
    errors, warnings = [], []
    missing = [joint for joint in REQUIRED if not mapping.get(joint) or mapping[joint] not in names]
    if missing:
        errors.append({"code": "missing_required_bones", "joints": missing})
    if len(names) != len(set(names)) or any(not isinstance(n, str) or not n for n in names):
        errors.append({"code": "duplicate_or_invalid_bone_names"})
    mapped = [mapping[j] for j in REQUIRED if j in mapping]
    if len(mapped) != len(set(mapped)):
        errors.append({"code": "required_joints_share_bones"})
    try:
        forward_kinematics(bones)
    except (ValueError, TypeError, KeyError, RecursionError):
        errors.append({"code": "invalid_hierarchy_or_rest_transform"})
    by_name = {bone["name"]: bone for bone in bones if isinstance(bone.get("name"), str)}

    def descendant(child, ancestor):
        seen = set()
        while child in by_name and child not in seen:
            seen.add(child)
            child = by_name[child].get("parent")
            if child == ancestor:
                return True
        return False

    chains = [("spine", "chest"), ("chest", "neck"), ("neck", "head")]
    for side in ("left", "right"):
        chains += [
            (f"{side}_{a}", f"{side}_{b}")
            for a, b in (("clavicle", "shoulder"), ("shoulder", "elbow"), ("elbow", "wrist"))
        ]
        for finger in FINGERS:
            chains += [
                (f"{side}_wrist", f"{side}_{finger}_1"),
                (f"{side}_{finger}_1", f"{side}_{finger}_2"),
                (f"{side}_{finger}_2", f"{side}_{finger}_3"),
            ]
    for parent, child in chains:
        if (
            parent in mapping
            and child in mapping
            and not descendant(mapping[child], mapping[parent])
        ):
            errors.append({"code": "invalid_mapped_hierarchy", "parent": parent, "child": child})
    for bone in bones:
        length = bone.get("length")
        if not isinstance(length, (int, float)) or not math.isfinite(length) or length < 0.00001:
            errors.append({"code": "invalid_bone_length", "bone": bone.get("name")})
    face = document.get("facial_controls", [])
    if require_face and not face:
        errors.append({"code": "missing_facial_controls"})
    axes = document.get("control_axes", {})
    for joint in REQUIRED:
        if joint in mapping and joint not in axes:
            errors.append({"code": "missing_calibrated_control_axis", "joint": joint})
        elif joint in axes and (
            len(axes[joint]) != 3
            or any(not math.isfinite(x) for x in axes[joint])
            or abs(sum(x * x for x in axes[joint]) - 1) > 0.001
        ):
            errors.append({"code": "invalid_control_axis", "joint": joint})
    if (
        document.get("units") != "metres"
        or document.get("coordinate_system") != "Blender Z-up right-handed"
    ):
        errors.append({"code": "coordinate_calibration_required"})
    if "hinge_axes" in document:
        for joint in REQUIRED:
            if not any(f"_{finger}_" in joint for finger in FINGERS):
                continue
            axis = document["hinge_axes"].get(joint, [])
            limit = document.get("finger_limits", {}).get(joint)
            if (
                len(axis) != 3
                or any(not math.isfinite(x) for x in axis)
                or abs(sum(x * x for x in axis) - 1) > 0.001
                or abs(axis[1]) > 0.001
            ):
                errors.append({"code": "invalid_finger_hinge_axis", "joint": joint})
            if (
                not isinstance(limit, (int, float))
                or not math.isfinite(limit)
                or not 0 < limit < math.pi
            ):
                errors.append({"code": "invalid_finger_limit", "joint": joint})
    return {
        "valid": not errors,
        "bone_count": len(bones),
        "required_joint_count": len(REQUIRED),
        "mapped_required_count": len(REQUIRED) - len(missing),
        "missing": missing,
        "facial_control_count": len(face),
        "errors": errors,
        "warnings": warnings,
        "linguistic_validation": False,
    }
