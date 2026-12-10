# Independent video benchmark - Phase 4.4

2026-12-08. **TECHNICAL SYNCHRONISATION TEST — NOT BSL.** Inputs are original locally generated
colour/counter media: 30-second 1280x720 lecture, 360x640 portrait and 640x360 landscape secondary
videos, all at 24 fps. Lecture has 440-Hz AAC; secondary videos have 880-Hz AAC to test muting.
There are no gestures, signing performances, model outputs or human participants.

Actual selected exports:

| Case / requirement | Output / decoded frames | Final worker attempt s | Peak sampled media RSS MiB | Bytes | Max measured secondary error ms |
|---|---|---:|---:|---:|---:|
| A: continuous PiP; E: continuity across chunks | 720p24 / 720 | 9.598 | 253.72 | 898,649 | 0 |
| B: continuous side-by-side, burned captions/safe band | 720p24 / 720 | 10.487 | 257.00 | 804,269 | 0 |
| C: variable 7/10/11-second intervals and explicit end pause | 720p24 / 720 | 9.418 | 259.63 | 884,580 | 0 |
| D: explicit two-second interpretation offset | 720p24 / 720 | 9.107 | 252.80 | 887,249 | 0 |
| F: real cancellation/resume, verified checkpoint reuse | 1080p24 / 720 | 12.106 | 447.18 | 1,118,924 | 0 |
| H: landscape PiP/custom position and 24-to-30 resampling | 720p30 / 900 | 9.469 | 253.22 | 953,179 | 25 |

All are actually 30 seconds. G (original audio preservation) passed for every case: original AAC
payload hash equality, 0-ms observed audio start/duration difference, full FFmpeg decode and
video duration verification. Source secondary audio was not included. Six outputs cover A-H;
E/G are cross-cutting measurements, not invented extra videos.

F used two actual job attempts. Cancellation occurred after the first ten-second chunk committed;
resume reused that chunk with the same file hash. Final metrics record one reused segment. Its
12.106 s is the **final attempt**, not total time including cancellation, earlier work or queue
waiting. Accumulated subprocess metrics cover committed work and exclude discarded partial work.
RSS is sampled subprocess-tree memory, not whole-host/container RAM. CPU-only results on this
shared host are not a throughput guarantee or a two-hour unique-signing capacity measurement.

## Actual application integration

Real PostgreSQL persisted one new lecture, six tracks and ten render rows: nine independent-video
jobs including three preserved layout iterations, plus a successful old-avatar regression export.
Actual authenticated HTTP dispatched the jobs through Celery and the media worker. Source/output
range access returned 206; wrong-owner detail/video returned 404. Missing grant, missing CSRF,
revoked derivative permission, changed file bytes, invalid source classification, false fixture
BSL approval, changed transcript/alignment and self-assigned distribution were rejected. No real
BSL or learner approval was created; fixture accounts were deactivated after testing.

Final regression: **396 Python / 34 frontend tests passed**, Ruff, native/media dependency checks,
Django system/migration drift checks and frontend build passed. Actual PostgreSQL/pgvector 0.8.2,
migrations, Redis/Celery/result, Channels, HTTP health/OpenAPI and Vite/component/proxy checks
passed. The existing shared-avatar bundle warning remains. Actual browser inspection failed
because its access host was unavailable; no browser/LMS or audible-player acceptance is claimed.

## Evidence and limitations

`artifacts/studio/phase44/integration-results.json` contains real IDs, manifests, measured worker
metrics, negative HTTP outcomes and final render IDs. `outputs/*/` contains actual MP4, original-time
SRT, alignment/metrics, decoded CSV, summary JSON, six PNGs and a contact sheet per selected case.
[review.html](artifacts/studio/phase44/review.html) links the six selected outputs. All six final
contact sheets were opened directly, including start/middle/end and chunk-boundary frames.

The first C marker-occluded output/measurement was rejected and retained. Initial B caption
proximity prompted the safe-band guard and a corrected export; the earlier B is archived too.
Initial right-position H remains archived alongside its final custom-left-position case. These
iterations are recorded, not silently relabelled passes. See SYNCHRONISATION_MEASUREMENTS.md
for how observations were obtained and the precise frame-aware limits.
