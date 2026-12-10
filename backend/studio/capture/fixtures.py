"""Original analytical test topology, never used as a fallback for human inference."""

import math

from .schema import LABEL, validate

CASES = (
    "rest",
    "both-arms",
    "independent-arms",
    "open-close",
    "individual-fingers",
    "thumb",
    "wrists",
    "contact",
    "near-face",
    "head-face",
    "continuous",
)


def fixture(seconds=30, fps=24):
    if not 1 <= seconds <= 30 or not 12 <= fps <= 30:
        raise ValueError("Bounded synthetic calibration required")
    frames = []
    for n in range(seconds * fps + 1):
        t = n / fps
        segment = min(10, int(t / seconds * 11))
        phase = t / seconds * 11 - segment
        gain = math.sin(math.pi * min(1, phase)) ** 2
        body = [[0.0, 0.0, 0.0] for _ in range(33)]
        body[11], body[12], body[23], body[24] = (
            [0.18, -0.48, 0],
            [-0.18, -0.48, 0],
            [0.12, 0, 0],
            [-0.12, 0, 0],
        )
        hands = {}
        for side, sign, _si, ei, wi in (("left", 1, 11, 13, 15), ("right", -1, 12, 14, 16)):
            raise_gain = gain if segment not in (0, 9) else 0
            if segment == 2:
                local = phase * 2 if side == "left" else (phase - 0.5) * 2
                raise_gain = math.sin(math.pi * local) ** 2 if 0 < local < 1 else 0
            # Physically bounded source shoulder/elbow/wrist positions with an explicit depth.
            wrist = [
                sign * (0.25 + 0.07 * raise_gain),
                -0.04 - 0.58 * raise_gain,
                -0.04 - 0.22 * raise_gain,
            ]
            if segment == 8:
                wrist = [sign * (0.25 - 0.09 * gain), -0.04 - 0.61 * gain, -0.04 - 0.14 * gain]
            body[ei] = [sign * 0.30, -0.25 - 0.08 * raise_gain, -0.02]
            body[wi] = wrist
            curl = gain if segment in (3, 10) else 0
            hand = [[0.0, 0.0, 0.0]]
            for index, _start in enumerate((1, 5, 9, 13, 17)):
                x = (2 - index) * 0.022
                base = [x, -0.026, 0]
                hand.append(base)
                position = base[:]
                for joint in range(3):
                    value = curl
                    if segment == 4 and index == min(4, int(phase * 5)):
                        value = math.sin(math.pi * (phase * 5 % 1)) ** 2
                    theta = value * (joint + 1) * 0.42
                    position = [
                        position[0],
                        position[1] - 0.023 * math.cos(theta),
                        position[2] + 0.023 * math.sin(theta),
                    ]
                    hand.append(position[:])
            if segment == 5:
                hand[4] = [
                    x + (y - x) * gain for x, y in zip(hand[4], [0.015, -0.06, 0.025], strict=True)
                ]
            if segment == 7:
                hand[4] = [x + (y - x) * gain for x, y in zip(hand[4], hand[8], strict=True)]
            # Relaxed fingers point down; raise the palm continuously with the arm.
            pitch = math.pi * (1 - raise_gain)
            hand = [
                [
                    p[0],
                    p[1] * math.cos(pitch) - p[2] * math.sin(pitch),
                    p[1] * math.sin(pitch) + p[2] * math.cos(pitch),
                ]
                for p in hand
            ]
            world = [[(-p[0] * sign), p[1], p[2]] for p in hand]
            if segment == 6:
                angle = 0.5 * math.sin(phase * 2 * math.pi)
                world = [
                    [
                        p[0] * math.cos(angle) - p[2] * math.sin(angle),
                        p[1],
                        p[0] * math.sin(angle) + p[2] * math.cos(angle),
                    ]
                    for p in world
                ]
            image = [
                [0.5 + (wrist[0] + p[0]) * 0.65, 0.25 + (wrist[1] + 0.48 + p[1]) * 0.7, p[2]]
                for p in world
            ]
            hands[f"{side}_hand"] = {
                "world": world,
                "image": image,
                "confidence": [0.99] * 21,
                "identity_source": "original analytical fixture; no detector",
            }
        face = [
            [
                0.5 + 0.045 * math.cos(i / 478 * 2 * math.pi),
                0.12 + 0.06 * math.sin(i / 478 * 2 * math.pi),
                0,
            ]
            for i in range(478)
        ]
        face[33], face[263], face[10], face[152] = (
            [0.47, 0.12, 0],
            [0.53, 0.12, 0],
            [0.5, 0.06, 0],
            [0.5, 0.18, 0],
        )
        if segment == 9:
            for p in face:
                p[2] = 0.025 * gain * (p[0] - 0.5) / 0.05
        frame = {
            "time_ms": round(t * 1000, 4),
            "case": CASES[segment],
            "body": {
                "world": body,
                "image": [[0.5 + p[0] * 0.65, 0.25 + (p[1] + 0.48) * 0.7, p[2]] for p in body],
                "confidence": [0.99] * 33,
            },
            **hands,
            "face": {"image": face, "world": None, "confidence": [None] * 478},
            "blendshapes": {
                "jawOpen": 0.5 * gain if segment in (9, 10) else 0,
                "mouthSmileLeft": gain if segment == 9 else 0,
                "mouthSmileRight": gain if segment == 9 else 0,
                "eyeBlinkLeft": gain if segment == 9 else 0,
                "eyeBlinkRight": gain if segment == 9 else 0,
                "browInnerUp": 0.6 * gain if segment == 9 else 0,
            },
        }
        frames.append(frame)
    return validate(
        {
            "schema": "local-capture/1",
            "origin": "synthetic_test",
            "label": LABEL,
            "validated_bsl": False,
            "coordinates": "image-normalised; separate camera-world metres; unmirrored",
            "provider": {"name": "original analytical test fixture; not inference"},
            "frames": frames,
        }
    )
