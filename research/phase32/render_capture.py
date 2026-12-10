"""Preserve approved native avatar; solve tracked constraints in its actual rest/parent spaces."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, "/app")
from studio.calibration import clamp_reach, flexion_quaternion, sample  # noqa: E402
from studio.capture.schema import LABEL  # noqa: E402
from studio.rig_validation import validate_rig  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--constraints", required=True)
parser.add_argument("--rig", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--no-render", action="store_true")
parser.add_argument("--still", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
output = Path(args.output)
output.mkdir(parents=True, exist_ok=True)
rig_doc = json.loads(Path(args.rig).read_text())
motion = json.loads(Path(args.constraints).read_text())
if (
    not validate_rig(rig_doc)["valid"]
    or motion["schema"] != "avatar-constraints/1"
    or motion["validated_bsl"]
):
    raise ValueError("Invalid calibrated input")
rig = bpy.data.objects["EducatorRig"]
mapping, height = rig_doc["bone_mapping"], rig_doc["height_metres"]
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device, scene.cycles.samples = "CPU", 8
scene.cycles.use_denoising, scene.cycles.max_bounces = True, 3
scene.cycles.denoising_quality = "FAST"
scene.cycles.denoising_prefilter = "FAST"
scene.render.threads_mode, scene.render.threads = "FIXED", 8
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = (
    1920,
    1080,
    100,
)
scene.render.fps = 24
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
scene.render.film_transparent = True
scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Preserved educator studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
centre = Vector((0, 0, 0.765 * height))
cam = bpy.data.objects.new("Capture front", bpy.data.cameras.new("Capture front"))
scene.collection.objects.link(cam)
cam.location = centre + Vector((0, -3 * height, 0))
cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type, cam.data.ortho_scale = "ORTHO", height * 1.18
scene.camera = cam
for name, loc, energy, size in (
    ("Key", (-1, -1.8, 2), 200, 2),
    ("Fill", (1, -1, 1.3), 100, 2),
    ("Rim", (0, 0.8, 1.8), 120, 1.2),
):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size = energy, size * height
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = Vector(loc) * height
    obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()


def quat(q):
    return Quaternion((q[3], q[0], q[1], q[2]))


def frame(across, forward):
    y = forward.normalized()
    x = (across - y * across.dot(y)).normalized()
    return Matrix((x, y, x.cross(y).normalized())).transposed()


def world_rotation(bone, rotation):
    m = rotation.to_matrix().to_4x4()
    m.translation = bone.head
    bone.rotation_quaternion = (
        rig.convert_space(pose_bone=bone, matrix=m, from_space="POSE", to_space="LOCAL")
        .to_quaternion()
        .normalized()
    )


previous, measurements = {}, []
neutral = sample("idle", 0)
frames = motion["frames"]
duration = frames[-1]["time_ms"] / 1000
scene.frame_start, scene.frame_end = 1, max(1, round(duration * 24))
cursor = 0
for number in range(1, scene.frame_end + 2):
    time = min((number - 1) / 24 * 1000, frames[-1]["time_ms"])
    while cursor + 1 < len(frames) and frames[cursor + 1]["time_ms"] <= time:
        cursor += 1
    a, b = frames[cursor], frames[min(cursor + 1, len(frames) - 1)]
    factor = (time - a["time_ms"]) / max(1, b["time_ms"] - a["time_ms"])

    def vector(x, y, factor=factor):
        return Vector(x).lerp(Vector(y), factor)

    def rotation(x, y, factor=factor):
        return quat(x).slerp(quat(y), factor)

    scene.frame_set(number)
    weight = a["boundary_weight"] * (1 - factor) + b["boundary_weight"] * factor
    for bone in rig.pose.bones:
        bone.rotation_mode, bone.rotation_quaternion, bone.scale = (
            "QUATERNION",
            Quaternion(),
            (1, 1, 1),
        )
    torso = rotation(a["torso"], b["torso"])
    for part in ("spine", "chest"):
        bone = rig.pose.bones[mapping[part]]
        # Convert the world torso delta through each bone's rest orientation.
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_quaternion = rest.inverted() @ Quaternion().slerp(torso, 0.5) @ rest
    head = rotation(a["head"], b["head"])
    for part, gain in (("head", 0.7), ("neck", 0.3)):
        bone = rig.pose.bones[mapping[part]]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_quaternion = rest.inverted() @ Quaternion().slerp(head, gain) @ rest
    bpy.context.view_layer.update()
    errors, limits = {}, []
    for side in ("left", "right"):
        ah, bh = a["hands"][side], b["hands"][side]
        hand_weight = weight * (
            ah.get("tracking_weight", 1) * (1 - factor) + bh.get("tracking_weight", 1) * factor
        )
        upper, lower, hand = [
            rig.pose.bones[mapping[f"{side}_{part}"]] for part in ("shoulder", "elbow", "wrist")
        ]
        target = vector(ah["wrist"], bh["wrist"])
        source_target = target.copy()
        target = (Vector(neutral[f"{side}_wrist"]) * height).lerp(target, weight)
        requested_target = target.copy()
        shoulder = upper.head.copy()
        ray = target - shoulder
        if ray.length > 1e-6 and ray.angle(Vector((0, 0, -1))) > math.radians(150):
            down = Vector((0, 0, -1))
            axis = down.cross(ray)
            if axis.length > 1e-6:
                target = (
                    shoulder
                    + (Quaternion(axis.normalized(), math.radians(150)) @ down) * ray.length
                )
                limits.append(side + "_shoulder_cone_limit")
        bounded, clamped = clamp_reach(list(shoulder), list(target), upper.length, lower.length)
        if clamped:
            limits.append(side + "_elbow_reach_limit")
        bounded = Vector(bounded)
        direction, distance = (bounded - shoulder).normalized(), (bounded - shoulder).length
        pole = (
            vector(ah["elbow"], bh["elbow"]) - shoulder
            if ah["elbow"] and bh["elbow"]
            else Vector((math.copysign(0.12, shoulder.x), 1, -0.35))
        )
        bend = pole - direction * pole.dot(direction)
        if bend.length < 1e-5:
            bend = Vector((0, 1, 0)) - direction * direction.y
        bend.normalize()
        cosine = max(
            -1,
            min(
                1, (upper.length**2 + distance**2 - lower.length**2) / (2 * upper.length * distance)
            ),
        )
        elbow = (
            shoulder
            + direction * (upper.length * cosine)
            + bend * (upper.length * math.sqrt(1 - cosine * cosine))
        )
        # A bounded clavicle swing follows shoulder elevation, not raw landmark coordinates.
        clavicle = rig.pose.bones[mapping[f"{side}_clavicle"]]
        elevation = max(0, min(0.12, (bounded.z - shoulder.z) * 0.35)) * weight
        clavicle.rotation_quaternion = Quaternion((0, 1, 0), math.copysign(elevation, -shoulder.x))
        bpy.context.view_layer.update()
        # Recompute chain from its actually moved shoulder after clavicle rotation.
        shift = upper.head - shoulder
        shoulder = upper.head.copy()
        elbow += shift
        for bone, direction_target in ((upper, elbow - shoulder), (lower, bounded - elbow)):
            rest = bone.bone.tail_local - bone.bone.head_local
            world_rotation(
                bone,
                rest.rotation_difference(direction_target) @ bone.bone.matrix_local.to_quaternion(),
            )
            bpy.context.view_layer.update()
        across = (
            rig.data.bones[mapping[f"{side}_index_1"]].head_local
            - rig.data.bones[mapping[f"{side}_pinky_1"]].head_local
        )
        forward = rig.data.bones[mapping[f"{side}_middle_3"]].tail_local - hand.bone.head_local
        rest_palm = frame(across, forward).to_quaternion()
        relaxed_palm = frame(Vector((-math.copysign(1, shoulder.x), 0, 0)), Vector((0, 0, -1)))
        world_rotation(
            hand,
            relaxed_palm.to_quaternion()
            @ rest_palm.inverted()
            @ hand.bone.matrix_local.to_quaternion(),
        )
        relaxed_q = hand.rotation_quaternion.copy()
        if ah["palm"] and bh["palm"]:
            across = (
                rig.data.bones[mapping[f"{side}_index_1"]].head_local
                - rig.data.bones[mapping[f"{side}_pinky_1"]].head_local
            )
            forward = rig.data.bones[mapping[f"{side}_middle_3"]].tail_local - hand.bone.head_local
            target_q = rotation(ah["palm"], bh["palm"])
            desired = (
                target_q
                @ frame(across, forward).to_quaternion().inverted()
                @ hand.bone.matrix_local.to_quaternion()
            )
            world_rotation(hand, desired)
            hand.rotation_quaternion = relaxed_q.slerp(hand.rotation_quaternion, hand_weight)
            swing, twist = hand.rotation_quaternion.to_swing_twist("Y")
            if swing.angle > math.radians(65) or abs(twist) > math.radians(65):
                limits.append(side + "_wrist_limit")
            swing = (
                Quaternion(swing.axis, min(swing.angle, math.radians(65)))
                if swing.angle
                else Quaternion()
            )
            hand.rotation_quaternion = swing @ Quaternion(
                (0, 1, 0), max(-math.radians(65), min(math.radians(65), twist))
            )
        errors[side] = {
            "wrist_target_error_m": (hand.head - requested_target).length,
            "source_fitted_wrist_error_m": (hand.head - source_target).length,
            "elbow_flexion_degrees": math.degrees(
                math.pi - (shoulder - elbow).angle(bounded - elbow)
            ),
            "shoulder_elevation_degrees": math.degrees(
                (elbow - shoulder).angle(Vector((0, 0, -1)))
            ),
        }
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            for joint in range(1, 4):
                key = f"{side}_{finger}_{joint}"
                value = (
                    ah["fingers"].get(key, 0.07) * (1 - factor)
                    + bh["fingers"].get(key, 0.07) * factor
                )
                value = 0.07 + (value - 0.07) * hand_weight
                q = flexion_quaternion(
                    key, value, rig_doc["control_axes"][key], rig_doc["hinge_axes"][key]
                )
                bone = rig.pose.bones[mapping[key]]
                bone.rotation_quaternion = quat(q)
                if joint == 1:
                    if finger == "thumb":
                        bone.rotation_quaternion @= Quaternion((0, 1, 0), 0.12)
                        opposition = ah["opposition"] if ah["opposition"] is not None else 0.12
                        bone.rotation_quaternion = (
                            Quaternion(
                                Vector(rig_doc["thumb_opposition_axes"][key]),
                                (opposition - 0.12) * hand_weight,
                            )
                            @ bone.rotation_quaternion
                        )
                    else:
                        spread = (
                            ah["spread"].get(finger, 0) * (1 - factor)
                            + bh["spread"].get(finger, 0) * factor
                        )
                        hinge = Vector(rig_doc["hinge_axes"][key])
                        bone.rotation_quaternion = (
                            Quaternion(
                                hinge.cross(Vector((0, 1, 0))).normalized(), spread * hand_weight
                            )
                            @ bone.rotation_quaternion
                        )
    for bone in rig.pose.bones:
        q = bone.rotation_quaternion.normalized()
        if bone.name in previous and q.dot(previous[bone.name]) < 0:
            q.negate()
        previous[bone.name] = q.copy()
        bone.rotation_quaternion = q
        bone.keyframe_insert("rotation_quaternion", frame=number)
    for obj in scene.objects:
        if obj.type == "MESH" and obj.data.shape_keys:
            for key in obj.data.shape_keys.key_blocks:
                if key.name in a["face"]:
                    key.value = (
                        a["face"][key.name] * (1 - factor) + b["face"][key.name] * factor
                    ) * weight
                    key.keyframe_insert("value", frame=number)
    bpy.context.view_layer.update()
    projected = []
    for side in ("left", "right"):
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            point = rig.pose.bones[mapping[f"{side}_{finger}_3"]].tail
            view = world_to_camera_view(scene, cam, rig.matrix_world @ point)
            projected.append([view.x, view.y])
    measurements.append(
        {
            "time_ms": time,
            "hands": errors,
            "constraint_actions": limits,
            "hand_points": projected,
            "outside_frame": any(
                not 0.04 <= x <= 0.96 or not 0.06 <= y <= 0.94 for x, y in projected
            ),
            "rotations": {b.name: list(b.rotation_quaternion) for b in rig.pose.bones},
            "joint_positions_m": {b.name: list(b.head) for b in rig.pose.bones},
            "fingertip_ground_truth_error_m": None,
        }
    )

# Fit the tested sequence without changing avatar geometry or silently cropping outlying gestures.
outside = sum(f["outside_frame"] for f in measurements)
if outside:
    xs = [p[0] for f in measurements for p in f["hand_points"]]
    ys = [p[1] for f in measurements for p in f["hand_points"]]
    expansion = max(1, max(abs(x - 0.5) for x in xs) / 0.44, max(abs(y - 0.5) for y in ys) / 0.42)
    cam.data.ortho_scale *= expansion * 1.02
    for measured in measurements:
        measured["hand_points"] = [
            [0.5 + (x - 0.5) / (expansion * 1.02), 0.5 + (y - 0.5) / (expansion * 1.02)]
            for x, y in measured["hand_points"]
        ]
for measured in measurements:
    measured["outside_final_frame"] = any(
        not 0.04 <= x <= 0.96 or not 0.06 <= y <= 0.94 for x, y in measured["hand_points"]
    )
if any(f["outside_final_frame"] for f in measurements):
    raise ValueError("Capture camera safety fit failed")
# Trace only empty-margin-free signing space, preserving the full transparent canvas.
# Bounds include every measured fingertip plus margin and the original torso/face region.
scene.render.use_border = True
scene.render.use_crop_to_border = False
scene.render.border_min_x = max(
    0, min(0.23, min(x for f in measurements for x, y in f["hand_points"]) - 0.04)
)
scene.render.border_max_x = min(
    1, max(0.77, max(x for f in measurements for x, y in f["hand_points"]) + 0.04)
)
scene.render.border_min_y, scene.render.border_max_y = 0, 1
# Report original framing warnings plus actual revised camera; do not erase the evidence.
for action in bpy.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
scene.frame_end += 1
bpy.ops.export_scene.gltf(
    filepath=str(output / "avatar.glb"),
    export_format="GLB",
    export_animations=True,
    export_frame_range=True,
    export_force_sampling=True,
    export_anim_slide_to_zero=True,
    export_yup=True,
    export_cameras=False,
    export_lights=False,
)
scene.frame_end -= 1
(output / "measurements.json").write_text(
    json.dumps(
        {
            "label": LABEL,
            "origin": motion["origin"],
            "validated_bsl": False,
            "fps": 24,
            "duration_seconds": duration,
            "frames": measurements,
            "original_frame_warning_count": outside,
            "final_frame_warning_count": sum(f["outside_final_frame"] for f in measurements),
            "camera_ortho_scale": cam.data.ortho_scale,
            "mesh_collision_detection": "not implemented; contact requires review",
        },
        separators=(",", ":"),
    )
)
scene.frame_set(1)
if args.still:
    scene.frame_set(max(1, scene.frame_end // 2))
    scene.render.filepath = str(output / "frame.png")
    bpy.ops.render.render(write_still=True)
elif not args.no_render:
    (output / "frames").mkdir(exist_ok=True)
    scene.render.filepath = str(output / "frames/frame-")
    bpy.ops.render.render(animation=True)
