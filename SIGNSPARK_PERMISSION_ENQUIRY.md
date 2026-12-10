# SignSparK permission and technical clarification enquiry

**UNSENT LOCAL DRAFT - 2026-12-08.** Replace organisation/contact placeholders before sending.
No permission has been received. This document does not authorise downloads or use.

Suggested recipient: Jianhe Low, `jianhe.low@surrey.ac.uk`, listed in the
[paper's author contact block](https://arxiv.org/html/2603.10446v4).
Please route rights questions to the institution and source-data rights holders; authorship
alone does not establish authority to grant every requested right.

Subject: SignSparK: written permission for internal BSL feasibility testing and downstream scope

Dear Jianhe and SignSparK team,

We are developing BSL-Lecture-Translator for an educational business:
[legal organisation name, country, website, responsible contact and email]. We request one written
clarification covering a small initial local test and separate future uses, to avoid repeated or
ambiguous requests. We do not assume that local testing, educational intent or no immediate revenue
makes our organisation eligible for non-commercial research terms.

The initial test would generate BSL motion from five original English sentences, retarget it to
our existing CC0 MakeHuman character and make private internal previews. We would not download
source-corpus recordings, extract a person's motion, redistribute weights/media, train/fine-tune
models, send lecture content to external services or publish output to learners. A later goal is
an avatar track alongside an authorised lecture, subject to separate rights and qualified BSL
review. No inference, weight/corpus-motion download or SMPL-X body-model download has occurred.

We inspected code commit `916402d0ecd6322fb4a9e5f513229a94a57bf4b6`, checkpoint revision
`b907f25f9bb9f5a0adcaf131a23a155dc471d9a8` in `LionelLow/SignSparK` (hand/body/face
`ema_0.9999_200000.pt`) and dataset card revision `9fe7e04ef59204c787cd6094c747f889efff6ba0`.
We understand Apache-2.0 code does not replace non-commercial research/source-data restrictions.

Please mark each scope allowed, prohibited or requiring a separate agreement, identify who can
grant it, and provide licence texts and conditions (attribution, participant rights, retention,
internal sharing, security, territory, duration, deletion, fees or other restrictions):

| Scope | Requested clarification |
|---|---|
| Research | May this educational business download/cache and execute the pinned three streams locally for the five-sentence feasibility test? Does organisational status exclude us under inherited terms? |
| Education | Are staff evaluation, classroom use and delivery to enrolled learners separate permissions? |
| Commercial use | Is a negotiated licence available for paid courses/services, and from whom? |
| Original video redistribution | Not needed for the initial test. Which source owners must authorise any future storage, internal sharing or redistribution? |
| Motion extraction | Not planned on restricted sources. What source-specific/participant permissions would future extraction require? |
| Model training | Not planned now. What separate agreement would future fine-tuning/training on cleared data or generated motion need? |
| Generated derivatives | May we retain numeric outputs, cache locally, retarget to MakeHuman, share within an authorised team and render private videos? What restrictions follow generated assets? |
| Production deployment | What additional grant covers public/learner videos, downloadable assets and hosted inference? May output assets be distributed separately from weights? |

Please distinguish checkpoint, output and original-data rights. The model card lists
CSL-Daily/How2Sign/BOBSL; the repository actual-training note adds CSL-News and excludes PHOENIX,
while its licence paragraph names PHOENIX too. Which contributed to these exact checkpoints?
Which agreements apply to a checkpoint-only user who never accesses recordings? BOBSL standard
access excludes commercial organisations and independent researchers. Can you authorise our use,
or must BBC/BOBSL, CSL-Daily, How2Sign, CSL-News, PHOENIX or other rights holders separately agree?
Please provide the applicable documents/contacts. Also distinguish SMPL-X/MANO/FLAME/SMPLFX
software/model requirements from checkpoint rights.

For a minimal valid test, please clarify:

1. The **exact BSL training-record language string** and distinct ASL string; whether language
   conditioning was enabled in these released weights; checkpoint training/inference configs,
   corpus-language mapping and pinned text encoder/tokenizer. We will not guess or substitute ASL.
2. A supported arbitrary-English dataset-free entry point without LMDB/reference human poses or
   keyframes. Does `keyframes_mask_all=True` remove all reference-motion conditioning? Specify
   empty shape-container/mask requirements if any; we will not insert synthetic reference movement
   and describe it as text-only generation.
3. Whether length is independently predicted or caller-specified; verified source FPS/timebase
   and how stream/hand-pair IDs and lengths align. Cue length cannot establish natural signing length.
4. Body order after `body_pose[:, 11*6:]`, finger order, L/R pairing, row Rot6D, left-hand
   conjugation, local/global conventions, rest pose, bone axes, units, normalisation and the
   50 facial coefficients. Is an authorised coordinate/rest specification available without
   downloading restricted body models?
5. Actual minimum CPU/RAM or GPU/VRAM for sequential batch-one inference, CPU support and tested
   reduced precision. Our host has 32 GiB RAM (about 6.6 GiB free during inspection) and GTX 660/2 GiB.
   Is a minimal offline runner available? We must measure compatibility and peak memory first.

Initial original inputs:

- Hello. Welcome to today's lecture.
- The meeting will start tomorrow.
- We need to identify the risks.
- The project is over budget.
- Please review the project schedule.

Research previews would carry “AI-GENERATED SIGNING — NOT LINGUISTICALLY VALIDATED”. We will
not claim BSL correctness before independent qualified review. Please identify what you can
authorise, what requires another rights holder and what remains unavailable. A pilot grant would
not be interpreted as permission for future use; unresolved scopes will remain blocked.

Thank you,
[responsible person's name, role, legal organisation, contact details]

---

Sending is a separate user action. No email tool was used, agreement accepted or reply invented.
Permissions remain as recorded in SIGNSPARK_LICENCE_AUDIT.md.
