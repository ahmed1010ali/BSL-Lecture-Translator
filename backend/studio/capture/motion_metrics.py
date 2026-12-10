"""Per-bone measured rotation events; target fit is distinct from reconstruction accuracy."""

import math


def angular_distance(a, b):
    if len(a) != 4 or len(b) != 4:
        raise ValueError("Expected two quaternions")
    if any(not math.isfinite(x) for x in (*a, *b)):
        raise ValueError("Non-finite quaternion")
    norms = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    if norms < 1e-12:
        raise ValueError("Degenerate quaternion")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return math.degrees(2 * math.acos(min(1, abs(dot) / norms)))


def rotation_events(measurements):
    velocities, changes, warnings, previous = [], [], [], {}
    frames = measurements["frames"]
    for a, b in zip(frames, frames[1:], strict=False):
        dt = (b["time_ms"] - a["time_ms"]) / 1000
        if dt <= 0:
            raise ValueError("Measured timestamps must increase")
        for bone, q in b["rotations"].items():
            velocity = angular_distance(a["rotations"][bone], q) / dt
            velocities.append(velocity)
            if bone in previous:
                changes.append(abs(velocity - previous[bone]) / dt)
            previous[bone] = velocity
            if velocity > 720:
                warnings.append(
                    {
                        "bone": bone,
                        "time_ms": b["time_ms"],
                        "previous_time_ms": a["time_ms"],
                        "angular_velocity_deg_s": velocity,
                        "rotation_before": a["rotations"][bone],
                        "rotation_after": q,
                    }
                )
    errors = [h["wrist_target_error_m"] for f in frames for h in f.get("hands", {}).values()]
    return {
        "angular_warning_threshold_deg_s": 720,
        "max_angular_velocity_deg_s": max(velocities, default=None),
        "max_scalar_speed_change_deg_s2": max(changes, default=None),
        "angular_speed_warning_count": len(warnings),
        "events": warnings,
        "mean_wrist_target_error_m": sum(errors) / len(errors) if errors else None,
        "max_wrist_target_error_m": max(errors, default=None),
        "constraint_action_count": sum(len(f.get("constraint_actions", [])) for f in frames),
        "fingertip_ground_truth_error_m": None,
        "human_reconstruction_accuracy": None,
        "note": "Local bone quaternions; scalar speed-change proxy, not vector acceleration. "
        "Wrist target fit is an IK/software measure, not source reconstruction accuracy.",
    }
