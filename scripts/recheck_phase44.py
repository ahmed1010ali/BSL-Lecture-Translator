"""Re-render only the two fixture layouts changed after actual pixel inspection.

Requires smoke_phase44.py on the Python path; preserves the original run receipt and files.
"""

import argparse
import json
import shutil

from smoke_phase44 import (
    HTTP,
    ROOT,
    SigningTrack,
    StudioRender,
    atomic_json,
    get_user_model,
    private_path,
    wait,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--names", nargs="+", default=["B-continuous-side", "C-variable", "H-landscape"]
    )
    options = parser.parse_args()
    results = json.loads((ROOT / "integration-results.json").read_text())
    user = get_user_model().objects.get(username="phase44-technical-owner")
    user.is_active = True
    user.save(update_fields=["is_active"])
    try:
        http = HTTP(user)
        revisions = []
        for item in results["experiments"]:
            if item["name"] not in options.names:
                continue
            config = dict(item["config"])
            config["layout"] = {
                "B-continuous-side": "side-by-side",
                "C-variable": "bottom-right",
                "H-landscape": "bottom-left",
            }[item["name"]]
            if item["name"] == "B-continuous-side":
                config["caption_safe"] = True
            config["protected_regions"] = [[0.01, 0.49, 0.27, 0.06]]
            if item["name"] == "H-landscape":
                config["signing_position"] = [0.05, 0.66]
            queued = http.call(
                f"/api/studio/signing-tracks/{item['track_id']}/render/",
                {"config": config},
                "POST",
                expected=202,
            )
            render_id = queued["id"]
            render = wait(
                lambda identifier=render_id: StudioRender.objects.select_related("job").get(
                    pk=identifier
                ),
                lambda r: r.job.status in ("complete", "failed"),
            )
            assert render.job.status == "complete", render.job.error_code
            assert (
                http.call(
                    f"/api/studio/renders/{render_id}/video/",
                    headers={"Range": "bytes=0-31"},
                    expected=206,
                    binary=True,
                )[4:8]
                == b"ftyp"
            )
            revisions.append(
                {
                    "name": item["name"],
                    "previous_render_id": item["render_id"],
                    "final_render_id": render_id,
                    "reason": (
                        "Keep original lecture counter visible; "
                        "exercise direct custom position for landscape"
                    ),
                }
            )
            item.update(
                render_id=render_id,
                config=config,
                metrics=render.metrics,
                job_attempts=render.job.attempts,
            )
            directory = ROOT / "outputs" / item["name"]
            shutil.copyfile(private_path(render.output_path), directory / "combined.mp4")
            shutil.copyfile(private_path(render.subtitle_path), directory / "captions.srt")
            atomic_json(directory / "metrics.json", render.metrics)
            print(
                json.dumps({"final_layout_rendered": item["name"], "render_id": render_id}),
                flush=True,
            )
        track = SigningTrack.objects.get(pk=results["experiments"][1]["track_id"])
        http.call(
            f"/api/studio/signing-tracks/{track.pk}/",
            {"linguistic_status": "approved"},
            "PATCH",
            expected=400,
        )
        results["final_layout_revisions"] = results.get("final_layout_revisions", []) + revisions
        results["final_permission_gate_rechecked"] = True
        results["database_counts"]["renders_this_lecture"] = StudioRender.objects.filter(
            lecture_id=results["lecture_id"]
        ).count()
        atomic_json(ROOT / "integration-results.json", results)
    finally:
        user.is_active = False
        user.save(update_fields=["is_active"])


if __name__ == "__main__":
    main()
