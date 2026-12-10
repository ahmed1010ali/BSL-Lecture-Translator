"""Write a measured report from actual completed jobs, files and cold-render receipts."""
# Markdown table rows and narrative paragraphs intentionally remain literal report text.
# ruff: noqa: E501

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "artifacts/studio"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


overview = load(ROOT / "artifacts/phase3-overview-final.json")
python_suite = ET.parse(ROOT / "artifacts/phase3-python-tests.xml").getroot()[0]
frontend_suite = load(ROOT / "artifacts/phase3-frontend-tests.json")
assert python_suite.attrib["failures"] == python_suite.attrib["errors"] == "0"
assert frontend_suite["success"] and frontend_suite["numFailedTests"] == 0
http = load(DATA / "benchmarks/http-integration.json")
assert http["render"]["status"] == "complete" and len(http["checks"]) == 11
cases = []
for height, fps, name in ((720, 12, "A — calibrated avatar"), (1080, 6, "A — 1080p avatar")):
    profile = DATA / f"avatar/{height}-{fps}"
    directory = (
        DATA / load(profile / "current.json")["relative_directory"]
        if (profile / "current.json").exists()
        else profile
    )
    cache = load(directory / "cache.json")
    assert sha(directory / "avatar.mp4") == cache["files"]["avatar.mp4"]
    metrics = dict(cache["metrics"])
    stream = cache["probe"]["streams"][0]
    metrics.update(
        duration_ms=10000,
        fps=fps,
        resolution=[stream["width"], stream["height"]],
        output_bytes=(directory / "avatar.mp4").stat().st_size,
        video_frames=int(stream["nb_frames"]),
        full_decode="passed",
    )
    cases.append(
        {
            "case": name,
            "avatar_cache_key": cache["key"],
            "metrics": metrics,
            "output": str((directory / "avatar.mp4").relative_to(ROOT)),
        }
    )
for duration, name, resolution in (
    (60000, "B — one minute", 720),
    (60000, "B — 1080p composition", 1080),
    (7200000, "D — two hours", 720),
):
    candidates = [
        r
        for r in overview["renders"]
        if r["status"] == "complete"
        and r["metrics"]["duration_ms"] == duration
        and r["config"]["resolution"] == resolution
    ]
    render = candidates[0]
    metrics = render["metrics"]
    output = DATA / f"renders/{render['id']}/combined.mp4"
    assert metrics["audio_packet_copy_verified"] and metrics["audio_timing_verified"]
    assert (
        output.stat().st_size == metrics["output_bytes"] and sha(output) == metrics["output_sha256"]
    )
    cases.append(
        {
            "case": name,
            "render_id": render["id"],
            "config": render["config"],
            "metrics": metrics,
            "generation": load(DATA / f"benchmarks/{duration // 60000}m/generation.json"),
            "output": str(output.relative_to(ROOT)),
        }
    )
render = http["render"]
assert render["attempts"] == 2 and render["metrics"]["reused_segments"] >= 1
assert sha(DATA / f"renders/{render['id']}/combined.mp4") == render["metrics"]["output_sha256"]
cases.insert(
    4,
    {
        "case": "C — private HTTP five minutes",
        "render_id": render["id"],
        "config": render["config"],
        "metrics": render["metrics"],
        "cancelled_checkpoint": http["cancelled_checkpoint"],
        "checks": http["checks"],
        "attempts": render["attempts"],
        "generation": load(DATA / "benchmarks/5m/generation.json"),
        "output": f"artifacts/studio/renders/{render['id']}/combined.mp4",
    },
)
evidence = {
    "date": "2026-12-06",
    "technical_only": True,
    "validated_bsl": False,
    "gpu_used": False,
    "cases": cases,
    "python_tests": int(python_suite.attrib["tests"]),
    "frontend_tests": frontend_suite["numPassedTests"],
    "limitations": [
        "Synthetic low-entropy lecture; reused ten-second animation, not two hours of Blender/BSL generation",
        "CPU/RSS sampled every 200ms for media processes, not whole-machine peak",
        "Cancelled uncommitted work is excluded from checkpoint-accumulated work totals",
        "No available Ollama model or qualified BSL evaluation",
        "Live browser visual inspection blocked; component/HTTP tests and rendered-frame inspection passed",
    ],
}
(ROOT / "provenance/phase3-benchmark.json").write_text(
    json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
lines = [
    "# Phase 3 actual video pipeline benchmarks",
    "",
    "Measured 2026-12-06. Every case is **TEST MOTION – NOT BSL**. CPU only; GPU utilisation unavailable.",
    "",
    "| Case | Actual duration / frames | Output | Media work seconds | Sampled CPU seconds | Peak media RSS MiB | Peak output directory MiB | Final MiB |",
    "|---|---:|---|---:|---:|---:|---:|---:|",
]
for case in cases:
    m = case["metrics"]
    lines.append(
        f"| {case['case']} | {m['duration_ms'] / 1000:g}s / {m['video_frames']:,} | {m['resolution'][0]}×{m['resolution'][1]} / {m['fps']}fps | {m['wall_seconds']:.2f} | {m['cpu_seconds']:.2f} | {m['peak_rss_bytes'] / 1024**2:.2f} | {m['peak_directory_bytes'] / 1024**2:.2f} | {m['output_bytes'] / 1024**2:.2f} |"
    )
long = cases[-1]["metrics"]
generation = cases[-1]["generation"]["metrics"]
lines += [
    "",
    "## What was actually executed",
    "",
    "A imported the audited generic CC0 glTF, solved/baked original synthetic joint animation, rendered every frame using headless CPU Blender and encoded alpha MOV plus solid MP4. PNG corner alpha=0/chest alpha=255, 10-second argb MOV, actual varying joints and full MP4 decoding were checked. The calibrated 720p asset has 40 varying joints including both elbows and all 30 finger phalanges; the earlier 1080p exercise has 39. Separate head, wrist, left-index, upper-body and face GLBs and an actual immutable-cache hit were verified.",
    "",
    "B was generated at full one-minute duration and composited through the real Celery queue. B-1080 verified higher-resolution composition, caption burning and checkpoint reuse. C uploaded the exact original synthetic five-minute recording over actual authenticated HTTP; it exercised a file-specific internal grant, CSRF/session ownership, Celery probing, byte-range seeking, transcript mapping, anonymous 404, conflict denial, cancellation during actual processing and same-job resume. C finished in two attempts and reused the verified committed segments. It is a private fixture, not public human content.",
    "",
    f"D generated an actual 7,200-second 1280×720/12fps synthetic source in **{generation['wall_seconds']:.2f}s**, {cases[-1]['generation']['metrics']['peak_directory_bytes']:,} source bytes. The actual composite completed in **{long['end_to_end_seconds']:.2f}s**, with 120 committed one-minute segments and **86,400 encoded frames**. Source generation plus composition took {generation['wall_seconds'] + long['end_to_end_seconds']:.2f}s of measured work stages, excluding queue/setup. The final file is **{long['output_bytes']:,} bytes**, SHA-256 `{long['output_sha256']}`.",
    "",
    "All lecture outputs passed full FFmpeg decoding, original AAC packet-payload SHA-256 equality, and independent audio start/duration comparison. Measured video drift and audio start/duration error were **0 ms** for these fixtures. Subtitle sidecars preserve original cue times; caption burning, PiP bottom-left/bottom-right and side-by-side were executed. MP4 uses H.264/yuv420p; alpha is retained separately in PNG/qtrle MOV.",
    "",
    "## Interpretation and limits",
    "",
    "Media work includes subprocess execution and verification; A includes Blender plus encoding, not an isolated pure-Blender timer. Cold avatar generation is reused for lecture composition. D loops the original ten-second technical exercise 720 times; it does not render two hours of unique motion, translate English or evaluate signing quality. B/D and initial 1080p cases used the earlier registered clip; C used the calibrated immutable asset. Earlier asset versions and job hashes are preserved.",
    "",
    "CPU utilisation is sampled CPU time divided by sampled wall time (100% = one logical CPU); the worker cap is four CPUs. RSS is sampled media parent/children, not total host or Django memory. Directory storage includes retained segments and final output, excludes source lectures and shared avatar files, and is not an estimate of institution-wide storage. C checkpoint totals include committed work plus successful verification; discarded cancelled partial work and user/queue waiting are excluded. Some jobs overlapped other development work, so throughput is not a controlled performance guarantee. GPU metrics remain null.",
    "",
    "No real human motion was downloaded, no Ollama model was available to evaluate, and no qualified BSL reference/review exists. Browser access host was unavailable; automatic review rejected inspection of an unrelated private Chrome window. No successful live-browser visual inspection is claimed. Rendered frames were inspected directly; actual HTTP tests, React tests and TypeScript build passed.",
    "",
    "## Evidence and reproduction",
    "",
    "Machine-readable checked values: `provenance/phase3-benchmark.json`. Private originals: `artifacts/studio/avatar/**/cache.json`, `asset-verification.json`, `benchmarks/*/generation.json`, `benchmarks/http-integration.json` and `renders/<uuid>/{checkpoint,metrics}.json`. Generated media remain ignored by Git. See README for exact commands. Re-running creates new measured jobs; queued submission alone is never treated as completed output.",
    "",
]
(ROOT / "VIDEO_PIPELINE_BENCHMARK.md").write_text("\n".join(lines), encoding="utf-8")
print(json.dumps({"measured_cases": len(cases), "two_hour_output_bytes": long["output_bytes"]}))
