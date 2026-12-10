# Phase 3 technical proof of concept

Work started 2026-12-06 after the user explicitly authorised Phase 3. Before changes, the
complete existing suite passed: **111 Python tests and 18 frontend tests**, plus Ruff.
The development stack had been stopped at the user's request; necessary services may be
started for this newly authorised implementation and benchmarks.

## Initial code audit

| Component | Existing state | Phase 3 approach |
|---|---|---|
| Dataset providers / evidence / rights | Implemented, including independent source/motion/participant gates | Reuse unchanged; uncleared human assets remain blocked |
| Transcript parsing | VTT/Teams speaker tags, SRT and untimed text | Reuse parser, extend grouping/mapping while preserving original cues |
| Timeline utilities | Bounds/overlap checks and synthetic landmark inspection | Extend scheduling/conflict validation and synchronised lecture playback |
| Durable jobs | PostgreSQL attempts, input hashes, checkpoints/cancellation; real Celery/Redis | Reuse job state for media work on an isolated queue |
| Motion provider/schema | Metadata and canonical landmarks; native formats mostly opaque | Retarget only original synthetic 3D joint exercises; no inferred 3D BSL from 2D points |
| FFmpeg | Separate synthetic 2-second composition smoke test | Extend to bounded segmented lecture composition and verified audio preservation |
| Rigged avatar / preview / offline renderer | Missing | Audit licensed generic asset; Three.js and isolated headless Blender |
| Lecture intake / editor / render queue / export | Missing | Private authorised intake and technical-only exports with visible test label |
| Translation provider / review / evaluation set | Missing; research audit exists, no validated checkpoint | Provisional research interface only; no connection to educational rendering |

Source modules and all project Markdown documentation were consulted. No reference pipeline,
unrestricted pickle loader or restricted signing media is adopted. Source-code licensing and
asset licensing remain separate. Completion evidence, actual benchmarks and remaining limits
are recorded below and in DEVELOPMENT_STATUS.md.

## Implemented architecture

The additive `studio` Django app reuses `ProcessingJob`, the licence/evidence registry and the
original transcript parser. Models cover independently licensed avatars, exact-file lecture
authorisations, owner-filtered lectures, durable render jobs and private unapproved research
drafts. Catalogue metadata/media/motion gates remain intact. A separate avatar licence scope
does not qualify as a recording or participant permission.

An isolated `studio_worker` service adds Blender/FFmpeg and psutil; the web image stays free of
ML/render stacks and has no Docker socket. It runs one media task at a time with four CPUs and
3 GiB RAM. Native 3D assets come from the audited CC0 generic avatar; all motion/expressions are
original synthetic geometry. Source/dependency/derived hashes and immutable content caches
protect lineage. Single-joint GLBs and alpha/solid offline video are retained privately.

Lecture intake accepts bounded MP4 and original timed VTT/SRT only after a reviewed owner/hash
grant. The media worker verifies the file, duration, streams and cue bounds. Context groups and
cue IDs remain separate from synthetic scheduling. The video is the preview master clock; the
editor reports unresolved bounds, overlap, duration and rate conflicts. No unreviewed gloss can
select an animation. The default synthetic exercise runs at rate one; gaps remain explicit.

FFmpeg processes bounded one-minute segments. Verified segments commit atomically with input
identity and SHA-256 checkpoints; cancellation terminates child process groups. Retry reuses
matching segments, and stale/broker-lost jobs can be explicitly reconciled. Original AAC packets
are copied when muxing the whole source after video concatenation; hashes, audio offsets,
frame counts, timing and decoding are checked. Subtitle sidecars and optional burned captions
are supported. MP4 always bears TEST MOTION – NOT BSL. ASGI media routes use asynchronous
64-KiB chunks/ranges rather than buffering synchronous file iterators.

The six React studio sections expose real records, editable owner timelines, actual queue/results,
Three.js settings, private upload and manual research review. Existing dashboards and the motion
inspector remain. The local API documents 22 paths; session/CSRF and owner/private boundaries
are exercised. No default login, automatic model pull, paid API or BSL publication flow is created.

## Acceptance evidence

| Criterion | Executed result |
|---|---|
| Licensed generic avatar loads | Official/ZIP CC0 evidence; actual glTF import and GLB binary verification passed |
| Synthetic motion animates | 40 varying joints in calibrated GLB, all 30 finger phalanges, wrists, both elbows, head/neck; rough technical face morphs |
| Offline video renders | Actual 10-second 720p/1080p outputs; PNG alpha/argb MOV and full MP4 decode passed |
| Timelines synchronise | Original cue times/groups, frame-clock preview functions, conflict denial and real HTTP editing exercised |
| Combined MP4 exports | Actual one-minute, five-minute and two-hour files; PiP left/right, side-by-side and caption burning tested |
| Original audio preserved | All completed fixtures: AAC packet SHA-256 and audio start/duration match; 0 ms measured error |
| Long processing measured | 120 real minutes, 86,400 frames, 120 segments; 768.86s composition/verification, 360,155,314-byte output |
| Existing restrictions hold | Metadata is separate from media/motion/avatar; all 21 existing tested SignVerse uses still denied |
| Automated checks pass | 140 Python, 21 frontend; Ruff, pip, Django/migrations, TypeScript/Vite and real service/HTTP integration passed |
| Technical/linguistic distinction | Visible test label, unapproved research records, no real BSL model/motion/reviewer or educational BSL publication claimed |

## Remaining limits

Human media/motion rights, reliable 3D signing reconstruction and qualified BSL review remain
blocked. Ollama inference could not be evaluated because no model was available. Facial controls
and CPU four-sample renders are technical, not adequate linguistic NMMs or final visual quality.
The long benchmark uses low-entropy synthetic lecture video and cached animation; it is not a
unique two-hour avatar-rendering or translation throughput estimate. Current verified audio-copy
input is AAC only; full institutional security, user onboarding, deployment and software/image
distribution review remain future work. Browser visual inspection was blocked as documented;
no successful WebGL-in-browser validation is invented.

Detailed measured receipts and reproduction commands are in README,
[VIDEO_PIPELINE_BENCHMARK.md](VIDEO_PIPELINE_BENCHMARK.md),
[HARDWARE_ASSESSMENT.md](HARDWARE_ASSESSMENT.md), [AVATAR_ASSET_AUDIT.md](AVATAR_ASSET_AUDIT.md),
[MOTION_RETARGETING.md](MOTION_RETARGETING.md), [TRANSLATION_EXPERIMENT.md](TRANSLATION_EXPERIMENT.md)
and [LICENSING.md](LICENSING.md).
