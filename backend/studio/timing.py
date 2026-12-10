"""Timing is preserved. Conflicts require explicit editing rather than hidden speed-up."""

import math


def groups(cues, duration_ms):
    if not 0 < duration_ms <= 10_800_000 or len(cues) > 10000:
        raise ValueError("Lecture must be timed and at most 180 minutes")
    output = []
    previous = -1
    for cue in cues:
        start, end = cue["start_ms"], cue["end_ms"]
        if start is None or end is None or not 0 <= start < end <= duration_ms:
            raise ValueError("Transcript cue is outside the lecture")
        if start < previous:
            raise ValueError("Transcript must be ordered")
        previous = start
        # Preserve individual cues even if overlapping speakers share context.
        if (
            output
            and output[-1]["speaker"] == cue["speaker"]
            and start - output[-1]["end_ms"] <= 1500
            and end - output[-1]["start_ms"] <= 30000
        ):
            output[-1]["cue_ids"].append(cue["id"])
            output[-1]["text"] += " " + cue["text"]
            output[-1]["end_ms"] = max(end, output[-1]["end_ms"])
        else:
            output.append(
                {
                    "start_ms": start,
                    "end_ms": end,
                    "speaker": cue["speaker"],
                    "cue_ids": [cue["id"]],
                    "text": cue["text"],
                }
            )
    return output


def validate_plan(plan, duration_ms, clip_ms=10000):
    errors = []
    previous = 0
    if not isinstance(plan, list) or len(plan) > 1080:
        raise ValueError("Invalid or oversized timeline")
    for index, item in enumerate(plan):
        try:
            start, end = item["start_ms"], item["end_ms"]
            rate = item.get("rate", 1)
            if any(
                isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
                for x in (start, end, rate)
            ):
                raise ValueError
            if item.get("asset") != "synthetic-joint-exercise" or rate != 1:
                errors.append({"index": index, "code": "only_original_synthetic_rate_one"})
            if not 0 <= start < end <= duration_ms or start < previous:
                errors.append({"index": index, "code": "bounds_or_overlap"})
            if end - start != clip_ms:
                errors.append({"index": index, "code": "duration_conflict", "required_ms": clip_ms})
            previous = end
        except (KeyError, TypeError, ValueError):
            errors.append({"index": index, "code": "invalid_segment"})
    return errors


def default_plan(duration_ms, cues=()):
    return [
        {
            "start_ms": start,
            "end_ms": start + 10000,
            "rate": 1,
            "asset": "synthetic-joint-exercise",
            "cue_ids": [
                c["id"] for c in cues if c["start_ms"] < start + 10000 and c["end_ms"] > start
            ],
        }
        for start in range(0, duration_ms - 9999, 10000)
    ]


def srt(cues):
    def stamp(ms):
        seconds, millis = divmod(int(ms), 1000)
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"

    return (
        "\n\n".join(
            f"{i + 1}\n{stamp(c['start_ms'])} --> {stamp(c['end_ms'])}\n"
            + (f"{c['speaker']}: " if c.get("speaker") else "")
            + c["text"]
            for i, c in enumerate(cues)
        )
        + "\n"
    )
