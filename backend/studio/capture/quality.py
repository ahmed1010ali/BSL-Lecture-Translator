"""Measured observations and proxies; absent ground truth is represented by null."""

import statistics

from .geometry import add, dot, length, scale, sub
from .retarget import points
from .schema import BODY_EDGES, COUNTS, HAND_EDGES, LABEL, validate


def segment_distance(a, b, c, d):
    """Closest distance between finite segments, including degenerate points."""
    u, v, w = sub(b, a), sub(d, c), sub(a, c)
    aa, bb, cc, dd, ee = dot(u, u), dot(u, v), dot(v, v), dot(u, w), dot(v, w)
    denom = aa * cc - bb * bb
    s = max(0, min(1, (bb * ee - cc * dd) / denom)) if denom > 1e-12 else 0
    t = max(0, min(1, (bb * s + ee) / cc)) if cc > 1e-12 else 0
    s = max(0, min(1, (bb * t - dd) / aa)) if aa > 1e-12 else 0
    return length(sub(add(a, scale(u, s)), add(c, scale(v, t))))


def diagnostics(document):
    validate(document)
    frames, warnings = document["frames"], []
    coverage, bone_lengths = {}, {}
    for channel, count in COUNTS.items():
        observed = sum(
            sum(p is not None for p in f[channel].get("image") or []) if f[channel] else 0
            for f in frames
        )
        coverage[channel] = {
            "observed_landmarks": observed,
            "possible_landmarks": len(frames) * count,
            "coverage": observed / (len(frames) * count),
            "missing_frames": sum(not f[channel] for f in frames),
        }
    for a, b in BODY_EDGES:
        values = [
            length(sub(p[a], p[b]))
            for f in frames
            if len(p := points(f["body"])) > max(a, b) and p[a] and p[b]
        ]
        if values:
            mean = statistics.mean(values)
            bone_lengths[f"{a}-{b}"] = {
                "mean_m": mean,
                "cv": statistics.pstdev(values) / mean if mean else None,
            }
    contacts, swaps, previous = [], [], None
    intersections, penetrations, hand_lengths = [], [], {}
    for i, frame in enumerate(frames):
        body_world = points(frame["body"])
        for side, wi in (("left", 15), ("right", 16)):
            world = points(frame[f"{side}_hand"])
            if len(world) != 21 or world[0] is None:
                continue
            for a, b in HAND_EDGES:
                if world[a] is not None and world[b] is not None:
                    hand_lengths.setdefault(f"{side}:{a}-{b}", []).append(
                        length(sub(world[a], world[b]))
                    )
            # Separate hand-world origins: only compare torso/face after wrist anchoring.
            if len(body_world) > 24 and all(
                body_world[j] is not None for j in (0, 11, 12, 15, 16, 23, 24)
            ):
                anchored = [
                    add(body_world[wi], sub(p, world[0])) if p is not None else None for p in world
                ]
                centre = scale(
                    add(
                        scale(add(body_world[11], body_world[12]), 0.5),
                        scale(add(body_world[23], body_world[24]), 0.5),
                    ),
                    0.5,
                )
                width = length(sub(body_world[11], body_world[12]))
                for tip in (4, 8, 12, 16, 20):
                    if anchored[tip] is None:
                        continue
                    if length(sub(anchored[tip], body_world[0])) < 0.07:
                        penetrations.append(
                            {
                                "frame": i,
                                "side": side,
                                "tip": tip,
                                "kind": "face/nose proximity proxy; intentional contact possible",
                            }
                        )
                    delta = sub(anchored[tip], centre)
                    if (
                        sum(
                            (x / r) ** 2
                            for x, r in zip(
                                delta, (max(width * 0.35, 0.05), 0.14, 0.24), strict=True
                            )
                        )
                        < 1
                    ):
                        penetrations.append(
                            {
                                "frame": i,
                                "side": side,
                                "tip": tip,
                                "kind": "torso ellipsoid proxy; review, no automatic displacement",
                            }
                        )
            # Non-adjacent phalanges only; anatomical knuckle adjacency is not a collision.
            edges = [(a, b) for a, b in HAND_EDGES if a != 0]
            for e, (a, b) in enumerate(edges):
                for c, d in edges[e + 1 :]:
                    if {a, b} & {c, d} or any(world[j] is None for j in (a, b, c, d)):
                        continue
                    if segment_distance(world[a], world[b], world[c], world[d]) < 0.004:
                        intersections.append(
                            {
                                "frame": i,
                                "side": side,
                                "segments": [[a, b], [c, d]],
                                "kind": "segment proximity; contact/intersection needs review",
                            }
                        )
        wrists = []
        body = points(frame["body"], "image")
        for side, wi in (("left", 15), ("right", 16)):
            h = points(frame[f"{side}_hand"], "image")
            wrists.append(h[0] if h and h[0] else None)
            if h and h[0] and len(body) > wi and body[wi] is not None:
                other = 31 - wi
                if (
                    body[other]
                    and length(sub(h[0], body[wi])) > length(sub(h[0], body[other])) + 0.08
                ):
                    swaps.append(
                        {
                            "frame": i,
                            "side": side,
                            "reason": "hand/pose wrist disagreement; possible identity mismatch",
                        }
                    )
            if len(h) == 21 and h[4] and h[8] and length(sub(h[4], h[8])) < 0.025:
                contacts.append(
                    {"frame": i, "side": side, "kind": "thumb-index proximity; not removed"}
                )
        if previous and all(wrists) and all(previous):
            direct = sum(length(sub(a, b)) for a, b in zip(wrists, previous, strict=False))
            crossed = sum(
                length(sub(a, b)) for a, b in zip(wrists, reversed(previous), strict=False)
            )
            if direct > crossed + 0.2:
                swaps.append(
                    {
                        "frame": i,
                        "reason": "temporal assignment ambiguity; may be intentional crossing",
                    }
                )
        previous = wrists
    if swaps:
        warnings.append("possible_hand_identity_mismatch_review")
    for side in ("left_hand", "right_hand"):
        if coverage[side]["coverage"] < 0.9:
            warnings.append(f"{side}_missing_or_occluded")
    consistency = {
        name: {
            "mean_m": statistics.mean(v),
            "cv": statistics.pstdev(v) / statistics.mean(v) if statistics.mean(v) > 0 else None,
        }
        for name, v in hand_lengths.items()
    }
    if any(v["cv"] is not None and v["cv"] > 0.15 for v in consistency.values()):
        warnings.append("variable_hand_bone_length_review_possible_stretch_or_tracking_error")
    return {
        "label": LABEL,
        "origin": document["origin"],
        "validated_bsl": False,
        "sample_count": len(frames),
        "duration_ms": frames[-1]["time_ms"] - frames[0]["time_ms"],
        "coverage": coverage,
        "body_world_bone_lengths": bone_lengths,
        "possible_identity_swaps": swaps,
        "contact_candidates": contacts,
        "hand_bone_lengths": consistency,
        "finger_intersection_candidates": intersections,
        "body_face_penetration_candidates": penetrations,
        "contact_policy": "Flag uncertain contact; never separate or remove automatically",
        "provider_identity_warnings": [
            {"frame": i, "warnings": f["identity_warnings"]}
            for i, f in enumerate(frames)
            if f.get("identity_warnings")
        ],
        "warnings": warnings,
        "occlusion_cause": "not distinguishable from detection failure",
        "ground_truth_fingertip_error_m": None,
        "human_motion_accuracy": None,
        "note": "No independent ground truth. Coverage is detection availability, not accuracy.",
    }
