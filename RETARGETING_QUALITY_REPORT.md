# Phase 3.3 measured retargeting quality

Date: 2026-12-07. **CG control only; HandTalk and human acceptance remain pending.** The approved MakeHuman native character, geometry, clothes, textures and weights are preserved.

## Configurations and actual measurements

The baseline is Phase 3.2's confidence masking, short-gap handling, landmark One Euro filter, calibrated quaternion/IK mapping and 180-ms neutral clip envelope. The candidate adds adaptive finger-angle filtering after nonlinear angle reconstruction and preserves clip endpoint poses. Tracking-loss hold/fade/reacquisition remains independent of the endpoint choice. No threshold, bone length or source timestamp was changed.

| Measure | Baseline | Candidate (`avatar_improved`) | Holistic candidate replay |
|---|---:|---:|---:|
| Velocity warnings over 720 deg/s | 5 | 0 | 5 |
| Peak local-bone angular velocity, deg/s | 887.12 | 615.22 | 2,890.63 |
| Mean IK wrist target-fit error, mm | 0.485 | 0.692 | 3.799 |
| Maximum IK wrist target-fit error, mm | 24.671 | 26.982 | 101.258 |
| Constraint clamp actions | 56 | 66 | 171 |
| **Mean true CG wrist position error, mm** | **98.01** | **99.59** | **114.04** |
| Maximum true CG wrist position error, mm | 213.71 | 213.71 | 199.96 |
| Mean true CG finger-joint-head position error, mm | 95.75 | 97.78 | 111.75 |

True CG errors compare actual FK bone heads with recorded positions from the same native source rig, in the same armature metre coordinates, over 240 visible frames: 480 wrist and 7,200 finger-joint-head samples per configuration. Independent instrumented Blender runs reproduced all original pose quaternions exactly (maximum component difference zero). Reference data was used only for evaluation, never to drive or correct capture. Joint heads are not fingertips; fingertip error and human reconstruction accuracy remain null.

Small target-fit error means IK follows an estimated target; it does not mean that target matches the source. This experiment demonstrates that difference directly. The candidate removes the five speed warnings but slightly worsens CG spatial error and increases clamp actions. It is not accepted as a general accuracy improvement and does not replace defaults.

## Visual inspection

Actual source/target frames, baseline/candidate contact sheets, hand close-ups, detector overlays and the Holistic-driven still were opened directly. At early samples the target's hand height and arm symmetry visibly disagree with the source; finger pose discrepancies persist. The main Tasks replay has no detected face-channel expression/head tracking. Holistic supplies real face observations, but neutral-expression false activation and remaining discontinuities prevent a fidelity claim.

The final source-left/target-right framing was corrected to remove the previous nested banner and use the same aspect-preserving horizontal crop bounds, including all measured source/target hand extents. Labels remain visible. This is viewport fitting, not motion alignment or an accuracy correction. Hands/face crops derive from real rendered frames. The professional appearance is retained; cloth folds, exact contact, all-frame mesh penetration and anatomical correctness are not certified. No clothing repaint, avatar replacement, hidden collision separation or invented facial controls were applied.

## Timing, resource use and synchronisation

| Successful 240-frame CPU render | Wall seconds | Peak process-tree RSS MiB |
|---|---:|---:|
| Baseline | 842.96 | 1,019.63 |
| Candidate | 827.77 | 968.39 |

The two eight-CPU/4-GiB passes ran concurrently. These timings exclude model provisioning, inference, encoding, comparison generation and earlier pose-only solves. They are not real-time performance or a statistically established speedup. No GPU was exposed. `peak_directory_bytes` in MediaRunner receipts describes its log directory, not total output storage. Composite generation has no single process-tree timing receipt; decode/screenshot timings cover only those subprocesses.

A separate final storage snapshot measured **641,901,054 bytes** under
`artifacts/studio/phase33_handtalk/`, excluding the aggregate receipt itself. This includes
intermediate images, GLBs, observations and diagnostic replays; it is not a peak measurement.

All ten final CG MP4s passed full FFmpeg decoding and probes: 1920x1080, 24 fps, 240 frames, ten seconds, zero start-time/duration difference from the CG source. Raw PTS remain stored; integer SDK timestamps have their recorded rounding error. Matching duration/start is container timing evidence, not measured perceptual motion synchronisation or human fidelity. This silent CG control does not evaluate source audio handling. No HandTalk timing comparison exists.

Receipts: `authorised_control/ablation-results.json`, `cg-reference-accuracy.json`, `warning-analysis.json`, `provider-comparison.json`, `provider-performance.json` and `video-verification.json` under `artifacts/studio/phase33_handtalk/`. The aggregate benchmark and preservation receipts accompany them. Human visual review and a separately permitted source experiment remain the next gates; no next phase is started.

The [aggregate benchmark](artifacts/studio/phase33_handtalk/benchmark-results.json) records all
ten video hashes, seventy-seven image hashes, measured runs, tests and stopped services.
Sixteen prior native/video files, including all eight Phase 3.2 videos and the existing two-hour
output, were rehashed unchanged. The supplied HandTalk file is also unchanged.
