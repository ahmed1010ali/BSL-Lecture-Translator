# BSL generator comparison

2026-12-08. Current official-source audit, **not an inference benchmark**. No candidate
produced project output. Provider claims below have not been independently validated on
the academic passage. Unknown rights remain blocked. Source snapshots, retrieval dates,
URLs and SHA-256 values are in `artifacts/translation/phase50/source-receipt.json`.

## Execution and language evidence

| Candidate | Production direction and BSL evidence | Executable/checkpoint and execution | Reference inputs, output, duration and hardware | Decision now |
| --- | --- | --- | --- | --- |
| SignSparK | Research multilingual text-to-motion, including claimed BSL; exact supported BSL conditioning remains unresolved | Public code/card; restricted research checkpoint. No permission response supplied | Existing reference/calibration and dataset-free inference questions remain open; motion requires retargeting. Natural duration/continuous academic generation unmeasured. Local GPU compatibility unresolved | Keep existing NO-GO; no weights downloaded or inference executed |
| UK SignGPT | BSL-English research programme with signing production objectives | Official page still announces forthcoming code/data; no usable pretrained BSL inference release established | Manual/non-manual and spatial research goals; output interface, references, duration, continuous limits and hardware unpublished | Research watchlist, not an executable engine |
| Stable Signer | Text/prompt-to-gloss-to-pose-to-video; inspected defaults use **ASL WLASL**, paper evaluates How2Sign ASL | Actual pipeline source now public in the linked Hugging Face dataset repository; T5 and One-to-All components referenced. No verified BSL checkpoint/config | Pose dictionary/NPZ clips plus reference image; pose and refined MP4 outputs. CUDA pipeline, 1.3B video stage; verified minimum VRAM/CPU support and natural continuous BSL duration unavailable | Do not substitute ASL or assemble new BSL motion data |
| SignLLM | Research multilingual production; released Prompt2Sign language list does not establish BSL | Official project says model will not be open sourced; public preprocessing/data is not pretrained SignLLM inference | Research pose outputs; no executable BSL duration, reference-free contract or supported hardware established | Not locally runnable BSL |
| Signapse SignStream | Hosted English-to-BSL video, Digital Signers; AI-only Chat and live streaming | Account-gated Chat and Dev/API; no public weights or local deployment | No user reference motion advertised. Video/streams; Dev RTMP/SRT/HLS. Exact Chat text limit, actual output FPS/resolution and passage duration unknown; vendor operates compute | Best conditional zero-cost experiment; account and free export entitlement missing |
| Signapse SignStudio | Hosted BSL post-production from text/documents/audio/video; automatic, reviewed and fully human options differ | Self-service account; enterprise API access by arrangement, no verified public inference contract | No user reference motion advertised. Downloadable video, plan-specific SD/HD/4K; provider FAQ states no video-length limit. Natural generated duration/FPS/codec unmeasured; hosted compute | Potential educational procurement path, not a confirmed free trial |
| Signa AI | English `en` to British `bfi` claimed; documented implementation signs English words in order and skips unknown words | Hosted bearer-key API; no public checkpoint. Enterprise on-premises deployment advertised, not a downloadable local model | SGN 2D landmarks and MP4; sentence/caption oriented. Provider video limit about 80 seconds. No supplied reference required by API; hosted/on-prem hardware specification unknown | Lexical behaviour fails this phase's contextual-translation requirement |
| Silence Speaks | Provider advertises text/voice/video-to-signing; BSL is explicit on its official BSL landing page | Demo/contact route, no verified public BSL checkpoint or self-service API | Photorealistic/animated avatar offering; reference requirements, export contract, natural duration, continuous limits and hardware unknown | Requires provider access and written product terms |
| Robotica | BSL production offerings for correspondence, notices and announcements | Public product information; no verified public pretrained checkpoint or documented callable interface | Outputs and end-to-end academic-passage limits, references and hardware not established | Contact-only candidate, not demonstrated executable access |
| Talksign | Production product exists, but current site labels **BSL in development**, ASL live | No verified released BSL route | BSL format, natural duration, reference needs and hardware not established | Exclude from present BSL experiment |
| SIGNATURE-BSL | BSL virtual-human/capture research demonstrator | No verified general English-to-BSL pretrained inference release | Capture/replay research is not an arbitrary-text generation contract; duration/hardware unknown | Research watchlist |

Primary references: [SignSparK card](https://huggingface.co/LionelLow/SignSparK),
[UK SignGPT](https://cogvis-cvssp.github.io/signgpt/index.html),
[Stable Signer project](https://stablesigner.github.io/),
[Stable Signer paper](https://arxiv.org/abs/2512.04048v2),
[SignLLM project](https://signllm.github.io/),
[Prompt2Sign](https://github.com/SignLLM/Prompt2Sign),
[Silence Speaks](https://silencespeaks.io/),
[official BSL landing page](https://silence-speaks.ghost.io/),
[Robotica](https://robotica.ml/), [Talksign](https://www.talksign.co/),
[SIGNATURE-BSL](https://iet.open.ac.uk/projects/signature-bsl).
Recognition-only namesakes and video-to-text systems are excluded.

## Stable Signer: actual code inspection

Inspected only small source files at repository revision
`a16e5a28ada305d3de4e6aafbf2285db7bd787d4`; no model, image, motion NPZ or video downloaded.
`pipeline01_text2gloss.py` and `pipeline02_gloss2pose.py` default to `WLASL_train.json`;
the latter retrieves per-gloss NPZ motion. `pipeline03_pose2video.sh` requires pose video
and a reference image and invokes CUDA One-to-All inference. This is actual released
source, but it does not establish a licensed BSL production configuration. The paper's
reported ASL results cannot validate BSL. [Pinned source tree](https://huggingface.co/datasets/SignerX/StableSigner/tree/a16e5a28ada305d3de4e6aafbf2285db7bd787d4),
[WLASL official description and non-commercial data terms](https://github.com/dxli94/WLASL).

The vendored One-to-All README states Apache-2.0 for that component and links video-model
checkpoints; this does not license every Stable Signer component, motion source or generated
BSL output. A complete root/component/data/output grant was not established. No installation
or model execution was attempted. Existing GTX 660 / 2 GiB observations are historical;
no compatible local run has been demonstrated.

## Signa: exact API and translation limitations

Documented request is `POST https://api.usesigna.org/v1/sign`, JSON with `text`,
explicit `from: "en"`, `to: "bfi"`, and bearer authentication. Omitting language fields
selects Rwandan defaults. Response is `application/vnd.signa.sgn`. Documentation describes
punctuation removal, English-order lexical lookup and omission of unsignable words;
multi-sentence input is not evidence of contextual discourse translation. No independently
qualified BSL evaluation of this benchmark exists. [Sign endpoint](https://usesigna.org/en/docs/sign),
[language codes](https://usesigna.org/en/docs/languages).

SGN1 uses little-endian word segments: frame dimensions, FPS times 100, frame count,
8 body points, one face-centre point and 21 points per hand, delta x/y and confidence.
It does not supply a full facial rig or 3D bone rotations. The playback example suggests
1.25x speed and short inter-word blending; this project must not adopt that as natural
BSL timing. [SGN specification](https://usesigna.org/en/docs/sgn-format).

`POST /v1/sign/video` takes raw SGN, `application/octet-stream`, returning silent
H.264 MP4, documented 720x960, usually 25 fps, signing duration plus a one-second ending
hold, approximately 80-second maximum and plan-dependent watermark. These are published
specifications, not measurements. Numeric maximum JSON characters/bytes is not established;
the recommendation is short sentences/captions of a few hundred characters. No request
was sent. [Video API](https://usesigna.org/en/docs/videos),
[errors/limits](https://usesigna.org/en/docs/errors),
[API reference](https://usesigna.org/en/docs/api-reference).

API trial access requires provider-arranged keys/quotas; free web usage does not establish
free API video access. Published web allowance is 6,000 characters/month; Pro is
25,000 RWF/month (provider approximates USD 20), 25,000 characters and clean export/embed.
Schools/Deaf-community applicants may request 50% off. Enterprise advertises on-premises
deployment. Business API rates are negotiated separately. [Access](https://usesigna.org/en/docs/keys),
[pricing](https://usesigna.org/en/pricing).

The December 3, 2026 terms retain users' input rights but restrict using the app/outputs
for resale or a competing service without written permission. Educational-commercial
lecture compositing and production rights are not established by a free preview or paid
export button. [Signa terms](https://usesigna.org/terms-of-service).

## Signapse: access, prices and output rights

SignStream Chat advertises 60 free seconds weekly, multiple Digital Signers and downloads;
the release article also associates additional generation/downloads with paid credits.
Exact free-download entitlement, signer choices, whole-passage limit and natural duration
must be checked in the account. `https://stream.signapse.com/` returned a login form on
this audit; the official workflow requires a dedicated SignStream account. None is available.
AI-only output has no per-output human grammar/quality check. Provider collaboration with
Deaf interpreters is not qualified acceptance of our passage.
[Chat announcement](https://www.signapse.ai/new/signstream-chat-instant-messaging-translator-for-sign-language),
[SignStream product and access workflow](https://www.signapse.ai/signstream-api).

An official integration article illustrates a WebSocket `LiveTranslation` message with
`responseFormat: "mp4"` and a presigned SD video URL. This is evidence of a vendor MP4
delivery example, not a verified current callable endpoint or free Chat download contract.
No undocumented endpoints were guessed. [Vendor MP4 example](https://www.signapse.ai/post/unlock-instant-bsl-access-how-the-signstream-api-brings-real-time-british-sign-language-translation-to-your-app).

SignStudio offers BSL post-production and human review as an option. Record the actual
mode: a human-created result cannot prove automatic inference. Enterprise API integration
needs provider documentation. The public platform advertises downloadable output and a
3-5-working-day turnaround; it is not evidence of measured inference latency.
[SignStudio platform](https://www.signapse.ai/signstudio-platform).

| Published rate basis | 30 seconds | 5 minutes | 120 minutes |
| --- | ---: | ---: | ---: |
| SignStream first published tier, USD 2/minute | USD 1 | USD 10 | USD 240 |
| SignStudio Starter add-on, USD 10/minute | USD 5 | USD 50 | USD 1,200 |

These are **conditional arithmetic estimates**, assuming prorated billable minutes.
Actual rounding, minimum credits, tax, review, input/output-duration billing and longer
natural signing could change costs. No quote accepted and no purchase made.
SignStream publishes lower volume rates of USD 1.75 and USD 1.50/minute. SignStudio Starter
is USD 0 subscription with paid add-on minutes; included free generation is not established.
Team is USD 390/month with 400 AI minutes/year, Enterprise USD 780/month with 1,200/year;
published subscriptions require 12 months (USD 4,680 / USD 9,360 base respectively).
No verified institutional discount or automatic educational redistribution grant was found.
[SignStream pricing](https://www.signapse.ai/signstream-pricing),
[SignStudio pricing](https://www.signapse.ai/signstudio-monthly-pricing).

Product-specific terms were followed through to their full PDFs, not inferred from
marketing or the older general website terms:

- [SignStream terms, June 26, 2026](https://www.signapse.ai/signstream-terms-and-conditions):
  sections 2, 3 and 7 limit content use, commercial exploitation and automated access.
- [SignStudio terms, November 10, 2026](https://www.signapse.ai/signstudio-terms-and-conditions):
  similar content/commercial and automation restrictions; no blanket output-specific
  educational lecture redistribution grant identified.

Both permit limited properly accessed content downloads in their stated scope; neither
establishes a free downloadable AI output entitlement for this account or broad learner
distribution/compositing rights. Promotional shareability and restrictive terms need
product-specific clarification. Do not automate the consumer UI or treat enterprise API
marketing as an override. A user-performed permitted trial is distinct from production
API permission. PDFs and rendered relevant pages are retained in `evidence/`.

## Remaining candidates: rights and evaluation

SignSparK remains subject to the existing research/non-commercial and unresolved source
constraints; its unsent enquiry remains unsent. No author reply exists here. Card/code pins
remain `b907f25f9bb9f5a0adcaf131a23a155dc471d9a8` /
`916402d0ecd6322fb4a9e5f513229a94a57bf4b6`.

Prompt2Sign's actual licence is **CC BY-NC-SA 4.0**, not a commercial model/output grant.
The released language list is ASL, German, Swiss German, Swiss French, Swiss Italian,
Argentine, Korean and Turkish sign languages. A BSL corpus in a comparison table does
not establish BSL inference. [Released README](https://github.com/SignLLM/Prompt2Sign),
[licence](https://github.com/SignLLM/Prompt2Sign/blob/main/LICENSE).

For UK SignGPT, Silence Speaks, Robotica, Talksign BSL and SIGNATURE-BSL, this audit did
not establish a combination of available BSL execution, usable pretrained access, price,
educational/commercial output retention/compositing rights and passage-level independent
BSL evaluation. These fields remain **unknown**, not free/allowed/zero. No demo request,
email or account creation was submitted. No claim of comprehensive absence across the
internet is made; these are the inspected official sources on the stated date.
