"""Verify later tracking-loss handling leaves complete calibration poses unchanged."""

import json
import sys

sys.path.insert(0, "/app")
from studio.pipeline import MediaRunner  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402

base = private_path("phase32/calibration")
receipts = {}
for branch in ("raw", "filtered"):
    output = private_path(f"phase32/pose-parity/{branch}")
    runner = MediaRunner(output)
    runner.run(
        [
            "/opt/blender/blender",
            "--background",
            "--disable-autoexec",
            str(private_path("phase31/avatar/educator-source.blend")),
            "--python-exit-code",
            "1",
            "--python",
            "/capture-tools/render_capture.py",
            "--",
            "--constraints",
            str(base / f"{branch}-constraints.json"),
            "--rig",
            str(private_path("phase31/avatar/rig-source.json")),
            "--output",
            str(output),
            "--no-render",
        ]
    )
    original = json.loads((base / branch / "measurements.json").read_text())["frames"]
    current = json.loads((output / "measurements.json").read_text())["frames"]
    assert len(original) == len(current) == 721
    max_error = 0
    for a, b in zip(original, current, strict=True):
        for name, q in a["rotations"].items():
            p = b["rotations"][name]
            max_error = max(
                max_error,
                min(
                    max(abs(x - y) for x, y in zip(p, q, strict=True)),
                    max(abs(x + y) for x, y in zip(p, q, strict=True)),
                ),
            )
    assert max_error < 1e-6, max_error
    receipts[branch] = {
        "frame_keys": len(current),
        "quaternion_component_max_difference": max_error,
        "scope": "Complete synthetic input only; no loss/reacquisition occurs in this fixture",
        "metrics": runner.metrics,
    }
atomic_json(private_path("phase32/pose-parity.json"), receipts)
print(json.dumps(receipts, indent=2))
