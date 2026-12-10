"""Run only inside Blender. Import audited glTF, animate original technical exercises."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

# Debian Blender 3.4's glTF importer uses the alias removed by Debian NumPy 1.24.
# Scope this compatibility alias to this isolated Blender process.
if "bool" not in np.__dict__:
    np.bool = np.bool_

sys.path.insert(0, "/app")
from studio.rig import JOINT_MAP, exercise, slerp  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--root", default="/data/studio")
parser.add_argument("--output", required=True)
parser.add_argument("--resolution", type=int, choices=(720, 1080), default=720)
parser.add_argument("--fps", type=int, choices=range(6, 31), default=12)
parser.add_argument("--samples", type=int, default=4)
parser.add_argument("--size", type=float, default=1)
parser.add_argument("--solid", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
output = Path(args.output)
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path(args.root) / "avatar/source/avatar.gltf"))
rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
missing = set(JOINT_MAP.values()) - set(rig.pose.bones.keys())
if missing:
    raise RuntimeError(f"Missing audited bones: {sorted(missing)}")
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = False
for layer in scene.view_layers:
    layer.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = int(os.environ.get("BLENDER_THREADS", "4"))
scene.render.resolution_x = args.resolution * 16 // 9
scene.render.resolution_y = args.resolution
scene.render.resolution_percentage = 100
scene.render.fps = args.fps
scene.frame_start, scene.frame_end = 1, args.fps * 10
scene.render.film_transparent = not args.solid
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.compression = 15
scene.world = bpy.data.worlds.new("Studio world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.11, 0.15, 0.20, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
meshes = [o for o in scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
minimum = Vector(tuple(min(v[i] for v in points) for i in range(3)))
maximum = Vector(tuple(max(v[i] for v in points) for i in range(3)))
height = maximum.z - minimum.z
centre = Vector(
    ((minimum.x + maximum.x) / 2, (minimum.y + maximum.y) / 2, minimum.z + height * 0.69)
)

# Original geometric expression controls added to this CC0 derivative. They are not
# linguistically validated NMMs and the upstream asset has zero blendshapes.
face_keys = []
for obj in meshes:
    head_group = obj.vertex_groups.get("Head")
    brow_object = "brow" in obj.name.lower()
    if not head_group and not brow_object:
        continue
    obj.shape_key_add(name="Basis")
    for label in ("technical_smile", "technical_brow_raise", "technical_blink"):
        key = obj.shape_key_add(name=label)
        count = 0
        for vertex, dst in zip(obj.data.vertices, key.data, strict=True):
            world = obj.matrix_world @ vertex.co
            weight = next(
                (g.weight for g in vertex.groups if head_group and g.group == head_group.index), 0
            )
            if weight < 0.5 and not brow_object:
                continue
            local_height = (world.z - minimum.z) / height
            if label == "technical_brow_raise" and (brow_object or 0.94 < local_height < 0.97):
                dst.co.z += height * 0.006
                count += 1
            elif label == "technical_smile" and 0.89 < local_height < 0.925:
                dst.co.z += height * 0.004 * min(1, abs(world.x - centre.x) / (height * 0.035))
                count += 1
            elif label == "technical_blink" and "eye" in obj.name.lower() and not brow_object:
                dst.co.z -= height * 0.002
                count += 1
        if count:
            face_keys.append((key, count))

# Solve elbows using Blender's two-bone IK with separate wrist rotation. Bake the
# evaluated bone transforms before glTF export so browser playback needs no solver.
targets = []
for side in ("l", "r"):
    elbow = rig.pose.bones[f"lowerarm_{side}"]
    target = bpy.data.objects.new(f"technical_wrist_target_{side}", None)
    scene.collection.objects.link(target)
    target.location = rig.matrix_world @ elbow.tail
    rest = target.location.copy()
    pole = bpy.data.objects.new(f"elbow_pole_{side}", None)
    scene.collection.objects.link(pole)
    pole.location = rest + Vector((0, -height, -height * 0.3))
    constraint = elbow.constraints.new("IK")
    constraint.target, constraint.pole_target, constraint.chain_count = target, pole, 2
    constraint.use_tail = True
    constraint.pole_angle = math.pi / 2 if side == "l" else -math.pi / 2
    targets.append((target, rest, side))
for bone in rig.pose.bones:
    bone.rotation_mode = "QUATERNION"
for frame in range(1, args.fps * 10 + 2):
    seconds = (frame - 1) / args.fps
    scene.frame_set(frame)
    motion = exercise(seconds)
    for target, rest, _side in targets:
        target.location = rest + Vector(
            (
                -math.copysign(height * (0.10 + 0.035 * motion["wave"]), rest.x - centre.x),
                -height * 0.11,
                height * (0.08 + 0.025 * motion["wave"]),
            )
        )
        target.keyframe_insert("location", frame=frame)
    for canonical, name in JOINT_MAP.items():
        bone = rig.pose.bones[name]
        angle = 0
        axis = "Y"
        if canonical == "head":
            angle, axis = motion["head"], "Y"
        elif canonical == "neck":
            angle = motion["head"] * 0.4
        elif canonical in ("chest", "spine"):
            angle, axis = motion["head"] * 0.2, "Z"
        elif canonical.endswith("wrist"):
            angle, axis = motion["wrist"], "Y"
        elif any(
            f"_{finger}_" in canonical for finger in ("thumb", "index", "middle", "ring", "pinky")
        ):
            angle, axis = motion["fingers"][canonical.split("_", 1)[1]], "X"
        target_q = Quaternion(
            axis_vector := {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[axis], angle
        )
        # Smooth blend between rest and procedural target. XYZ W kernel -> Blender WXYZ.
        q = slerp((0, 0, 0, 1), (target_q.x, target_q.y, target_q.z, target_q.w), 0.85)
        bone.rotation_quaternion = (q[3], *q[:3])
        bone.keyframe_insert("rotation_quaternion", frame=frame)
    for key, _ in face_keys:
        key.value = (
            motion["face"]
            if "brow" in key.name
            else (0.5 + 0.5 * math.sin(seconds * 2 * math.pi / 5))
        )
        key.keyframe_insert("value", frame=frame)

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.select_all(action="SELECT")
bpy.ops.nla.bake(
    frame_start=1,
    frame_end=args.fps * 10 + 1,
    step=1,
    only_selected=True,
    visual_keying=True,
    clear_constraints=True,
    use_current_action=True,
    bake_types={"POSE"},
)
bpy.ops.object.mode_set(mode="OBJECT")
scene.frame_end = args.fps * 10 + 1
bpy.ops.export_scene.gltf(
    filepath=str(output / "exercise.glb"),
    export_format="GLB",
    export_animations=True,
    export_frame_range=True,
    export_force_sampling=True,
    export_cameras=False,
    export_lights=False,
)
scene.frame_end = args.fps * 10

# Orthographic front view, upper body with full arms/hands in frame.
camera_data = bpy.data.cameras.new("Technical camera")
camera = bpy.data.objects.new("Technical camera", camera_data)
scene.collection.objects.link(camera)
camera.location = centre + Vector((0, -height * 2.4, 0))
camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = height * 1.35 / args.size
scene.camera = camera
for name, offset, power in (("key", (-1, -2, 2), 600), ("fill", (1, -1, 1), 350)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size = power, height * 2
    light = bpy.data.objects.new(name, data)
    scene.collection.objects.link(light)
    light.location = centre + Vector(offset) * height
    light.rotation_euler = (centre - light.location).to_track_quat("-Z", "Y").to_euler()
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.render.filepath = str(output / "frames" / "frame-")
(output / "frames").mkdir(exist_ok=True)
manifest = {
    "ik_revision": 2,
    "joint_map": JOINT_MAP,
    "source_has_blendshapes": False,
    "added_technical_morphs": [{"name": k.name, "vertex_count": count} for k, count in face_keys],
    "ik": "two-bone wrist-target IK baked to local bone quaternions",
    "duration_seconds": 10,
    "fps": args.fps,
    "resolution": [scene.render.resolution_x, args.resolution],
    "transparent": not args.solid,
    "cpu_threads": scene.render.threads,
    "camera": {"centre": list(centre), "height": height, "ortho_scale": camera_data.ortho_scale},
    "label": "TEST MOTION - NOT BSL",
    "renderer": bpy.app.version_string,
}
(output / "rig-manifest.json").write_text(json.dumps(manifest, indent=2))
bpy.ops.render.render(animation=True)
