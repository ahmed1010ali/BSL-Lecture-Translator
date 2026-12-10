# Phase 3.3 hand tracking comparison

Date: 2026-12-07. The supplied HandTalk file was not used for capture. These are actual observations and renders from the authorised ten-second CG control, not a BSL handshape benchmark.

| Actual CG measure | Separate Tasks | Holistic |
|---|---:|---:|
| Left observed landmarks / possible | 4,935 / 5,040 | 5,019 / 5,040 |
| Right observed landmarks / possible | 4,872 / 5,040 | 4,746 / 5,040 |
| Missing left / right frames | 5 / 8 | 1 / 14 |
| Left wrist projection error, mean px | 10.18 | 10.04 |
| Right wrist projection error, mean px | 10.99 | 11.44 |
| Possible temporal identity flags | 7 | 0 |
| Finger-segment intersection candidates | 33 | 37 |
| Body/face proximity candidates in this control | 0 | 0 |

Possible identity/intersection/proximity flags are diagnostic proxies, not verified swaps or mesh collision counts. Zero proximity flags do not prove collision-free hands. Anatomical association, original classifier evidence and raw missingness remain recorded. Holistic uses its graph's side association; that classification is not marked verified automatically. No unknown per-landmark hand confidence is filled with a made-up score.

The CG source commands constant 0.07-radian finger flexion. The detector-derived flexion varies substantially: baseline mean absolute command deviation is **0.2670 rad**, candidate **0.2660 rad**, across 7,200 values. Their maximum deviations are 1.1856/1.1676 rad. These are command-space deviations on the known CG control, not fingertip or human accuracy. Adaptive angle filtering reduces the three distal-finger speed warnings without recovering the correct handshape. Known commands are evaluation references only and are never substituted into inferred motion.

The separate-Tasks baseline/candidate mean actual CG finger-joint-head position errors are 95.75/97.78 mm; Holistic gives 111.75 mm. These values include wrist/palm placement error and should not be described as isolated finger-angle accuracy. Finger-joint heads are not fingertips. Independent fingertip position error, skin contact, thumb-index contact fidelity and human two-hand interaction accuracy remain unmeasured.

Representative actual hand contact sheets and decoded frames were inspected. Finger curling/spreading and thumb posture visibly differ from the source, and one early target hand is too low. The new candidate therefore remains experimental even with zero angular-speed warnings. Existing individual phalange axes/limits, thumb approximation and palm reconstruction are retained. Partial occlusion and degenerate/persistently inaccurate hand geometry remain failure cases. No automatic collision push-out removes potentially intentional contact.

See [provider comparison](POSE_PROVIDER_COMPARISON.md), [retargeting quality](RETARGETING_QUALITY_REPORT.md) and the [private gallery](artifacts/studio/phase33_handtalk/review.html). There is no signing vocabulary import, training dataset, source-video publication, ASL substitution or linguistic approval.
