# Independent signing-track architecture

Phase 4.4, 2026-12-08. A common **video artifact** boundary connects delivery to a source without
requiring MediaPipe, SMPL-X, MakeHuman or a particular AI engine.

## Data and permission boundaries

- `Lecture`: existing owner/recording grant, private MP4 hash and cue records; new immutable
  original transcript path/hash/revision for uploads. Raw transcript times are never retimed.
- `SigningVideoAuthorisation`: owner plus exact file hash, source type, declared language,
  existing media licence, provenance, written evidence, reviewer/date and accepted-terms record.
  Created by an operator using `review_signing_video`, not a public permission-edit API.
- `SigningTrack`: UUID, lecture/owner/grant, immutable private source path/hash/type/provenance,
  FFprobe duration, rational FPS/timebase, dimensions, technical/linguistic/distribution statuses,
  current alignment revision, optional assigned independent reviewer and creation/update times.
- `SigningAlignment`: append-only document and SHA, incrementing revision, frozen source hashes,
  segment data, reviewer/qualification snapshot, notes/checklist and separate linguistic decision.
  A new revision resets review. Reviewed revisions cannot be overwritten through the service.
- `StudioRender`: existing ProcessingJob, lecture, config, metrics, output paths and lease; either
  AvatarAsset **or** SigningTrack plus SigningAlignment is required by a database constraint.

Every boundary checks owner/exact file/source provenance and explicit registry permissions.
Storage/research access is distinct from derivative/private composition and participant scope.
Unknown/prohibited rights deny use. Lecture and signing grants are independent. Dispatch, running
worker heartbeats, completion and protected file access recheck live permissions and bindings.
Source/transcript bytes are hashed before work and before publication; input/review/metadata/layout
changes invalidate the render. Publication to learners is not implemented; all exports are private
and the render API returns distribution_approved=false.

Technical grants match only hash-verified, project-authored secondary files in the generator
receipt. A fixture licence cannot clear a real source; known fixture hashes cannot be registered
as BSL under another licence. Technical tracks have a DB-enforced `und`, not_applicable linguistic
status and prohibited distribution status. Only staff technical review of their exact alignment
is available. Real tracks require the assigned independent, currently qualified reviewer for
alignment acceptance. Optional linguistic acceptance requires the full separate checklist; it
never grants source or learner-distribution rights. AI research previews without linguistic
acceptance retain the unvalidated-signing notice. Synthetic reviewer credentials cannot approve
ordinary real-track content.

## Alignment contract

`signing-alignment/1` has lecture_sha256, transcript_sha256, transcript_revision, signing_sha256,
revision and segments. Every segment has kind, timeline_start_ms, timeline_end_ms and cue_ids.
Signing segments additionally contain source_in_ms, source_out_ms, meaning_start_ms,
meaning_end_ms, natural_duration_ms and interpretation_offset_ms. Non-signing intervals instead
require a reason and empty cue_ids. Reviewed pauses cannot satisfy spoken-meaning coverage.

The whole lecture timeline must be covered by signing or explicit pauses, with every source cue
covered by signing meaning references. Source/meaning/timeline bounds, integer values, offsets,
order, overlap, gaps and revisions are validated. A later skipped source interval needs
source_gap_reason. Selecting an initial source in-point is explicit, not an inferred translation.
Natural duration equals source_out-source_in and timeline_end-timeline_start; offset is
timeline_start-meaning_start and must be nonnegative. No rate, repetition, silent fill or automatic
cue-duration fit is available. Human review must establish the actual semantic correspondence;
these arithmetic checks cannot do so.

For lecture time L inside a signing interval:

`secondary_time = source_in + L - timeline_start`

Chunk seeking uses this same expression at each chunk intersection. The compositor does not
restart the source from zero at each chunk. Input fingerprints include both media hashes,
transcript/alignment revisions, full manifest, technical metadata, provenance, review snapshot,
cues and layout. Content-verified atomic checkpoints and existing cancel/lease/recovery logic
are reused. A changed alignment cannot resume an earlier job or access its previous private export.

## Private API / UI

| Endpoint under `/api/studio/` | Purpose |
|---|---|
| `lectures/{lecture_id}/signing-tracks/` GET/POST | Owner list / local MP4 attachment; POST requires X-Signing-SHA256 and multipart video only. Metadata comes from the operator's grant. |
| `signing-tracks/{pk}/` GET/PATCH | Source/status/manifest; PATCH only assigns an independently qualified reviewer. |
| `signing-tracks/{pk}/alignment/` PUT | Complete new document plus expected_revision; conflicts or stale edits fail. |
| `signing-tracks/{pk}/review/` POST | Reasoned exact-revision review; fixture technical review cannot approve BSL. |
| `signing-tracks/{pk}/render/` POST | Private export with config; qualified/alignment/rights gates apply. |
| `signing-tracks/{pk}/video/` GET | Verified owner/assigned-reviewer source video, protected byte ranges. |
| Existing `renders/{pk}/control/`, `renders/{pk}/{kind}/` | Cancel/resume and verified private video/SRT access for either source branch. |

Session authentication and CSRF protect mutations. Filenames are generated UUID paths outside web
roots, not supplied filenames. Default signing upload limit is 512 MiB, configurable by
SIGNING_MAX_UPLOAD_BYTES. H.264 MP4, AAC if audio exists, one video stream, square pixels and
normalised zero-start orientation are required. Media inspection runs in the existing isolated
worker; no ffprobe/pose/ML package is installed in Django. No automatic URL fetch exists.

The existing Lecture Studio panel supplies attachment/status/selection, complete alignment editing,
conflict display, fixture review, real reviewer assignment and direct export. PiP, side-by-side,
normalised custom position and width use actual source geometry, full-frame fitting and letterbox
padding. Burned captions require a safe band. Signing audio is muted; only original lecture audio
is copied. A single composited MP4 has one playback clock, normal seek/play/pause and a permanently
burned window; visibility/placement cannot be changed after export. SRT is a sidecar. No dual-video
LMS player or independently switchable burned caption/window is claimed.

## Minimum future automatic-engine contract

An authorised engine must supply the exact source transcript hash/revision, **verified BSL**
language/configuration, an immutable video artifact (or an animation first rendered by an authorised
adapter), natural duration/timebase, semantic source-to-lecture alignment, provenance, model and
checkpoint/configuration pins, per-use rights and independent review status. The provider creates
no licence by generating a file. The normal local attachment/review boundary can then deliver that
video without changing the core compositor. No speculative provider, paid client or external
processing was added. SignSparK's existing six unresolved gates remain intact.
