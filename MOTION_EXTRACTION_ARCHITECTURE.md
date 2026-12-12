# Independent motion extraction — Phase 5.3.2

Three explicit modes share the existing capture backend and authorisation records. The
existing REST/Celery capture workflow remains **avatar** mode. A new trusted operator CLI
uses existing `LectureAuthorisation` records directly for dataset work; it needs no
`CaptureSession`, avatar FK or new database model/migration. No frontend change.

| Mode | Operations | Required media decisions |
| --- | --- | --- |
| `extract` | Native MP4/WebM decode, pinned CPU Tasks, masks, raw/processed observations | `local_storage`, `research`, `participant_privacy_likeness`, `motion_extraction`, `generated_derivative_assets` |
| `visualise` | Extraction plus private original-frame overlays and skeletons | All extraction requirements plus `motion_visualisation` |
| `avatar` | Existing MakeHuman constraints, GLB generation and rendering | Extraction requirements plus `motion_visualisation`, `motion_retargeting`, and independently checked avatar rights |

No mode automatically requires media training, commercial-distribution or production
permission for private technical work. No permission is granted by choosing a mode.
Unknown/missing/unevidenced decisions, wrong owner/hash, unaccepted terms or an invalid
privacy evidence domain still deny the operation. File-specific source and avatar gates
remain separate. The previous Phase 5.3.1 coupling report is historical; `mode="extract"`
now returns before all avatar asset, retargeting and Blender code.

```mermaid
flowchart LR
  S[Immutable local source + existing exact-file grant] --> G[Live owner, hash and scoped permission checks]
  G --> A[extract: detector, raw, processed, measurements]
  G --> B[visualise: extraction plus overlay and skeleton]
  G --> C[avatar: existing asset and retarget workflow]
```

## Implementation and output contracts

- `capture/rights.py`: scoped checks, including export checks; default `avatar` preserves
  existing callers. `modes.py` rejects unknown modes.
- `capture/pipeline.py`: early independent-mode dispatch. `independent.py` loads no avatar
  assets or retarget module. `source.py` validates local native containers, size, dimensions
  and duration; FFmpeg/FFprobe protocols are restricted to local file/pipe.
- `capture/observations.py`: explicit missing masks, coverage, interruptions and timestamp/
  coordinate-change proxies. Missing confidence remains unavailable; no anatomical accuracy.
- `capture/batch.py` and `manage.py extract_motion`: guarded one-file/small-batch operation,
  private attempts, progress, deduplication, resume and live output verification.
- `research/phase32/visualise_motion.py`: independent overlays/skeletons; no avatar assets,
  Blender or GLB. A separate caption strip preserves the entire source image/face area.

Each new attempt retains `detector.json` unchanged from actual inference, `raw.json` with
observation masks, `processed.json`, `diagnostics.json`, `benchmark.json`, output hashes and
input provenance. Visual mode adds `overlay.mp4`, `skeleton.mp4` and `preview-timing.json`.
Internal analytical fixtures are explicitly `synthetic_test`, have no detector file or
inference measurement, and are never an inference fallback or CLI input format.

The existing numeric `local-capture/1` contract is reused. Its legacy label mentions
retargeting; independent raw/processed documents additionally state `processing_mode` and
`avatar_generated=false`. This schema label does not imply that retargeting occurred.
Original detector observations stay separate from filtering. `missing_masks` preserve raw
observation missingness; `value_missing_masks` describe available processed values.
Independent defaults disable gap interpolation. Any explicitly requested processed estimate
retains the original masks and existing per-frame interpolation annotations.

## Native timestamps and limits

WebM inputs need no MP4 conversion in `extract`/`visualise`. The provider retains every
accepted source frame's original PTS, source frame index and complete PTS list. `time_ms`
keeps source-relative timing; integer `detector_time_ms` is only the MediaPipe API clock,
with quantisation error recorded separately. The old silent 33-ms frame skipping is removed.
Unsupported/non-increasing/colliding detector timestamps fail instead of being silently
resampled. Raw/processed source clocks are unchanged. Preview encoding is VFR with a 1-ms
image timebase, checked against actual source timestamps in the smoke run.

Bounds: local MP4/WebM only, existing capture upload byte limit (128 MiB by default), one
video stream, <=3840x2160, <=60 seconds and 2-1801 native frames. Higher native frame counts
are rejected, not truncated. Avatar mode retains its existing MP4 validation and renderer;
`render=False` in that legacy mode still creates GLBs and is not extraction-only mode.

## Operator batch interface

After genuine scoped permission review, use the existing `import_permission_review` and
`review_capture` commands. For native WebM, bind the exact original WebM SHA-256; no MP4
derivative/hash is needed. Nothing in the new command imports permission decisions.

Put a byte-identical, hash-verified private input copy or read-only bind under `STUDIO_ROOT`.
Preserve the immutable dataset original. The source-only JSON format is:

```json
{
  "batch_id": "reviewed-pilot",
  "items": [
    {
      "sample_id": "reviewed-source-1",
      "source_path": "private/phase532/inputs/source.webm",
      "source_sha256": "REPLACE_WITH_ACTUAL_REVIEWED_SHA256"
    }
  ]
}
```

One item is a one-file run; maximum 100 items. Inline rights, URLs and extra manifest fields
are rejected. All source paths must resolve inside private studio storage. Output attempts
cannot overlap inputs or escape their private batch. A reused batch ID cannot change owner.

With existing services available after authorisation, actual Windows command syntax is:

```powershell
$env:DOCKER_HOST = 'npipe:////./pipe/dockerDesktopLinuxEngine'
$env:DOCKER_CONFIG = Join-Path $PWD '.docker-local'
$phase532Compose = 'C:\Program Files\Docker\cli-plugins\docker-compose.exe'
& $phase532Compose exec -T backend python manage.py import_permission_review /data/translation/phase532/private/approvals/commons-37636790-media.review.json --attest-authorised-review
& $phase532Compose exec -T backend python manage.py review_capture /data/translation/phase532/private/approvals/commons-37636790-capture.review.json
& $phase532Compose exec -T capture_worker python manage.py extract_motion /data/studio/private/phase532/batch.json --owner EXISTING_REVIEWED_OWNER --mode extract
```

The first two commands require completed evidence-supported reviews; templates are not
approvals. Repeat per approved file. Backend mounts translation artifacts at `/data/translation`;
the capture worker mounts studio storage at `/data/studio`. Copy the completed source-only
batch JSON there before invoking the third command. Use `--mode visualise` only with its
extra permission; use `--mode avatar --avatar-id ACTUAL_REGISTERED_ID` for separately
approved avatar reproduction. No such human-file commands ran during this phase.

The CLI is for a trusted authorised operator, not a new public API. Source grants must belong
to the existing active owner. The operator handoff and ten incomplete per-file templates are
under `artifacts/translation/phase532/`; the five-recording decision remains pending.

## Resume, failures, resource measurements and exports

State is private at `phase532/batches/<batch_id>/state.json`. Each attempt has a fresh UUID.
Fingerprints include source, owner, exact grant/review reference, mode, options, provider code/
model pins and applicable avatar identity. Resume verifies current rights/source and every
output hash before reuse. A duplicate is an alias to an existing result after its own rights
check, not another extracted recording. Failed files are isolated; later files continue and
the command exits nonzero if any fail. Output manifests publish only after final permission
and integrity checks. Revocation blocks reuse/controlled reads, without silently deleting evidence.
Completed files resume; an interrupted file reruns in a new attempt, rather than resuming
inside a detector's internal state.

There is one exclusive writer lock per batch. A crash can leave `batch.lock`; an operator
must confirm no writer remains before removing that specific stale lock. No automatic lock
stealing, output deletion or overwrite of successful attempts is implemented. Local filesystem
access remains an operator/storage-security responsibility.

`MediaRunner` rechecks rights during child processes. Its CPU/RSS samples are taken every
200 ms; reported peak RSS is sampled, not a guaranteed hardware maximum. Inference timing
includes model startup. CPU percentage is relative to one CPU core and may exceed 100%.
FPS, coverage, confidence availability, missingness, interruptions, coordinate-change proxies,
source intervals and output bytes are retained; coverage is not anatomical accuracy.

Private file creation/inline viewing is distinct from export. The guarded `output_path`
helper rechecks live permission and hashes. Motion JSON downloads require
`motion_data_redistribution`; visual-mode skeleton download additionally requires visualisation,
and overlay download also requires `original_video_redistribution`. No avatar permission is
substituted for those visual-mode checks. The existing avatar API/export checks remain intact.
No public/learner distribution or model-training path was added.

## Verification boundary

### Phase 5.4 optional normalisation

`extract_motion ... --mode extract --normalise` adds a reduced-geometry observation document
and measured normalisation benchmark while retaining detector/raw/processed JSON. Use
`--mode visualise --normalise` for the additionally approved canonical skeleton and four-panel
original/overlay/raw/canonical comparison. Existing defaults and avatar mode are unchanged;
`--normalise` with avatar mode is rejected. Its private batch namespace is `phase54/batches/`.
The source-only manifest and existing exact-file review commands remain mandatory. No
approval is implied by this flag. Normalisation is within the scoped extraction/derivative/
privacy review; images additionally require visualisation. Controlled reads, downloads,
resume, code fingerprints and revocation checks include the new outputs. Comparisons include
source frames, so their export needs original-video and motion redistribution permission.

Canonical shoulder/torso/hip/limb/finger lengths are fixed engineering constants. A constant
clip scale removes absolute body size; relative body movement, observed torso/head rotations,
hand segment directions, palm axes, wrist signing targets, image-plane head/hand references,
available facial coefficients and source clocks remain explicit. Distinct body/hand world
origins and 2-D coordinates are never merged as a calibrated 3-D scene. Camera-world arms
use two-bone IK for attainable wrist targets; unreachable/degenerate chains remain missing,
with original relative signing targets retained. No silent target clamping/interpolation.
Segment quaternions encode observed direction, not unobservable axial twist.

The normalised file omits the source face mesh and face-matrix translation, retaining
expression coefficients and rotation. It does not contain source bone measurements. This
reduces source geometry; **it does not guarantee anonymisation**. Facial coefficients and
motion can remain identifying. Changing proportions can change elbow placement, contacts
and fingertip relationships; available expression coefficients do not prove preservation of
all BSL non-manual distinctions. Canonical fitting errors and timing invariants are technical
measurements, not human reconstruction or linguistic accuracy. Required qualified review
and access/retention conditions remain independent. Human pilot acceptance is pending.

Focused tests cover independent-mode denials, no avatar dependency, old avatar gates,
privacy/terms/owner/hash checks, cache invalidation, revocation, resume, duplicates and CLI.
Actual offline CPU integration runs are under `artifacts/translation/phase532/runtime-verified/`:
original synthetic non-uniform timecode video, ephemeral in-memory test database, no human
media/credentials/avatar mounts, `--network none`, existing image/models only. A separate
original mathematical fixture tests positive drawing; it is not detector output or BSL.
No full legacy avatar render or human-motion acceptance is claimed from these tests.
To reproduce with the existing Docker engine/image/models, run
`& .\artifacts\translation\phase532\run_runtime_smoke.ps1` from PowerShell. It creates a fresh
private output directory, disables image pulls/network, and uses only generated fixtures.
