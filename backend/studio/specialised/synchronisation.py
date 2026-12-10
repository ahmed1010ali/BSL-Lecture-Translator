"""Reuse transcript parsing/grouping; never invent duration or accelerate a generated sequence."""

import copy
import math

from processing.transcripts import parse_transcript

from studio.timing import groups


def transcript_plan(vtt, lecture_duration_ms):
    cues = parse_transcript(vtt, "vtt")
    segments = groups(cues, lecture_duration_ms)
    return {
        "cues": cues,
        "segments": segments,
        "grouping_method": "existing speaker/gap heuristic",
        "semantic_review_required": True,
        "model_inference_performed": False,
    }


def timing_review(segments, durations_ms, lecture_duration_ms):
    if len(segments) != len(durations_ms):
        raise ValueError("One measured natural duration or null per segment required")
    output = []
    for index, (segment, duration) in enumerate(zip(segments, durations_ms, strict=True)):
        item = {
            "source": copy.deepcopy(segment),
            "natural_duration_ms": duration,
            "playback_rate": 1.0,
            "start_ms": segment["start_ms"],
            "end_ms": None,
            "issues": [],
            "render_eligible": False,
        }
        if duration is None:
            item["issues"].append("natural_generated_duration_unavailable")
        else:
            if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
                raise ValueError("Positive measured duration required")
            item["end_ms"] = segment["start_ms"] + duration
            if item["end_ms"] > segment["end_ms"]:
                item["issues"].append("exceeds_source_window")
            if index + 1 < len(segments) and item["end_ms"] > segments[index + 1]["start_ms"]:
                item["issues"].append("overlaps_next_segment")
            if item["end_ms"] > lecture_duration_ms:
                item["issues"].append("beyond_lecture")
        output.append(item)
    return output
