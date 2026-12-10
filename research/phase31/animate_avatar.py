"""Rest-calibrated synthetic IK, explicit anatomical limits and a measured 1080p studio."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, "/app")
from studio.calibration import SEQUENCES, clamp_reach, flexion_quaternion, quality_warnings, sample  # noqa: E402
from studio.rig_validation import validate_rig  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--output", required=True)
parser.add_argument("--sequence", choices=SEQUENCES, default="idle")
parser.add_argument("--fps", type=int, default=24)
parser.add_argument("--samples", type=int, default=16)
parser.add_argument("--still", action="store_true")
parser.add_argument("--no-render", action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
output = Path(args.output)
output.mkdir(parents=True, exist_ok=True)
source = Path(bpy.data.filepath).parent
manifest = json.loads((source / "rig-source.json").read_text())
validation = validate_rig(manifest)
if not validation["valid"]:
    raise ValueError(f"Rig validation failed: {validation['errors']}")
(output / "rig-validation.json").write_text(json.dumps(validation, indent=2))
rig = bpy.data.objects["EducatorRig"]
mapping = manifest["bone_mapping"]
height = manifest["height_metres"]
scene = bpy.context.scene
scene.render.engine = os.environ.get("PHASE31_RENDER_ENGINE", "CYCLES")
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.denoising_prefilter = "FAST"
scene.cycles.denoising_quality = "FAST"
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 1
scene.cycles.transmission_bounces = 1
scene.render.use_persistent_data = True
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = args.samples
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.render.fps = args.fps
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.compression = 15
scene.render.film_transparent = True
# The empty side thirds need no ray tracing or denoising. Keep the full 1080p
# transparent canvas, with a border wider than every measured tested hand position.
scene.render.use_border = True
scene.render.use_crop_to_border = False
scene.render.border_min_x, scene.render.border_max_x = 0.23, 0.77
scene.render.border_min_y, scene.render.border_max_y = 0, 1
scene.frame_start, scene.frame_end = 1, args.fps * SEQUENCES[args.sequence]
scene.world = bpy.data.worlds.new("Neutral studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.28, 0.34, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

# Front-facing orthographic signing studio: waist-up, with explicit safety margins.
camera_data = bpy.data.cameras.new("Waist-up front camera")
camera = bpy.data.objects.new("Waist-up front camera", camera_data)
scene.collection.objects.link(camera)
centre = Vector((0, 0, 0.765 * height))
camera.location = centre + Vector((0, -3.0 * height, 0))
camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = height * 1.18
scene.camera = camera
for name, location, energy, size in (
    ("Large soft key", (-1.0, -1.8, 2), 200, 2),
    ("Soft fill", (1.0, -1.0, 1.3), 100, 2),
    ("Shoulder separation", (0, 0.8, 1.8), 120, 1.2),
):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size = energy, "DISK", size * height
    lamp = bpy.data.objects.new(name, data)
    scene.collection.objects.link(lamp)
    lamp.location = Vector(location) * height
    lamp.rotation_euler = (centre - lamp.location).to_track_quat("-Z", "Y").to_euler()

for bone in rig.pose.bones:
    bone.rotation_mode = "QUATERNION"
    bone.scale = (1, 1, 1)


def set_global_rotation(bone, rotation):
    desired = rotation.to_matrix().to_4x4()
    desired.translation = bone.head
    local = rig.convert_space(pose_bone=bone, matrix=desired, from_space="POSE", to_space="LOCAL")
    bone.rotation_quaternion = local.to_quaternion().normalized()


def hand_frame(across, forward):
    forward = forward.normalized()
    across = (across - forward * across.dot(forward)).normalized()
    normal = across.cross(forward).normalized()
    return Matrix((across, forward, normal)).transposed()


def pose_at(seconds, frame):
    motion = sample(args.sequence, seconds)
    for bone in rig.pose.bones:
        bone.rotation_quaternion = Quaternion()
    for canonical, angle in (
        ("spine", 0.003 * math.sin(seconds * 2 * math.pi / 5)),
        ("chest", 0.012 * motion["blend_weight"]),
    ):
        rig.pose.bones[mapping[canonical]].rotation_quaternion = Quaternion((0, 0, 1), angle)
    rig.pose.bones[mapping["head"]].rotation_quaternion = Quaternion(
        (0, 0, 1), motion["head"][2]
    ) @ Quaternion((1, 0, 0), motion["head"][0])
    rig.pose.bones[mapping["neck"]].rotation_quaternion = Quaternion((0, 1, 0), motion["head"][1])
    bpy.context.view_layer.update()
    constraints, angles = [], {}
    for side in ("left", "right"):
        upper = rig.pose.bones[mapping[f"{side}_shoulder"]]
        lower = rig.pose.bones[mapping[f"{side}_elbow"]]
        hand = rig.pose.bones[mapping[f"{side}_wrist"]]
        shoulder = upper.head.copy()
        target = Vector(motion[f"{side}_wrist"]) * height
        bounded, clamped = clamp_reach(list(shoulder), list(target), upper.length, lower.length)
        target = Vector(bounded)
        if clamped:
            constraints.append(f"{side}_reach_limited")
        direction = (target - shoulder).normalized()
        distance = (target - shoulder).length
        cosine = max(
            -1,
            min(
                1, (upper.length**2 + distance**2 - lower.length**2) / (2 * upper.length * distance)
            ),
        )
        pole = Vector((math.copysign(0.12, shoulder.x), 1, -0.35))
        bend = (pole - direction * pole.dot(direction)).normalized()
        elbow = (
            shoulder
            + direction * (upper.length * cosine)
            + bend * (upper.length * math.sqrt(1 - cosine * cosine))
        )
        rest_upper = upper.bone.tail_local - upper.bone.head_local
        rest_lower = lower.bone.tail_local - lower.bone.head_local
        set_global_rotation(
            upper,
            rest_upper.rotation_difference(elbow - shoulder)
            @ upper.bone.matrix_local.to_quaternion(),
        )
        bpy.context.view_layer.update()
        set_global_rotation(
            lower,
            rest_lower.rotation_difference(target - elbow)
            @ lower.bone.matrix_local.to_quaternion(),
        )
        bpy.context.view_layer.update()
        source_across = (
            rig.data.bones[mapping[f"{side}_index_1"]].head_local
            - rig.data.bones[mapping[f"{side}_pinky_1"]].head_local
        )
        source_forward = (
            rig.data.bones[mapping[f"{side}_middle_3"]].tail_local - hand.bone.head_local
        )
        original = hand_frame(source_across, source_forward)
        raised = max(0, min(1, (motion[f"{side}_wrist"][2] - 0.60) / 0.22))
        raised = max(raised, motion.get("palm_presentation", 0))
        pitch = math.pi * raised
        target_forward = Vector((0, -math.sin(pitch), -math.cos(pitch)))
        target_across = Vector((-math.copysign(1, shoulder.x), 0, 0))
        desired = hand_frame(target_across, target_forward) @ original.transposed()
        desired_q = desired.to_quaternion() @ hand.bone.matrix_local.to_quaternion()
        set_global_rotation(hand, desired_q)
        swing, twist = hand.rotation_quaternion.to_swing_twist("Y")
        if swing.angle > math.radians(65):
            swing = Quaternion(swing.axis, math.radians(65))
            constraints.append(f"{side}_wrist_swing_limited")
        twist = max(-math.radians(65), min(math.radians(65), twist + motion["wrist_twist"][side]))
        hand.rotation_quaternion = (swing @ Quaternion((0, 1, 0), twist)).normalized()
        elbow_flex = math.pi - (shoulder - elbow).angle(target - elbow)
        angles[f"{side}_elbow_degrees"] = math.degrees(elbow_flex)
        angles[f"{side}_shoulder_abduction_degrees"] = math.degrees(
            (elbow - shoulder).angle(Vector((0, 0, -1)))
        )
    for canonical, angle in motion["finger_flexion"].items():
        bone = rig.pose.bones[mapping[canonical]]
        bounded_angle = min(manifest.get("finger_limits", {}).get(canonical, 1.25), max(0, angle))
        bone.rotation_quaternion = Quaternion(
            Vector(manifest["control_axes"][canonical]),
            bounded_angle,
        )
        if canonical in manifest.get("hinge_axes", {}):
            x, y, z, w = flexion_quaternion(
                canonical,
                bounded_angle,
                manifest["control_axes"][canonical],
                manifest["hinge_axes"][canonical],
            )
            bone.rotation_quaternion = Quaternion((w, x, y, z))
        if canonical.endswith("thumb_1"):
            opposition = motion.get("thumb_opposition_by_hand", {}).get(
                canonical.split("_")[0], motion["thumb_opposition"]
            )
            opposition_axis = manifest.get("thumb_opposition_axes", {}).get(canonical)
            if opposition_axis:
                # Retain the calibrated neutral, and oppose toward the index pad
                # around a measured CMC axis rather than twisting the thumb shaft.
                bone.rotation_quaternion @= Quaternion((0, 1, 0), 0.12)
                bone.rotation_quaternion = (
                    Quaternion(Vector(opposition_axis), opposition - 0.12)
                    @ bone.rotation_quaternion
                )
            else:
                bone.rotation_quaternion @= Quaternion((0, 1, 0), opposition)
    face_values = {
        "smile": motion["face"]["smile"],
        "brow_left": motion["face"]["brow_raise"],
        "brow_right": motion["face"]["brow_raise"],
        "blink_left": motion["face"]["blink"],
        "blink_right": motion["face"]["blink"],
        "jaw_open": motion["face"]["jaw_open"],
    }
    for obj in scene.objects:
        if obj.type == "MESH" and obj.data.shape_keys:
            for key in obj.data.shape_keys.key_blocks:
                if key.name in face_values:
                    key.value = face_values[key.name]
                    key.keyframe_insert("value", frame=frame)
    for bone in rig.pose.bones:
        bone.keyframe_insert("rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()
    joints = {name: list(bone.head) for name, bone in rig.pose.bones.items()}
    wrists = {
        f"{side}_wrist": list(rig.pose.bones[mapping[f"{side}_wrist"]].head)
        for side in ("left", "right")
    }
    limits = []
    for side in ("left", "right"):
        points = [rig.pose.bones[mapping[f"{side}_wrist"]].head]
        points += [
            rig.pose.bones[mapping[f"{side}_{finger}_3"]].tail
            for finger in ("thumb", "index", "middle", "ring", "pinky")
        ]
        for point in points:
            view = world_to_camera_view(scene, camera, rig.matrix_world @ point)
            limits.append([view.x, view.y])
    outside = any(not 0.04 <= x <= 0.96 or not 0.06 <= y <= 0.94 for x, y in limits)
    return {
        "seconds": seconds,
        "source": motion,
        "joint_positions": joints,
        "wrist_positions": wrists,
        "angles": angles,
        "constraint_actions": constraints,
        "collision_warnings": quality_warnings(wrists, height),
        "hands_outside_safe_frame": outside,
        "projected_hand_points": limits,
        "quaternion_max_norm_error": max(
            abs(b.rotation_quaternion.magnitude - 1) for b in rig.pose.bones
        ),
    }


reports = []
for frame in range(1, scene.frame_end + 2):
    scene.frame_set(frame)
    reports.append(pose_at((frame - 1) / args.fps, frame))
scene.frame_set(1)
for action in bpy.data.actions:
    # Samples remain linear in time; no Bezier overshoot or smoothing away joint detail.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = "LINEAR"
report = {
    "sequence": args.sequence,
    "duration_seconds": SEQUENCES[args.sequence],
    "fps": args.fps,
    "rig_validation": validation,
    "label": "TECHNICAL MOTION TEST — NOT BSL",
    "frames": reports,
    "camera": {
        "centre": list(centre),
        "ortho_scale": camera_data.ortho_scale,
        "resolution": [1920, 1080],
        "safe_margin": [0.04, 0.06],
    },
    "hands_outside_safe_frame_count": sum(f["hands_outside_safe_frame"] for f in reports),
    "collision_warning_count": sum(len(f["collision_warnings"]) for f in reports),
    "limits": {"elbow": [12, 140], "wrist_swing": 65, "wrist_twist": [-65, 65]},
    "coordinate_system": "Blender Z-up right-handed metres",
    "linguistic_validation": False,
}
(output / "motion-report.json").write_text(json.dumps(report, separators=(",", ":")))
scene.frame_end += 1
bpy.ops.export_scene.gltf(
    filepath=str(output / "exercise.glb"),
    export_format="GLB",
    export_animations=True,
    export_anim_slide_to_zero=True,
    export_frame_range=True,
    export_force_sampling=True,
    export_cameras=False,
    export_lights=False,
    export_yup=True,
)
scene.frame_end -= 1
scene.render.filepath = str(output / "frames/frame-")
(output / "frames").mkdir(exist_ok=True)
if args.still:
    scene.frame_set(1)
    scene.render.filepath = str(output / "neutral.png")
    bpy.ops.render.render(write_still=True)
elif not args.no_render:
    if report["hands_outside_safe_frame_count"]:
        raise ValueError(
            "Hands leave the measured safe signing frame; revise framing before rendering"
        )
    bpy.ops.render.render(animation=True)
