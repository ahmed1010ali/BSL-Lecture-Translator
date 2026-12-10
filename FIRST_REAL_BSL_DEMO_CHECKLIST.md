# First real synchronised BSL demonstration checklist

2026-12-08. **Gate closed: no render authorised by the available paired inputs/review.**
No real signing track or qualified paired alignment review was supplied for Phase 4.3. Items below
are requirements, not assertions that evidence exists. Existing technical CG videos are ineligible.

## Required external inputs

- [ ] Approximately 30-second original academic lecture MP4 and final timed VTT for exactly its
  meaning; record both hashes, source, owner and reviewed recording/participant/privacy rights.
  Use an institution-authorised recording or a newly commissioned original sample. Existing
  English text fixtures alone are not lecture recordings or BSL translations.
- [ ] Matching prerecorded **British Sign Language** interpreter video is the preferred first
  source. Document its exact file, creator/interpreter, `bfi`, natural duration/timebase and scope
  for local storage, compositing, private review and any intended distribution. An approved
  externally generated result is possible with independent source/output rights and review.
  Local-only intent, accessible URLs and avatar copyright do not clear an uncleared track.
- [ ] Independent appropriately qualified BSL reviewer and documented qualification; review the
  actual signing against the actual lecture meaning, specialist terms, omissions, grammar,
  spatial reference, non-manuals, handshape/orientation/movement/location and comprehensibility.
  Retain reasoned decisions. English captions or a text-model score are not a signing review.
- [ ] Reviewed semantic alignment sheet tied to those hashes and transcript revision, recording
  source in/out, lecture start, natural signing duration and any explicit interpretation offsets.
  Confirm lead-in/out and complete coverage; resolve overlap, overflow and absent meaning.

## Before the first render

- [ ] Implement/test the minimum independent-video binding and compositor branch in
  [SIGNING_TRACK_INTEGRATION_GAPS.md](SIGNING_TRACK_INTEGRATION_GAPS.md). It is currently missing.
  Test unknown/revoked rights, wrong owner/hash, changed alignment/review and source bounds.
  Do not register the human track as a synthetic AvatarAsset or send it through MediaPipe.
- [ ] Confirm all applicable permissions independently for lecture, signing track and output.
  Keep model generation/linguistic review/execution statuses separate. A private preview grant
  does not clear learner distribution. External processing stays disabled unless separately
  authorised; a locally supplied authorised file needs no API call.
- [ ] Choose PiP or side-by-side and size using actual signing aspect ratio. Keep face/hands
  visible; review slide/caption obstruction. Use normal speed, original lecture audio, muted
  signing audio, original cue timestamps and explicitly reviewed offsets. Review any conflict.
- [ ] Freeze the reviewed content/alignment/layout and checkpoint hashes. For genuinely AI-made
  signing previews use “AI-GENERATED SIGNING — NOT LINGUISTICALLY VALIDATED” while review is pending;
  do not label human interpreter footage as AI-generated or claim automatic linguistic validation.

**If any required media, permission, paired alignment or qualified review is missing, stop before
rendering. No repeated synthetic exercise, model substitute or artificial two-hour video.**

## Acceptance after permitted approximately 30-second export

- [ ] Decode/probe the complete output; confirm original audio payload and start/duration,
  expected video duration/FPS, signing source offsets at start/middle/end and chunk boundaries.
  Record actual errors/measurements. Audio/video duration equality alone does not prove meaning
  alignment. Review final rendered hand/face visibility and any lost frames or cropped articulation.
- [ ] In the actual player, verify continuous normal-speed playback, pause/resume, forward and
  backward seek, audio and optional subtitles. Document browser and, if used, target LMS results.
  Burned-in signing cannot be hidden/moved after export; burned captions cannot be switched off.
  Switchable captions require separately supported subtitle delivery. Separate-video visibility
  requires a future tested dual-track player; it is not supplied by the composite MP4.
- [ ] Obtain qualified acceptance of the final paired rendered output and keep distribution
  within its grant. Save hashes, evidence, alignment/review revision and technical measurements.
  Technical success is separate from linguistic acceptance. Expansion to two hours is a later
  decision after genuine short-demo review, not a task performed in this readiness phase.

Current outcome: **zero new signing renders; project completion and genuine BSL acceptance remain
pending.** See [PHASE43_DELIVERY_READINESS.md](PHASE43_DELIVERY_READINESS.md) for actual checks.
