"""Timestamp-aware One Euro filter; short gaps are annotated, never silently invented."""

import copy
import math

from .schema import COUNTS, config, validate


def alpha(cutoff, dt):
    return 1 / (1 + 1 / (2 * math.pi * cutoff * dt))


class OneEuro:
    def __init__(self, cutoff, beta):
        self.cutoff, self.beta = cutoff, beta
        self.raw = self.value = self.time = None
        self.derivative = 0.0

    def __call__(self, value, time, confidence=1):
        if self.time is None or time - self.time > 0.2:
            self.raw, self.value, self.time = value, value, time
            self.derivative = 0.0
            return value
        dt = max(time - self.time, 1e-6)
        velocity = (value - self.raw) / dt
        a = alpha(1, dt)
        self.derivative += a * (velocity - self.derivative)
        # Lower trust reduces update gain, but fast confident motion raises cutoff.
        a = alpha(self.cutoff + self.beta * abs(self.derivative), dt) * max(0.1, confidence)
        self.value += a * (value - self.value)
        self.raw, self.time = value, time
        return self.value


def filter_motion(document, options):
    validate(document)
    options = config(options)
    result = copy.deepcopy(document)
    result["filter_options"] = options
    # First reject weak observations without destroying the immutable raw document.
    for frame in result["frames"]:
        frame["interpolated"] = []
        for channel in COUNTS:
            entry = frame[channel]
            if not entry:
                continue
            for i, confidence in enumerate(entry.get("confidence") or [None] * COUNTS[channel]):
                if confidence is not None and confidence < options["confidence_threshold"]:
                    for space in ("image", "world"):
                        if entry.get(space):
                            entry[space][i] = None
    frames = result["frames"]
    # Only interpolate bounded, two-sided gaps, including channel-wide detection misses.
    for channel, count in COUNTS.items():
        for space in ("image", "world"):
            for point in range(count):
                valid = [
                    (i, f[channel][space][point])
                    for i, f in enumerate(frames)
                    if f[channel] and f[channel].get(space) and f[channel][space][point] is not None
                ]
                for (a, pa), (b, pb) in zip(valid, valid[1:], strict=False):
                    gap = frames[b]["time_ms"] - frames[a]["time_ms"]
                    if b == a + 1 or gap > options["max_gap_ms"]:
                        continue
                    for i in range(a + 1, b):
                        f = frames[i]
                        if f[channel] is None:
                            f[channel] = {
                                "image": None,
                                "world": None,
                                "confidence": [None] * count,
                            }
                        if f[channel].get(space) is None:
                            f[channel][space] = [None] * count
                        factor = (f["time_ms"] - frames[a]["time_ms"]) / gap
                        f[channel][space][point] = [
                            x + factor * (y - x) for x, y in zip(pa, pb, strict=False)
                        ]
                        f["interpolated"].append(f"{channel}.{space}.{point}")
                if options["filter"] == "none":
                    continue
                filters = [OneEuro(options["min_cutoff"], options["beta"]) for _ in range(3)]
                for frame in frames:
                    entry = frame[channel]
                    if not entry or not entry.get(space) or entry[space][point] is None:
                        continue
                    confidence = (entry.get("confidence") or [None] * count)[point]
                    entry[space][point] = [
                        f(x, frame["time_ms"] / 1000, confidence if confidence is not None else 1)
                        for f, x in zip(filters, entry[space][point], strict=False)
                    ]
    return result
