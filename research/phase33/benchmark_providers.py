"""Sequential CPU child-process timings on the identical authorised CG input."""

import json
import sys

sys.path[:0] = ["/app", "/experiment"]
from holistic import CONTROL_SHA, LABEL  # noqa: E402
from run_control import ROOT, SOURCE  # noqa: E402
from studio.pipeline import MediaRunner  # noqa: E402
from studio.storage import atomic_json, digest  # noqa: E402


def main():
    if digest(SOURCE) != CONTROL_SHA:
        raise ValueError("Only authorised original CG control is permitted")
    results = {}
    for name in ("tasks", "holistic"):
        runner = MediaRunner(ROOT / f"logs-benchmark-{name}")
        output = ROOT / f"performance-{name}.json"
        command = (
            ["python", "/capture-tools/extract.py", "--source", str(SOURCE)]
            if name == "tasks"
            else ["python", "/experiment/holistic.py"]
        )
        runner.run([*command, "--output", str(output)])
        doc = json.loads(output.read_text())
        prior = json.loads(
            (ROOT / ("raw.json" if name == "tasks" else "alternative.json")).read_text()
        )
        if doc["source_sha256"] != CONTROL_SHA or doc["frames"] != prior["frames"]:
            raise ValueError("Timed observations do not match the evaluated source/results")
        results[name] = {
            **runner.metrics,
            "samples": len(doc["frames"]),
            "samples_per_wall_second": len(doc["frames"]) / runner.metrics["wall_seconds"],
            "exact_observation_repeat": True,
        }
    atomic_json(
        ROOT / "provider-performance.json",
        {
            "label": LABEL,
            "results": results,
            "source_domain": "Same ten-second CG control; no HandTalk",
            "scope": "Sequential commands, same CPU image/limits; "
            "includes model load and JSON writing. "
            "Host background load and warm caches are uncontrolled; not a universal speed ranking.",
        },
    )


if __name__ == "__main__":
    main()
