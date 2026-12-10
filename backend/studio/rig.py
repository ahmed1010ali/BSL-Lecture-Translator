"""Small dependency-free retargeting kernel. Quaternions are glTF x,y,z,w."""

import math

JOINT_MAP = {
    "head": "Head",
    "neck": "neck_01",
    "chest": "spine_03",
    "spine": "spine_01",
    **{
        f"{side}_{joint}": f"{bone}_{suffix}"
        for side, suffix in (("left", "l"), ("right", "r"))
        for joint, bone in (("shoulder", "upperarm"), ("elbow", "lowerarm"), ("wrist", "hand"))
    },
    **{
        f"{side}_{finger}_{joint}": f"{finger}_{joint:02}_{suffix}"
        for side, suffix in (("left", "l"), ("right", "r"))
        for finger in ("thumb", "index", "middle", "ring", "pinky")
        for joint in (1, 2, 3)
    },
}


def normalize(q):
    if len(q) != 4 or any(not math.isfinite(x) for x in q):
        raise ValueError("Invalid quaternion")
    length = math.sqrt(sum(x * x for x in q))
    if length < 1e-12:
        raise ValueError("Zero quaternion")
    return tuple(x / length for x in q)


def multiply(a, b):
    x, y, z, w = a
    u, v, s, t = b
    return (
        w * u + x * t + y * s - z * v,
        w * v - x * s + y * t + z * u,
        w * s + x * v - y * u + z * t,
        w * t - x * u - y * v - z * s,
    )


def change_basis(q, basis):
    basis, q = normalize(basis), normalize(q)
    return normalize(multiply(multiply(basis, q), (-basis[0], -basis[1], -basis[2], basis[3])))


def retarget_rotations(rotations, *, basis=(0, 0, 0, 1), rest_offsets=None, joint_map=None):
    """Map calibrated local rest-relative synthetic quaternions to audited rig bones.

    Basis is an explicit source-to-target rotation. glTF Y-up -> Blender Z-up is
    +90 degrees about X. Position units, global-to-local conversion and bone rolls
    must already be calibrated; 2D landmark coordinates are never accepted here.
    """
    joint_map = JOINT_MAP if joint_map is None else joint_map
    if not isinstance(rotations, dict) or set(rotations) - set(joint_map):
        raise ValueError("Unknown canonical skeleton joint")
    offsets = rest_offsets or {}
    return {
        joint_map[name]: normalize(
            multiply(offsets.get(name, (0, 0, 0, 1)), change_basis(rotation, basis))
        )
        for name, rotation in rotations.items()
    }


def slerp(a, b, factor):
    if not 0 <= factor <= 1:
        raise ValueError("Blend weight must be in [0, 1]")
    a, b = normalize(a), normalize(b)
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    if dot < 0:
        b, dot = tuple(-x for x in b), -dot
    if dot > 0.9995:
        return normalize(tuple(x + factor * (y - x) for x, y in zip(a, b, strict=True)))
    angle = math.acos(max(-1, min(1, dot)))
    return tuple(
        (math.sin((1 - factor) * angle) * x + math.sin(factor * angle) * y) / math.sin(angle)
        for x, y in zip(a, b, strict=True)
    )


def ik_angles(upper, lower, distance):
    """Analytic two-bone planar IK; caller supplies target/pole plane and rest transforms."""
    if min(upper, lower, distance) <= 0 or not all(
        math.isfinite(x) for x in (upper, lower, distance)
    ):
        raise ValueError("IK lengths must be positive and finite")
    distance = min(max(distance, abs(upper - lower) + 1e-6), upper + lower - 1e-6)
    shoulder = math.acos(
        max(-1, min(1, (upper**2 + distance**2 - lower**2) / (2 * upper * distance)))
    )
    elbow = math.pi - math.acos(
        max(-1, min(1, (upper**2 + lower**2 - distance**2) / (2 * upper * lower)))
    )
    return shoulder, elbow


def exercise(seconds):
    """Original periodic technical joint exercise, no human motion or linguistic content."""
    if not math.isfinite(seconds):
        raise ValueError("Invalid exercise time")
    wave = math.sin(2 * math.pi * seconds / 10)
    return {
        "wave": wave,
        "head": 0.18 * wave,
        "wrist": 0.45 * wave,
        "fingers": {
            f"{finger}_{joint}": (0.35 + 0.3 * math.sin(2 * math.pi * seconds / 10 + i)) * joint / 3
            for i, finger in enumerate(("thumb", "index", "middle", "ring", "pinky"))
            for joint in (1, 2, 3)
        },
        "face": (wave + 1) / 2,
    }
