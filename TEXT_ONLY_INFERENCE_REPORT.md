# Text-only inference investigation - Phase 4.2

**Actual checkpoint loads: 0. Actual model generations: 0. Five requested sentences: blocked
before inference.** See `artifacts/translation/phase42/five-sentence-preflight.json`.
No synthetic movement was inserted into a sampler or passed off as a model output.

## What the released sampler actually does

`sample.py` creates the model (including its text encoder), loads the entire state dict strictly
on CPU, moves the model to the selected device, then loads an evaluation LMDB. It reads evaluation
batches into an in-memory list before sampling. Defaults are not a minimal arbitrary-text API:
batch sizes are large, the dataset defaults to CSL-Daily and records contain motion, segment tags,
translation and an unspecified language string.

The loader derives valid length from `len(segment)`, repeats the final feature to pad short
records and truncates long records to the configured canvas (304 frames by default). It builds
a valid-length mask and keyframe list from segment annotations. The observation tensor is the
loaded motion; the initial noise has its shape. Default keyframe masking therefore conditions
on reference signing anchors. A subtitle duration or LMDB reference length is not an independently
predicted natural signing duration.

`eval.keyframes_mask_all=True` replaces the observation mask with all false. The inspected flow
initialisation, per-step clamping and model forward then mask out reference pose values. Text and
the length mask remain conditioning. This supports a **static-code hypothesis** for pose-free
generation, not an executed dataset-free BSL experiment. The shipped entry point still opens LMDB
and still obtains text/shape/valid lengths from its records. No independent sequence-length
predictor or learned stopping mechanism was found in the inspected code/configuration.

## Minimal future dataset-free route

After permission, verified language/encoder/checkpoint configuration and suitable hardware:

1. Replace the LMDB evaluation loader with a bounded text-request batch builder; retain exact
   text and source context. Do not manufacture a BOBSL record or a signing video identity.
2. Use the verified model language string. Require an explicitly justified canvas/valid-length
   policy and established source FPS. Mark any manual duration as a supplied constraint,
   not a learned prediction or measured natural speech-to-sign alignment.
3. Allocate a finite zero observation container solely for shape, with an all-false observation
   mask and no keyframe positions. Start from Gaussian noise. Confirm that no pose value reaches
   conditioning or clamping. A container of masked zeros is not a synthetic reference movement;
   introducing actual movement anchors would be a separate keyframe-conditioned test.
4. Sample hand/body/face one at a time with batch size one. Preserve separate-hand interleaving,
   valid lengths, exact settings, timing/provenance and all generated channels.
5. Export numeric JSON from an isolated worker. Do not load upstream pickle-based LMDB/NPY into
   Django. Check actual frames and timestamps without silently dropping or speeding signing.

No such torch worker is enabled in this phase: the permission and exact-language gates are
unresolved. The provider's blocked output reports null FPS/duration/performance and performs no
fetch, reference read, checkpoint load or fake generation. A future externally chosen length may
make generation possible but would not, by itself, establish independent natural-duration inference.

The 30-second original English VTT fixture is only a transcript-planning test. Its five cues are
preserved and grouped by existing speaker/gap logic; generated durations are null and render
eligibility is false. It is not a recorded Teams sample, not a synthetic signing demonstration
and not evidence that transcript-to-avatar compositing has succeeded.

Source: [pinned sampling implementation](https://github.com/JianHe0628/SignSparK/blob/916402d0ecd6322fb4a9e5f513229a94a57bf4b6/sample.py),
data loader, keyframe masking, flow decoder and model forward in the same audited commit.
