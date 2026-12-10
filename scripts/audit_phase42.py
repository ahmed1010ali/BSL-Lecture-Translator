"""Offline pinned-source and blocked feasibility audit; no model, dataset or renderer import."""

import hashlib
import json
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "backend"))
from studio.rig_validation import MAKEHUMAN_MAPPING  # noqa: E402
from studio.specialised.signspark import SENTENCES, SignSparKProvider  # noqa: E402
from studio.specialised.smplx_adapter import CHANNELS  # noqa: E402
from studio.specialised.synchronisation import timing_review, transcript_plan  # noqa: E402


def main():
    root = PROJECT / "artifacts/translation/phase42"
    root.mkdir(parents=True, exist_ok=True)
    provenance = json.loads(
        (PROJECT / "provenance/phase42-signspark.json").read_text(encoding="utf-8")
    )
    references = PROJECT / "references/signspark-phase42"
    for entry in provenance["files"]:
        assert (
            hashlib.sha256((references / entry["path"]).read_bytes()).hexdigest() == entry["sha256"]
        )
    native = PROJECT / "artifacts/studio/phase31/avatar/educator-source.blend"
    digest = hashlib.sha256(native.read_bytes()).hexdigest()
    assert digest == "e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e"
    rig = json.loads((native.parent / "rig-source.json").read_text(encoding="utf-8"))
    assert all(rig["bone_mapping"][name] == MAKEHUMAN_MAPPING[name] for name in CHANNELS)
    template = {
        "verified": False,
        "source_rig_sha256": None,
        "target_native_sha256": digest,
        "evidence": None,
        "synthetic_test_only": False,
        "source_extraction_joint_order_verified": False,
        "joints": {
            name: {
                "target_bone": MAKEHUMAN_MAPPING[name],
                "source_rest_xyzw": None,
                "source_to_target_local_xyzw": None,
                "target_offset_xyzw": None,
            }
            for name in CHANNELS
        },
    }
    provider = SignSparKProvider()
    cases = []
    for sentence in SENTENCES:
        start = time.perf_counter()
        result = provider.generate_motion(sentence)
        result["preflight_wall_seconds"] = time.perf_counter() - start
        cases.append(result)
    vtt = (
        "WEBVTT\n\n"
        + "\n\n".join(
            f"{n + 1}\n00:{n * 6:02}.000 --> 00:{(n + 1) * 6:02}.000\n<v Lecturer>{sentence}"
            for n, sentence in enumerate(SENTENCES)
        )
        + "\n"
    )
    (root / "original-30s-fixture.vtt").write_text(vtt, encoding="utf-8")
    plan = transcript_plan(vtt, 30000)
    plan["origin"] = "original_English_VTT_fixture_not_a_Teams_recording"
    plan["timing_review"] = timing_review(plan["segments"], [None] * len(plan["segments"]), 30000)
    outputs = {
        "calibration-template.json": template,
        "five-sentence-preflight.json": cases,
        "transcript-plan.json": plan,
        "provider-readiness.json": provider.readiness(),
        "benchmark.json": {
            "code_audit_files_verified": len(provenance["files"]),
            "checkpoint_loaded": False,
            "model_generations": 0,
            "blocked_requests": 5,
            "bsl_model_token": None,
            "reference_motion_used": False,
            "generated_duration_seconds": None,
            "processing_seconds": None,
            "peak_ram_bytes": None,
            "peak_vram_bytes": None,
            "generated_fps": None,
            "invalid_model_rotation_count": None,
            "mapping_failures": None,
            "rendered_videos": 0,
            "native_avatar_unchanged": True,
            "facial_mapping": None,
            "linguistic_assessment": None,
        },
    }
    for name, value in outputs.items():
        (root / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(outputs["benchmark.json"], indent=2))


if __name__ == "__main__":
    main()
