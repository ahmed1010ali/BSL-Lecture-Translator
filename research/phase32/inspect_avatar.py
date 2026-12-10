"""Measure current shirt skinning without changing the approved appearance or source file."""

import json
import sys
from pathlib import Path

import bpy

parser = sys.argv.index("--")
output = Path(sys.argv[parser + 1])
records = []
for obj in bpy.data.objects:
    if obj.type != "MESH":
        continue
    weighted = [sum(g.weight for g in v.groups) for v in obj.data.vertices]
    records.append(
        {
            "name": obj.name,
            "vertices": len(obj.data.vertices),
            "vertex_groups": len(obj.vertex_groups),
            "zero_weight_vertices": sum(w < 1e-6 for w in weighted),
            "weight_sum_min": min(weighted, default=0),
            "weight_sum_max": max(weighted, default=0),
            "armatures": [
                {"name": m.name, "preserve_volume": m.use_deform_preserve_volume}
                for m in obj.modifiers
                if m.type == "ARMATURE"
            ],
            "shape_keys": [k.name for k in obj.data.shape_keys.key_blocks]
            if obj.data.shape_keys
            else [],
        }
    )
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    json.dumps(
        {
            "source": bpy.data.filepath,
            "meshes": records,
            "source_modified": False,
            "images": [
                {
                    "name": image.name,
                    "path": image.filepath,
                    "resolved": bpy.path.abspath(image.filepath),
                    "exists": Path(bpy.path.abspath(image.filepath)).is_file(),
                    "packed": bool(image.packed_file),
                }
                for image in bpy.data.images
                if image.source == "FILE"
            ],
            "limitations": (
                "Weight sums are structural diagnostics, not proof of collision-free animation. "
                "No automatic repaint was applied."
            ),
        },
        indent=2,
    )
)
