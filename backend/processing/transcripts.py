"""Timestamp-preserving VTT/Teams VTT, SRT and explicitly untimed text parsing."""

import html
import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Cue:
    id: str
    start_ms: int | None
    end_ms: int | None
    speaker: str | None
    text: str
    raw: str


def timestamp(value):
    if not re.fullmatch(r"(?:\d{2,}:)?\d{2}:\d{2}[.,]\d{3}", value):
        raise ValueError("Invalid transcript timestamp")
    parts = value.replace(",", ".").split(":")
    hours, minutes, seconds = (
        (int(parts[0]), int(parts[1]), parts[2])
        if len(parts) == 3
        else (0, int(parts[0]), parts[1])
    )
    second, millis = map(int, seconds.split("."))
    if minutes >= 60 or second >= 60:
        raise ValueError("Invalid minute/second value")
    return ((hours * 60 + minutes) * 60 + second) * 1000 + millis


def parse_transcript(text, format):
    if len(text) > 10 * 1024 * 1024 or format not in {"vtt", "srt", "txt"}:
        raise ValueError("Unsupported or oversized transcript")
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if format == "txt":
        return [
            asdict(Cue(str(i), None, None, None, line.strip(), line))
            for i, line in enumerate(text.split("\n\n"))
            if line.strip()
        ]
    blocks = re.split(r"\n\s*\n", text.strip())
    output = []
    for block in blocks:
        lines = block.splitlines()
        if not lines or lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        timing_index = 0 if "-->" in lines[0] else 1
        if len(lines) <= timing_index or "-->" not in lines[timing_index]:
            raise ValueError("Malformed transcript cue")
        start, end = lines[timing_index].split("-->", 1)
        start_ms, end_ms = timestamp(start.strip()), timestamp(end.strip().split()[0])
        if end_ms <= start_ms:
            raise ValueError("Cue end must follow start")
        raw = "\n".join(lines[timing_index + 1 :])
        voice = re.match(r"<v(?:\.[^ >]+)*\s+([^>]+)>", raw)
        clean = html.unescape(re.sub(r"<[^>]*>", "", raw)).strip()
        if not clean:
            raise ValueError("Empty cue")
        output.append(
            asdict(
                Cue(
                    lines[0] if timing_index else str(len(output)),
                    start_ms,
                    end_ms,
                    html.unescape(voice[1]) if voice else None,
                    clean,
                    raw,
                )
            )
        )
    return output
