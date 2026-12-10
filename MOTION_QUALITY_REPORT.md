# Phase 3.1 motion quality report

Date: 2026-12-06. **The complete technical demonstration set is available for human visual review.** This is synthetic calibration, not British Sign Language, a validated translation system or production approval. No next major phase has begun.

## Actual outputs

Open [the local review gallery](artifacts/studio/phase31/review.html). All videos below are actual 1920x1080, 24fps H.264 renders. The five avatar clips retain separate transparent qtrle/ARGB intermediates. The strict verifier reports `complete: true`, five clips and eight screenshots in [benchmark-results.json](artifacts/studio/phase31/benchmark-results.json).

| Test | Output | Duration / frames | MP4 bytes | Successful render wall time |
|---|---|---|---|---|
| A: neutral idle | [idle](artifacts/studio/phase31/clips/idle/avatar.mp4) | 5 s / 120 | 150,401 | 488.62 s |
| B: upper body | [upper-body](artifacts/studio/phase31/clips/upper-body/avatar.mp4) | 10 s / 240 | 911,176 | 952.83 s |
| C: hands and fingers | [hands](artifacts/studio/phase31/clips/hands/avatar.mp4) | 10 s / 240 | 552,983 | 795.83 s |
| D: face | [face](artifacts/studio/phase31/clips/face/avatar.mp4) | 10 s / 240 | 261,640 | 967.47 s |
| E: combined | [combined](artifacts/studio/phase31/clips/combined/avatar.mp4) | 30 s / 720 | 2,317,669 | 2,208.54 s |
| F: own synthetic lecture | [lecture](artifacts/studio/phase31/lecture/combined.mp4) | 60 s / 1,440 | 4,197,897 | 65.66 s end to end; cached avatar composition |

A-E times measure successful final Blender passes, excluding discarded experiments and separate encoding/verification. Some passes ran alongside other work. CPU Cycles used eight samples and denoising; no GPU was exposed. Peak measured render-process RSS ranged from approximately 960 to 1,128 MiB. These timings do not establish real-time avatar generation. F reused the rendered ten-second upper-body exercise six times; it is not sixty seconds of unique animation or translation.

Each short MP4 passed full FFmpeg decode at encoding. The final strict pass bound source, motion report, GLB, alpha and preview hashes; measured timing, resolution and frame count; fully decoded alpha intermediates; and measured alpha 0 at the corner and 255 at the chest. All five report zero tested wrists/fingertips outside the calibrated camera safety rectangle. All 18 actual GLBs were inspected independently: 53 skin joints, 42 required rig mappings, 30 varying individual-finger tracks and six varying facial morph tracks. See [glb-verification.json](artifacts/studio/phase31/glb-verification.json) and [rig report](RIG_VALIDATION_REPORT.md).

The complete registered avatar is ID 5, version `cf1de2514fad33e3f0991840619b6e54ddab434c5fb23b074c7a08b305a2c160`. Its 18 exercises and five offline previews are immutable snapshots. F retains its earlier registered ID 4 lineage; upper-body tracks were compared with the final calibration, with maximum component difference 1.7881393432617188e-7. The later corrections affect the separate hand/combined exercises. No completed render was silently rebound to a different asset.

## Direct visual inspection

The eight final labelled PNGs were opened and inspected directly, in addition to intermediate diagnostic stills and the actual collected lecture frame. They were extracted from completed MP4s, not generated illustrations. Full browser playback and continuous human review of every frame have not been performed.

| Screenshot | Observation |
|---|---|
| [Neutral](artifacts/studio/phase31/screenshots/neutral.png) | Relaxed shoulders, hands down, visible fingertips; no unexplained playback T-pose in the sampled frame. |
| [Raised hands](artifacts/studio/phase31/screenshots/raised-hands.png) | Both hands and face visible; elbows bent, plain long sleeves; shoulder cloth deformation remains visible. |
| [Open hands](artifacts/studio/phase31/screenshots/open-hands.png) | Separate fingers and palms visible against navy clothing/background. |
| [Closed hands](artifacts/studio/phase31/screenshots/closed-hands.png) | Flexed phalanges with corrected hinge directions; this is a bounded closure exercise, not a certified contact-accurate fist. |
| [Independent fingers](artifacts/studio/phase31/screenshots/independent-fingers.png) | Ring-finger flexion is visibly distinct from neighbouring relaxed fingers. |
| [Wrist rotation](artifacts/studio/phase31/screenshots/wrist-rotation.png) | Hands remain framed; orientation changes are supported by varying binary wrist tracks, rather than inferred from this one still. |
| [Facial expression](artifacts/studio/phase31/screenshots/facial-expression.png) | Smile/jaw deformation visible; six actual morph tracks vary across the facial clip. |
| [Hands near face](artifacts/studio/phase31/screenshots/both-hands-near-face.png) | Both hands remain visible beside the face; the sampled pose does not occlude it. |

The lecture frame shows separate slide/avatar panels and a reserved caption band. The exported portrait window is x=1037, y=24, width=806, height=838 at 1080p, with a 194-pixel caption band. The declared left slide region is protected. Layout controls reject rectangle overlap; no automatic slide-content recognition is claimed.

## Audio and synchronisation

FFprobe reports H.264 High/yuv420p video plus one AAC-LC, 48 kHz mono audio stream, both 60 seconds. Full FFmpeg decode passed. Original AAC packet identity was verified; maximum measured audio timing error and video timeline error were both **0 ms**. F completed through the actual Celery worker in 65.6637632 seconds, with media-process wall time 62.4709234 seconds and peak RSS 543,252,480 bytes. [Actual result and stream receipt](artifacts/studio/phase31/lecture/result.json).

Final F SHA256: `30a362cad8729348f1f468308562494d3963e89cb5b200bf3a9c4e47e9cefe1c`.

Microsoft documents that VS Code webviews do not support AAC audio: [supported media formats](https://code.visualstudio.com/api/extension-guides/webview#supported-media-formats). That preview limitation is separate from encoding integrity. Browser access was unavailable; an authorised AIMP attempt could not load the file reliably through its owned file dialog, so external-player playback and audible review remain **unverified**. Standard H.264/AAC was retained; no valid audio was removed.

## Regression and real-service verification

- Final native suite: **200 Python tests passed in 11.67 seconds; 24 frontend tests passed**. Ruff, dependency consistency, Django checks and TypeScript/Vite build passed. The 661.80 kB studio bundle produces a non-failing build size warning.
- Real PostgreSQL/pgvector 0.8.2, migration completion/no drift, Redis, Celery task/result and Channels round-trip passed after image rebuild. Unit mocks are not counted as infrastructure evidence.
- Final registered ID 5 passed real GLB/MP4 range requests (206), actual motion JSON, missing offline exercise (404), invalid format (400), anonymous write rejection (403) and frontend HTTP checks. All five registered avatars, including legacy assets, passed the actual rig/animation/alpha/MP4 verification command.
- Existing human-motion permission integration still denies all 21 tested uncleared uses. No blocked signing videos, participant motion, model weights or ASL substitute were downloaded.
- Existing two-hour output was hash-verified unchanged: `9db6ca9dda7a84d0ca992e49f04bf60394ca6cab3a40a31d1d7b6e49974f7e6b`. No new two-hour render ran.

Receipts are under `artifacts/phase31-*` and `artifacts/studio/phase31/`. Hosted CI was not triggered. Browser WebGL controls have automated component/actual Three.js mixer tests and live asset/API checks, but have not been visually exercised in a browser here.

## Remaining limits and review gate

Human visual acceptance remains pending. Review motion continuity, raised-arm shirt deformation, stylised skin/hair, thumb opposition, finger/palm contact, facial detail and readability at the intended final display size. Eight CPU samples with denoising prioritise a usable local demonstration; this is not photorealistic production rendering. The waist-focused camera includes upper hips to retain relaxed fingertips. Collision diagnostics use wrist distances/torso proxies, not full skin/cloth/mesh collision detection. Wrist calibration does not establish arbitrary human-motion retargeting quality. Only one working generic male preset is delivered; a female preset is deferred.

All calibration outputs say **TECHNICAL MOTION TEST — NOT BSL**. Visual improvement, valid rigs and passing tests do not establish linguistic accuracy. Real BSL motion, participant/source permissions, qualified BSL/Deaf review and production deployment remain separate unresolved gates.
