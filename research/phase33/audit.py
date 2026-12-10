"""Measured CG provider/reference comparison and detailed prior warning evidence."""

import json
import math
import sys

sys.path[:0] = ["/app", "/experiment"]
from holistic import LABEL  # noqa: E402
from studio.capture.motion_metrics import rotation_events  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402


def main():
    root = private_path("phase33_handtalk/authorised_control")
    reference = json.loads(private_path("phase31/clips/upper-body/motion-report.json").read_text())
    reports = {}
    for provider, filename in (("mediapipe_tasks", "raw.json"), ("holistic", "alternative.json")):
        doc = json.loads((root / filename).read_text())
        report = json.loads(
            (
                root
                / (
                    "mediapipe-quality.json"
                    if filename == "raw.json"
                    else "alternative-quality.json"
                )
            ).read_text()
        )
        errors, hand_errors = [], {"left": [], "right": []}
        for frame in doc["frames"]:
            ref = reference["frames"][
                min(round(frame["time_ms"] / 1000 * reference["fps"]), len(reference["frames"]) - 1)
            ]
            for side, wi, ri in (("left", 15, 0), ("right", 16, 6)):
                truth = ref["projected_hand_points"][ri]
                if frame["body"]:
                    observed = frame["body"]["image"][wi]
                    errors.append(
                        math.hypot(
                            (observed[0] - truth[0]) * 1920, (observed[1] - (1 - truth[1])) * 1080
                        )
                    )
                if frame[side + "_hand"]:
                    observed = frame[side + "_hand"]["image"][0]
                    hand_errors[side].append(
                        math.hypot(
                            (observed[0] - truth[0]) * 1920, (observed[1] - (1 - truth[1])) * 1080
                        )
                    )

        def stats(values):
            return {
                "samples": len(values),
                "mean_pixels": sum(values) / len(values) if values else None,
                "max_pixels": max(values, default=None),
            }

        report["cg_body_wrist_projection"] = stats(errors)
        report["cg_hand_wrist_projection"] = {
            side: stats(values) for side, values in hand_errors.items()
        }
        report["scope"] = (
            "Availability/projection against exact CG reference only; not human accuracy"
        )
        reports[provider] = report
    atomic_json(
        root / "provider-comparison.json",
        {
            "label": LABEL,
            "source_domain": "Existing licensed project CG; HandTalk blocked",
            "providers": reports,
            "independent_model_families": False,
            "selection": "No provider selected for HandTalk or human capture "
            "without permitted validation",
        },
    )
    baseline = json.loads((root / "baseline/measurements.json").read_text())
    constraints = json.loads((root / "baseline-constraints.json").read_text())
    events = rotation_events(baseline)["events"]
    raw = json.loads((root / "raw.json").read_text())
    old = json.loads(private_path("phase32/cg-retarget/raw.json").read_text())
    for event in events:
        side = "left" if event["bone"].endswith("_l") else "right"
        source = sorted(raw["frames"], key=lambda f: abs(f["time_ms"] - event["time_ms"]))[:4]
        adjacent = sorted(
            constraints["frames"], key=lambda f: abs(f["time_ms"] - event["time_ms"])
        )[:4]
        event["constraint_context"] = [
            {
                "time_ms": f["time_ms"],
                "boundary_weight": f["boundary_weight"],
                "hand": f["hands"][side],
                "warnings": f["warnings"],
            }
            for f in sorted(adjacent, key=lambda f: f["time_ms"])
        ]
        event["source_hand_present"] = [
            {"time_ms": f["time_ms"], "present": f[side + "_hand"] is not None}
            for f in sorted(source, key=lambda f: f["time_ms"])
        ]
        event["cause_evidence"] = (
            "Artificial 180-ms end-to-neutral position envelope changes IK elbow solution; "
            "preserve-only ablation removes both forearm warnings."
            if event["bone"].startswith("lowerarm")
            else "Reconstructed distal finger angle changes despite constant 0.07-radian "
            "CG source command; nonlinear angle sensitivity to detector landmark changes, "
            "not intended source articulation."
        )
    deviations = {}
    for branch in ("baseline", "preserve_only", "joint_only", "improved"):
        doc = json.loads((root / f"{branch}-constraints.json").read_text())
        values = [
            abs(value - 0.07)
            for frame in doc["frames"]
            if not frame.get("presentation_end_hold")
            for hand in frame["hands"].values()
            for value in hand["fingers"].values()
        ]
        deviations[branch] = {
            "mean_absolute_command_deviation_rad": sum(values) / len(values),
            "max_absolute_command_deviation_rad": max(values),
            "samples": len(values),
            "scope": "CG commanded flexion versus estimated flexion; "
            "not human/mesh fingertip error",
        }
    atomic_json(
        root / "warning-analysis.json",
        {
            "label": LABEL,
            "unchanged_threshold_deg_s": 720,
            "events": events,
            "fresh_observations_equal_phase32": raw["frames"] == old["frames"],
            "cg_source_finger_command_range_rad": [
                min(v for f in reference["frames"] for v in f["source"]["finger_flexion"].values()),
                max(v for f in reference["frames"] for v in f["source"]["finger_flexion"].values()),
            ],
            "command_deviations": deviations,
            "reference_used_for_evaluation_only": True,
            "warning_reduction_is_not_reconstruction_accuracy": True,
        },
    )


if __name__ == "__main__":
    main()
