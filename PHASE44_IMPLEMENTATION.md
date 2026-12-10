# Phase 4.4 - independent signing-video delivery

2026-12-08. **Technical integration passed using original counter/colour fixtures.** Automatic
English-to-BSL generation and genuine linguistic acceptance remain unresolved. No technical
footage is registered as BSL, and SignSparK remains NO-GO.

## Implemented

`SigningTrack` and `SigningVideoAuthorisation` provide a private, owner-scoped video boundary
independent of AvatarAsset. Human interpreter, external/local AI, rendered avatar and technical
fixture origins have separate provenance, exact-file rights, language, media verification,
linguistic and distribution statuses. The operator records existing permissions; upload cannot
issue grants, change source classification or fetch a remote URL. Fixtures are `und`, never `bfi`.

New lecture uploads preserve the **original transcript bytes**, SHA and revision. Append-only
`SigningAlignment` records bind lecture, transcript and secondary-video hashes/revisions, cue and
meaning references, natural source intervals, timeline intervals, interpretation offsets and
review. Continuous and variable-duration segments use normal speed. Explicit reviewed pauses
cover non-signing intervals; they cannot stand for translated spoken meaning. Source gaps need
reasons, overlapping/repeated/out-of-order intervals and unexplained timeline gaps are rejected.

The existing StudioRender/job/lease/checkpoint/cancellation/recovery path now selects either an
avatar or an independent video. The original ten-second synthetic validator remains separate.
FFmpeg seeks into the secondary source using source_in plus elapsed lecture time across chunks,
fits its full frame without cropping, supports PiP/side-by-side/custom placement and copies only
lecture audio. Burned independent-video captions require a reserved safe band. SRT remains a
sidecar with original times. Private video access rechecks rights, revisions, review and hashes.

Lecture Studio adds attachment, track selection, provenance/status, alignment editing/conflicts,
reviewer assignment, fixture technical review, placement/size and private MP4 export controls.
There is no unrelated dashboard, automatic provider implementation or dual-video LMS player.
See [SIGNING_TRACK_ARCHITECTURE.md](SIGNING_TRACK_ARCHITECTURE.md) for contracts and endpoints.

One migration, `studio.0004_signingvideoauthorisation_lecture_transcript_path_and_more`, adds these
entities/bindings and makes StudioRender.avatar nullable with an exclusive-source constraint.
It was applied to actual PostgreSQL. Older lecture rows are not given invented original VTT
hashes: independent tracks require a new authorised intake with the original transcript snapshot.

## What actually ran

| Acceptance criterion | Evidence |
|---|---|
| Independent permitted intake | Actual authenticated HTTP uploaded two original fixture formats into six track records; FFprobe inspection ran on the real isolated media worker. |
| Lecture/transcript binding | Original VTT hash and revision 1 persisted in PostgreSQL; immutable manifests were saved/reviewed through the private API. |
| Real worker export | Nine independent-video jobs completed, comprising six selected outputs and three retained layout iterations; a separate existing-avatar job also completed. No two-hour render. |
| Cross-chunk continuity | Three ten-second chunks per selected output. Actual counter pixels verified all 4,500 final decoded frames, including both sides of chunk boundaries. |
| Alignment measurements | Five 24-fps outputs: 0 ms maximum observed frame-marker error. The 24-to-30-fps landscape output: 25 ms maximum; boundary maximum 8.333333 ms. These are frame-grid measurements, not subframe precision or BSL meaning scores. |
| Original audio | All selected outputs passed original AAC payload equality, full decode and audio timing checks; observed audio start/duration error was 0 ms. Secondary 880-Hz test audio was not mixed with the 440-Hz lecture source. |
| Negative controls | Actual HTTP rejected wrong owner, absent/revoked grant, missing CSRF, changed file/transcript/alignment, unsupported source, self-approved distribution and fixture BSL approval. Details in integration-results.json. |
| Avatar regression | Registered unchanged MakeHuman clip successfully composited into the same 30-second original lecture through the old API/real worker. |
| Non-linguistic fixture gate | DB constraint, source/grant checks, protected review fields and known-fixture hash guard prevent the technical route becoming learner-approved BSL. Actual fixture records remain `und` / not_applicable / prohibited. |

Final checks: **396 Python tests passed in 20.86 s**, including 29 new cases; **34 frontend tests
passed**, including three new cases. Ruff, Django system checks, migration drift checks, native
and media-worker dependency checks and frontend build passed. Real health, PostgreSQL/pgvector,
Redis/Celery/result and Channels checks passed. OpenAPI has 39 documented routes. Actual Vite
served the new component and proxied sessions; browser access host was unavailable, so no browser
visual, audible-player or LMS acceptance is claimed. Existing avatar chunk-size warning remains.

## Retained corrections and boundaries

- First C layout hid the **lecture** counter behind a left portrait window: 672 primary counter
  reads were unavailable, despite valid secondary reads. That measurement was rejected. The
  original output/log is retained; right placement and a protected marker region passed remeasurement.
- Actual B screenshots showed caption/window proximity. A direct-video caption-safe guard and
  corrected layout were implemented/tested; its initial output remains archived.
- The documentation test's old 33-route constant was updated to 39 plus lecture-ID resolution.
  Its failing 395-pass/one-failure receipt is retained before the final passing run.
- Migration generation invoked the known global Anaconda formatter; its project-specific child
  processes were identified and stopped, then the generated migration was Ruff-formatted. No
  unrelated Python process was stopped. Initial script import-path/CLI/Host-header setup failures
  were corrected without weakening application host protections; logs remain in the artifact folder.

All project services started for this work were stopped afterward with volumes preserved;
pre-existing stopped model/capture services and unrelated workloads were untouched. Native avatar,
previous Phase 4.2 evidence and original two-hour artifact are hash-checked unchanged. No model,
restricted data, human motion, new training or external lecture processing was used.

Start at the [local review gallery](artifacts/studio/phase44/review.html),
[benchmark](SIGNING_VIDEO_BENCHMARK.md) and [measurement method](SYNCHRONISATION_MEASUREMENTS.md).
Reproduction commands are in README. Stop after this technical phase; the
[first real BSL demonstration](FIRST_REAL_BSL_DEMO_STATUS.md) is still pending.
