"""Explicit synthetic-only calibration runner; no human acceptance can be granted here."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app")
from studio.capture.encoding import preview_command  # noqa: E402
from studio.capture.fixtures import fixture  # noqa: E402
from studio.capture.pipeline import process  # noqa: E402
from studio.capture.schema import LABEL  # noqa: E402
from studio.pipeline import MediaRunner, probe  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("prepare", "render", "still", "encode", "compare"))
    parser.add_argument("--branch", choices=("raw", "filtered"), default="filtered")
    parser.add_argument("--collect-only", action="store_true")
    args = parser.parse_args()
    root = private_path("phase32/calibration")
    branch = root / args.branch
    runner = MediaRunner(root / f"logs-{args.stage}-{args.branch}")
    if args.stage == "prepare":
        process(None, root, {}, raw_fixture=fixture(), render=False)
        atomic_json(
            root / "human-acceptance.json",
            {
                "status": "pending_authorised_recording",
                "source": None,
                "synthetic_fixtures_do_not_validate_human_capture": True,
                "validated_bsl": False,
            },
        )
        return
    if args.stage in ("render", "still"):
        state = branch / "render-state.json"
        specification = {
            "renderer_sha256": digest(Path("/capture-tools/render_capture.py")),
            "constraints_sha256": digest(root / f"{args.branch}-constraints.json"),
        }
        if args.stage == "render":
            atomic_json(state, {"complete": False, "specification": specification})
        runner.run(
            [
                "/opt/blender/blender",
                "--background",
                "--disable-autoexec",
                str(private_path("phase31/avatar/educator-source.blend")),
                "--python-exit-code",
                "1",
                "--threads",
                "8",
                "--python",
                "/capture-tools/render_capture.py",
                "--",
                "--constraints",
                str(root / f"{args.branch}-constraints.json"),
                "--rig",
                str(private_path("phase31/avatar/rig-source.json")),
                "--output",
                str(branch),
                *(["--still"] if args.stage == "still" else []),
            ]
        )
        atomic_json(root / f"{args.branch}-{args.stage}-metrics.json", runner.metrics)
        if args.stage == "render":
            atomic_json(state, {"complete": True, "specification": specification})
        return
    if args.stage == "encode":
        state = json.loads((branch / "render-state.json").read_text())
        if not state["complete"] or state["specification"]["constraints_sha256"] != digest(
            root / f"{args.branch}-constraints.json"
        ):
            raise ValueError("Refuse incomplete or mismatched calibration render")
        frames = sorted((branch / "frames").glob("frame-*.png"))
        if len(frames) != 720 or any(
            p.name != f"frame-{i:04}.png" for i, p in enumerate(frames, 1)
        ):
            raise ValueError("Expected all 720 actual frames before encoding")
        runner.run(preview_command(branch, synthetic=True))
        runner.run(["ffmpeg", "-v", "error", "-i", str(branch / "avatar.mp4"), "-f", "null", "-"])
        atomic_json(
            root / f"{args.branch}-encode.json",
            {
                "probe": probe(branch / "avatar.mp4"),
                "sha256": digest(branch / "avatar.mp4"),
                "full_decode": "passed",
                "metrics": runner.metrics,
            },
        )
        return
    if not args.collect_only:
        runner.run(["python", "/capture-tools/comparisons.py", "--directory", str(root)])
    files = [
        "raw/avatar.mp4",
        "filtered/avatar.mp4",
        *[f"{n}.mp4" for n in ("overlay", "skeleton", "comparison", "smoothing", "hands", "face")],
    ]
    receipts = {
        name: {"sha256": digest(root / name), "probe": probe(root / name)} for name in files
    }
    verification_runner = MediaRunner(root / "logs-final-verification")
    for name, entry in receipts.items():
        video = next(s for s in entry["probe"]["streams"] if s["codec_type"] == "video")
        num, den = map(int, video["avg_frame_rate"].split("/"))
        if (
            (video["width"], video["height"], int(video["nb_frames"])) != (1920, 1080, 720)
            or num / den != 24
            or abs(float(entry["probe"]["format"]["duration"]) - 30) > 0.001
        ):
            raise ValueError(f"Unexpected actual comparison format: {name}")
        verification_runner.run(
            ["ffmpeg", "-v", "error", "-i", str(root / name), "-f", "null", "-"]
        )
        entry["full_decode"] = "passed"
    for branch in ("raw", "filtered"):
        encoded = json.loads((root / f"{branch}-encode.json").read_text())
        if (
            encoded["full_decode"] != "passed"
            or encoded["sha256"] != receipts[f"{branch}/avatar.mp4"]["sha256"]
        ):
            raise ValueError("Comparison does not match actual encoder receipt")
    atomic_json(
        root / "video-verification.json",
        {
            "label": LABEL,
            "origin": "synthetic_test",
            "human_acceptance": "pending_authorised_recording",
            "validated_bsl": False,
            "files": receipts,
            "comparison_metrics": runner.metrics if not args.collect_only else None,
            "verification_metrics": verification_runner.metrics,
        },
    )
    screenshots = [
        {"path": f"{name}-frame.png", "sha256": digest(root / f"{name}-frame.png")}
        for name in ("overlay", "skeleton", "comparison", "smoothing", "hands", "face")
    ]
    receipt_path = root / "video-verification.json"
    receipt = json.loads(receipt_path.read_text())
    receipt["screenshots"] = screenshots
    receipt["screenshot_scope"] = (
        "Actual final compositor frames; synthetic input only; "
        "avatar panels decoded from rendered MP4s"
    )
    atomic_json(receipt_path, receipt)
    pictures = (
        "<h2>Actual comparison frames</h2><div class=grid>"
        + "".join(
            f'<figure><img src="calibration/{shot["path"]}" alt="{shot["path"]}">'
            f'<figcaption>{shot["path"]}</figcaption></figure>'
            for shot in screenshots
        )
        + "</div>"
    )
    cards = "".join(
        f'<section><h2>{name}</h2><video controls preload="metadata" '
        f'src="{name}"></video></section>'
        for name in files
    )
    (private_path("phase32") / "review.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Phase 3.2 synthetic calibration review</title>'
        "<style>body{background:#172333;color:white;font:16px system-ui;max-width:1400px;"
        "margin:auto;padding:2rem}video,img{width:100%}.grid{display:grid;"
        "grid-template-columns:1fr 1fr;gap:1rem}figure{margin:0}"
        "@media(max-width:900px){.grid{grid-template-columns:1fr}}</style>"
        f"<h1>{LABEL}</h1><p>SYNTHETIC INPUT ONLY. No authorised human recording supplied; "
        "human acceptance remains pending.</p><p>These videos test landmark-to-avatar mapping, "
        'not human detection accuracy or BSL.</p><div class="grid">'
        + cards.replace('src="', 'src="calibration/')
        + "</div>"
        + pictures
        + '<p><a href="../../../MOTION_QUALITY_BENCHMARK.md">'
        'Measured results and limitations</a></p>'
    )


if __name__ == "__main__":
    main()
