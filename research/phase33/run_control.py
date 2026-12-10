"""Private independent CG ablation. HandTalk is never mounted or accepted by this runner."""

import argparse
import json
import sys

sys.path[:0] = ["/app", "/capture-tools", "/experiment"]
from holistic import CONTROL_SHA, LABEL  # noqa: E402
from studio.capture.encoding import preview_command  # noqa: E402
from studio.capture.filters import filter_motion  # noqa: E402
from studio.capture.motion_metrics import rotation_events  # noqa: E402
from studio.capture.quality import diagnostics  # noqa: E402
from studio.capture.retarget import constraints  # noqa: E402
from studio.capture.schema import config  # noqa: E402
from studio.pipeline import MediaRunner, probe  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402

ROOT = private_path("phase33_handtalk/authorised_control")
SOURCE = private_path("phase31/clips/upper-body/avatar.mp4")
RIG = private_path("phase31/avatar/rig-source.json")
NATIVE = RIG.parent / "educator-source.blend"
OLD = private_path("phase32/cg-retarget")
OPTIONS = {
    "baseline": {},
    "preserve_only": {"boundary_mode": "preserve"},
    "joint_only": {"joint_filter": "one_euro"},
    "improved": {"boundary_mode": "preserve", "joint_filter": "one_euro"},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage", choices=("prepare", "alternate", "solve", "render", "encode", "measure")
    )
    parser.add_argument("--branch", choices=tuple(OPTIONS), default="improved")
    args = parser.parse_args()
    if digest(SOURCE) != CONTROL_SHA:
        raise ValueError("Authorised CG control changed; no fallback to HandTalk")
    if digest(NATIVE) != "e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e":
        raise ValueError("Approved character changed")
    ROOT.mkdir(parents=True, exist_ok=True)
    branch = ROOT / args.branch
    runner = MediaRunner(ROOT / f"logs-{args.stage}-{args.branch}")
    if args.stage == "prepare":
        # Rerun actual inference in this phase, retaining earlier results separately.
        runner.run(
            [
                "python",
                "/capture-tools/extract.py",
                "--source",
                str(SOURCE),
                "--output",
                str(ROOT / "raw.json"),
            ]
        )
        raw = json.loads((ROOT / "raw.json").read_text())
        filtered = filter_motion(raw, {})
        atomic_json(ROOT / "filtered.json", filtered)
        rig = json.loads(RIG.read_text())
        for name, options in OPTIONS.items():
            doc = constraints(filtered, rig, config(options))
            doc["label"] = LABEL
            atomic_json(ROOT / f"{name}-constraints.json", doc)
        atomic_json(ROOT / "mediapipe-quality.json", diagnostics(raw))
        atomic_json(
            ROOT / "control-source.json",
            {
                "path": str(SOURCE),
                "sha256": CONTROL_SHA,
                "scope": "Existing original synthetic animation and audited CC0 character only",
                "handtalk_processed": False,
                "probe": probe(SOURCE),
            },
        )
    elif args.stage == "alternate":
        runner.run(
            ["python", "/experiment/holistic.py", "--output", str(ROOT / "alternative.json")]
        )
        raw = json.loads((ROOT / "alternative.json").read_text())
        atomic_json(ROOT / "alternative-quality.json", diagnostics(raw))
    elif args.stage in ("solve", "render"):
        runner.run(
            [
                "/opt/blender/blender",
                "--background",
                "--disable-autoexec",
                str(NATIVE),
                "--python-exit-code",
                "1",
                "--threads",
                "8",
                "--python",
                "/capture-tools/render_capture.py",
                "--",
                "--constraints",
                str(ROOT / f"{args.branch}-constraints.json"),
                "--rig",
                str(RIG),
                "--output",
                str(branch),
                *(["--no-render"] if args.stage == "solve" else []),
            ]
        )
    elif args.stage == "encode":
        frames = sorted((branch / "frames").glob("frame-*.png"))
        if len(frames) != 240 or any(
            p.name != f"frame-{i:04}.png" for i, p in enumerate(frames, 1)
        ):
            raise ValueError("Require 240 complete actual rendered frames")
        command = preview_command(branch)
        command = [
            part.replace("HUMAN MOTION RETARGETING TEST — NOT VALIDATED BSL", LABEL)
            for part in command
        ]
        runner.run(command)
        runner.run(["ffmpeg", "-v", "error", "-i", str(branch / "avatar.mp4"), "-f", "null", "-"])
        atomic_json(
            branch / "video.json",
            {
                "sha256": digest(branch / "avatar.mp4"),
                "probe": probe(branch / "avatar.mp4"),
                "full_decode": "passed",
                "label": LABEL,
            },
        )
    else:
        summary = {
            name: rotation_events(json.loads((ROOT / name / "measurements.json").read_text()))
            for name in OPTIONS
        }
        summary.update(
            {
                "label": LABEL,
                "domain": "Authorised CG only",
                "handtalk_processed": False,
                "validated_bsl": False,
                "human_acceptance": "pending_authorised_recording",
            }
        )
        atomic_json(ROOT / "ablation-results.json", summary)
        print(json.dumps(summary, indent=2))
    atomic_json(ROOT / f"{args.stage}-{args.branch}-metrics.json", runner.metrics)


if __name__ == "__main__":
    main()
