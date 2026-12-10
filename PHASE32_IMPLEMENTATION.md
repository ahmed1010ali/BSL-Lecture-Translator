# Phase 3.2 implementation and acceptance record

Date: 2026-12-07. The approved Phase 3.1 MakeHuman appearance is preserved. **Human-motion acceptance remains pending:** the user confirmed that no authorised human recording is currently available. A synthetic fixture, a blank clip or detection on a computer-generated character cannot satisfy that acceptance criterion. No next major phase is authorised by this report.

## Implemented scope

- Local MP4 intake without a transcript, up to 128 MiB and sixty seconds. Authenticated owner access, CSRF, exact-file SHA-256 and an existing reviewed recording/participant grant are mandatory. No public permission-writing endpoint exists.
- An optional isolated `capture_worker` service runs MediaPipe Tasks 1.3.0 and Blender. The original web requirements are unchanged. Three pinned, hash-verified, model-specifically Apache-2.0 bundles are provisioned explicitly; application requests never download models. Runtime inference uses CPU and an internal Docker network with no external routing.
- `local-capture/1` preserves actual timestamps, separate body/hand world origins, image coordinates, confidence where supplied, unassigned hand detections, classifier evidence, facial coefficients and the available face matrix. It carries no BSL validation.
- Confidence masking, annotated short-gap interpolation, configurable One Euro filtering, source/target calibration, quaternion palm frames, independent finger curl/splay, thumb opposition, torso/head estimates and rest-aware constrained Blender IK are implemented. Raw observations and filtered derivatives stay separate.
- `/capture` provides private upload, original-video/landmark overlay, actual GLB playback, raw/filtered selection, shared playback clock, speed/frame inspection, smoothing controls, warnings, cancellation, real offline comparisons and permission-checked exports. Existing Studio, transcript, provider, review, timeline and long-render paths remain in place.
- Capture tasks use leases, immutable run directories, input/output hashes and repeated permission checks. Missing body calibration publishes actual observations as `needs_review`, with no fabricated avatar. Stale workers cannot overwrite a replacement lease. Explicit recovery is available through `recover_capture_jobs`.

See [capture and installation](HUMAN_MOTION_CAPTURE.md), [retargeting](ADVANCED_RETARGETING.md), [hands](HAND_TRACKING_REPORT.md), [face](FACIAL_ANIMATION_REPORT.md) and [measured benchmarks](MOTION_QUALITY_BENCHMARK.md).

## Actual verification

The baseline before this work was 200 passing Python tests and 24 passing frontend tests. The final suite passed **246 Python tests and 27 frontend tests**, with zero failures. New tests cover numeric/schema rejection, confidence/gap handling, jitter response, coordinate conversion, quaternion continuity, calibration, unsupported facial controls, contact proxies, ownership/CSRF, separate rights, revocation, upload integrity, cancellation, stale leases and missing-body review. Ruff, pip consistency, Django system/migration drift checks and the TypeScript/Vite build passed. Detailed receipts and limitations are in the benchmark report.

Actual PostgreSQL migrations, Redis, Celery and Channels integration passed. The private HTTP test uploaded an original constant-pixel clip (201), queued a real capture task (202), executed the actual local models and reached `needs_review` with zero body detections and no avatar output. Export without redistribution rights, live permission revocation and anonymous access each returned 403. Its fixture account was deactivated and its fixture permissions revoked after the check. This creates no permission for human or third-party recordings.

Three real models also executed on a 48-sample blank runtime probe. A separate 240-sample test on the project's existing licensed CG avatar exercised nonempty body and hand result paths. It detected no face. The measured CG results are reported separately and do not establish human tracking or linguistic accuracy.

## Artefacts and review gate

Output root: `artifacts/studio/phase32/`. The [local gallery](artifacts/studio/phase32/review.html) contains **eight actual synthetic-input videos and six inspected comparison PNGs**. All videos passed full decoding and hash checks at 1080p/24fps, 720 frames/thirty seconds each. `calibration/` holds the original analytical eleven-case fixture, raw/filtered observations, actual GLBs and measurements. `runtime-probe/` and `cg-probe/` hold real SDK execution receipts; `cg-retarget/` holds actual nonempty detector-to-Blender replay on licensed CG input. `benchmark-results.json` aggregates the measured evidence. `avatar-inspection.json` records actual clothing weights and texture availability. Private uploaded recordings are isolated under `sessions/{uuid}/`; they are not added to a public gallery.

All comparison outputs must say **HUMAN MOTION RETARGETING TEST — NOT VALIDATED BSL**, and synthetic outputs additionally identify their synthetic input. A reviewed human input and its original/landmark/avatar comparison remain missing. Short synthetic outputs must be visually reviewed before any next major phase. No new two-hour render is performed.

The final frames were directly inspected during implementation; user visual acceptance remains pending. Five angular-speed warnings remain in the filtered CG replay, facial detection on a person is untested and contact fidelity is not established. Browser access was unavailable, so no visual WebGL acceptance is claimed. All eight project services are stopped with volumes preserved; see `artifacts/phase32-services-stopped.json`.

## Failures investigated

The initial capture image lacked `libGLESv2.so.2`; adding the isolated GLES runtime enabled real CPU model execution. A nested read-only manifest mount initially prevented container creation; its target was moved outside the read-only tools directory. An explicit settings module was required for standalone storage utilities. Native Django migration formatting again selected an unrelated Anaconda Black executable; only the verified stalled child was stopped and project Ruff formatted the already-created migration.

PostgreSQL rejected `FOR UPDATE` over the nullable job join, although SQLite tests passed. Capture locks now explicitly lock the session row with `of=("self",)`; the complete real HTTP/worker test then passed. OpenAPI coverage grew from 22 to 26 routes, requiring the route-count assertion to be updated while retaining actual URL resolution checks.

Direct still inspection caught missing texture mounts, a reversed analytical hand basis and bind-relative wrist boundary blending. The original assets were mounted read-only; the synthetic anatomy and calibrated relaxed-wrist blend were corrected. Large source-fixture seams were removed before the final comparison run. Empty-margin rendering and the existing fast denoising prefilter reduce CPU work without changing character geometry or cropping the measured signing space.
