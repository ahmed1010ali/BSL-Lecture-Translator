# Phase 4.0 — Local translation research engine

Implemented a private, local English-to-`bfi` proposal workflow for qualified review. It does not
establish linguistic correctness, learner suitability or production BSL translation. The stable
MakeHuman character, motion defaults and existing render/export pipeline were retained. No new
video render, fine-tuning, restricted source extraction or external inference was performed.

## Existing functionality and reuse

The audit read AGENTS, the project/status/environment/licensing/dataset documents,
`TRANSLATION_MODEL_AUDIT.md`, `TRANSLATION_EXPERIMENT.md` and existing studio research/API/UI code.
The earlier `studio.research.provisional` flow already preserved source timing/context, selected
actual permitted BSLDict IDs, optionally called local Ollama and permanently blocked animation.
It lacked a formal rich proposal schema, installed-model evaluation, revisioned independent
review, licensed text retrieval, academic term registry and comparative evaluation receipts.

Those boundaries were reused: existing catalogue/rights functions, `TranslationDraft`, owner
sessions/CSRF, lecture transcript/authorisation checks, durable infrastructure and the studio UI.
Legacy research records remain readable; their notes-only endpoint rejects new versioned drafts
so that corrections cannot bypass revision history. No capture engine or avatar was rebuilt.

## Modules and data flow

1. `source_for` loads manual English or an owned permitted transcript cue, preserving original
   timing, speaker and adjacent context; no fabricated timestamps for untimed input.
2. `engine.semantic_analysis` records deterministic English surface features. Intended meaning
   is a separate untrusted model/human field, not a certified semantic parse.
3. `providers.LocalProvider` discovers actual installed models in local llama.cpp or Ollama;
   there is no paid API, automatic pull, redirect or external fallback.
4. `retrieval` supplies live permitted `bfi` dictionary metadata and, in B/C, attributed licensed
   linguistic references. Dictionary IDs must exist; an English label is only a lexical candidate.
5. `schema` validates the bounded proposal and full server-owned document, including unresolved
   spatial, non-manual and facial fields. Failures keep raw output/error and never become success.
6. `review` appends revisions, prevents stale writes/self-approval, checks independent verified
   reviewer credentials and retains decision evidence/checklists. Corrections invalidate approval.
7. Mapping checks require approval and separately permitted reviewed motion bindings. None exist
   for the proposed translations; the endpoint reports that blocker and schedules no animation.

New migrations add independent reviewer qualifications, immutable translation revisions,
licensed linguistic resources with nullable pgvector storage and original English terminology.
All source models/recordings, credentials and generated outputs remain Git/Docker-build excluded.

## Playground and API

Open `http://localhost:5173/translation` after the README startup commands, or follow the link in
the existing studio Translation Playground tab. Sign in with your local Django account. Input,
context, nullable original timing, owned transcript selection, actual model/condition selection,
private history/comparison, dictionary lookup, unsupported terms, correction JSON, reviewer
assignment, checklist decisions and JSON/CSV exports are functional. Unavailable providers and
missing verified reviewers are explicit. The label **EXPERIMENTAL TRANSLATION — NOT VALIDATED BSL**
is always visible. No animation or learner-publication button is offered.

Seven authenticated route families under `/api/studio/translation/` cover status, schema,
draft list/create, draft detail/revision, dictionary lookup, private export and mapping checks.
Generation is throttled at 12 requests/minute per account. The local OpenAPI now documents 33
route families. Session/CSRF protection and owner/assigned-reviewer permissions apply; exports
are owner-only and permission-rechecked. Provider URLs are operator-configured local allowlist
hosts only, HTTP responses are bounded and HTTP proxy/redirect use is disabled.

The optional pinned `llm` Compose profile runs CPU inference on an internal Docker network,
with read-only weights, no GPU, eight CPUs and a 4-GiB limit. Its final definition publishes no
model port. Only the existing authenticated API/frontend are exposed on loopback. Diagnostics,
models, native hardware observations and actual failed attempts are documented in
[LOCAL_LLM_ASSESSMENT](LOCAL_LLM_ASSESSMENT.md).

## Evidence and remaining gates

The 100 original academic English inputs and actual A/B/C/D results live in the ignored local
`artifacts/translation/phase40/` directory. See [evaluation](TRANSLATION_EVALUATION_REPORT.md),
[schema](BSL_TRANSLATION_SCHEMA.md), [retrieval](RAG_ARCHITECTURE.md),
[terminology](ACADEMIC_TERMINOLOGY_REPORT.md), [model research](BSL_MODEL_RESEARCH.md) and
[wrist audit](WRIST_ERROR_MEASUREMENT_AUDIT.md). Exact final checks and shutdown evidence are
recorded in DEVELOPMENT_STATUS. Technical review tests use explicitly synthetic, source-bound
credentials, subsequently revoked; no qualified human BSL review was performed.

Progress beyond research still requires qualified BSL/Deaf-user evaluation, authoritative reference
translations, broader authorised linguistic examples and separately cleared motion/animation
bindings. Existing HandTalk, SignVerse and original dictionary-video restrictions remain enforced.


## Final technical verification

309 Python tests and 31 frontend tests passed, together with Ruff, dependency consistency,
Django checks, migration drift check and frontend build. Actual PostgreSQL/pgvector, Redis,
Celery and Channels smoke checks passed; the live private workflow also passed source/ID/CSRF/
owner checks, synthetic independent-review/history/revocation and no-render-dispatch checks.
The frontend route/modules/styles/session proxy were served successfully. The previous capture
image still passes its Django compatibility check. Browser visual acceptance remains unverified
because the browser access host was unavailable. The existing shared-avatar bundle-size warning
remains non-failing.

The complete research comparison produced 344/400 valid original JSON outputs and 56 truncated
failures. Two nonempty gloss fields contained English/context sentences, and no linguistic success
was established. No real qualified human review, authoritative BSL reference, approved retrieval
example, semantic embedding, production release or translation-driven animation was fabricated.

Project services were stopped after verification, with data/volumes preserved; see
`artifacts/phase40-services-stopped.json` and README startup commands.
