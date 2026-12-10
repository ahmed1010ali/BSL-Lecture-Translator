"""Landmark topology -> calibrated pose constraints, never raw XYZ -> Euler angles."""

import copy
import math
import statistics

from studio.rig import multiply, slerp

from .geometry import (
    add,
    angle,
    bounded,
    camera_to_blender,
    continuous,
    frame_quaternion,
    inverse,
    length,
    scale,
    sub,
)
from .jointspace import condition_fingers
from .schema import LABEL, validate

FINGERS = {"thumb": 1, "index": 5, "middle": 9, "ring": 13, "pinky": 17}
SUPPORTED_FACE = ("brow_left", "brow_right", "blink_left", "blink_right", "smile", "jaw_open")


def points(entry, space="world"):
    return (
        [camera_to_blender(p) if p is not None else None for p in entry.get(space) or []]
        if entry
        else []
    )


def available(p, indices):
    return len(p) > max(indices) and all(p[i] is not None for i in indices)


def facial(blend):
    return {
        "brow_left": min(1, blend.get("browInnerUp", 0) + blend.get("browOuterUpLeft", 0)),
        "brow_right": min(1, blend.get("browInnerUp", 0) + blend.get("browOuterUpRight", 0)),
        "blink_left": blend.get("eyeBlinkLeft", 0),
        "blink_right": blend.get("eyeBlinkRight", 0),
        "smile": (blend.get("mouthSmileLeft", 0) + blend.get("mouthSmileRight", 0)) / 2,
        "jaw_open": blend.get("jawOpen", 0),
    }


def torso_up(p):
    centre = scale(add(p[11], p[12]), 0.5)
    if available(p, (23, 24)):
        return sub(centre, scale(add(p[23], p[24]), 0.5)), "pelvis"
    if available(p, (0,)):
        return sub(p[0], centre), "nose_proxy"
    raise ValueError("No observed torso reference")


def constraints(document, rig, options):
    validate(document)
    bones = {b["name"]: b for b in rig["bones"]}
    mapping = rig["bone_mapping"]
    shoulder = {s: bones[mapping[f"{s}_shoulder"]]["head"] for s in ("left", "right")}
    centre = scale(add(shoulder["left"], shoulder["right"]), 0.5)
    target_width = length(sub(shoulder["left"], shoulder["right"]))
    candidates = []
    for frame in document["frames"]:
        p = points(frame["body"])
        if available(p, (11, 12)) and (available(p, (23, 24)) or available(p, (0,))):
            width = length(sub(p[11], p[12]))
            if width > 0.05:
                candidates.append((p, width))
    if len(candidates) < 2:
        raise ValueError("Insufficient reliable world-body calibration; no synthetic fallback")
    source_width = statistics.median(width for _, width in candidates[:24])
    initial = candidates[0][0]
    initial_up, initial_reference = torso_up(initial)
    initial_torso = frame_quaternion(sub(initial[11], initial[12]), initial_up)
    outputs, previous_palms, previous_head = [], {}, None
    last_hand, last_hand_time, reacquiring = {}, {}, {}
    tracking_weight = {}
    last_wrist = {
        s: add(centre, (math.copysign(0.13, shoulder[s][0]), -0.03, -0.4)) for s in shoulder
    }
    last_seen = {s: None for s in shoulder}
    for frame in document["frames"]:
        p, warnings = points(frame["body"]), []
        reliable = available(p, (11, 12)) and (available(p, (23, 24)) or available(p, (0,)))
        torso = (0, 0, 0, 1)
        if reliable:
            origin = scale(add(p[11], p[12]), 0.5)
            up, reference = torso_up(p)
            if reference != "pelvis":
                warnings.append("torso_nose_proxy_pelvis_unobserved")
            try:
                torso, limited = bounded(
                    multiply(frame_quaternion(sub(p[11], p[12]), up), inverse(initial_torso)),
                    math.radians(35),
                )
                if limited:
                    warnings.append("torso_limit")
            except ValueError:
                reliable = False
        if not reliable:
            warnings.append("missing_body_calibration")
        item = {
            "time_ms": frame["time_ms"],
            "torso": torso,
            "hands": {},
            "face": facial(frame.get("blendshapes", {})),
            "warnings": warnings,
        }
        for side, si, ei, wi in (("left", 11, 13, 15), ("right", 12, 14, 16)):
            hand = {
                "palm": None,
                "fingers": {},
                "spread": {},
                "opposition": None,
                "elbow": None,
                "wrist": None,
            }
            if reliable and available(p, (si, ei, wi)):
                # Body-world is metres from hips; recenter on shoulder midpoint and fit target span.
                hand["wrist"] = add(centre, scale(sub(p[wi], origin), target_width / source_width))
                hand["elbow"] = add(centre, scale(sub(p[ei], origin), target_width / source_width))
                last_wrist[side], last_seen[side] = hand["wrist"], frame["time_ms"]
            else:
                warnings.append(f"{side}_arm_missing")
                # Do not snap to bind pose: briefly hold, then ease toward known relaxed rest.
                elapsed = frame["time_ms"] - (last_seen[side] if last_seen[side] is not None else 0)
                neutral = add(centre, (math.copysign(0.13, shoulder[side][0]), -0.03, -0.4))
                factor = max(0, min(1, (elapsed - 100) / max(options["blend_ms"], 1)))
                hand["wrist"] = add(scale(last_wrist[side], 1 - factor), scale(neutral, factor))
            h = points(frame[f"{side}_hand"])
            if available(h, (0, 5, 9, 17)):
                try:
                    palm = frame_quaternion(sub(h[5], h[17]), sub(h[9], h[0]))
                    palm = continuous(previous_palms.get(side), palm)
                    previous_palms[side], hand["palm"] = palm, palm
                    from .geometry import cross, dot, unit

                    palm_normal = unit(cross(sub(h[5], h[17]), sub(h[9], h[0])))
                    for finger, start in FINGERS.items():
                        if not available(h, (0, start, start + 1, start + 2, start + 3)):
                            warnings.append(f"{side}_{finger}_missing")
                            continue
                        chain = [h[0], *h[start : start + 4]]
                        for j in range(1, 4):
                            raw = angle(sub(chain[j], chain[j - 1]), sub(chain[j + 1], chain[j]))
                            if j == 1:
                                # MCP curl is out-of-palm-plane, not in-plane finger splay.
                                raw = abs(
                                    math.asin(
                                        max(
                                            -1,
                                            min(1, dot(unit(sub(chain[2], chain[1])), palm_normal)),
                                        )
                                    )
                                )
                            key = f"{side}_{finger}_{j}"
                            limit = rig["finger_limits"].get(key, 1.25)
                            if raw > limit:
                                warnings.append(f"{key}_limit")
                            hand["fingers"][key] = min(raw, limit)
                        if finger != "thumb":
                            # Signed palm-plane splay, independent of curl; middle is reference.
                            normal = unit(cross(sub(h[5], h[17]), sub(h[9], h[0])))
                            a, b = unit(sub(h[start], h[0])), unit(sub(h[9], h[0]))
                            spread = math.atan2(dot(cross(b, a), normal), dot(a, b))
                            hand["spread"][finger] = max(-0.3, min(0.3, spread))
                    if available(h, (0, 1, 2, 5)):
                        hand["opposition"] = max(
                            0, min(0.8, 1.2 - angle(sub(h[2], h[0]), sub(h[5], h[0])))
                        )
                except ValueError:
                    warnings.append(f"{side}_degenerate_hand")
            else:
                warnings.append(f"{side}_hand_missing")
            if hand["palm"] is not None:
                if side in last_hand_time and frame["time_ms"] - last_hand_time[side] > 100:
                    reacquiring.setdefault(
                        side,
                        (
                            frame["time_ms"],
                            copy.deepcopy(last_hand[side]),
                            tracking_weight.get(side, 1),
                        ),
                    )
                hand["tracking_weight"] = 1
                if side in reacquiring:
                    start, held, held_weight = reacquiring[side]
                    amount = (
                        min(1, (frame["time_ms"] - start) / max(1, options["blend_ms"]))
                        if options["blend_ms"]
                        else 1
                    )
                    hand["palm"] = slerp(held["palm"], hand["palm"], amount)
                    for name in ("fingers", "spread"):
                        hand[name] = {
                            key: held[name].get(key, 0) + (value - held[name].get(key, 0)) * amount
                            for key, value in hand[name].items()
                        }
                    hand["tracking_weight"] = held_weight + (1 - held_weight) * amount
                    warnings.append(f"{side}_hand_reacquisition_blend")
                    if amount == 1:
                        reacquiring.pop(side, None)
                last_hand[side], last_hand_time[side] = copy.deepcopy(hand), frame["time_ms"]
            elif side in last_hand:
                elapsed = frame["time_ms"] - last_hand_time[side]
                hand.update(
                    {
                        k: copy.deepcopy(last_hand[side][k])
                        for k in ("palm", "fingers", "spread", "opposition")
                    }
                )
                hand["tracking_weight"] = max(
                    0, 1 - max(0, elapsed - 100) / max(1, options["blend_ms"])
                )
                warnings.append(f"{side}_hand_missing_hold_or_neutral_blend")
            else:
                hand["tracking_weight"] = 0
            tracking_weight[side] = hand["tracking_weight"]
            item["hands"][side] = hand
        # Head pose comes from face surface axes; no Euler assignment from landmark XYZ.
        f = points(frame["face"], "image")
        head = (0, 0, 0, 1)
        if available(f, (33, 263, 10, 152)):
            try:
                q = frame_quaternion(sub(f[263], f[33]), sub(f[10], f[152]))
                if previous_head is None:
                    previous_head = q
                head, _ = bounded(multiply(q, inverse(previous_head)), math.radians(45))
            except ValueError:
                warnings.append("degenerate_head")
        else:
            warnings.append("face_missing")
        item["head"] = head
        outputs.append(item)
    # Sign-consistent quaternions and configurable boundary blending; internal speed is untouched.
    for index, item in enumerate(outputs):
        time, end = item["time_ms"], document.get("duration_ms", outputs[-1]["time_ms"])
        blend = options["blend_ms"] if options.get("boundary_mode", "neutral") == "neutral" else 0
        weight = min(1, time / max(blend, 1), (end - time) / max(blend, 1)) if blend else 1
        weight = weight * weight * (3 - 2 * weight)
        item["boundary_weight"] = weight
        for key in ("head", "torso"):
            q = continuous(outputs[index - 1][key] if index else None, item[key])
            item[key] = slerp((0, 0, 0, 1), q, weight)
    if document.get("duration_ms", 0) > outputs[-1]["time_ms"]:
        closing = copy.deepcopy(outputs[-1])
        closing["time_ms"] = document["duration_ms"]
        neutral_boundary = (
            options["blend_ms"] and options.get("boundary_mode", "neutral") == "neutral"
        )
        closing["boundary_weight"] = 0 if neutral_boundary else 1
        if neutral_boundary:
            closing["head"] = closing["torso"] = (0, 0, 0, 1)
        closing["presentation_end_hold"] = True
        outputs.append(closing)
    result = {
        "schema": "avatar-constraints/1",
        "origin": document["origin"],
        "label": LABEL,
        "validated_bsl": False,
        "head_tracking_method": "Face-plane proxy; metric head pose and monocular depth unverified",
        "calibration": {
            "source_shoulder_span_m": source_width,
            "initial_torso_reference": initial_reference,
            "target_shoulder_span_m": target_width,
            "scale": target_width / source_width,
            "coordinate_conversion": "camera (x,y,z) -> Blender (x,z,-y)",
        },
        "frames": outputs,
        "boundary_mode": options.get("boundary_mode", "neutral"),
    }
    return condition_fingers(result) if options.get("joint_filter") == "one_euro" else result
