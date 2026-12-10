# Phase 3.2 measured motion benchmark

Date: 2026-12-07. **Human-motion acceptance is pending an authorised recording.** The user confirmed no permitted human input is currently available. Results below separate actual infrastructure/model execution, synthetic retargeting and linguistic readiness.

## Reproducible checks

```powershell
.venv/Scripts/python.exe -m pytest --junitxml=artifacts/phase32-python.xml
.venv/Scripts/ruff.exe check .
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test
.venv/Scripts/python.exe backend/manage.py makemigrations --check --dry-run --settings=config.settings_test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
Get-Content scripts/smoke_stack.py -Raw | docker compose exec -T backend python -
Get-Content scripts/smoke_phase32.py -Raw | docker compose --profile capture exec -T backend python -
```

The last script uses only an original constant-pixel fixture, a named private test owner and permissions restricted to that exact generated file. It deactivates the fixture account and revokes fixture permissions afterward; it grants no right to human media. Unit fixtures/mocked workers are not counted as real infrastructure/model evidence.

## Actual capture execution

- The 48-sample blank SDK probe executed all three real CPU models and observed zero people/landmarks. The SDK exposes HolisticLandmarker; the selected implementation uses separate Tasks.
- The 240-sample licensed CG probe observed body and hand points but no face. Measured counts and CG-only wrist projection errors are in HAND_TRACKING_REPORT.md and `cg-probe/result.json`.
- The actual PostgreSQL/HTTP/Celery test passed upload 201, queue 202, real local inference and `needs_review` without invented animation. Disallowed export, live revocation and anonymous access each returned 403. `http-integration.json` binds the test to its generated source hash.
- PostgreSQL/pgvector 0.8.2, database migrations, Redis, an actual diagnostic Celery result and Channels Redis round-trip passed. OpenAPI documents 26 actual routed paths. The real PostgreSQL-only nullable-join lock failure was corrected and the full capture integration repeated successfully.

## Synthetic calibration and visual evidence

The repeatable original thirty-second fixture covers rest, both arms, independent arms, open/close, individual fingers, thumb opposition, wrist rotation, contact, near-face, head/face and continuous upper-body motion. Raw/filtered inputs, actual GLBs and Blender measurements are in `artifacts/studio/phase32/calibration/`. Start at the [local gallery](artifacts/studio/phase32/review.html). **All eight final H.264/yuv420p videos passed complete FFmpeg decoding and SHA-256 verification.** Each has 720 actual frames, 1920x1080 resolution, 24 fps and 30.000 seconds duration.

| File under `calibration/` | Bytes | Scope |
|---|---:|---|
| `raw/avatar.mp4` | 1,697,875 | Raw synthetic constraints, combined eleven-case exercise |
| `filtered/avatar.mp4` | 1,706,974 | Filtered synthetic constraints, combined eleven-case exercise |
| `overlay.mp4` | 937,823 | Labelled synthetic landmarks; no human original available |
| `skeleton.mp4` | 935,801 | Extracted analytical skeleton view, same synthetic fixture |
| `comparison.mp4` | 1,969,100 | Synthetic landmark source beside rendered avatar |
| `smoothing.mp4` | 2,943,781 | Raw versus filtered actual avatar frames |
| `hands.mp4` | 5,111,963 | Hand/finger crop from actual avatar frames |
| `face.mp4` | 2,955,495 | Face crop, generated coefficients only |

All six final comparison PNGs were directly inspected and hash-verified. The approved clothing, skin, hair and face appearance are retained. The hand view shows both palms and thumb articulation, but does not establish exact fingertip contact. The face frame at 25.917 seconds shows the generated expression controls; it is not detector evidence. Direct inspection caught a duplicated clipped banner in the two panel comparisons; those composites were corrected and all eight final videos decoded again. The source/result and raw/filtered panel labels are readable. Landmark overlay/skeleton views are explicitly synthetic: an original-human overlay and original-human/avatar comparison remain unavailable.

## Measured rendering and motion results

| Successful Blender pass | Wall seconds | Process-tree peak RSS MiB |
|---|---:|---:|
| Raw, 720 frames | 2,567.01 | 1,131.15 |
| Filtered, 720 frames | 2,566.86 | 1,121.39 |

These two CPU-only passes ran concurrently, each limited to eight CPUs/4 GiB. Times exclude setup, discarded experiments, encoding and composite generation; they are not real-time capture figures. GPU utilisation is null because no GPU was exposed. Composite generation has no single aggregate timing because two composites were regenerated separately. `peak_directory_bytes` in the render receipts measures the log directory only. A separate final storage snapshot measured **1,500,485,450 bytes** under `artifacts/studio/phase32/`, excluding the aggregate receipt itself; it includes retained intermediate frames and is not a peak-storage measurement.

| Actual renderer measurement | Synthetic raw | Synthetic filtered | CG detector raw | CG detector filtered |
|---|---:|---:|---:|---:|
| Maximum quaternion angular velocity, deg/s | 685.05 | 655.48 | 1,477.44 | 887.12 |
| Maximum scalar speed-change proxy, deg/s² | 9,203.96 | 9,203.96 | 35,458.45 | 20,718.19 |
| Mean wrist target-fit error, mm | 0.446 | 0.454 | 1.139 | 0.485 |
| Maximum wrist target-fit error, mm | 34.006 | 34.614 | 38.410 | 24.671 |
| Joint-limit clamp actions | 693 | 689 | 69 | 56 |
| Angular-speed warnings, threshold 720 deg/s | 0 | 0 | 24 | 5 |

The CG columns use actual model observations from the existing licensed ten-second project avatar video, followed by filters, constraints and real Blender GLB export. They contain no human subject. Smoothing does not improve every measure: synthetic wrist target fit is slightly worse, and five CG speed warnings remain. Constraint actions are counted adjustments, not proof of anatomically correct movement. Rapid motion, loss/reacquisition, hand contact and shirt deformation still need review. Current dropout handling was checked against the complete-input render: all 721 pose keys in each branch matched exactly, maximum quaternion-component difference zero. That parity check does not test human tracking losses.

Technical measures include observation coverage, missing frames, potential identity mismatches, bone-length variability, source contact/intersection proxies, target-fit wrist error, constraint actions, quaternion angular velocity and scalar speed-change proxies. Actual fingertip reconstruction accuracy and human motion accuracy remain **null** without independent ground truth. An output-frame interval is not presented as a measured synchronisation error. Synthetic reference errors and detection coverage do not imply a BSL accuracy percentage.

## Final checks and receipts

**246 Python tests and 27 frontend tests passed, with zero failures.** Ruff, pip dependency consistency, Django system checks, migration drift checks and TypeScript/Vite build passed. The shared avatar bundle produces a non-failing size warning (634.87 kB). Actual rebuilt services passed PostgreSQL migrations, Redis, Celery task/result, Channels and HTTP integration. All 21 tested uncleared human-motion uses stayed denied; the SignVerse catalogue contains 1,026 metadata references and zero downloaded motion files.

Machine-readable evidence: [aggregate benchmark](artifacts/studio/phase32/benchmark-results.json), [video/hash/decode receipt](artifacts/studio/phase32/calibration/video-verification.json), [regression results](artifacts/studio/phase32/regression-results.json), [HTTP/model integration](artifacts/studio/phase32/http-integration.json), [preserved source/output hashes](artifacts/studio/phase32/preserved-source-and-outputs.json), and [stopped services](artifacts/phase32-services-stopped.json). Detailed test receipts are `artifacts/phase32-python.xml` and `artifacts/phase32-frontend.json`.

All eight project services are stopped and no project container remains running. Volumes were preserved and unrelated services were untouched. During the explicit Compose stop, Celery workers exited 137 and the frontend 143; Docker inspection recorded `OOMKilled=false` for every service. The static gallery and files remain available without starting the stack.

## Clothing and source preservation

The actual casualsuit shirt has **8,426 vertices and 22 vertex groups, with zero unweighted vertices**. Weight sums range from 0.9977801 to 1.0169810; its source armature uses linear deformation with preserve-volume disabled. Those structural observations do not prove that individual vertex weights or cloth/body contacts are visually correct. No automatic weight repaint, mesh replacement or unsupported cloth simulation was applied. Arm/shoulder constraints and calibrated transforms address motion-driven deformation; residual shirt folds/penetration require direct review, especially on future human inputs.

Actual external skin/eye/hair/brow/teeth texture paths were inspected and all resolved once the original assets were mounted read-only. The approved native character hash is enforced. Prior Phase 3.1 outputs and the previous two-hour output are retained; no new two-hour render is performed.

## Limits and current gate

No human capture, human side-by-side fidelity, human facial expression, contact-accurate fingers, BSL translation or production approval is claimed. Browser access was attempted, but the browser access host was unavailable; no unrelated private browser window was inspected. React/actual Three.js tests and real HTTP checks are distinct from visual WebGL validation. All final files remain for human review. No next major phase is started.
