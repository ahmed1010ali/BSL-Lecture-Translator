"""Run in isolated Blender only. Generate a dressed, generic CC0 MakeHuman character."""

import argparse
import hashlib
import importlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree

parser = argparse.ArgumentParser()
parser.add_argument("--assets", default="/assets")
parser.add_argument("--output", default="/data/studio/phase31/avatar")
parser.add_argument("--preset", choices=("male", "female"), default="male")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
assets, output = Path(args.assets), Path(args.output)
output.mkdir(parents=True, exist_ok=True)
receipt = json.loads((assets / "download-receipt.json").read_text())
if receipt["mpfb_commit"] != "d0a32e57a7f915cb2f2b95410e2117648c7bbb7e":
    raise ValueError("MPFB source is outside the audited release")
for entry in receipt["downloads"]:
    if hashlib.sha256((assets / entry["file"]).read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError("Downloaded source archive changed")
mpfb_root = assets / "mpfb" / f"mpfb2-{receipt['mpfb_commit']}"
sys.path.insert(0, str(mpfb_root / "src"))
sys.path.insert(0, "/app")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.system.use_online_access = False
import addon_utils  # noqa: E402

bpy.context.preferences.extensions.repos.new(
    name="Phase31Offline", module="phase31", custom_directory=str(mpfb_root / "src"), source="USER"
)
addon_utils.enable("bl_ext.phase31.mpfb", default_set=True)
HumanService = importlib.import_module("bl_ext.phase31.mpfb.services.humanservice").HumanService
TargetService = importlib.import_module("bl_ext.phase31.mpfb.services.targetservice").TargetService
from studio.calibration import finger_limit, hinge_axis  # noqa: E402
from studio.rig_validation import MAKEHUMAN_MAPPING  # noqa: E402

source_files = []
licence_path = mpfb_root / "LICENSE.ASSETS.md"
licence_text = licence_path.read_text()
if "CC0" not in licence_text:
    raise ValueError("Missing core asset licence")


def record(path):
    path = Path(path)
    source_files.append(
        {
            "path": str(path.relative_to(assets)),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    )


macro = TargetService.get_default_macro_info_dict()
macro.update(gender=1.0 if args.preset == "male" else 0.0, age=0.55, muscle=0.35, weight=0.48)
body = HumanService.create_human(scale=0.1, macro_detail_dict=macro)
body.name = "ProfessionalEducator"
rig = HumanService.add_builtin_rig(body, "game_engine")
rig.name = "EducatorRig"
system = assets / "system-assets"
skin = (
    system
    / "skins"
    / f"middleage_caucasian_{args.preset}"
    / f"middleage_caucasian_{args.preset}.mhmat"
)
HumanService.set_character_skin(str(skin), body, skin_type="GAMEENGINE")
record(skin)
# Exportable PBR nodes explicitly bind the actual CC0 skin texture. The MPFB
# game-engine group is not reliably translated by glTF and had emissive skin.
texture_name = next(
    line.split(None, 1)[1].strip()
    for line in skin.read_text().splitlines()
    if line.startswith("diffuseTexture ")
)
skin_texture = (skin.parent / texture_name).resolve()
if not skin_texture.is_relative_to(assets.resolve()) or not skin_texture.is_file():
    raise ValueError("Selected skin texture is missing or outside the audited asset root")
record(skin_texture)
material = bpy.data.materials.new("CC0 textured educator skin")
material.use_nodes = True
node = material.node_tree.nodes.get("Principled BSDF")
node.inputs["Roughness"].default_value = 0.60
node.inputs["Subsurface Weight"].default_value = 0.025
node.inputs["Specular IOR Level"].default_value = 0.25
texture = material.node_tree.nodes.new("ShaderNodeTexImage")
texture.image = bpy.data.images.load(str(skin_texture), check_existing=True)
material.node_tree.links.new(texture.outputs["Color"], node.inputs["Base Color"])
body.data.materials.clear()
body.data.materials.append(material)

parts = []
chosen = [
    ("clothes", f"{args.preset}_casualsuit01", "Clothes"),
    ("eyes", "high-poly", "Eyes"),
    ("eyebrows", "eyebrow001", "Eyebrows"),
    ("hair", "short02", "Hair"),
    ("teeth", "teeth_base", "Teeth"),
]
for folder, name, kind in chosen:
    candidates = list((system / folder / name).glob("*.mhclo"))
    if not candidates:
        raise ValueError(f"Required CC0 asset missing: {folder}/{name}")
    path = candidates[0]
    if "CC0" not in path.read_text(errors="replace")[:2000]:
        raise ValueError(f"Missing per-asset CC0 evidence: {name}")
    part = HumanService.add_mhclo_asset(
        str(path), body, asset_type=kind, subdiv_levels=0, material_type="GAMEENGINE"
    )
    parts.append(part)
    record(path)
    for local in path.parent.iterdir():
        if local.suffix in {".obj", ".mhmat", ".png", ".jpg"}:
            record(local)
    if kind == "Clothes":
        # Actual fitted long-sleeved shirt and trousers, with a plain dark studio material.
        material = bpy.data.materials.new("Plain dark navy fabric")
        material.use_nodes = True
        principled = material.node_tree.nodes.get("Principled BSDF")
        principled.inputs["Base Color"].default_value = (0.018, 0.030, 0.055, 1)
        principled.inputs["Roughness"].default_value = 0.85
        principled.inputs["Specular IOR Level"].default_value = 0.22
        part.data.materials.clear()
        part.data.materials.append(material)

# Bake phenotype targets once, then add actual author-supplied anatomical face targets.
TargetService.bake_targets(body)
face_directory = mpfb_root / "src/mpfb/data/targets/expression/units/caucasian"
targets = {
    "brow_left": "eyebrows-left-up",
    "brow_right": "eyebrows-right-up",
    "blink_left": "eye-left-closure",
    "blink_right": "eye-right-closure",
    "smile": "mouth-corner-puller",
    "jaw_open": "mouth-open",
}
for name, source in targets.items():
    path = face_directory / f"{source}.target.gz"
    record(path)
    TargetService.load_target(body, str(path), name=name, weight=0)

# Interpolate genuine face deformations to eyebrows by nearest base-skin vertices.
tree = KDTree(len(body.data.vertices))
for vertex in body.data.vertices:
    tree.insert(vertex.co, vertex.index)
tree.balance()
for part in parts:
    if "eyebrow" not in part.name.lower():
        continue
    part.shape_key_add(name="Basis")
    for name in ("brow_left", "brow_right"):
        key = part.shape_key_add(name=name)
        source = body.data.shape_keys.key_blocks[name]
        for vertex, dest in zip(part.data.vertices, key.data, strict=True):
            _, index, distance = tree.find(vertex.co)
            if distance < 0.04:
                dest.co += source.data[index].co - body.data.vertices[index].co


def prune_masked_vertices(obj):
    """Bake visibility masks while retaining UVs, weights and every face shape key."""
    masks = [m for m in obj.modifiers if m.type == "MASK"]
    if not masks:
        return
    allowed = set(range(len(obj.data.vertices)))
    for mask in masks:
        group = obj.vertex_groups.get(mask.vertex_group)
        if not group:
            raise ValueError("Invalid MakeHuman visibility mask")
        members = {
            v.index
            for v in obj.data.vertices
            for g in v.groups
            if g.group == group.index and g.weight > mask.threshold
        }
        allowed &= (
            set(range(len(obj.data.vertices))) - members if mask.invert_vertex_group else members
        )
    original = obj.data
    indices = sorted(allowed)
    remap = {old: new for new, old in enumerate(indices)}
    polygons = [p for p in original.polygons if all(v in allowed for v in p.vertices)]
    mesh = bpy.data.meshes.new(original.name + ".visible")
    mesh.from_pydata(
        [original.vertices[i].co for i in indices],
        [],
        [[remap[i] for i in p.vertices] for p in polygons],
    )
    for material in original.materials:
        mesh.materials.append(material)
    for old, new in zip(polygons, mesh.polygons, strict=True):
        new.material_index, new.use_smooth = old.material_index, True
    for old_uv in original.uv_layers:
        uv = mesh.uv_layers.new(name=old_uv.name)
        for old, new in zip(polygons, mesh.polygons, strict=True):
            for old_loop, new_loop in zip(old.loop_indices, new.loop_indices, strict=True):
                uv.data[new_loop].uv = old_uv.data[old_loop].uv
    shapes = (
        [(k.name, [k.data[i].co.copy() for i in indices]) for k in original.shape_keys.key_blocks]
        if original.shape_keys
        else []
    )
    weights = [
        (remap[i], [(g.group, g.weight) for g in original.vertices[i].groups]) for i in indices
    ]
    group_names = [group.name for group in obj.vertex_groups]
    obj.data = mesh
    obj.vertex_groups.clear()
    for name in group_names:
        obj.vertex_groups.new(name=name)
    for index, groups in weights:
        for group, weight in groups:
            obj.vertex_groups[group].add([index], weight, "REPLACE")
    for name, coordinates in shapes:
        key = obj.shape_key_add(name=name)
        for dest, coordinate in zip(key.data, coordinates, strict=True):
            dest.co = coordinate
    for mask in masks:
        obj.modifiers.remove(mask)


body_group = body.vertex_groups["body"].index
skin_vertices = [v for v in body.data.vertices if any(g.group == body_group for g in v.groups)]
height = max(v.co.z for v in skin_vertices) - min(v.co.z for v in skin_vertices)
prune_masked_vertices(body)
for obj in [body, *parts]:
    for poly in obj.data.polygons:
        poly.use_smooth = True
    for modifier in list(obj.modifiers):
        if modifier.type == "SUBSURF":
            obj.modifiers.remove(modifier)

# Export diagnostics before posing: these are actual measured rest matrices and hierarchy.
bpy.context.view_layer.update()
heads = [rig.matrix_world @ b.head_local for b in rig.data.bones]
bones = [
    {
        "name": bone.name,
        "parent": bone.parent.name if bone.parent else None,
        "length": bone.length,
        "head": list(bone.head_local),
        "tail": list(bone.tail_local),
        "rest_global": [list(row) for row in bone.matrix_local],
        "rest_local": [
            list(row)
            for row in (
                (bone.parent.matrix_local.inverted() @ bone.matrix_local)
                if bone.parent
                else bone.matrix_local
            )
        ],
    }
    for bone in rig.data.bones
]
control_axes = {}
for canonical, name in MAKEHUMAN_MAPPING.items():
    bone = rig.data.bones[name]
    side = "l" if canonical.startswith("left_") else "r"
    if any(f"_{finger}_" in canonical for finger in ("thumb", "index", "middle", "ring", "pinky")):
        across = (
            rig.data.bones[f"index_01_{side}"].head_local
            - rig.data.bones[f"pinky_01_{side}"].head_local
        )
        sign = -math.copysign(1, rig.data.bones[f"hand_{side}"].head_local.x)
        axis = bone.matrix_local.to_quaternion().inverted() @ (sign * across.normalized())
    else:
        axis = Vector((1, 0, 0))
    control_axes[canonical] = list(axis.normalized())
finger_names = [
    name
    for name in control_axes
    if any(f"_{finger}_" in name for finger in ("thumb", "index", "middle", "ring", "pinky"))
]
opposition_axes = {}
for side in ("left", "right"):
    thumb = rig.data.bones[MAKEHUMAN_MAPPING[f"{side}_thumb_1"]]
    index = rig.data.bones[MAKEHUMAN_MAPPING[f"{side}_index_2"]]
    axis = (
        (thumb.tail_local - thumb.head_local)
        .cross(index.head_local - thumb.head_local)
        .normalized()
    )
    opposition_axes[f"{side}_thumb_1"] = list(
        (thumb.matrix_local.to_quaternion().inverted() @ axis).normalized()
    )
manifest = {
    "source": "MakeHuman/MPFB core and system CC0 assets",
    "profile_version": "phase31",
    "preset": args.preset,
    "height_metres": height,
    "coordinate_system": "Blender Z-up right-handed",
    "units": "metres",
    "bones": bones,
    "bone_mapping": MAKEHUMAN_MAPPING,
    "control_axes": control_axes,
    "hinge_axes": {name: hinge_axis(control_axes[name]) for name in finger_names},
    "finger_limits": {name: finger_limit(name) for name in finger_names},
    "thumb_opposition_axes": opposition_axes,
    "facial_controls": list(targets),
    "macro_settings": macro,
    "clothing": f"{args.preset}_casualsuit01; original fitted mesh, plain navy material",
    "source_files": source_files,
    "download_receipt": receipt,
    "asset_licence": {
        "text": licence_text,
        "sha256": hashlib.sha256(licence_path.read_bytes()).hexdigest(),
        "url": "https://github.com/makehumancommunity/mpfb2/blob/v2.0.18/LICENSE.ASSETS.md",
    },
    "source_rest_pose": "authored MakeHuman rest pose; calibrated neutral is separate",
    "label": "TECHNICAL MOTION TEST — NOT BSL",
    "linguistic_validation": False,
}
(output / "rig-source.json").write_text(json.dumps(manifest, indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(output / "educator-source.blend"))
print(
    "PHASE31_CHARACTER_BUILT",
    json.dumps({"bones": len(bones), "height_metres": height, "face_controls": list(targets)}),
)
