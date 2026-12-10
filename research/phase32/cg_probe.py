"""Exercise nonempty detector outputs on the licensed CG avatar; no human test claim."""

import json
import math
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/capture-tools")
from extract import extract  # noqa: E402
from studio.capture.quality import diagnostics  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402

root = private_path("phase32/cg-probe")
root.mkdir(parents=True, exist_ok=True)
source = private_path("phase31/clips/upper-body/avatar.mp4")
doc = extract(source)
doc["origin"] = "synthetic_test"
doc["provider"]["probe_input"] = (
    "Existing project-authored animation of licensed generic CC0 educator; no human"
)
atomic_json(root / "observations.json", doc)
reference = json.loads(private_path("phase31/clips/upper-body/motion-report.json").read_text())
errors = []
for frame in doc["frames"]:
    ref = reference["frames"][
        min(round(frame["time_ms"] / 1000 * reference["fps"]), len(reference["frames"]) - 1)
    ]
    if not frame["body"]:
        continue
    for wi, ri in ((15, 0), (16, 6)):
        observed = frame["body"]["image"][wi]
        truth = ref["projected_hand_points"][ri]
        errors.append(
            math.hypot((observed[0] - truth[0]) * 1920, (observed[1] - (1 - truth[1])) * 1080)
        )
quality = diagnostics(doc)
quality["cg_wrist_projection"] = {
    "samples": len(errors),
    "mean_pixels": sum(errors) / len(errors) if errors else None,
    "max_pixels": max(errors) if errors else None,
    "scope": "CG rendered reference only; not human reconstruction accuracy",
}
quality["human_acceptance"] = "pending_authorised_recording"
atomic_json(root / "result.json", quality)
print(
    json.dumps(
        {
            "scope": "licensed CG, no human",
            "sample_count": len(doc["frames"]),
            "coverage": quality["coverage"],
            "cg_wrist_projection": quality["cg_wrist_projection"],
        },
        indent=2,
    )
)
