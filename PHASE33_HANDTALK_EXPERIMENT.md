# Phase 3.3 private avatar retargeting experiment

Date: 2026-12-07, Africa/Cairo. **HandTalk motion extraction is blocked pending documented source permission.** Independent testing on the project's existing licensed CG animation is complete for review. Accurate avatar-to-avatar replication has not been established.

## Supplied input and rights check

`artifacts/input/handtalk_test.mp4` exists: 1,563,413 bytes, SHA-256 `15263c15c7489dbe7fbe4dc1cea97c170e31f654f8426b7690066edeb5ed1c1c`. Actual FFprobe reports **27.800 seconds, 576x1024, 30 fps, 834 frames, H.264/yuv420p and AAC audio**. Only container/stream metadata and a checksum were inspected. No image frames, landmarks, embeddings or derivatives were extracted from this file; it was not copied into the output directory or uploaded.

The actual PostgreSQL recording registry returned **zero matching exact-file permission reviews**. The user's clarification establishes local-only intent; it supplies no documented source-owner grant. The request explicitly says local-only usage must not override the permission engine. Its existing unknown/prohibited-use gates remain enforced; two new regression tests verify that a local-only flag does not override either state. Receipt: `artifacts/studio/phase33_handtalk/permission-audit.json`.

No grant was inferred from the [Hand Talk website](https://www.handtalk.me/en/), and the attempted terms URL was inaccessible. The website describes ASL/Libras products; the supplied file's signed language remains unverified and it is not treated as BSL. Source processing remains unknown/blocked. Training, production dictionaries, reusable sign libraries, external upload and distribution are excluded by the experiment's instructions; those exclusions are not invented vendor licence decisions.

## Independent authorised control

The control is the existing ten-second Phase 3.1 upper-body animation of the audited CC0 MakeHuman character. Its original animation is project-authored, and its exact source hash is enforced by the research runners. No HandTalk input path is accepted or mounted. Actual MediaPipe Tasks and a separately pinned Holistic bundle ran locally; raw detector observations remain distinct from analytical fixtures.

The [private local gallery](artifacts/studio/phase33_handtalk/review.html) explicitly identifies the block. Under `artifacts/studio/phase33_handtalk/authorised_control/` it contains **ten actual CG-only MP4s**, each 1920x1080, 24 fps, 240 frames and ten seconds, with successful full FFmpeg decoding and SHA-256 receipts:

- `original.mp4`: labelled preview of the authorised CG source, not the HandTalk file.
- `mediapipe_landmarks.mp4`, `alternative_provider_landmarks.mp4`, `skeleton_preview.mp4`.
- `avatar_baseline.mp4`, `avatar_improved.mp4` (the latter is an experimental candidate).
- `hands_closeup.mp4`, `face_closeup.mp4`, `side_by_side.mp4`, `baseline_vs_improved.mp4`.

The side-by-side has the authorised CG source on the left and the target educator on the right. All videos carry **LOCAL TECHNICAL EXPERIMENT — NOT VALIDATED BSL**. Seventy-seven PNGs include ten FFmpeg contact sheets, ten decoded frames, timestamped compositor frames and one actual Holistic-driven still. Representative frames/contact sheets were directly inspected; this is not a claim that every frame or PNG was manually reviewed. Holistic additionally produced a real animated GLB and one still, not a third full avatar video.

## Measured outcome

The baseline's five velocity warnings were reproduced from exactly matching Phase 3.2 observations. Separate configuration ablations produced **5 / 3 / 2 / 0 warnings**, keeping the threshold at 720 deg/s. However, actual same-native CG wrist error changed from **98.01 mm to 99.59 mm**; estimated finger command error also remains substantial. The candidate reduces measured discontinuities and does not establish better spatial fidelity. Visual inspection shows mismatched hand height, asymmetric arm reconstruction and incorrect finger poses. It has not replaced the default configuration.

Holistic supplied face landmarks in 240/240 frames, but lost more right-hand frames and its replay had five velocity warnings, peak 2,890.63 deg/s and mean CG wrist error 114.04 mm. It has not replaced the default provider. See [provider comparison](POSE_PROVIDER_COMPARISON.md), [retargeting quality](RETARGETING_QUALITY_REPORT.md), [hands](HAND_TRACKING_COMPARISON.md) and [warning analysis](MOTION_WARNING_ANALYSIS.md).

## Reproduce locally

Prerequisites are the existing Phase 3.1 native assets and Phase 3.2 CPU capture image/models; follow README and HUMAN_MOTION_CAPTURE.md. Provision only the additional audited bundle explicitly:

```powershell
.venv/Scripts/python.exe scripts/fetch_phase32_models.py --manifest provenance/phase33-models.json --target datasets/capture-models/phase33
$env:DOCKER_HOST='npipe:////./pipe/dockerDesktopLinuxEngine'
$env:DOCKER_CONFIG="$PWD\.docker-local"
$phase33Compose = 'C:\Program Files\Docker\cli-plugins\docker-compose.exe'
$phase33Mounts = @(
  '--volume', "${PWD}\research\phase33:/experiment:ro",
  '--volume', "${PWD}\datasets\capture-models\phase33:/alternative-models:ro",
  '--volume', "${PWD}\provenance\phase33-models.json:/experiment-model-pins.json:ro"
)
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py prepare
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py alternate
foreach ($phase33Branch in @('baseline','preserve_only','joint_only','improved')) {
  & $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py solve --branch $phase33Branch
  if ($LASTEXITCODE -ne 0) { throw 'CG solve failed' }
}
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py measure
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/audit.py
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/make_review.py landmarks
foreach ($phase33Branch in @('baseline','improved')) {
  & $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py render --branch $phase33Branch
  if ($LASTEXITCODE -ne 0) { throw 'CG render failed' }
  & $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/run_control.py encode --branch $phase33Branch
  if ($LASTEXITCODE -ne 0) { throw 'CG encode failed' }
}
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/retarget_alternative.py
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/make_review.py all
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/reference_accuracy.py
& $phase33Compose --profile capture run --rm --no-deps @phase33Mounts capture_worker python /experiment/benchmark_providers.py
& $phase33Compose --profile capture stop
```

These commands regenerate control outputs; preserve the existing evidence directory separately before rerunning. Rendering takes approximately fourteen minutes per branch on this host. Model provisioning is an explicit public model download; all video inference/rendering is local. The capture container has no external network route and no published port.

## Verification and remaining gate

Baseline: 246 Python tests passed. Final: **260 Python tests and 27 frontend tests passed**, with no failures. Ruff, pip consistency, Django system checks, migration drift check and TypeScript/Vite build passed. The existing non-failing shared-avatar bundle warning remains (634.87 kB). Actual SDK, Blender, FFmpeg and PostgreSQL permission inspection ran; unit mocks are not counted as source-capture evidence. This phase did not rerun the full HTTP/Celery infrastructure smoke from Phase 3.2.

The approved native appearance and prior outputs are preserved. All experiment files stay private and outside Git/catalogue ingestion. No new two-hour render ran. Source permission, HandTalk extraction/provider comparison and HandTalk visual fidelity remain pending; human and BSL validation remain pending independently. Stop here for review; no next major phase or production promotion is claimed.

All eight project services are stopped, with volumes preserved and unrelated services untouched;
see `artifacts/phase33-services-stopped.json`. The static gallery does not require a running server.

To unblock the requested HandTalk evaluation, supply applicable published terms or written source
permission covering local frame analysis, motion extraction, retargeting and private derivative
previews, with any participant/contract conditions resolved. Bind the actual evidence to the exact
hash through the existing review workflow in HUMAN_MOTION_CAPTURE.md. Local possession and a
completed template do not create a grant. No training or public-distribution permission is inferred.
