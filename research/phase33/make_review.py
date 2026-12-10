"""Actual private CG-only visual comparisons. Never reads the uncleared HandTalk input."""

import argparse
import json
import shutil
import sys

import cv2
import numpy as np

sys.path[:0] = ["/app", "/capture-tools", "/experiment"]
from comparisons import fit, label, skeleton, write_video  # noqa: E402
from holistic import CONTROL_SHA, LABEL  # noqa: E402
from studio.pipeline import MediaRunner, probe  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("landmarks", "all"))
    parser.add_argument("--only-side-by-side", action="store_true")
    args = parser.parse_args()
    parent = private_path("phase33_handtalk")
    root = parent / "authorised_control"
    source = private_path("phase31/clips/upper-body/avatar.mp4")
    if digest(source) != CONTROL_SHA:
        raise ValueError("Authorised CG source changed; HandTalk is not a fallback")
    raw = json.loads((root / "raw.json").read_text())
    alternate = json.loads((root / "alternative.json").read_text())
    runner = MediaRunner(root / f"logs-review-{args.stage}")
    if args.stage == "landmarks":
        kinds = (
            "original",
            "mediapipe_landmarks",
            "alternative_provider_landmarks",
            "skeleton_preview",
        )
    else:
        if (root / "holistic-retarget/frame.png").exists():
            from retarget_alternative import label_still

            label_still()
        kinds = ("hands_closeup", "face_closeup", "side_by_side", "baseline_vs_improved")
        if args.only_side_by_side:
            kinds = ("side_by_side",)
        for branch in ("baseline", "improved"):
            shutil.copyfile(root / branch / "avatar.mp4", root / f"avatar_{branch}.mp4")
    all_measurements = []
    if args.stage == "all":
        for branch in ("baseline", "improved"):
            all_measurements.extend(
                json.loads((root / branch / "measurements.json").read_text())["frames"]
            )
        xs = [x for f in all_measurements for x, y in f["hand_points"]]
        reference = json.loads(
            private_path("phase31/clips/upper-body/motion-report.json").read_text()
        )
        xs.extend(x for frame in reference["frames"] for x, y in frame["projected_hand_points"])
        x0, x1 = (
            max(0, int(min(0.23, min(xs) - 0.04) * 1920)),
            min(1920, int(max(0.77, max(xs) + 0.04) * 1920)),
        )
        measured = json.loads((root / "improved/measurements.json").read_text())["frames"]
    snapshot_times = (0.375, 0.542, 2.5, 5.0, 7.5, 9.625, 9.875)

    def stream(kind):
        original = cv2.VideoCapture(str(source))
        improved = (
            cv2.VideoCapture(str(root / "improved/avatar.mp4")) if args.stage == "all" else None
        )
        baseline = (
            cv2.VideoCapture(str(root / "baseline/avatar.mp4")) if args.stage == "all" else None
        )
        try:
            for n in range(240):
                ok, image = original.read()
                if not ok:
                    raise ValueError("Actual source decode ended early")
                # Replace the previous source banner before scaling it into a comparison panel.
                image[:64] = (69, 56, 48)
                panels = None
                if args.stage == "landmarks":
                    if kind == "skeleton_preview":
                        image = skeleton(raw["frames"][n])
                    elif kind != "original":
                        doc = alternate if kind == "alternative_provider_landmarks" else raw
                        overlay = skeleton(doc["frames"][n], image.shape[1], image.shape[0])
                        mask = np.any(overlay != (45, 36, 28), axis=2)
                        image[mask] = overlay[mask]
                    result = fit(image)
                else:
                    valid, target = improved.read()
                    valid2, base = baseline.read()
                    if not valid or not valid2:
                        raise ValueError("Actual target decode ended early")
                    target[:64] = base[:64] = (69, 56, 48)
                    if kind == "side_by_side":
                        result = np.hstack(
                            (fit(image[:, x0:x1], 960, 1080), fit(target[:, x0:x1], 960, 1080))
                        )
                        panels = (
                            "LEFT: AUTHORISED CG SOURCE (NOT HANDTALK)",
                            "RIGHT: RETARGETED EDUCATOR",
                        )
                    elif kind == "baseline_vs_improved":
                        result = np.hstack(
                            (fit(base[:, x0:x1], 960, 1080), fit(target[:, x0:x1], 960, 1080))
                        )
                        panels = (
                            "BASELINE: LANDMARK FILTER + NEUTRAL ENVELOPE",
                            "EXPERIMENT: JOINT FILTER + PRESERVED ENDPOINTS",
                        )
                    elif kind == "hands_closeup":
                        points = measured[n]["hand_points"]
                        left = max(0, int(min(p[0] for p in points) * 1920) - 90)
                        right = min(1920, int(max(p[0] for p in points) * 1920) + 90)
                        top = max(64, int((1 - max(p[1] for p in points)) * 1080) - 90)
                        bottom = min(1080, int((1 - min(p[1] for p in points)) * 1080) + 90)
                        result = fit(target[top:bottom, left:right])
                    else:
                        result = fit(target[120:530, 700:1220])
                result = label(result, f"{LABEL} | CG CONTROL | {kind} | {n / 24:.3f}s", panels)
                for stamp in snapshot_times:
                    if n == round(stamp * 24):
                        cv2.imwrite(str(root / f"{kind}-{n:03}.png"), result)
                yield result
        finally:
            original.release()
            if improved:
                improved.release()
                baseline.release()

    for kind in kinds:
        write_video(root / f"{kind}.mp4", stream(kind))
        runner.run(["ffmpeg", "-v", "error", "-i", str(root / f"{kind}.mp4"), "-f", "null", "-"])
    files = sorted(root.glob("*.mp4"))
    receipts = {}
    for path in files:
        runner.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"])
        data = probe(path)
        video = next(s for s in data["streams"] if s["codec_type"] == "video")
        if (video["width"], video["height"], int(video["nb_frames"])) != (1920, 1080, 240):
            raise ValueError("Unexpected comparison format")
        if abs(float(data["format"]["duration"]) - 10) > 0.001 or video["avg_frame_rate"] != "24/1":
            raise ValueError("Source timing not preserved")
        receipts[path.name] = {"sha256": digest(path), "probe": data, "full_decode": "passed"}
        runner.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(path),
                "-vf",
                "fps=1/2.5,scale=480:270,tile=2x2",
                "-frames:v",
                "1",
                "-update",
                "1",
                str(root / f"{path.stem}-contact-sheet.png"),
            ]
        )
        runner.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                "0.542",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-update",
                "1",
                str(root / f"{path.stem}-decoded-frame.png"),
            ]
        )
    expected = 4 if args.stage == "landmarks" else 10
    if len(files) != expected:
        raise ValueError("Unexpected number of actual CG comparison files")
    atomic_json(
        root / "video-verification.json",
        {
            "label": LABEL,
            "scope": "CG control only",
            "handtalk_processed": False,
            "files": receipts,
        },
    )
    cards = "".join(
        f'<section><h2>{p.name}</h2><video controls preload="metadata" '
        f'src="authorised_control/{p.name}"></video></section>'
        for p in files
    )
    pictures = "".join(
        f'<img loading="lazy" alt="{p.name}" src="authorised_control/{p.name}">'
        for p in sorted(root.glob("*.png"))
    )
    (parent / "review.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Phase 3.3 private technical review</title>'
        "<style>body{background:#172333;color:white;font:16px system-ui;"
        "max-width:1450px;margin:auto;padding:2rem}"
        "video,img{width:100%}.grid{display:grid;grid-template-columns:1fr 1fr;"
        "gap:1rem}a{color:#8fcfff}"
        "@media(max-width:900px){.grid{grid-template-columns:1fr}}</style>"
        f"<h1>{LABEL}</h1><h2>HandTalk experiment: BLOCKED pending source permission</h2>"
        "<p>The supplied HandTalk file was not decoded for images, processed, "
        "copied here or used to create motion. "
        "Local-only intent does not supply an exact-file rights grant. "
        "No HandTalk comparison is available.</p>"
        "<h2>Independent authorised CG control</h2><p>Everything below uses only "
        "the existing licensed "
        "project avatar animation, not HandTalk, a human recording or validated BSL. "
        "Keep these experiments private. "
        "Zero velocity warnings does not establish correct fingers, contact or facial motion. "
        "The current default provider detected no face in this control; "
        "Holistic face points require visual review.</p>"
        f'<div class="grid">{cards}</div><h2>Actual representative frames</h2>'
        f'<div class="grid">{pictures}</div>'
        '<p><a href="../../../PHASE33_HANDTALK_EXPERIMENT.md">'
        "Measured report and limitations</a></p>",
        encoding="utf-8",
    )
    atomic_json(root / f"review-{args.stage}-metrics.json", runner.metrics)


if __name__ == "__main__":
    main()
