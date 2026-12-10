# Phase 5.1 acquisition and training feasibility

2026-12-09. **Investigation completed; NO-GO for commercial BSL training now.** No genuine
BSL generation, human pose extraction or training success is claimed. The practical next
route is a separately reviewed owned/expressly licensed BSL pilot, independent of waiting
for SignSparK or paying recurring translation charges.

The user explicitly confirmed the intended use is commercial / a paid service. User-reported
Signapse previews require paid downloads and Signa's appearance was rejected. Those previews
were not acquired, screen-recorded or used as training data. Phase 5.0 reports remain intact
as historical evidence; their conditional SignStream trial is not this phase's dependency.

## Actual work and results

- Read the requested current project documentation, inspected existing locally acquired
  metadata/assets and preserved the existing architecture and rights gates.
- Inspected current official dataset sources, actual manifests and pinned model source/config
  files. New sources beyond previous audits include Hansard, BANZ-FS, ECHO, Dicta-Sign,
  EASIER Wordnet, Glasgow RF, NVSign, SignON and SSC terminology resources. Existing
  SignVerse/SignSparK data revisions were unchanged, so their detailed earlier audits were reused.
- Acquired **7,459,722 bytes in three English annotation archives**, plus a 7,565-byte README
  and bounded public documentation. All three archives match publisher sizes/MD5, local SHA-256
  and complete CRC reads. **669 matching file stems / 2,007 annotation files**, all UTF-8;
  existing parser read **49,197 English cues**, **39,861 exact unique texts** and **9,336
  repeated occurrences**. No annotation was treated as measured BSL semantic alignment.
- Created a separate ignored **20-record annotation-only pilot** across four source files.
  Its source signing intervals/motion are null. **0 verified English-BSL training pairs,
  0 human media bytes, 0 motion bytes**, within the <=2-GiB new-media budget.
- Created a **19-row** machine-readable rights matrix and detailed JSON inventory. No new
  operational training grant; existing database/permission rows were not changed. Added scoped
  evidence records to the existing JSON registry and appended a Phase 5.1 provenance section.
- Measured current hardware: Xeon 14c/28t with AVX2, 31.92 GiB visible / about 7.00 GiB free RAM,
  GTX 660 2 GiB / driver 456.71, about 10.98 GiB free C: and 198.01 GiB D:. Docker exposes
  about 15.57 GiB / 28 CPUs; existing capture limit 4 GiB / 8 CPUs. All nine containers stopped.
- Compared actual architecture availability/licences, training representation and four strategies.
  Calculated labelled storage/parameter-state scenarios; no invented step time or VRAM peak.
  Photorealistic rendering remains a later stage; no model weights or ML runtime installed.

## Material findings

Hansard's Zenodo CC BY record is not evidence Parliament/interpreter rights allow commercial
motion-model training. Correct Parliamentlive terms require written commercial-use consent;
the separate website-video AI ban has a Parliamentlive exception and was not conflated with
those terms. Its smallest video ZIP also exceeds the entire pilot budget.

Corpus's open project BY-SA notice can permit commercial copyright adaptations; it is not an
AI ban. Fresh independently sampled Birmingham entries still lack exact licence/file matching
and usable delivery. The old BF1n licence conflict remains specific to that record. BANZ-FS's
actual pinned download terms are NC-SA, not the permissive label found in third-party summaries.
SignVerse's derived NC data and BBC/SignSparK restrictions are not suitable commercial grants.
EASIER is a promising CC BY lexical resource but has current storage restrictions and no motion.
Glasgow's open BSL data are radar signals, not a visual generation corpus. NVSign is a new
research lead with rich claimed channels, but no verified released payload/licence here.

For models, MotionDiffuse is noncommercial S-Lab code; MDM/MotionGPT have MIT source but
not ready, complete, permitted BSL weights. Ham2Pose/SOKE/HandMDM inspected trees do not
establish root code licences. Hands/face, source data, duration and language are separate
requirements. No architecture was presented as a functioning BSL translator.

## Verification and limits

The focused source/permission/provenance/Git-boundary tests passed: **9 tests in 2.97 s**.
These are existing regressions run for the changed registry/evidence boundaries, not hundreds
of unrelated tests. Local real annotation analysis checked all 669 VTTs and 2,007 ZIP members.
No frontend/backend code, dependencies, migrations or infrastructure changed, so frontend
build/full suite/distributed service tests were not repeated in this research phase.

Audit helper lint was checked separately, ignoring E501 only for long literal source URLs/data
statements; repository lint configuration was not changed. Initial helper lint found import
ordering/semicolon formatting, corrected by the scoped project Ruff formatter. Final logs,
source checksums, original-file preservation and stopped-service verification are in
`artifacts/translation/phase51/checks/` and `acceptance-receipt.json`.

Public-source acquisition has **113 request receipts: 96 captured responses, 17 failures**,
11,936,394 captured response bytes, including the annotation archives. Failures are retained
as 403, wrong-branch/path or TLS/delivery errors, not silently counted as usable content.
Where official Parliament text was readable through the web reader after local 403,
`web-evidence-notes.json` records the source and method; no local original-PDF hash is claimed.

Preservation checks cover the prior Phase 4.4 and 5.0 receipt files plus existing provenance.
Only `DEVELOPMENT_STATUS.md`, `DATASET_PROVENANCE.json` and `provenance/registry.json` are
intentional updates among prior files. All prior application/source/media/measurements are
preserved. Services were not started, volumes were not modified/deleted, no paid API/cloud
resource, restricted corpus, unsafe pickle/NPZ import, training, new avatar or lecture render.

## Deliverables

1. This implementation/decision record.
2. [Dataset inventory](OPEN_BSL_DATASET_INVENTORY.md).
3. [Machine-readable licence matrix](OPEN_BSL_LICENSING_MATRIX.csv).
4. [Acquisition evidence](BSL_DATASET_ACQUISITION_REPORT.md).
5. [Data quality and representation](BSL_TRAINING_DATA_QUALITY_REPORT.md).
6. [Extraction benchmark status](BSL_MOTION_EXTRACTION_BENCHMARK.md).
7. [Architecture and rendering comparison](OPEN_BSL_MODEL_ARCHITECTURE_COMPARISON.md).
8. [Training feasibility](BSL_TRAINING_FEASIBILITY_REPORT.md).
9. [Hardware/storage/cost analysis](GPU_AND_STORAGE_REQUIREMENTS.md).
10. [Independent development roadmap](BSL_MODEL_DEVELOPMENT_ROADMAP.md).
11. [Phase 5.2 GO/NO-GO and all twelve answers](PHASE52_GO_NO_GO_RECOMMENDATION.md).

New private/ignored evidence is under `artifacts/translation/phase51/`; annotation samples
are under `datasets/open-bsl/phase51/annotations/`. Stop after these findings for user review.
Conditional Phase 5.2 should obtain and verify 20-100 original commercially cleared BSL
sentences, measure 3-5 detector runs and establish qualified phrase review before training.
