# Phase 3.3 local pose provider comparison

Date: 2026-12-07. **The HandTalk source is blocked.** All measurements here use the exact existing ten-second authorised project CG clip, 240 detector samples. No human or stylised HandTalk accuracy was measured.

## Providers actually executed

The baseline uses the existing MediaPipe 1.3.0 separate Pose/Hand/Face Tasks. The alternate uses the same installed SDK's Holistic graph, with the [officially linked bundle](https://developers.google.com/edge/mediapipe/solutions/vision/holistic_landmarker) and its [model-specific Apache-2.0 card](https://huggingface.co/litert-community/MediaPipe-HolisticLandmarker/blob/4f2fac960e1bbb53343073a56ff524a1cfcc177e/README.md). Revision `4f2fac960e1bbb53343073a56ff524a1cfcc177e`, 13,683,609 bytes, SHA-256 `e2dab61191e2dcd0a15f943d8e3ed1dce13c82dfa597b9dd39f562975a50c3f8`. Pinned evidence is in `provenance/phase33-models.json`; downloaded weights/cards stay ignored.

Holistic is another graph in the MediaPipe family, not an independent model-family benchmark. Its model card describes pose-guided hand ROI refinement and a compact face model. Actual topology was validated as 33 body, 21 points per hand and 478 face points. Separate origins and unavailable per-landmark confidences remain explicit.

RTMPose WholeBody remains an investigated alternative, not an executed comparator. The [official project](https://github.com/open-mmlab/mmpose/tree/main/projects/rtmpose) and [installation documentation](https://mmpose.readthedocs.io/en/latest/installation.html) describe another dependency/model stack. This phase uses the compatible already-installed Holistic graph instead of introducing untested Torch/MMCV/model-weight dependencies. No RTMPose performance or failure is fabricated.

## Measured availability and CG reference error

| Measure | Separate Tasks | Holistic |
|---|---:|---:|
| Body points observed / possible | 7,920 / 7,920 | 7,920 / 7,920 |
| Left-hand points observed / possible | 4,935 / 5,040 | 5,019 / 5,040 |
| Right-hand points observed / possible | 4,872 / 5,040 | 4,746 / 5,040 |
| Face points observed / possible | 0 / 114,720 | 114,720 / 114,720 |
| Missing body / left / right / face frames | 0 / 5 / 8 / 240 | 0 / 1 / 14 / 0 |
| Shoulder-span coefficient of variation | 0.03057 | 0.02562 |
| CG body-wrist projection error, mean / maximum px | 16.25 / 38.14 | 17.20 / 36.09 |
| CG left hand-wrist projection error, mean / maximum px | 10.18 / 46.22 | 10.04 / 21.97 |
| CG right hand-wrist projection error, mean / maximum px | 10.99 / 45.18 | 11.44 / 43.43 |
| Possible temporal identity-swap flags | 7 | 0 |

Projection errors use known wrist projections from the exact CG render at 1920x1080. Coverage is availability of detector estimates, including uncertain estimates, not accuracy. Temporal identity flags are suspicions, not confirmed swaps. Missing channels do not prove an occlusion cause. Body/hand image positions can look reasonable while monocular world coordinates are wrong.

Actual overlays at 0.542 seconds were inspected: Holistic places facial points on the CG face and supplies both hands at that sample; the separate Tasks lose one hand. This sample does not establish sequence-wide accuracy. Holistic's downstream replay has five speed warnings, peak 2,890.63 deg/s and mean true CG wrist error 114.04 mm, compared with 99.59 mm for the experimental separate-Tasks replay. Its facial controls also show nonzero activation on a neutral-expression reference.

Sequential CPU process measurements are **31.84 seconds / 414.02 MiB peak RSS / 7.54 samples per second** for separate Tasks, and **21.97 seconds / 438.69 MiB / 10.93 samples per second** for Holistic. Both repeats matched the evaluated observations exactly. Receipts are in `artifacts/studio/phase33_handtalk/authorised_control/provider-performance.json`. Both used the same image, eight-CPU/4-GiB limits, input and CPU delegate. Timings include model load and JSON writes; caches and unrelated host load are uncontrolled. Neither processes the 24-fps control in real time on this CPU. Initial passes made during rendering are not used as a fair speed ranking.

## Selection

Retain the existing default provider. Holistic is a useful research candidate for face/left-hand availability, with weaker right-hand availability and worse measured 3D replay in this control. There is no universal winner or cleared HandTalk evaluation. More landmarks do not by themselves justify promotion. Candidate code remains local research under `research/phase33/`, outside the production provider allowlist; core web dependencies are unchanged.
