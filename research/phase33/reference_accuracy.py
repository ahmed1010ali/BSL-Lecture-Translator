"""Compare real FK positions to same-native CG ground truth, without feeding it to capture."""

import json
import math
import sys

sys.path[:0] = ["/app", "/experiment"]
from holistic import CONTROL_SHA, LABEL  # noqa: E402
from run_control import NATIVE, RIG, ROOT, SOURCE  # noqa: E402
from studio.pipeline import MediaRunner  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402


def main():
    if digest(SOURCE) != CONTROL_SHA:
        raise ValueError("Only the original CG control is permitted")
    if digest(NATIVE) != "e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e":
        raise ValueError("Approved native avatar changed")
    reference = json.loads(private_path("phase31/clips/upper-body/motion-report.json").read_text())
    mapping = json.loads(RIG.read_text())["bone_mapping"]
    results = {}
    for name in ("baseline", "improved", "holistic"):
        output = ROOT / "source-accuracy" / name
        runner = MediaRunner(ROOT / f"logs-source-accuracy-{name}")
        runner.run(
            [
                "/opt/blender/blender",
                "--background",
                "--disable-autoexec",
                str(NATIVE),
                "--python-exit-code",
                "1",
                "--threads",
                "8",
                "--python",
                "/capture-tools/render_capture.py",
                "--",
                "--constraints",
                str(ROOT / f"{name}-constraints.json"),
                "--rig",
                str(RIG),
                "--output",
                str(output),
                "--no-render",
            ]
        )
        measured = json.loads((output / "measurements.json").read_text())
        original = (
            ROOT / ("holistic-retarget" if name == "holistic" else name) / "measurements.json"
        )
        rendered = json.loads(original.read_text())
        assert len(measured["frames"]) == len(rendered["frames"])
        delta = max(
            abs(x - y)
            for a, b in zip(measured["frames"], rendered["frames"], strict=True)
            for bone, q in a["rotations"].items()
            for x, y in zip(q, b["rotations"][bone], strict=True)
        )
        if delta != 0:
            raise ValueError("Instrumented poses do not match actual rendered poses")
        wrist_errors, joint_errors = [], []
        for frame in measured["frames"][:240]:
            ref = reference["frames"][round(frame["time_ms"] / 1000 * reference["fps"])]
            for side in ("left", "right"):
                wrist_errors.append(
                    math.dist(
                        frame["joint_positions_m"][mapping[f"{side}_wrist"]],
                        ref["wrist_positions"][f"{side}_wrist"],
                    )
                )
                for finger in ("thumb", "index", "middle", "ring", "pinky"):
                    for joint in (1, 2, 3):
                        bone = mapping[f"{side}_{finger}_{joint}"]
                        joint_errors.append(
                            math.dist(
                                frame["joint_positions_m"][bone], ref["joint_positions"][bone]
                            )
                        )
        results[name] = {
            "cg_wrist_position_error_m": {
                "samples": len(wrist_errors),
                "mean": sum(wrist_errors) / len(wrist_errors),
                "max": max(wrist_errors),
            },
            "cg_finger_joint_head_position_error_m": {
                "samples": len(joint_errors),
                "mean": sum(joint_errors) / len(joint_errors),
                "max": max(joint_errors),
            },
            "rendered_pose_quaternion_max_difference": delta,
            "metrics": runner.metrics,
        }
    atomic_json(
        ROOT / "cg-reference-accuracy.json",
        {
            "label": LABEL,
            "results": results,
            "scope": "Same approved native rig and armature metre coordinates; "
            "240 visible CG frames. Joint heads are not fingertips. "
            "Reference used only for evaluation, never reconstruction.",
            "human_motion_accuracy": None,
            "fingertip_ground_truth_error_m": None,
        },
    )


if __name__ == "__main__":
    main()
