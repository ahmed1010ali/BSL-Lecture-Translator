# Phase 3 actual video pipeline benchmarks

Measured 2026-12-06. Every case is **TEST MOTION – NOT BSL**. CPU only; GPU utilisation unavailable.

| Case | Actual duration / frames | Output | Media work seconds | Sampled CPU seconds | Peak media RSS MiB | Peak output directory MiB | Final MiB |
|---|---:|---|---:|---:|---:|---:|---:|
| A — calibrated avatar | 10s / 120 | 1280×720 / 12fps | 153.47 | 390.24 | 599.68 | 147.21 | 2.45 |
| A — 1080p avatar | 10s / 60 | 1920×1080 / 6fps | 155.00 | 417.77 | 684.59 | 167.61 | 3.56 |
| B — one minute | 60s / 720 | 1280×720 / 12fps | 8.28 | 14.58 | 159.69 | 5.93 | 3.21 |
| B — 1080p composition | 60s / 720 | 1920×1080 / 12fps | 13.93 | 27.70 | 211.81 | 11.88 | 6.18 |
| C — private HTTP five minutes | 300s / 3,600 | 1280×720 / 12fps | 37.55 | 69.97 | 162.30 | 27.44 | 14.91 |
| D — two hours | 7200s / 86,400 | 1280×720 / 12fps | 734.40 | 1510.87 | 185.67 | 629.78 | 343.47 |

## What was actually executed

A imported the audited generic CC0 glTF, solved/baked original synthetic joint animation, rendered every frame using headless CPU Blender and encoded alpha MOV plus solid MP4. PNG corner alpha=0/chest alpha=255, 10-second argb MOV, actual varying joints and full MP4 decoding were checked. The calibrated 720p asset has 40 varying joints including both elbows and all 30 finger phalanges; the earlier 1080p exercise has 39. Separate head, wrist, left-index, upper-body and face GLBs and an actual immutable-cache hit were verified.

B was generated at full one-minute duration and composited through the real Celery queue. B-1080 verified higher-resolution composition, caption burning and checkpoint reuse. C uploaded the exact original synthetic five-minute recording over actual authenticated HTTP; it exercised a file-specific internal grant, CSRF/session ownership, Celery probing, byte-range seeking, transcript mapping, anonymous 404, conflict denial, cancellation during actual processing and same-job resume. C finished in two attempts and reused the verified committed segments. It is a private fixture, not public human content.

D generated an actual 7,200-second 1280×720/12fps synthetic source in **245.53s**, 124,867,962 source bytes. The actual composite completed in **768.86s**, with 120 committed one-minute segments and **86,400 encoded frames**. Source generation plus composition took 1014.39s of measured work stages, excluding queue/setup. The final file is **360,155,314 bytes**, SHA-256 `9db6ca9dda7a84d0ca992e49f04bf60394ca6cab3a40a31d1d7b6e49974f7e6b`.

All lecture outputs passed full FFmpeg decoding, original AAC packet-payload SHA-256 equality, and independent audio start/duration comparison. Measured video drift and audio start/duration error were **0 ms** for these fixtures. Subtitle sidecars preserve original cue times; caption burning, PiP bottom-left/bottom-right and side-by-side were executed. MP4 uses H.264/yuv420p; alpha is retained separately in PNG/qtrle MOV.

## Interpretation and limits

Media work includes subprocess execution and verification; A includes Blender plus encoding, not an isolated pure-Blender timer. Cold avatar generation is reused for lecture composition. D loops the original ten-second technical exercise 720 times; it does not render two hours of unique motion, translate English or evaluate signing quality. B/D and initial 1080p cases used the earlier registered clip; C used the calibrated immutable asset. Earlier asset versions and job hashes are preserved.

CPU utilisation is sampled CPU time divided by sampled wall time (100% = one logical CPU); the worker cap is four CPUs. RSS is sampled media parent/children, not total host or Django memory. Directory storage includes retained segments and final output, excludes source lectures and shared avatar files, and is not an estimate of institution-wide storage. C checkpoint totals include committed work plus successful verification; discarded cancelled partial work and user/queue waiting are excluded. Some jobs overlapped other development work, so throughput is not a controlled performance guarantee. GPU metrics remain null.

No real human motion was downloaded, no Ollama model was available to evaluate, and no qualified BSL reference/review exists. Browser access host was unavailable; automatic review rejected inspection of an unrelated private Chrome window. No successful live-browser visual inspection is claimed. Rendered frames were inspected directly; actual HTTP tests, React tests and TypeScript build passed.

## Evidence and reproduction

Machine-readable checked values: `provenance/phase3-benchmark.json`. Private originals: `artifacts/studio/avatar/**/cache.json`, `asset-verification.json`, `benchmarks/*/generation.json`, `benchmarks/http-integration.json` and `renders/<uuid>/{checkpoint,metrics}.json`. Generated media remain ignored by Git. See README for exact commands. Re-running creates new measured jobs; queued submission alone is never treated as completed output.
