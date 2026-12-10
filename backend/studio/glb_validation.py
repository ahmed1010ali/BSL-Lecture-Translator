"""Inspect actual binary glTF tracks, skin joints and morph targets without executing assets."""

import json
import math
import struct

from .rig import multiply, normalize


def delta_axis(first, second):
    first, second = normalize(first), normalize(second)
    delta = multiply((-first[0], -first[1], -first[2], first[3]), second)
    length = math.sqrt(sum(x * x for x in delta[:3]))
    if length < 1e-8:
        raise ValueError("No measurable rotational calibration")
    sign = -1 if delta[3] < 0 else 1
    return [sign * x / length for x in delta[:3]]


def inspect_glb(path, required_bones):
    payload = path.read_bytes()
    if len(payload) < 28 or payload[:4] != b"glTF":
        raise ValueError("Invalid GLB header")
    version, total, length, kind = struct.unpack_from("<4I", payload, 4)
    if version != 2 or total != len(payload) or kind != 0x4E4F534A or length > 16_000_000:
        raise ValueError("Invalid GLB container")
    data = json.loads(payload[20 : 20 + length])
    binary = payload[28 + length :]
    joints = {data["nodes"][n]["name"] for skin in data.get("skins", []) for n in skin["joints"]}
    if set(required_bones) - joints:
        raise ValueError("GLB skin is missing mapped bones")
    animated, morphs, duration, max_step, norm_error = set(), set(), 0.0, 0.0, 0.0
    varying_morphs, delta_axes = set(), {}

    def read(index, components):
        accessor = data["accessors"][index]
        view = data["bufferViews"][accessor["bufferView"]]
        if accessor["componentType"] != 5126:
            raise ValueError("Expected float animation data")
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", 4 * components)
        values = [
            struct.unpack_from(f"<{components}f", binary, offset + i * stride)
            for i in range(accessor["count"])
        ]
        if any(not math.isfinite(x) for v in values for x in v):
            raise ValueError("Non-finite animation data")
        return values

    for mesh in data.get("meshes", []):
        morphs.update(mesh.get("extras", {}).get("targetNames", []))
    for animation in data.get("animations", []):
        for channel in animation["channels"]:
            sampler = animation["samplers"][channel["sampler"]]
            times = read(sampler["input"], 1)
            duration = max(duration, max(t[0] for t in times))
            if channel["target"]["path"] == "weights":
                node = data["nodes"][channel["target"]["node"]]
                names = data["meshes"][node["mesh"]].get("extras", {}).get("targetNames", [])
                weights = read(sampler["output"], 1)
                if not names or len(weights) != len(names) * len(times):
                    raise ValueError("Unexpected morph-weight layout")
                for index, name in enumerate(names):
                    values = [v[0] for v in weights[index :: len(names)]]
                    if max(values) - min(values) > 1e-5:
                        varying_morphs.add(name)
            if channel["target"]["path"] != "rotation":
                continue
            values = read(sampler["output"], 4)
            for value in values:
                norm_error = max(norm_error, abs(math.sqrt(sum(x * x for x in value)) - 1))
            steps = [
                2 * math.acos(min(1, abs(sum(a * b for a, b in zip(first, second, strict=True)))))
                for first, second in zip(values, values[1:], strict=False)
            ]
            max_step = max(max_step, max(steps, default=0))
            if any(
                abs(sum(a * b for a, b in zip(values[0], value, strict=True))) < 0.999999
                for value in values[1:]
            ):
                name = data["nodes"][channel["target"]["node"]]["name"]
                animated.add(name)
                extreme = min(
                    values, key=lambda q: abs(sum(a * b for a, b in zip(values[0], q, strict=True)))
                )
                delta_axes[name] = delta_axis(values[0], extreme)
    if norm_error > 0.001 or duration <= 0 or not animated:
        raise ValueError("Invalid or static avatar animation")
    return {
        "skin_joint_count": len(joints),
        "animated_rotation_bones": sorted(animated),
        "morph_targets": sorted(morphs),
        "animated_morphs": sorted(varying_morphs),
        "measured_local_delta_axes": delta_axes,
        "duration_seconds": duration,
        "max_adjacent_rotation_degrees": math.degrees(max_step),
        "quaternion_max_norm_error": norm_error,
    }
