# Phase 3.1: professional avatar and technical motion improvements

Date: 2026-12-06. The complete six-video demonstration set and eight actual screenshots are ready for human visual review. No next major phase is advanced. Every motion is labelled **TECHNICAL MOTION TEST — NOT BSL**.

## Implemented

The previous Quaternius superhero was inspected, not assumed corrupt. Its clothing/proportions, rest-relative extended-arm targets, shared finger axes and broad camera were the main observed issues. The replacement is a generic MakeHuman/MPFB adult in actual fitted long-sleeved clothing, with natural proportions and a plain navy material. Official core/system CC0 asset evidence is separate from GPL addon software; MB-Lab's generated-model AGPL terms were reviewed separately and it was not selected.

The new asset has 53 actual bones, 42 required mappings, 30 finger joints and six authored face targets. Rest-local/global transforms, coordinate units, quaternion conventions and anatomical chains are exported and checked. Actual bone-length IK, elbow/wrist limits, corrected finger hinge axes, separate phalange bounds, thumb opposition, eased transitions and a common relaxed neutral are implemented. Eighteen original synthetic calibration fixtures include the required fourteen independent cases. Conservative collision proxies and real per-frame camera projections are reported; no exact collision-free signing claim is made.

The Avatar Studio loads real GLBs and exposes avatar selection, fullscreen, waist/full framing, front preset, camera yaw/framing, light/background/scale, skeleton overlay, actual bone rotations/positions, finger/face overrides, slow playback, source-FPS frame stepping and actual duration. The comparison shows original normalised targets, the actual skeleton, the animated avatar and an actual offline video. Missing/unrendered outputs remain explicit. Browser WebGL interaction was not visually verified because browser access was unavailable; component wiring is tested separately from actual offline rendering.

The existing composer supports left/right/side layouts, independent content scaling, caption-safe positioning and explicit protected slide rectangles. The professional portrait crop removes only verified transparent margins, making hands/face larger. Invalid overlaps and oversized windows fail. Visual-review encoding is x264 fast/CRF20; original draft defaults remain available. Standard H.264/AAC is retained.

## Actual evidence

- Baseline before changes: 140 Python and 21 frontend tests passed.
- Real PostgreSQL/pgvector, Redis, Celery and Channels round-trip, migrations, health APIs and API documentation passed. Actual avatar GLB/MP4 ranges returned 206, measured JSON returned real frames, missing previews returned 404, invalid format returned 400 and anonymous mutation returned 403.
- All five avatar-only clips (5/10/10/10/30 seconds) and the one-minute lecture are complete at 1080p/24fps. Strict verification reports five clips and eight screenshots, complete=true. All eight final labelled PNGs and the collected lecture frame were opened and inspected directly. Full continuous human playback remains pending.
- Final automated checks: **200 Python tests passed in 11.67 seconds; 24 frontend tests passed**. Ruff, pip check, Django checks and TypeScript/Vite build passed. Final real HTTP checks targeted the complete immutable avatar ID 5; all five registered old/new avatar versions passed the actual file/rig verifier.
- One-minute higher-quality lecture completed through the real worker: 1920x1080, 24fps, 1440 frames, 4,197,897 bytes, 65.66 seconds including verification. Source/output audio payloads match and measured video/audio timing error is 0 ms. Its original AAC-LC stream is 48kHz mono, 60 seconds.
- All 18 final GLBs were inspected; all 30 independent finger tracks and six facial morphs vary. Twenty-nine selected source-file hashes matched. Existing idle/upper-body/face tracks were preserved within 1.79e-7 components.
- Existing two-hour output remains byte-identical: SHA256 `9db6ca9dda7a84d0ca992e49f04bf60394ca6cab3a40a31d1d7b6e49974f7e6b`, 7200 seconds, 86400 frames. No new two-hour render ran.

## Files and reproducibility

Output root: `artifacts/studio/phase31/`. The five short files are `clips/{idle,upper-body,hands,face,combined}/avatar.mp4`; transparent intermediates and actual frames stay beside them. `lecture/combined.mp4` is the one-minute own synthetic fixture. See README's Phase 3.1 commands for exact downloads, isolated toolchain build, render, registration, queueing and verification. Human signing datasets remain blocked; no participant motion, ASL substitute, model download or BSL translation engine is introduced.

Reports: [asset comparison](AVATAR_ASSET_COMPARISON.md), [licences](AVATAR_LICENCE_REPORT.md), [rig validation](RIG_VALIDATION_REPORT.md), [motion diagnostics](MOTION_DIAGNOSTICS.md), [measured quality](MOTION_QUALITY_REPORT.md), [development status](DEVELOPMENT_STATUS.md).

## Review gate

Open [the actual local review gallery](artifacts/studio/phase31/review.html), [the one-minute lecture](artifacts/studio/phase31/lecture/combined.mp4) and [the measured quality report](MOTION_QUALITY_REPORT.md). Complete asset ID 5 is registered as immutable version `cf1de2514fad33e3f0991840619b6e54ddab434c5fb23b074c7a08b305a2c160`. Human visual acceptance remains required. Exact thumb contact, cloth deformation, finger/palm contact and linguistic signing quality are outside the guarantees of bounded synthetic calibration. Browser WebGL and compatible external-player playback remain unverified. Project development services are stopped after final verification; see the shutdown receipt in `artifacts/phase31-services-stopped.json`.
