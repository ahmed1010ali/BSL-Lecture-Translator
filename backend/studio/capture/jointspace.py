"""Optional adaptive filtering after nonlinear finger-angle reconstruction; no speed cap."""

import copy

from .filters import OneEuro


def condition_fingers(document):
    result = copy.deepcopy(document)
    filters, held = {}, {}
    for frame in result["frames"]:
        for side, hand in frame["hands"].items():
            if any(
                warning in frame["warnings"]
                for warning in (f"{side}_hand_missing", f"{side}_degenerate_hand")
            ):
                # Do not interpret a held/imputed pose as a new detector observation.
                if side in held:
                    hand["fingers"] = copy.deepcopy(held[side])
                continue
            if frame.get("presentation_end_hold"):
                continue
            for name, value in hand["fingers"].items():
                filter = filters.setdefault(name, OneEuro(6.0, 0.2))
                hand["fingers"][name] = filter(value, frame["time_ms"] / 1000)
            held[side] = copy.deepcopy(hand["fingers"])
    result["joint_conditioning"] = {
        "filter": "one_euro",
        "min_cutoff_hz": 6.0,
        "beta": 0.2,
        "units": "radians",
        "speed_limit": None,
        "scope": "observed finger flexion constraints only; raw landmarks unchanged",
        "risk": "May delay or alter meaningful handshape changes; inspect against the source",
    }
    # The final key represents display duration, not a new observation.
    if len(result["frames"]) > 1 and result["frames"][-1].get("presentation_end_hold"):
        for side, hand in result["frames"][-1]["hands"].items():
            hand["fingers"] = copy.deepcopy(result["frames"][-2]["hands"][side]["fingers"])
    return result
