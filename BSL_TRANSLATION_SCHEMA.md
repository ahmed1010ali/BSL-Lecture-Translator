# Private translation research schema — Phase 4.0

The target is always `bfi`. Every document carries **EXPERIMENTAL TRANSLATION — NOT VALIDATED BSL**,
`validated_bsl: false`, `animation_eligible: false`, `learner_distribution_allowed: false` and
`reference_bsl: null`. A qualified review of a private representation does not lift these gates.

The canonical definitions are in `backend/studio/translation/schema.py`. `prepare_phase40` writes
JSON Schema Draft 2020-12 files to `artifacts/translation/phase40/`: `translation.schema.json`
and `provider-payload.schema.json`. An authenticated GET of `/api/studio/translation/schema/`
returns the document schema. Runtime validation also enforces referenced sign IDs, unique JSON
keys, integer IDs (excluding booleans/floats), unique spatial referents and meaningful bounded strings.

## Source and proposal

| Location | Contents | Ownership |
|---|---|---|
| `source` | segment ID, exact English, speaker, original start/end milliseconds, previous/following context | Server; immutable across corrections |
| `semantic_analysis` | English negation, number/time tokens, question/conditional/referent flags | Deterministic English surface analysis; no claim of BSL grammar |
| `proposal.intended_meaning` | Provisional interpretation, at most 2,000 characters | Untrusted model or human proposal |
| `proposal.provisional_gloss_sequence` | Up to 30 provisional strings | Unverified; no automatic animation |
| `proposal.candidate_sign_ids` | Up to 30 actual allowed catalogue IDs | Runtime checked against live permitted `bfi` entries |
| `proposal.spatial_references` | `referent_id`, nullable `description`, `locus`, `scope` | Unique bounded referents; unresolved values allowed |
| `proposal.non_manual_markers` | nullable `marker`, `linguistic_function`, `scope` | Requires qualified interpretation |
| `proposal.facial_expression_requirements` | nullable `description`, `scope` | No emotion-to-BSL rule is assumed |
| Remaining proposal fields | fingerspelling candidates, ambiguous concepts, alternative interpretations | Empty lists are valid; invention is not required |
| `unsupported_terminology` | term, registry/domain/handling request and reason | Server flags English coverage and specialist needs |
| `dictionary_candidates`, `knowledge_sources` | actual IDs and attributed source/licence/version snapshots | Live rights rechecked before return/read/export |
| `provenance` | provider, model, checkpoint/prompt hashes, prompt version/mode, raw output and performance | Server-owned, retained for failures too |

Manual English is bounded to 4,000 characters, each adjacent context to 4,000. Untimed text has
two null timestamps, rather than fabricated zero-duration timing. Timed segments require integer
`0 <= start_ms < end_ms <= 10,800,000`. Owned, permitted transcript selection loads the original
cue, speaker/timing and adjacent cues on the server. Context is never silently truncated to fit
the model: a prompt budget failure is recorded explicitly.

The model receives only the nine proposal fields, never review/provenance authority. Unknown or
extra fields and unavailable IDs reject its payload. `model_output_valid: false` distinguishes
an invalid/incomplete raw response from the safe empty proposal in a schema-valid server record.
`null` means no model generation. These outcomes are not linguistic scores.

## Revisions and qualified decisions

POST creates a draft and revision 1 atomically. PATCH requires the current integer `revision` and
one of `correct`, `assign`, `approve`, `reject`; stale writes return 409. Source, provenance and
approval flags cannot be overwritten by clients. Corrections append a complete proposal and
reasoned notes. Terminology can be explicitly resolved for review; the owner cannot approve it.

Only an assigned independent reviewer with current, administratively verified BSL credential
evidence can decide. Approval additionally requires resolved meaning/gloss/ambiguity/terminology
and confirmations for meaning, grammar, space, non-manuals, terminology, sign choices and omissions.
Each immutable revision stores actor, notes, checklist, qualification link and an evidence-hash/
verifier/expiry snapshot. Revocation, expiry, inactive accounts or changed credential evidence
invalidate effective approval; later edits require review again. Original raw-model provenance
remains separate from human corrections. No real qualified reviewer is configured yet.

JSON and formula-neutralised CSV exports are owner-only private research records with history,
not learner assets. Mapping checks require current qualified approval and still return 409 until
reviewed sign-to-permitted-motion bindings exist. No render is queued by these endpoints.
