# Phase 3 translation research boundary

The previous [TRANSLATION_MODEL_AUDIT.md](TRANSLATION_MODEL_AUDIT.md) remains applicable:
no validated local English-to-BSL lecture checkpoint or permitted production motion inventory
has been established. A language-model gloss is not a linguistically reviewed BSL translation.

Actual assessment on 2026-12-06 found no Ollama executable/installation and connection refused
on localhost:11434. No available local model could be evaluated. No model was automatically
downloaded. Translation quality, BLEU, accuracy and linguistic approval are **not measured**;
none is fabricated or inferred from successful technical rendering.

## Implemented research provider

`studio.research` exposes a manual research record and an optional local Ollama adapter. It
lists already installed models via `/api/tags`; only a returned model name may be sent to
`/api/generate`. There is no pull/install endpoint, paid API, external translation request or
automatic model recommendation. `OLLAMA_URL` is an operator-controlled setting, never a
URL supplied by an API user. Keep it pointed at a trusted local installation.

The structured result records source sentence, original timestamps, context, provisional gloss
(null without actual inference), actual candidate dictionary IDs, ambiguity, unsupported English
terms, non-manual/spatial review requirements, provider errors, review status and a null BSL
reference. English-label candidates come directly from PostgreSQL; an LLM cannot create IDs.
Candidate matching is unverified vocabulary lookup and confers no motion or linguistic rights.
The conservative ambiguity list includes all source tokens pending qualified review.

Authenticated private drafts and reviewer notes are available in the Translation Playground.
Notes cannot grant qualified approval; all drafts remain `needs_qualified_bsl_review`,
`export_eligible=false`, `validated_bsl=false`. No render task imports or consumes a draft or
gloss. The timeline accepts only the original synthetic exercise asset. This is an interface for
future qualified reviewers; qualification verification and a linguistic approval workflow remain
future work before any genuine BSL publication.

## Evaluation material

`research/studio/evaluation.json` contains **15 original English prompts**: five each for Project
Controls, Project Management and Marketing. They include uncertainty, temporal dependencies,
questions, negation and technical terminology. Every `reference_bsl` and the BSL reviewer field
are null. Qualified BSL reviewers must supply meaningful references and assess grammar,
handshape, orientation, movement, location, non-manual markers and spatial reference before
linguistic metrics can be interpreted. These prompts are not training data or reference signs.
