# BSL Lecture Translator contributor instructions

## Scope and phase gate

The active scope is **Phase 4.4: independent signing-video delivery**, explicitly requested after
the Phase 4.3 assessment. Implement/test owner-scoped video intake, immutable transcript/alignment
bindings, direct FFmpeg composition, minimal existing-studio controls and actual 30-second original
counter-fixture experiments. The explicit request authorises starting the necessary project
services; stop only those started for this phase afterward, preserving data. Technical footage
must stay `und`, non-linguistic and prohibited for learner approval. Use separate lecture/track
rights and live review/revocation checks. No remote fetch/upload, paid API, new model or two-hour
render. Preserve avatar appearance, synthetic workflow and all previous artifacts. SignSparK
remains NO-GO; do not weaken its provider, guess tags or calibrate restricted sources. Stop after
technical delivery results; genuine BSL generation and qualified acceptance remain separate.

Historical Phase 4.2 scope: **specialised BSL text-to-motion feasibility**, explicitly requested
after Phase 4.0. Read PHASE42_SIGNSPARK_FEASIBILITY.md and GO_NO_GO_RECOMMENDATION.md. Public
SignSparK source/card inspection, an independent blocked provider, mathematical conversion tests
and transcript timing review are authorised. Exact BSL conditioning, business-use permission,
dataset-free inference and real source calibration remain unresolved. Do not guess a language
tag, download/execute restricted weights or motion, substitute synthetic output, train models,
redesign the avatar/infrastructure or run another general LLM experiment/two-hour render.
Keep project services stopped and stop for feasibility review. The permission enquiry is an
unsent draft; do not send messages without explicit authorisation. Synthetic tests do not satisfy
real inference/avatar acceptance. Preserve all earlier rights boundaries and capture defaults.

Historical Phase 4.0 scope: **local English-to-BSL translation research**, explicitly requested
after Phase 3.3. Reuse the stable avatar/capture configuration. Local licensed CPU language-model
inference, original English evaluation inputs, source-audited text retrieval, a private versioned
Playground and independent qualified review are authorised. No fine-tuning, restricted signing
media/motion, learner publication, automatic animation from proposals or new two-hour render.
Do not claim JSON validity or synthetic review tests establish BSL correctness. Stop for review
before a later phase. Read the Phase 4 reports and preserve all previous rights boundaries.

Historical Phase 3 scope: private avatar-to-avatar retargeting experiments, explicitly authorised
after the Phase 1 gate passed. Read PROJECT_PLAN.md, DEVELOPMENT_STATUS.md, ENVIRONMENT.md,
LICENSING.md and DATASET_AUDIT.md. The explicit Phase 2.1 request authorises transcript/timeline,
dictionary search, motion schema, synthetic compositing and durable checkpoint work while
rights are unresolved. Phase 2.2 additionally authorises metadata-only SignVerse/alternative
investigation, a precomputed-motion ingestion boundary and local landmark inspection with
synthetic fallback. Preserve native formats and original timing/coordinates; do not load unsafe
NPZ/pickle in Django or install ML stacks for an unverified format. Phase 3 explicitly authorises
licensed generic avatars, synthetic 3D retargeting, isolated Blender rendering, authorised lecture
intake, synchronisation/export and research-only provisional translation/review. Reuse existing
parsers, permissions and durable jobs. No unreviewed gloss may drive educational exports.
Never claim technical animation is genuine or linguistically approved BSL. Original-media
rights remain separate from metadata and avatar rights.
The user confirmed no existing video-provider permissions: keep uncleared media blocked.
Phase 3.1 authorises a licensed professional avatar replacement, calibrated rigs, short synthetic
visual acceptance videos and studio/compositing controls. Preserve the existing long-duration
pipeline but do not run another two-hour render. Prioritise direct inspection of actual frames;
passing tests alone does not establish appearance or linguistic quality. Do not advance phases
until the short demonstration artefacts are produced for human review.
Phase 3.2 preserves the approved MakeHuman appearance and adds an isolated local capture
provider, private file-specific authorised intake, confidence-aware filtering, calibrated
retargeting and short comparison artefacts. Synthetic fixtures do not validate human motion.
Without an authorised human recording, implement/test the workflow and report human acceptance
pending. Do not use blocked datasets, send recordings externally or run another two-hour render.
Phase 3.3 permits a source-specific local HandTalk experiment only after actual permission is
established. Local-only intent is not a grant. The current supplied file has no exact-file review
and remains blocked after header/hash inspection. Continue independent testing on the explicitly
authorised project CG control, keep its outputs separate/labelled/private and preserve the native
character. Do not publish media, train models, import experimental signs or advance phases.
Zero velocity warnings or landmark availability do not establish accurate replication. Report
reference-based errors and visual failures; candidate configurations/providers need review before
promotion. See PHASE33_HANDTALK_EXPERIMENT.md for actual results and unresolved source rights.

## Linguistic integrity

- BSL (`bfi`) is mandatory. Never substitute ASL (`ase`) or another sign language.
- English token lookup, sign concatenation, fingerspelling and an LLM gloss are not a
  validated BSL translation. Never label generated output validated automatically.
- Future translations require qualified BSL review of meaning, grammar, spatial reference,
  non-manual markers, handshape, orientation, movement and location.
- Flag unsupported terminology. Do not invent signs or silently drop unknown words.
- Keep translation review, asset rights and job execution states independent.

## Engineering

- Keep references read-only and excluded from application builds and commits. Do not run
  reference video downloaders or import reference packages into Django. Convert the official
  metadata in a separate no-network restricted-unpickler container; Django accepts validated
  JSON only. Never expose pickle loading through an API or run unrestricted pickle.load.
- Do not copy datasets, motion, weights, fonts or avatars without documented rights.
  LICENSING.md and provenance/registry.json record unresolved items as blocked.
- Core web dependencies belong in backend/requirements.in. Resolve and commit the lock
  files after changes; do not mix CUDA/PyTorch/MMPose/legacy Conda dependencies into them.
- React/TypeScript lives in frontend. Store exact direct pins and package-lock.json.
- No paid external API or automatic model download by default.
- Never commit credentials, lecture content or personal data. Keep ports on loopback.
- Implement automated tests for every implemented module. Exercise error paths and
  authentication boundaries. Report exactly what ran; mocks are not integration evidence.
- Record decisions, failed attempts and unresolved dependencies in DEVELOPMENT_STATUS.md.
- CI includes a real Docker integration check. Never call Phase 1 accepted with that check
  unrun or failing. Never call the platform production-ready during environment setup.

## Checks

Run `.venv/Scripts/python.exe -m pytest`, `.venv/Scripts/ruff.exe check .`,
`.venv/Scripts/python.exe -m pip check`, and
`.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test`.
From frontend run `npm.cmd test` and `npm.cmd run build` on Windows (`npm` on Linux).
Run the Compose integration steps in README.md when changing infrastructure.
