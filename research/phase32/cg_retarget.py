"""Run the actual model-to-GLB path on owned CG content, never human acceptance."""

import json
import sys

sys.path.insert(0, "/app")
from studio.capture.pipeline import process  # noqa: E402
from studio.pipeline import MediaRunner  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402

root = private_path("phase32/cg-retarget")
manifest, quality = process(
    private_path("phase31/clips/upper-body/avatar.mp4"), root, {}, render=False
)
receipt = {
    "test_domain": "Existing licensed CG avatar video, no human subject",
    "pipeline": "actual MediaPipe inference -> filters -> constraints -> Blender GLBs",
    "outputs": list(manifest),
    "human_motion_acceptance": "pending_authorised_recording",
    "validated_bsl": False,
    "retargeting_status": quality.get("retargeting_status", "GLBs generated"),
}
if "avatar" in manifest:
    runner = MediaRunner(root / "still-log")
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
            str(root / "filtered-constraints.json"),
            "--rig",
            str(private_path("phase31/avatar/rig-source.json")),
            "--output",
            str(root / "filtered"),
            "--still",
        ]
    )
    receipt["still_metrics"] = runner.metrics
atomic_json(root / "result.json", receipt)
print(json.dumps(receipt, indent=2))
