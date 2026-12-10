"""Read-only native-rig and reference-position audit. No animation, render or file save."""

import hashlib
import json
import math
from pathlib import Path

import bpy

root = Path("/data/studio")
native = root / "phase31/avatar/educator-source.blend"
rig = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
scene = bpy.context.scene
matrix = rig.matrix_world
report = {
    "native_sha256": hashlib.sha256(native.read_bytes()).hexdigest(),
    "armature": rig.name,
    "matrix_world": [list(row) for row in matrix],
    "object_scale": list(rig.scale),
    "unit_system": scene.unit_settings.system,
    "unit_scale_length": scene.unit_settings.scale_length,
    "native_height_m": json.loads((root / "phase31/avatar/rig-source.json").read_text())[
        "height_metres"
    ],
    "source_and_target_basis": "pose bone head, armature object space, Blender Z-up",
    "render_or_native_modification_performed": False,
}
ref = json.loads((root / "phase31/clips/upper-body/motion-report.json").read_text())
frames = ref["frames"]
results = {}
assert ref["fps"] == 24
for name in ("baseline", "improved", "holistic"):
    path = root / f"phase33_handtalk/authorised_control/source-accuracy/{name}/measurements.json"
    measured = json.loads(path.read_text())
    assert measured["fps"] == ref["fps"]
    errors = []
    for frame, source in zip(measured["frames"][:240], frames[:240], strict=True):
        assert abs(frame["time_ms"] - source["seconds"] * 1000) < 0.001
        for side in ("left", "right"):
            bone = "hand_l" if side == "left" else "hand_r"
            a = frame["joint_positions_m"][bone]
            b = source["wrist_positions"][f"{side}_wrist"]
            errors.append(math.dist(a, b))
    calibration = json.loads(
        (root / f"phase33_handtalk/authorised_control/{name}-constraints.json").read_text()
    )["calibration"]
    results[name] = {
        "samples": len(errors),
        "mean_m": sum(errors) / len(errors),
        "max_m": max(errors),
        "calibration": calibration,
        "frame_timing_verified": True,
    }
report["measured_reference_errors"] = results
out = Path("/data/translation/phase40/wrist-measurement-audit.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
