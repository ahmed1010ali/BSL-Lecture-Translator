# Phase 3.3 analysis of the five velocity warnings

Date: 2026-12-07. The actual Phase 3.2 CG observations were reproduced exactly. All counts below use the unchanged **720 deg/s** local-bone warning threshold. Quaternion signs and norms are handled explicitly; the small numerical difference from the earlier unnormalised-dot metric does not change its five events.

| Bone | Interval, ms | Baseline speed, deg/s | Observed evidence |
|---|---|---:|---|
| `pinky_03_r` | 375.000–416.667 | 866.65 | Estimated distal flexion changes 0.531 to 1.166 rad near a subsequent hand detection loss |
| `middle_03_l` | 500.000–541.667 | 887.12 | Estimated distal flexion changes 0.899 to 0.249 rad; distal segment estimate also shortens |
| `ring_03_r` | 9,583.333–9,625.000 | 814.86 | Estimated distal flexion changes 0.197 to 0.794 rad |
| `lowerarm_l` | 9,833.333–9,875.000 | 733.85 | Artificial endpoint envelope falls from about 0.985 toward 0.777 while solving IK |
| `lowerarm_r` | 9,875.000–9,916.667 | 772.90 | Envelope falls toward about 0.442, combined with hand reacquisition |

The source's actual recorded finger commands remain 0.07 rad throughout, so the three distal bursts are not intentional finger articulation in this control. Landmark/segment changes and nonlinear angle reconstruction amplify estimator noise. Confidence remains unknown where the SDK supplies none; no certainty about the physical occlusion cause is invented. The two forearm warnings coincide with the added 180-ms neutral return. Measured ablations separate that endpoint effect from the finger effect.

## Controlled ablation

| Configuration, same observations/rig | Warnings | Peak deg/s | Mean target-fit wrist error, mm |
|---|---:|---:|---:|
| Existing baseline | 5 | 887.12 | 0.485 |
| Preserve actual clip endpoint poses only | 3 | 887.12 | 0.692 |
| Adaptive finger-angle filter only | 2 | 772.90 | 0.485 |
| Both candidate changes | 0 | 615.22 | 0.692 |

The optional `boundary_mode=preserve` removes the added clip envelope while retaining tracking-loss transitions and source duration. It preserves the last observed pose over the final packet interval instead of inventing a new observation. The optional `joint_filter=one_euro` filters derived flexion in radians (6 Hz minimum cutoff, beta 0.2), after angle reconstruction. It retains timestamps, skips missing observations, holds the last conditioned pose during loss and has no hard velocity cap. It can still delay or distort meaningful finger changes and requires source review.

The angle filter consumes available derived constraints, which may include the upstream filter's
explicitly annotated short-gap interpolation. It does not turn those points into raw detector
observations. Missing-hand holds do not update its filter state. Raw/filtered observation files
retain the distinction for review.

The default remains `boundary_mode=neutral`, `joint_filter=none`; no existing UI or job is silently switched to the candidate. No warning threshold was raised, event deleted, bone stretched or ground-truth pose substituted. The remaining maximum speed is 615.22 deg/s, not zero motion. Scalar speed-change values are proxies, not vector acceleration or linguistic smoothness scores.

## What this does not resolve

True same-native CG wrist position error changes from 98.01 to 99.59 mm, and mean finger command deviation barely changes (0.2670 to 0.2660 rad). Zero warnings therefore does not establish accurate handshape or natural motion. Holistic replay has five separate warnings with peak 2,890.63 deg/s; it is not promoted on the basis of face coverage. Unknown HandTalk rights still block source processing, and human/BSL acceptance remains pending.

Per-event quaternions, nearby constraint samples, tracking flags, immutable-source equality and command-space errors are in `artifacts/studio/phase33_handtalk/authorised_control/warning-analysis.json`; complete configuration measures are in `ablation-results.json`.
