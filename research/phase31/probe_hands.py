"""One original synthetic closed-hand still for inspecting CMC calibration before adoption."""

import json
import runpy
import sys
from pathlib import Path

import bpy

sys.path.insert(0, "/app")
from studio import calibration  # noqa: E402

directory = Path("/data/studio/phase31/experiments/closed-hands")
directory.mkdir(parents=True, exist_ok=True)
source = json.loads(Path("/data/studio/phase31/avatar/rig-source.json").read_text())
rig = bpy.data.objects["EducatorRig"]
axes = {}
for side in ("left", "right"):
    thumb = rig.data.bones[source["bone_mapping"][f"{side}_thumb_1"]]
    index = rig.data.bones[source["bone_mapping"][f"{side}_index_2"]]
    axis = (
        (thumb.tail_local - thumb.head_local)
        .cross(index.head_local - thumb.head_local)
        .normalized()
    )
    axes[f"{side}_thumb_1"] = list(
        (thumb.matrix_local.to_quaternion().inverted() @ axis).normalized()
    )
source["thumb_opposition_axes"] = axes
source["hinge_axes"] = {
    name: [
        axis[0] / (axis[0] ** 2 + axis[2] ** 2) ** 0.5,
        0,
        axis[2] / (axis[0] ** 2 + axis[2] ** 2) ** 0.5,
    ]
    for name, axis in source["control_axes"].items()
}
source["finger_limits"] = {
    name: 1.75 if name.endswith("_2") else 1.45 for name in source["control_axes"]
}
(directory / "rig-source.json").write_text(json.dumps(source, indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(directory / "probe.blend"))
original = calibration.sample


def closed(sequence, seconds):
    motion = original("hands", 1.0)
    motion["seconds"] = seconds
    for name in motion["finger_flexion"]:
        motion["finger_flexion"][name] = (
            (0.60 if name.endswith("thumb_1") else 1.0)
            if "thumb" in name
            else (1.65 if name.endswith("_2") else 1.2)
        )
    motion["thumb_opposition"] = 0.80
    motion["palm_presentation"] = 1.0
    return motion


calibration.sample = closed
sys.argv = [
    "probe",
    "--",
    "--output",
    str(directory),
    "--sequence",
    "hands",
    "--fps",
    "24",
    "--samples",
    "8",
    "--still",
]
runpy.run_path("/quality-tools/animate_avatar.py", run_name="__main__")
