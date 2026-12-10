# Incremental project plan

Current scope, 2026-12-08: **Phase 4.2 specialised BSL text-to-motion feasibility**, explicitly
requested. The audit/scaffold is ready for review; real pipeline acceptance is **NO-GO**, not
complete. Exact BSL token/checkpoint config, internal business-use permission, dataset-free
inference/duration and source-rig calibration remain unresolved. No weights/data/model execution
or rendering took place. See PHASE42_SIGNSPARK_FEASIBILITY.md, SIGNSPARK_BENCHMARK.md and
GO_NO_GO_RECOMMENDATION.md. Preserve the existing avatar/services; no new LLM loop, training,
learner output or two-hour render. A local permission enquiry is prepared but has not been sent.

Previous scope, 2026-12-07: **Phase 4.0 local translation research**, explicitly requested.
See PHASE40_TRANSLATION_ENGINE.md and TRANSLATION_EVALUATION_REPORT.md for the local provider,
formal proposal schema, licensed text retrieval, original academic inputs and private review
workflow. Qualified human BSL evaluation, authoritative references and reviewed permitted motion
bindings remain pending. Preserve the stable avatar/capture configuration; no production rollout,
fine-tuning, restricted source extraction or another two-hour render is authorised.

Previous scope: **Phase 3.3 private avatar retargeting experiment**, explicitly requested.
The supplied HandTalk source lacks exact-file permission and remains blocked; local-only intent
does not settle that gate. Independent authorised-CG comparisons, provider evaluation and detailed
velocity/position analysis are available in PHASE33_HANDTALK_EXPERIMENT.md. Candidate changes
reduce warnings but do not improve true CG spatial fidelity; they are not promoted. Preserve the
approved native appearance. HandTalk/human/BSL acceptance remains pending. Stop for review;
no next major phase or new two-hour render is authorised.

Baseline: 2026-12-05; updated 2026-12-06. Current authorised scope: Phase 3 technical proof of
concept, implemented with licensed generic avatars and original synthetic exercises after the
user's explicit Phase 3 request. See PHASE3_IMPLEMENTATION.md for the actual acceptance record.
Validated BSL translation and cleared human signing motion remain unresolved. Earlier phase gates
below are retained as historical milestones; they do not prohibit the explicitly authorised studio.

## Phase 1 acceptance criteria

| ID | Criterion | Required evidence |
|---|---|---|
| P1-01 | Inspect all five references at recorded revisions | REFERENCE_AUDIT.md: source, README, dependencies, model/data availability, licence distinctions and limits |
| P1-02 | Establish repository and modular environments | Core backend/frontend, exact pins, resolved locks, ignored references/data/secrets, no copied research assets |
| P1-03 | Bring up local infrastructure | Compose config and image builds; PostgreSQL/pgvector, Redis, migrations, ASGI API, Celery worker and frontend start |
| P1-04 | Verify application infrastructure | Real readiness HTTP, database extension query, broker/worker/result round trip, Channels Redis message round trip, frontend proxy |
| P1-05 | Test implemented modules | Passing Python tests, frontend tests/build, Django checks, dependency consistency and lint |
| P1-06 | Document decisions and provenance | AGENTS, PROJECT_PLAN, ARCHITECTURE, REFERENCE_AUDIT, LICENSING, DEVELOPMENT_STATUS and initial registry |
| P1-07 | Enforce honest scope and privacy boundary | BSL identity, no translation claims, no lecture intake, auth/origin tests, loopback ingress, no paid APIs/models loaded |
| P1-08 | Inspect the host environment | Recorded OS, Python/Node/Docker/FFmpeg, CPU/RAM/storage, GPU and driver observations in ENVIRONMENT.md |
| P1-09 | Provide operational foundation | Live per-service dashboard, bounded probes with true worker failure results, JSON logging, consistent API errors, local OpenAPI documentation and automated checks |

Phase 1 is accepted only when every row has successful evidence. An unavailable engine,
failed image build or unrun integration check leaves the gate open. Stop after Phase 1
for the original foundation request. The user subsequently explicitly authorised Phase 2.

## Phase 2 acceptance record

| Criterion | Evidence / state |
|---|---|
| Actual metadata inspected | Official wget URL, full 154,466,982-byte file, isolated restricted conversion and source/schema hashes |
| PostgreSQL ingestion | Real Celery import: 9,283 labels and 14,122 exemplars/media references; idempotent reimport verified |
| Provenance | Source/JSON/licence SHA-256, upstream revision, source URLs, original fields and attribution |
| Rights enforced | Originally eight decisions per scope, extended to 14 in Phase 2.1; unknown/prohibited/unreviewed permissions deny use; metadata cannot clear media |
| Pilot | 100 real metadata entries; user confirmed no media clearances, so 100 original-video downloads blocked |
| Measured report/page | DATASET_AUDIT.md, machine-readable audit and live database page; ten HEAD checks with bounded sample claims |
| Automated checks | See DEVELOPMENT_STATUS.md for executed Python/frontend/converter and real PostgreSQL checks |

Original-media verification is conditional on provider clearance and the validation
toolchain. Metadata-pilot completion does not clear video, motion, training or production
rights. The user subsequently authorised Phase 2.1; the essential human-media gate remains open.

## Phase 2.1 implementation and remaining exit evidence

The multi-provider boundary supports BSLDict, observed open Corpus references and explicitly
authorised institution recordings. Per-use evidence now distinguishes copyright, participant
rights and contractual acceptance. The bounded UCL audit and actual database statistics are
recorded in BSL_CORPUS_AUDIT.md, DATASET_COMPARISON.md, PERMISSION_MATRIX.csv and
DATASET_PROVENANCE.json. Corpus source files, file-level licensing and participant scope still
require confirmation; no original human-video pilot has been verified.

Independent transcript parsing, timeline checks, metadata dictionary search, a synthetic motion
contract, FFmpeg composition and checkpointed jobs were authorised and tested in this phase.
These components do not satisfy the later expert dictionary/translation, real human motion,
avatar, long-lecture rendering or production readiness gates below. See DEVELOPMENT_STATUS.md
for actual tests and the four separate technical/dataset/licensing/linguistic readiness states.

## Later phases and their exit evidence

Phase 2.2 adds the bounded SignVerse/alternative motion audit, separate translation-model
investigation, motion provider/schema and a synthetic-first inspector. Actual `bfi` inventory counts,
copyright restrictions, delivery conflicts, tests and remaining rights/linguistic gates are recorded
in SIGNVERSE_DATASET_AUDIT.md, PRECOMPUTED_MOTION_AUDIT.md, TRANSLATION_MODEL_AUDIT.md,
MOTION_FORMAT_SPECIFICATION.md and DEVELOPMENT_STATUS.md. It does not authorise full avatar
generation or educational publication. Phase 2 remains incomplete without essential source rights.

| Phase | Deliverable | Exit evidence / dependencies |
|---|---|---|
| 2: dataset audit/licensing | Per-asset rights and consent inventory, dataset/model cards, institutional permission decisions | Authoritative terms, checksums, scope/expiry, derivative/training/render/export permissions; no unclear production assets |
| 3: dictionary/coverage | BSL senses, regional alternatives, domain terminology, reviewed variant selection | Expert-reviewed entries and measured coverage on permitted lecture samples; unknown terms explicitly queued |
| 4: translation research | Local baselines, context handling and a structured translation plan beyond gloss | Held-out assessment led by qualified BSL/Deaf reviewers; adequacy, grammar, non-manuals and terminology; no automatic validation |
| 5: motion extraction | Isolated pose container; body, hands and face with confidence/provenance | Consented input tests, occlusion/handshape limits, schema/FPS/coordinate conventions, expert motion checks |
| 6: avatar generation | Consistent rig with expressive hands/face, rights-cleared Blender/Three.js assets | Retargeting fidelity and intelligibility review; avatar/font/rig/export rights verified |
| 7: transcript/lecture processing | MP4 up to 3h; Teams VTT, VTT, SRT, plain text; contextual units | Real format fixtures, original cue/speaker preservation, ASR bypass; plain text flagged untimed; upload/probe/duration/size tests |
| 8: synchronisation/render | Timeline mapping, pause/seek/resume/replay and MP4 composition | 2h and 3h end-to-end fixtures, timing/drift checks, audio/caption preservation, overflow policy, resumable chunks and cancellation |
| 9: dashboard/review | Qualified review, corrections, terminology resolution and audit UI | Access control, revision invalidation and export gates tested; reviewed translation and permitted assets both required |
| 10: testing/deployment | Institutional deployment, performance/security/backup/recovery checks | End-to-end acceptance with BSL users, retention/deletion and restore evidence, dependency/image audit, operational runbooks |
| 11: LMS integration | Institution-selected LMS connector and restricted delivery | Auth/consent/accessibility assessment, integration tests, no unauthorised learner data disclosure |

Cross-cutting later requirements: tenant-scoped access, durable job state, idempotency,
bounded retries, cooperative cancellation, content-addressed validated caches, source/model/
reviewer provenance and accessible controls. Real Teams recording and long-duration tests
must be added when those modules exist; Phase 1 diagnostic tests cannot establish them.

Unresolved planning inputs: future ML/media capacity (current hardware is recorded in ENVIRONMENT.md), institution retention policy, LMS,
reviewer qualification and availability, permitted corpora, suitable BSL translation research
baseline and avatar rights. These do not prevent environment scaffolding.
