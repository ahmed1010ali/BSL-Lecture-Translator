# Architecture and technical decisions

Phase 3.2 adds `studio.capture` alongside the existing studio/providers. `CaptureSession` binds
an owner, exact recording hash, existing reviewed grant, approved avatar, job, lease and immutable
output manifest. The web process imports no MediaPipe/OpenCV runtime. An optional eight-CPU/4-GiB
worker consumes the separate `capture` queue, executes local models and Blender in subprocesses,
and uses an internal network reaching PostgreSQL/Redis. Code/model/asset mounts are read-only;
recordings/outputs remain private. Routes are owner-scoped and CSRF protected. `local-capture/1`
separates image, body-world and hand-world coordinates, avatar constraints and linguistic readiness.
See HUMAN_MOTION_CAPTURE.md and ADVANCED_RETARGETING.md.

## Implemented in Phase 3

`studio` extends the existing control plane with independently licensed avatar records, private
exact-file recording grants, owner-filtered lecture intake, transcript grouping and timelines,
durable `ProcessingJob`-backed renders and unapproved research drafts. The isolated CPU-only
`studio_worker` consumes its own Celery queue and shares only private studio files and the
existing PostgreSQL/Redis services. There is no Docker socket or ML stack in the web service.
Headless Blender bakes original technical quaternions/IK/morphs into immutable-version GLB and
alpha/solid clips. FFmpeg checkpoints streaming segments, preserves original AAC and verifies
audio, timing and decoding. ASGI serves protected file ranges through bounded async iterators.
Three.js/React use actual DB records and the lecture master clock. Research glosses have no
connection to rendering or linguistic approval. See PHASE3_IMPLEMENTATION.md and LICENSING.md.

## Implemented in Phase 2

`catalogue` adds Dataset, Licence, LicencePermission, SignEntry, SignVariant, MediaAsset and
PilotSelection. Entries preserve actual vocabulary IDs; variants represent source exemplars,
not inferred regional/linguistic identities. Missing signer and region remain null. Raw source
fields and attribution are retained independently of normalized display values.

The original pickle stays outside application images and mounts. A separately pinned NumPy
converter runs without networking, with restricted globals, read-only input and bounded
resources. It removes feature arrays and emits inert, checksum-pinned JSON. Backend/worker
see a read-only JSON catalogue mount. Celery imports validated records in atomic batches
with a resumable cursor and immutable version hashes. Actual metadata was imported and
reimported into PostgreSQL; no original video or model weight was acquired.

Eight usage permissions are independent for metadata and original media. Only affirmative,
evidenced/reviewed decisions allow use. Media requires collection and item permissions;
the metadata grant cannot satisfy them. The catalogue API also checks metadata permission.
No provider permission was supplied. Private media storage is outside web roots and no
binary-serving or public permission-editing endpoint exists.

`/datasets` consumes measured database statistics. Link checks are HEAD-only, capped at pilot
references, resumable across recorded checks, robots-aware and host-allowlisted, with request
spacing and Retry-After cooldowns. URL reachability, file verification and legal/linguistic
approval remain independent. Any future permitted file requires size/hash/resume checks,
HTML rejection, MP4/FFprobe validation and duplicate-hash checks. Current verified-video
count is zero, and FFprobe is required before a permitted-media download can begin.

## Implemented in Phase 1

React/TypeScript/Vite/Tailwind displays a live service-health dashboard. Its same-origin proxy
connects to Django REST Framework on Daphne/ASGI. PostgreSQL stores Django auth/session
tables; a migration enables pgvector, with no embedding table or retrieval workflow yet.
Redis serves Celery and Channels on separate logical databases. A diagnostic Celery task
proves worker connectivity. An authenticated diagnostic WebSocket establishes the Channels
boundary. No lecture, validated dictionary, translation, motion or rendering workflow is implemented.

```mermaid
flowchart LR
  B[Browser: environment status] --> F[Vite dev server: 5173]
  F -->|/api and /ws proxy| D[Django DRF / Daphne: 8000]
  D --> P[(PostgreSQL + pgvector)]
  D --> R[(Redis)]
  R <--> C[Celery: diagnostics and metadata import]
  D <-->|Channels transport| R
  O[Ollama: optional research profile]
```

This diagram describes the current scaffold. Ollama has no application caller. Diagnostics
are public read-only; WebSockets require an authenticated session and allowed origin.
No real job stream is implemented. The Vite server and DEBUG configuration are for local
development only; no production ingress, TLS, SSO or multi-tenant claim is made.

## Decisions

1. **Separate control plane from ML/media.** Python 3.13.12 and Django 5.2 LTS host
   orchestration. Legacy BSLDict (Python 3.8.3/PyTorch 1.7/CUDA 10.1), MMPose/MMCV CUDA
   builds, MediaPipe and Blender Python must use independently resolved containers.
   No pose library is installed in the backend.
2. **Exact top-level pins and resolved locks.** Package metadata was inspected on
   2026-12-05. React 19.3.1, Vite 8.4.1, TypeScript 7.0.2 and Tailwind 4.3.5 are built
   together. Backend runtime and development locks are separate. Image tags are versioned;
   runtime lock installation was verified in Linux containers. Immutable digest pinning,
   full development-lock portability and image/dependency audits remain deployment work.
3. **BSL-only identity.** `bfi` is the target language. No ASL fallback, pretrained BSL
   translator, validated gloss output or default model is provided.
4. **Local services by default.** No AWS/OpenAI key, paid translation endpoint, telemetry
   service or remote model download is part of application execution. Package/image installation
   requires network access; this is distinct from sending lecture data to an external service.
5. **Health is layered.** Liveness means HTTP responds. Readiness means database and Redis
   respond. The service-health endpoint checks database queries, migration state, Redis PING,
   an actual Celery diagnostic task/result and a Channels message round trip. Frontend HTTP
   health is checked by the dashboard itself. Failed API calls invalidate earlier green
   statuses. The dashboard polls every 10 seconds; full health checks enqueue only expiring
   diagnostic tasks, never lecture work. These checks do not establish translation quality,
   throughput or production readiness. Docker's socket is never mounted in application services.
6. **No early intake.** There is no upload endpoint or file picker. This avoids accepting
   sensitive content before authorisation, private storage, retention and rights checks exist.
7. **Local observability.** JSON application/worker logs include static event names, UTC
   timestamps, request/task IDs and bounded metadata. Request bodies, queries, raw exceptions
   and unknown URL paths are omitted. Framework messages become generic events to avoid
   embedding credentials or payloads. API errors use safe JSON with correlation IDs; health
   503 responses keep their diagnostic snapshot contract. Local HTML docs and an OpenAPI
   3.1 JSON schema require no CDN or extra documentation service.
   Daphne's duplicate raw access stream is disabled in the Linux image so query strings
   cannot bypass middleware log redaction.

## Planned domain boundaries (not implemented)

- Identity/access: institution, role and project-scoped permissions. Qualified reviewer
  credentials must be recorded; editing privileges alone cannot confer BSL qualification.
- Lecture/transcript: original immutable recording and captions, SHA-256, consent/rights,
  FFprobe stream metadata and rational timebase; integer cue milliseconds plus original cue
  IDs and speaker labels. Preserve raw input and normalised revisions independently.
- Dictionary: BSL concept/sense, regional variant, usage constraints, terminology and per-sign
  review; no English-word-to-sign equality assumption. Retrieval can suggest candidates only.
- Translation: versioned contextual units with discourse/spatial references, linguistic plan,
  uncertainty, non-manuals and selected permitted variants. Ollama proposals remain provisional.
- Motion/avatar: source media lineage, extraction model/checkpoint, body/hand/face channels,
  confidence/occlusion, coordinates/timebase, rig/retarget version and rendering provenance.
- Timeline/rendering: separate source and signing timelines; fit signing without unintelligible
  speedup or silent meaning loss. Flag overlaps/overflow for review. Stream/chunk FFmpeg exports
  with original audio and caption tracks; verify container stream metadata after export.
- Jobs/cache/audit: durable database state with attempts, checkpoints, input/config hashes,
  stage-specific queues, lease/heartbeat, cancellation request and structured errors. Redis alone
  is not the job record. Caches include source revision, BSL locale, reviewer approval, model,
  motion/rig/render configuration and licence status; edits/rights changes invalidate descendants.

## Planned independent states

Translation review: `draft -> needs_review -> in_review -> changes_requested -> needs_review`
or `in_review -> approved`; rejection is explicit. Any text/sign/motion/timeline/model change
invalidates downstream approval. Only a qualified BSL reviewer can approve a fixed revision.

Per-use rights: `unknown`, `allowed` or `prohibited`, with evidence/reviewer/scope. Copyright,
contractual acceptance and privacy are separate gates; future review/expiry workflows must not
substitute for an allowed per-use decision. Derived motion inherits source obligations;
extraction or anonymisation does not create usage rights.

Jobs: `queued -> running -> succeeded/failed/cancelled`; a retry is a new attempt from a durable
checkpoint, not a change to translation approval. A cancellation request is cooperative and
must prevent publication of incomplete output. Publishing requires approved translation,
permitted assets and successful synchronisation/export verification.

## Future privacy and deployment work

Private storage outside web roots, signed short-lived downloads, institutional SSO, least
privilege DB/application roles, encrypted transport/backups, configurable retention/deletion,
audit redaction, consent management and an institutional data protection assessment precede
real learner data. Dedicated unprivileged media containers need resource limits, safe argument
arrays, format validation, isolated temporary directories and no unnecessary network egress.
These are architecture requirements, not claims that Phase 1 implements them.

## Implemented Phase 2.1 boundary

`catalogue.providers` exposes independent BSLDict, observed open Corpus and custom institutional
providers with discovery/import, attribution, licence/media discovery, permission checks,
controlled downloads, verification, provenance and bounded UTF-8 EAF import. Original-media
discovery is distinct from operational permission. Corpus restricted activities are rejected.
Source IDs, raw fields and immutable manifest hashes are retained; public API summaries hide
private custom catalogues unless authenticated. No public upload, mutation or permission-edit API exists.

`LicencePermission` stores 14 uses with evidence, scope, legal domain, obligations, date/reviewer.
Per-asset contract acceptance is separate. Collection and item rights must both allow use;
derived/AI operations also require privacy-domain participant permission. A custom recording's
own written-reference scope must match its intended use. No actual human media is cleared.

`processing` contains independent transcript/time utilities, an explicitly synthetic motion
schema and immutable-input synthetic jobs. PostgreSQL persists attempts, results, checkpoints
and cancellation; chunk writes are atomic and repeated delivery does not duplicate results.
This small technical job is not a long-lecture translation scheduler, production lease service or
automatic linguistic review. `research/video` runs synthetic FFmpeg composition outside Django
and its ML dependencies, with no network during execution. It is not a signing renderer.

## Implemented Phase 2.2 motion boundary

`PrecomputedMotionProvider` extends the provider interface; `SignVerseProvider` imports the
inspected `bfi` inventory without manufacturing dictionary entries or fetching poses. `MotionAsset`
stores source references, separate motion licence, original metadata, payload integrity and optional
canonical document. `require_motion_use` combines motion, inherited media, participant and contract
gates. Motion access and original-video access are distinct; all actual human motion remains blocked.

`processing.motion` defines the bounded `bsl-motion/1` contract; `processing.dwpose` bridges only
authorised numeric JSON matching the inspected writer. No NPZ/pickle execution, model dependencies,
3D lifting or avatar retargeting is introduced. Nine source formats are registered; unimplemented
native decoding remains an opaque byte reference with unknown coordinates/kinematics retained in
source metadata. Metadata-only, verified-bytes and decoded-JSON states are independent of rights.

`/motion` is a local inspection page, defaulting to original synthetic geometry. Its only public
motion API produces that fixed synthetic fixture. Authorised real-data catalogue/preview endpoints
use session authentication and current permission checks. The page provides labelled channels,
timing controls, manual handedness inspection and quality warnings, not validated sign playback.
No public mutation, binary upload, rendering or publication path was added.


## Phase 4.0 private local translation research

The existing studio research boundary now has a versioned `bsl-research/1` workflow under
`studio.translation`: immutable source/context -> English surface analysis -> untrusted local model
proposal -> actual permitted dictionary references and licensed text RAG -> independent qualified
review. PostgreSQL stores drafts, immutable revisions, credential evidence, terminology and
linguistic resources with optional vector(384). Default retrieval is full-text; no semantic
embeddings or validated BSL references are fabricated. A pinned isolated CPU llama.cpp profile
serves read-only licensed Qwen weights without a published model port. `/translation` is the
private React Playground. No proposed gloss reaches the render scheduler; approved mapping still
requires a reviewed sign-to-permitted-motion registry, currently absent. Existing source rights,
recording privacy, capture isolation and avatar defaults remain unchanged. See
PHASE40_TRANSLATION_ENGINE.md, BSL_TRANSLATION_SCHEMA.md and RAG_ARCHITECTURE.md.
