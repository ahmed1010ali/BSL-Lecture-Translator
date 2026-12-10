# Signing track integration gaps - Phase 4.3

2026-12-08. Current architecture is partially reusable; independent signing-track delivery is
**not implemented**. This is an assessed minimal change set, not an enabled route or grant.

| Independent source | Current path | Missing boundary / dependency |
|---|---|---|
| A. Authorised prerecorded BSL interpreter | No signing-video intake/job. Lecture video intake exists, but is not a signing-track attachment. | Direct private video attachment, file-specific recording/participant permissions, review of the paired meaning/alignment and source-time mapping. No extraction or avatar conversion needed. Recommended first route. |
| B. Authorised externally generated BSL video | No external signing-service client or automatic upload path exists. | Same direct-video attachment, plus service/result provenance and applicable output/compositing/distribution rights. Independently confirm BSL and qualified review. An already-authorised locally supplied result need not invoke a service. New external processing remains disabled without separate authorisation. |
| C. Locally generated avatar animation | MakeHuman/GLB/Blender, capture replay and alpha clips exist; lecture compositor uses synthetic exercise assets only. | Bind actual authorised reviewed motion/animation to its lecture meaning, source timing and immutable rendered signing track. Existing captures/CG exercises are not approved BSL. Synthetic avatar verification must not be relabelled linguistic approval. |
| D. Future specialised model output | SignSparK blocked provider and independent mathematical kernel only. | All six Phase 4.2 gates below, actual verified output/calibration and review, then a source adapter producing a timed animation or video for the common delivery boundary. Not every future model needs a human-video/capture path. |

## Minimum direct-video change set, after paired inputs are available

1. **Track record and intake.** An owner-scoped signing-track entity separate from Lecture,
   AvatarAsset and TranslationDraft: source kind, `bfi`, original/source/provider attribution,
   exact file SHA, private path, probe dimensions/timebase/duration and independent per-use
   permissions/evidence. Reuse the existing licence registry, grant patterns and safe file serving;
   do not reuse a lecture/avatar grant as permission for a second recording. Restrict fetching
   remote URLs: a local approved file is enough. No extraction permission is required when no
   extraction occurs; storage, compositing/derivatives, distribution and participant scope remain
   applicable. External-service processing permission is separate from local delivery permission.
2. **Paired alignment/review.** Persist lecture SHA, final transcript hash/revision, signing SHA,
   semantic cue references, source-video in/out, timeline start, measured natural duration,
   interpretation offset and reasoned qualified review. TranslationDraft approval currently covers
   text proposals, not the new video/lecture pair. Reuse reviewer qualification checks but add the
   actual track/alignment binding; any content/timing/rights/qualification change invalidates it.
3. **Direct compositor branch.** Reuse segmented jobs/FFmpeg/audio checks; replace the mandatory
   AvatarAsset input and ten-second exercise-only validator with an explicitly selected, authorised
   signing source. Support continuous media offsets across chunk boundaries and variable segment
   durations. Do not relax the synthetic validator globally or pass arbitrary assets through it.
   Preserve signing aspect ratio/full hands/face, natural speed, silence signing audio, and hash
   both files, alignment revision and layout in checkpoints. Check permissions at dispatch,
   execution and file access; keep technical verification separate from linguistic approval.

The current compositor restarts the same clip for each timeline item. `validate_plan` requires
`asset == synthetic-joint-exercise`, rate 1 and 10,000-ms segments; `StudioRender.avatar` is
mandatory. `placement` calculates height using avatar crop/16:9 assumptions. These concrete
restrictions prevent treating the existing `compose(source, avatar, ...)` signature as generic
signing-video support. Simply replacing `avatar.clip_path` would omit rights, alignment and review.

At normal speed, a future item maps lecture time L to signing source time
`source_in_ms + (L - timeline_start_ms)`. A reviewed positive interpretation offset moves
timeline_start later than the meaning segment; it does not alter source cue timestamps. Validate
file bounds, offsets, source/timeline order, gaps, overlaps and ending beyond the lecture. Detect
coverage across the whole intended interpreted section, including lead-in/out. A conflict returns
for interpretation/alignment review; it must not cause automatic speedup or omitted meaning.
The Phase 4.2 `timing_review` helper detects some conflicts but is not a persisted approval or
full signing-track timeline validator. Grouping cues by speaker/gap is not semantic validation.

An initial reviewed direct-video MP4 export can be tested without a new dual-video frontend.
If requested later, the separate-track LMS player additionally needs a master-clock mapping,
buffer/seek/rate coordination and drift recovery, visibility/placement controls, authenticated
track access, caption support and real target-browser/LMS tests. Existing GLB clock tests do not
prove that two video decoders stay synchronised.

## Boundaries retained

No code change was necessary to **assess** these gaps; none of the above is claimed complete.
No new speculative provider/player/importer was added without a permitted paired test fixture.
External API processing remains unimplemented/disabled: no account, credit, paid call or lecture
upload was performed. If separately authorised later, consent/privacy, retention, provider BSL
support and output rights must be resolved before data leaves the local system.

SignSparK remains blocked for written permission, exact BSL conditioning, released-checkpoint
configuration, demonstrated dataset-free inference, hardware compatibility and source motion
calibration. No general LLM proposal, synthetic motion, ASL source or placeholder review satisfies
those gates. The first direct-interpreter demonstration does not depend on resolving SignSparK.
