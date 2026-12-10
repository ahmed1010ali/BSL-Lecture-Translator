import json
import struct
import subprocess

from django.core.management.base import BaseCommand

from studio.glb_validation import inspect_glb
from studio.models import AvatarAsset
from studio.rig_validation import validate_rig
from studio.rights import require_avatar
from studio.storage import atomic_json, digest, private_path


class Command(BaseCommand):
    help = "Verify real GLB joint animation, PNG alpha, MOV alpha format and full MP4 decoding"

    def handle(self, *args, **options):
        for avatar in AvatarAsset.objects.all():
            require_avatar(avatar)
            if avatar.manifest.get("profile_version") == "phase31":
                self.verify_professional(avatar)
                continue
            folder = private_path(avatar.glb_path).parent
            payload = private_path(avatar.glb_path).read_bytes()
            if digest(private_path(avatar.glb_path)) != avatar.sha256:
                raise ValueError("GLB checksum changed")
            length = struct.unpack_from("<I", payload, 12)[0]
            data = json.loads(payload[20 : 20 + length])
            binary = payload[28 + length :]
            animated = set()
            for animation in data["animations"]:
                for channel in animation["channels"]:
                    if channel["target"]["path"] != "rotation":
                        continue
                    sampler = animation["samplers"][channel["sampler"]]
                    accessor = data["accessors"][sampler["output"]]
                    view = data["bufferViews"][accessor["bufferView"]]
                    if accessor["componentType"] != 5126 or accessor["type"] != "VEC4":
                        raise ValueError("Unexpected rotation data type")
                    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
                    stride = view.get("byteStride", 16)
                    first = struct.unpack_from("<4f", binary, offset)
                    if any(
                        sum(
                            abs(a - b)
                            for a, b in zip(
                                first,
                                struct.unpack_from("<4f", binary, offset + i * stride),
                                strict=True,
                            )
                        )
                        > 1e-4
                        for i in range(1, accessor["count"])
                    ):
                        animated.add(data["nodes"][channel["target"]["node"]]["name"])
            expected = {"Head", "neck_01", "hand_l", "hand_r"} | {
                f"{finger}_{joint:02}_{side}"
                for side in ("l", "r")
                for finger in ("thumb", "index", "middle", "ring", "pinky")
                for joint in (1, 2, 3)
            }
            rig_manifest = json.loads((folder / "rig-manifest.json").read_text())
            if rig_manifest.get("ik_revision") == 2:
                expected |= {"lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r"}
            if not expected <= animated:
                raise ValueError(f"Required joints are not animated: {sorted(expected - animated)}")
            pixels = {}
            manifest = json.loads((folder / "rig-manifest.json").read_text())
            width, height = manifest["resolution"]
            for label, x, y in (("corner", 0, 0), ("chest", width // 2, height // 2)):
                result = subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-i",
                        str(folder / "frames/frame-0060.png"),
                        "-vf",
                        f"crop=1:1:{x}:{y},format=rgba",
                        "-frames:v",
                        "1",
                        "-f",
                        "rawvideo",
                        "-",
                    ],
                    capture_output=True,
                    check=True,
                    timeout=30,
                )
                if len(result.stdout) != 4:
                    raise ValueError("Invalid alpha sample")
                pixels[label] = result.stdout[3]
            if pixels != {"corner": 0, "chest": 255}:
                raise ValueError("Transparency samples failed")
            stream = json.loads(
                subprocess.run(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-select_streams",
                        "v:0",
                        "-show_entries",
                        "stream=pix_fmt,nb_frames,duration",
                        "-of",
                        "json",
                        str(folder / "alpha.mov"),
                    ],
                    capture_output=True,
                    check=True,
                    timeout=30,
                ).stdout
            )["streams"][0]
            if stream["pix_fmt"] != "argb" or float(stream["duration"]) != 10:
                raise ValueError("Alpha intermediate is invalid")
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-threads",
                    "4",
                    "-i",
                    str(folder / "avatar.mp4"),
                    "-f",
                    "null",
                    "-",
                ],
                check=True,
                timeout=60,
            )
            receipt = {
                "avatar_id": avatar.pk,
                "varying_joint_count": len(animated),
                "varying_joints": sorted(animated),
                "required_joint_count": len(expected),
                "pixel_alpha": pixels,
                "alpha_stream": stream,
                "mp4_full_decode": "passed",
            }
            atomic_json(folder / "asset-verification.json", receipt)
            avatar.manifest["preview_sha256"] = digest(folder / "avatar.mp4")
            avatar.manifest["asset_verification"] = receipt
            avatar.save(update_fields=["manifest"])
            self.stdout.write(json.dumps(receipt))

    def verify_professional(self, avatar):
        from studio.pipeline import probe

        source = avatar.manifest["rig_source"]
        if not validate_rig(source)["valid"]:
            raise ValueError("Registered professional rig failed validation")
        primary = private_path(avatar.glb_path)
        clip = private_path(avatar.clip_path)
        preview = clip.parent / "avatar.mp4"
        if (
            digest(primary) != avatar.sha256
            or digest(clip) != avatar.manifest["alpha_clip_sha256"]
            or digest(preview) != avatar.manifest["preview_sha256"]
        ):
            raise ValueError("Registered professional asset content changed")
        animated, faces = set(), set()
        for exercise in avatar.manifest["joint_exercises"].values():
            path = private_path(exercise["path"])
            if digest(path) != exercise["sha256"]:
                raise ValueError("Registered calibration content changed")
            result = inspect_glb(path, source["bone_mapping"].values())
            animated.update(result["animated_rotation_bones"])
            faces.update(result["animated_morphs"])
        expected = {
            source["bone_mapping"][name]
            for name in source["bone_mapping"]
            if any(
                f"_{finger}_" in name for finger in ("thumb", "index", "middle", "ring", "pinky")
            )
        }
        expected.update(
            source["bone_mapping"][name]
            for name in (
                "head",
                "neck",
                "spine",
                "chest",
                "left_shoulder",
                "right_shoulder",
                "left_elbow",
                "right_elbow",
                "left_wrist",
                "right_wrist",
            )
        )
        if not expected <= animated or not set(source["facial_controls"]) <= faces:
            raise ValueError("Registered calibration does not demonstrate required controls")
        stream = probe(clip)["streams"][0]
        if stream["pix_fmt"] != "argb":
            raise ValueError("Professional alpha stream was lost")
        pixels = {}
        for label, x, y in (("corner", 0, 0), ("chest", 960, 540)):
            value = subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-i",
                    str(clip),
                    "-vf",
                    f"format=rgba,crop=1:1:{x}:{y}",
                    "-frames:v",
                    "1",
                    "-f",
                    "rawvideo",
                    "-",
                ],
                capture_output=True,
                check=True,
                timeout=30,
            ).stdout
            if len(value) != 4:
                raise ValueError("Invalid professional alpha sample")
            pixels[label] = value[3]
        if pixels != {"corner": 0, "chest": 255}:
            raise ValueError("Professional transparency verification failed")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "2",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(preview),
                "-f",
                "null",
                "-",
            ],
            check=True,
            timeout=60,
        )
        receipt = {
            "avatar_id": avatar.pk,
            "varying_joint_count": len(animated),
            "varying_face_controls": sorted(faces),
            "pixel_alpha": pixels,
            "mp4_full_decode": "passed",
            "required_rig_validation": "passed",
        }
        atomic_json(private_path(f"phase31/verification/avatar-{avatar.pk}.json"), receipt)
        self.stdout.write(json.dumps(receipt))
