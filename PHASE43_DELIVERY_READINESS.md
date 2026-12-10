# Phase 4.3 - synchronised lecture delivery readiness

2026-12-08. **Assessment complete; genuine synchronised BSL delivery is not accepted.**
Phase 4.2 remains NO-GO. No authorised signing track, paired meaning/alignment approval or
qualified track review was supplied for this phase. Stop before rendering. The target is
precomputed playback of a two-hour lecture, not inference during playback.

## Existing implementation inspected

| Component | Reusable implementation and actual limit |
|---|---|
| MP4 intake | `backend/studio/views.py:upload`, `rights.py:require_lecture` and `storage.py` provide owner/session/CSRF boundaries, prior exact-file grant lookup, SHA verification and private storage. Default upload limit is 8 GiB. Isolated `pipeline.py:probe` accepts ISO MP4 up to 180 minutes and requires AAC for existing audio packet-copy verification. This is not unrestricted institutional intake. |
| Transcript | `processing/transcripts.py:parse_transcript` preserves VTT/SRT cue IDs, integer milliseconds, speaker, text and raw payload. `studio/timing.py:srt` preserves cue times in the export sidecar. Source VTT file bytes/hash are not separately versioned by the lecture model. |
| Grouping/editing | `studio/timing.py:groups` retains cue references and joins same-speaker cues with gaps up to 1.5 s and spans up to 30 s. This is a context heuristic, not semantic interpretation. Lecture PATCH/UI saves a timeline and reports conflicts; render dispatch rejects conflicts. The accepted timeline is still ten-second synthetic exercises at rate one. |
| Avatar | Existing licensed MakeHuman, Blender/GLB/alpha clips, calibration and private capture components remain reusable for an authorised animation. Their synthetic/CG tests do not establish a BSL performance. No redesign is needed. |
| Compositor/export | `studio/pipeline.py:compose` has chunked FFmpeg composition, hashes/checkpoints, cancellation/resume, PiP/side-by-side, caption burning and a subtitle sidecar. `tasks.py` binds immutable job inputs and leases. Current jobs require an AvatarAsset, synthetic timeline and the same clip for each item. |
| Audio/timing | Final mux maps original lecture audio, copies AAC packets and checks payload equality, audio start/duration within 25 ms, full decode and video duration within one output frame plus 2 ms. Signing-input audio is not mixed. Those are existing checks, not measurements of a new BSL export. |
| Playback | `frontend/src/StudioPage.tsx` uses lecture currentTime as the GLB clock, with play/pause, replay, seek, avatar visibility, placement/size and caption controls. Protected byte-range serving supports seeking. Exported composite MP4 has normal video controls. Independent signing-video playback is absent. |

Historical real FFmpeg/HTTP evidence is in [VIDEO_PIPELINE_BENCHMARK.md](VIDEO_PIPELINE_BENCHMARK.md)
and [PHASE31_AVATAR_IMPROVEMENT.md](PHASE31_AVATAR_IMPROVEMENT.md). The previous two-hour export
repeated a synthetic exercise; it proves neither continuous interpreted meaning nor BSL quality.
It was not rerun. Earlier architecture documents contain historical phase descriptions; this
assessment follows the current implementation rather than treating every old heading as current.

## Shortest practical route

Obtain an authorised approximately 30-second original academic recording and its final VTT,
plus a **prerecorded BSL interpreter video translating that exact content**, with documented
permissions and qualified independent review of meaning and alignment. Reuse lecture intake,
private storage, probing, FFmpeg/audio verification and job machinery. Add only the independent
track binding/direct-video branch described in
[SIGNING_TRACK_INTEGRATION_GAPS.md](SIGNING_TRACK_INTEGRATION_GAPS.md). This route needs no
MediaPipe, motion extraction, MakeHuman conversion, model weights or SignSparK clearance.

The architecture has reusable parts but **does not already support all four signing sources**.
Do not register an interpreter as a verified synthetic avatar or bypass the timeline validator.
No application, schema, infrastructure or dependency changes were made in this assessment:
the missing route is documented, not presented as implemented. A speculative importer with no
permitted paired media/review would not establish delivery readiness. The user requested a
readiness assessment and a stop before an unsupported render, not a replacement delivery system.

## Delivery choices

- **First target: composited MP4.** One media clock gives lecture, signing window and original
  audio continuous play/pause/seek after offline preparation. Window placement/size is selected
  before export. A burned-in window cannot subsequently be hidden or moved independently.
  Burned captions also cannot be toggled; the existing SRT sidecar is a separate option, not an
  embedded switchable MP4 subtitle track.
- **Optional later LMS mode:** separate lecture and muted signing videos, optional caption file
  and a reviewed alignment manifest. The lecture is the master clock; pause, seek, rate change,
  buffering and discontinuities must update both videos. Visibility controls affect only the
  separate signing layer. No such dual-video player/LMS package is implemented or tested. An
  actual LMS/player must be specified; uploading two MP4 files does not establish synchronisation.

Preserve original cue times separately from reviewed semantic segments, signing source in/out,
natural signing duration and explicit interpretation offsets. Use normal-speed signing; report
overlap, overflow, absent coverage or changed meaning for review. Do not trim meaning or accelerate
signing to fit English caption boundaries. Existing placement assumes avatar geometry and must
respect the real signing video's aspect ratio and keep hands/face visible before reuse.

## Verification performed this phase

**367 Python tests passed in 17.84 s; 31 frontend tests passed.** Ruff, pip consistency, Django
system check and TypeScript/Vite build passed. The existing 634.87-kB shared-avatar chunk warning
remains non-failing. Original-text contract probes verified VTT/SRT timestamps, current rejection
of an independent signing track, natural-duration conflict flags and the still-blocked provider.
These are synthetic/unit/source checks, not a new media, browser, LMS or live-service acceptance.

Fingerprints cover 235 application/configuration files; none changed. All 35 files in the previous
Phase 4.2 acceptance receipt and the native avatar SHA were rechecked unchanged. Nine project
containers were observed exited; no volume or unrelated workload was altered. No service was
started, paid API called, recording uploaded externally, model executed or video rendered.
Receipts: `artifacts/translation/phase43/` (`tests.xml`, logs, `source-contract-audit.json`,
`services-stopped.json`, `application-before.json` and `verification.json`). New live PostgreSQL,
Celery, FFmpeg and browser runs are not claimed; infrastructure/application code did not change.

Required inputs and acceptance gates are in
[FIRST_REAL_BSL_DEMO_CHECKLIST.md](FIRST_REAL_BSL_DEMO_CHECKLIST.md). Stop for review here;
neither the product nor the genuine demonstration is complete.
