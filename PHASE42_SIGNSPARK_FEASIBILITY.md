# Phase 4.2 SignSparK feasibility - 2026-12-08

**NO-GO for genuine BSL generation/rendering in the current project.** Public source and metadata
were inspected; no restricted weights, LMDB, human motion, SMPL-X model or reference video was
downloaded or executed. No general-purpose LLM experiment, training or new video render was run.
The MakeHuman character, working infrastructure, dashboard and compositor remain unchanged.

## Exact inspected versions

| Item | Pinned version / evidence |
|---|---|
| [Official code](https://github.com/JianHe0628/SignSparK) | `916402d0ecd6322fb4a9e5f513229a94a57bf4b6` |
| [Checkpoint repository](https://huggingface.co/LionelLow/SignSparK) | `b907f25f9bb9f5a0adcaf131a23a155dc471d9a8` |
| [Data repository](https://huggingface.co/datasets/LionelLow/SignSparK_data) | `9fe7e04ef59204c787cd6094c747f889efff6ba0` |
| [Paper](https://arxiv.org/html/2603.10446v4) | v4, 25 June 2026, arXiv 2603.10446 |
| [Project page](https://cogvis-cvssp.github.io/papers/signspark/) | inspected 2026-12-08; claims are separate from local execution evidence |

Forty-two source/config/licence/card files were saved under ignored `references/signspark-phase42/`
and hash-verified without importing their code. `provenance/phase42-signspark.json` records exact
URLs, locally measured text-file hashes and published LFS checkpoint hashes/sizes. The LFS hashes
are metadata observations; **the checkpoint bytes were not fetched or locally verified**.

Inspected `sample.py`, `sample_all.py`, `DATA.md`, `VISUALIZATION.md`, data loader, keyframe
masking, model wrapper/large UNet, flow decoder, classifier-free wrapper, device/weight loading,
all data/config files and visualisation. The release is conditional flow matching with separate
hand/body/face large temporal UNets. A frozen multilingual text encoder supplies a 640-dimensional
conditioning vector in the default configuration. Original application code does not import any
of these upstream modules or their ML dependencies.

## Blocking findings

1. Code is Apache-2.0; weights/data have separate non-commercial research/source-dataset terms.
   Internal feasibility work for an educational business is not explicitly cleared. No permission
   was invented or inferred from local-only execution. See SIGNSPARK_LICENCE_AUDIT.md and the
   prepared, unsent SIGNSPARK_PERMISSION_ENQUIRY.md.
2. Language prefixing exists, but the exact BSL record tag and actual released-checkpoint training
   configuration are not established. The model card's BOBSL claim does not verify selectable
   text-only BSL. See BSL_LANGUAGE_CONDITIONING.md.
3. The public sampling entry point requires LMDB records and inherits their motion-derived length.
   Zero keyframe masking exposes a possible dataset-free path, but there is no verified arbitrary
   text runner or independent duration predictor in the inspected release. See TEXT_ONLY_INFERENCE_REPORT.md.
4. This GTX 660/2-GiB system cannot be assumed compatible with the shipped CUDA 12.8 stack.
   CPU fallback exists in source, but actual checkpoint/encoder load and RAM/time remain unmeasured.
5. No real output or source SMPL-X rest/bone-axis calibration is available. Mathematical conversion
   and target-name checks cannot establish accurate avatar retargeting. Facial mapping is unresolved.

## Independent implementation completed

`studio.specialised.signspark.SignSparKProvider` implements the requested call shape and
an explicit blocked result: motion, FPS, duration and model performance are null; target `bfi`
does not become a guessed model tag. No environment flag enables weights or bypasses the gate.
`ControlledExecution` supplies separately tested bounded cancellation, transient retries and
permission-rechecked in-memory caching for a future authorised numeric-JSON worker. It is not
currently wired to an inference implementation. Synthetic callback tests do not execute a model.

`smplx_adapter.py` implements row-Rot6D to proper matrix/XYZW quaternion conversion, the inspected
left-hand conjugation, retained jaw/expression data, and required source-specific calibration
before MakeHuman local rotations can be returned. Unknown/degenerate channels fail explicitly.
`synchronisation.py` reuses existing VTT parsing/grouping and detects overrun/overlap without
changing source timestamps, speeding up or truncating motion. Grouping is the existing speaker/
gap heuristic and still needs semantic review. No new public API or render scheduling path exists.

## Actual permitted results

`scripts/audit_phase42.py` executed in a separate clean Python environment with no ML packages.
All five exact requested sentences returned blocked results; these are **zero model generations**.
A project-authored 30-second English VTT fixture produced a timing plan with missing generated
durations marked unresolved. It is not a Teams recording or a signing demonstration. Native avatar
SHA and all 40 intended target bone names were verified against the existing rig document.
Calibration values remain null and `verified: false`.

The full Python suite passed **367 tests** (including 58 new mathematical/contract cases), and
31 frontend tests/build passed. See SIGNSPARK_BENCHMARK.md for actual checks and first-run test
environment errors. Genuine text-to-motion, calibrated avatar videos and lecture synchronisation
acceptance are **not achieved**. Stop here for feasibility review; no two-hour lecture was rendered.
