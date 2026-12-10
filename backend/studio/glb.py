"""Bounded local GLB animation-channel derivatives; never a human motion decoder."""

import json
import struct

JOINT_EXERCISES = {
    "head": ("Head", "neck_01"),
    "wrists": ("hand_l", "hand_r"),
    "left-index": ("index_01_l", "index_02_l", "index_03_l"),
    "upper-body": ("spine_01", "spine_03"),
    "face": (),
}


def joint_clip(payload, exercise):
    if len(payload) > 64 * 1024 * 1024 or len(payload) < 20 or payload[:4] != b"glTF":
        raise ValueError("Expected bounded GLB")
    version, length = struct.unpack_from("<II", payload, 4)
    size, kind = struct.unpack_from("<II", payload, 12)
    if version != 2 or length != len(payload) or kind != 0x4E4F534A or 20 + size > length:
        raise ValueError("Invalid GLB container")
    if exercise not in JOINT_EXERCISES:
        raise ValueError("Unknown technical joint exercise")
    document = json.loads(payload[20 : 20 + size])
    count = 0
    animations = []
    for animation in document.get("animations", []):
        channels = []
        for channel in animation["channels"]:
            target = channel["target"]
            name = document["nodes"][target["node"]].get("name", "")
            if (exercise == "face" and target["path"] == "weights") or (
                name in JOINT_EXERCISES[exercise] and target["path"] == "rotation"
            ):
                channels.append(channel)
        if channels:
            animations.append({**animation, "name": f"technical-{exercise}", "channels": channels})
            count += len(channels)
    if not count:
        raise ValueError("Actual GLB has no matching exercise channels")
    document["animations"] = animations
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * ((-len(encoded)) % 4)
    remainder = payload[20 + size :]
    result = b"glTF" + struct.pack("<II", 2, 20 + len(encoded) + len(remainder))
    result += struct.pack("<II", len(encoded), kind) + encoded + remainder
    return result, count
