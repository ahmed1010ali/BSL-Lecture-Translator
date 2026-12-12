# Phase 5.3.2 results

2026-12-10. **Independent extraction and private visualisation implemented and demonstrated.**
The five acquired human recordings remain pending operator review and were not processed.
No actual-human benchmark, linguistic approval, model training or new media/model download.

## Implemented separation

- **A `extract`:** native local MP4/WebM to unchanged detector JSON, masked raw observations,
  processed observations and measurements. No avatar selection/assets, retargeting, Blender,
  GLB or rendering. Storage/research/privacy/motion/derived-storage checks remain mandatory.
- **B `visualise`:** separately guarded overlays and skeletons; no avatar dependency. Private
  visualisation and explicit export decisions are distinct from extraction permission.
- **C `avatar`:** existing source/avatar/retarget/render workflow and default API/Celery mode
  preserved. Its historical `render=False` GLB behaviour is not used to implement A.

The existing 17-value permission schema expresses these operations; **no database migration
or permission-record change** was needed. No frontend, avatar design or parallel application.
The new `extract_motion` management command reuses existing owner/hash-bound authorisations
for one file or up to 100 files, with failure isolation, progress, duplicate aliases, immutable
receipts, resume verification, live revocation checks and controlled output lookup.

Source timestamps are retained per native frame, including non-uniform intervals and a
separate rounded detector clock. Silent 33-ms frame skipping was removed; unsupported bounds
fail rather than truncate. Independent defaults do not interpolate gaps. Missing observations
and unavailable confidence remain explicit. Original WebMs need no conversion in A/B.

## Actual verification

**78 focused tests passed in 10.35 seconds**: 19 new separation/batch tests, 57 existing
capture/retarget tests and two existing review-command tests. They cover missing required
permission, privacy domain, terms, source hash, owner, avatar rights, visual/export boundaries,
failure isolation, deduplication, resume, corruption and revocation. Fixtures are isolated
software records, not participant approvals. No unrelated full regression or frontend rebuild.

Repository and changed-code Ruff, Django check, dependency check and migration dry-run passed.
Initial helper lint issues were corrected. Migration dry-run reports no changes. The previous
avatar path is covered by its existing tests; a full new avatar render was not repeated.

The existing CPU capture image also ran **actual offline MediaPipe inference** on an original
generated rectangle/timecode WebM: **24 frames with 33/67-ms intervals**, no person present.
No human footage, project credentials, persistent database or avatar assets were mounted.
Test permissions existed only in an ephemeral in-memory database; no project grants were issued.

| Synthetic negative-case run | Inference wall (s) | FPS including startup | Sampled CPU (% of one core) | Sampled peak RSS (bytes) |
| --- | ---: | ---: | ---: | ---: |
| Mode A | 6.5897 | 3.6421 | 66.92 | 293,326,848 |
| Mode B extraction stage | 5.2399 | 4.5803 | 74.81 | 294,047,744 |

These are **not human-signing throughput measurements**. No person was detected: all four
channels correctly remain missing in this negative fixture. Anatomical accuracy is null.
CPU/RSS are sampled at 200 ms; inference includes model startup and the RSS observation
includes the capture workload. Raw/processed bytes, coverage, confidence availability,
missingness and timing/coordinate proxies are in the runtime receipts.

Both actual detector-case preview MP4s fully decoded and retained 24 frames with **0.0 ms
maximum PTS difference in this fixture**. Resume reused outputs without another command;
the duplicate did not create another extraction. No Blender call or GLB occurred.
A separately labelled mathematical landmark fixture tested positive drawing; its coordinates
were generated analytically, not detected from the background or taken from a person.
Visual inspection identified and fixed a caption covering the upper image: captions now
occupy added space outside the source frame, preserving the face area. Earlier test runs
are retained separately; canonical final receipts are under `runtime-verified/`.

[Private software-proof gallery](artifacts/translation/phase532/review.html) — generated
fixtures only, not BSL output. Actual runtime evidence:
`artifacts/translation/phase532/runtime-verified/runtime-receipt.json`.

## Human and Ortega handoff

[Current decision checklist](BSL_OPERATOR_DECISION_CHECKLIST.md) contains exact five-file
hashes, CC BY evidence/credits, scoped A/B/C choices and the remaining performer/privacy,
controller/basis, access and retention decisions. No reviewer identity, processing basis or
approval was invented. Ten new incomplete templates and a source-only pending batch example
are under `artifacts/translation/phase532/`. Mode A no longer requires the reviewer to approve
avatar generation, future training, public/commercial distribution, deployment or likeness.

The existing official Ortega BSL archive evidence is preserved: expected 754,701,846 bytes
and the recorded remote SHA-256. Acquisition and processing remain separate pending decisions;
no BSL/DGS ZIP was downloaded. The existing 234 lexical CSV concepts remain metadata,
not validated sentence pairs or acquired motion.

[Architecture, exact commands and limits](MOTION_EXTRACTION_ARCHITECTURE.md).
Preservation, source/model hashes and final checks:
`artifacts/translation/phase532/acceptance-receipt.json`. Only the four necessary existing
capture/provider source files and development status were changed; prior reports, permission
records, human media, avatars, model weights and infrastructure are preserved. No project
services were started; offline test containers removed themselves. Stop for genuine scoped
human review before processing the five recordings.
