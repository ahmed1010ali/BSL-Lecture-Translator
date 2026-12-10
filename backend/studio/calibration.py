"""Original bounded technical targets, neutral at clip boundaries; never sign language."""

import math

SEQUENCES = {
    "idle": 5,
    "head": 5,
    "shoulders": 5,
    "elbows": 5,
    "wrists": 5,
    "hand-open-close": 5,
    "individual-fingers": 5,
    "thumb-opposition": 5,
    "independent-hands": 5,
    "simultaneous-hands": 5,
    "near-face": 5,
    "facial-controls": 5,
    "transitions": 5,
    "return-neutral": 5,
    "upper-body": 10,
    "hands": 10,
    "face": 10,
    "combined": 30,
}
WARNING = "TECHNICAL MOTION TEST — NOT BSL"


def finger_limit(canonical):
    if "thumb" in canonical:
        return 1.10 if canonical.endswith("_1") else 1.25
    return 1.75 if canonical.endswith("_2") else 1.45


def hinge_axis(axis):
    """Bones point along local Y; flexion must not twist along that shaft."""
    length = math.hypot(axis[0], axis[2])
    if length < 1e-8:
        raise ValueError("Cannot calibrate a hinge from a longitudinal axis")
    return [axis[0] / length, 0.0, axis[2] / length]


def flexion_quaternion(canonical, angle, neutral_axis, calibrated_axis):
    """XYZW local flexion with the exact existing relaxed neutral preserved."""
    from .rig import multiply, normalize

    bounded = max(0, min(finger_limit(canonical), angle))
    neutral = tuple(x * math.sin(0.07 / 2) for x in neutral_axis) + (math.cos(0.07 / 2),)
    delta = tuple(x * math.sin((bounded - 0.07) / 2) for x in calibrated_axis) + (
        math.cos((bounded - 0.07) / 2),
    )
    return normalize(multiply(delta, neutral))


def smoothstep(value):
    value = max(0, min(1, value))
    return value**3 * (10 - 15 * value + 6 * value**2)


def envelope(seconds, duration):
    return smoothstep(seconds / 0.9) * smoothstep((duration - seconds) / 0.9)


def sample(sequence, seconds):
    if sequence not in SEQUENCES or not math.isfinite(seconds):
        raise ValueError("Unknown sequence or invalid time")
    duration = SEQUENCES[sequence]
    seconds = max(0, min(duration, seconds))
    gain = envelope(seconds, duration)
    mode = sequence
    if mode == "combined":
        modes = list(SEQUENCES)[:14]
        mode = modes[min(13, int(seconds / 2))] if seconds < 28 else "idle"
        gain *= envelope(seconds % 2, 2) if seconds < 28 else 0
    wave = math.sin(2 * math.pi * seconds / 4)
    fingers = {
        f"{side}_{finger}_{joint}": 0.07
        for side in ("left", "right")
        for finger in ("thumb", "index", "middle", "ring", "pinky")
        for joint in (1, 2, 3)
    }
    # Targets are offsets from body-height-normalised, explicitly calibrated waist rest.
    left, right = [0.145, -0.13, 0.60], [-0.145, -0.13, 0.60]
    head = [0.0, 0.0, 0.0]
    wrist = {"left": 0.0, "right": 0.0}
    face = {"smile": 0.0, "brow_raise": 0.0, "blink": 0.0, "jaw_open": 0.0}
    closures = {"left": 0.0, "right": 0.0}
    if mode in {"head", "upper-body", "transitions"}:
        head = [0.06 * gain * wave, 0.05 * gain * wave, 0.18 * gain * wave]
    if mode in {"shoulders", "upper-body"}:
        left[0] += 0.06 * gain
        right[0] -= 0.06 * gain
        left[2] += 0.10 * gain
        right[2] += 0.10 * gain
    if mode in {"elbows", "upper-body", "simultaneous-hands", "transitions", "return-neutral"}:
        left[2] += 0.13 * gain * (0.6 + 0.4 * wave)
        right[2] += 0.13 * gain * (0.6 + 0.4 * wave)
        left[1] -= 0.05 * gain
        right[1] -= 0.05 * gain
    if mode == "independent-hands":
        left[2] += 0.13 * gain * (0.5 + 0.5 * wave)
        right[2] += 0.13 * gain * (0.5 + 0.5 * math.cos(2 * math.pi * seconds / 4))
    if mode == "near-face":
        left = [0.145 + 0.015 * gain, -0.13 - 0.07 * gain, 0.60 + 0.26 * gain]
        right = [-0.145 - 0.015 * gain, -0.13 - 0.07 * gain, 0.60 + 0.24 * gain]
    if mode in {"wrists", "hands", "upper-body"}:
        wrist = {"left": 0.32 * gain * wave, "right": -0.32 * gain * wave}
    if mode in {"hands", "wrists", "hand-open-close", "individual-fingers", "thumb-opposition"}:
        # Present the hands at chest height for readable finger calibration,
        # approaching and returning to the same relaxed waist neutral.
        left[2] += 0.16 * gain
        right[2] += 0.16 * gain
        left[1] -= 0.05 * gain
        right[1] -= 0.05 * gain
    if mode in {"hand-open-close", "hands", "simultaneous-hands"}:
        for name in fingers:
            side = name.split("_")[0]
            phase = 0 if side == "left" else math.pi / 2
            closure = smoothstep(0.5 + 0.5 * math.sin(2 * math.pi * seconds / 3 + phase))
            closures[side] = closure
            target = (
                (0.6 if name.endswith("_1") else 1.0)
                if "thumb" in name
                else (1.65 if name.endswith("_2") else 1.2)
            )
            fingers[name] += (target - 0.07) * gain * closure
    if mode in {"individual-fingers", "hands"}:
        for name in fingers:
            index = ("thumb", "index", "middle", "ring", "pinky").index(name.split("_")[1])
            phase = (seconds - index * 0.7) % 3.5
            pulse = (
                smoothstep(phase / 0.15) * smoothstep((0.65 - phase) / 0.15) if phase < 0.65 else 0
            )
            fingers[name] = min(finger_limit(name), fingers[name] + 0.6 * gain * pulse)
    opposition = (
        0.12 + 0.68 * gain * (0.5 + 0.5 * wave) if mode in {"thumb-opposition", "hands"} else 0.12
    )
    if mode in {"facial-controls", "face"}:
        face = {
            "smile": 0.65 * gain * (0.5 + 0.5 * wave),
            "brow_raise": 0.6 * gain * (0.5 - 0.5 * wave),
            "blink": gain * math.exp(-(((seconds % 3 - 1.5) / 0.13) ** 2)),
            "jaw_open": 0.18 * gain * (0.5 + 0.5 * wave),
        }
    return {
        "seconds": seconds,
        "mode": mode,
        "left_wrist": left,
        "right_wrist": right,
        "head": head,
        "wrist_twist": wrist,
        "finger_flexion": fingers,
        "thumb_opposition": opposition,
        "thumb_opposition_by_hand": {
            side: 0.12 + 0.68 * gain * closures[side]
            if mode in {"hand-open-close", "hands", "simultaneous-hands"}
            else opposition
            for side in ("left", "right")
        },
        "palm_presentation": gain
        if mode
        in {
            "hands",
            "wrists",
            "hand-open-close",
            "individual-fingers",
            "thumb-opposition",
            "simultaneous-hands",
        }
        else 0.0,
        "face": face,
        "blend_weight": gain,
        "kind": "synthetic_calibration",
        "signed_language": "und",
        "label": WARNING,
    }


def clamp_reach(shoulder, target, upper, lower, minimum_elbow=12, maximum_elbow=140):
    if min(upper, lower) <= 0:
        raise ValueError("Invalid limb lengths")
    delta = [target[i] - shoulder[i] for i in range(3)]
    distance = math.sqrt(sum(x * x for x in delta))

    def radius(degrees):
        return math.sqrt(upper**2 + lower**2 + 2 * upper * lower * math.cos(math.radians(degrees)))

    bounded = max(radius(maximum_elbow), min(radius(minimum_elbow), distance))
    if distance < 1e-9:
        raise ValueError("IK target coincides with shoulder")
    return [shoulder[i] + delta[i] * bounded / distance for i in range(3)], abs(
        bounded - distance
    ) > 1e-6


def quality_warnings(frame, body_height):
    """Conservative geometric proxies, not exact mesh collision or linguistic assessment."""
    warnings = []
    left, right = frame["left_wrist"], frame["right_wrist"]
    if math.dist(left, right) < 0.09 * body_height:
        warnings.append("hand_proximity_proxy")
    for side in ("left", "right"):
        x, y, z = frame[f"{side}_wrist"]
        if (x / (0.13 * body_height)) ** 2 + (y / (0.12 * body_height)) ** 2 + (
            (z - 0.66 * body_height) / (0.18 * body_height)
        ) ** 2 < 1:
            warnings.append(f"{side}_hand_torso_proxy")
    return warnings
