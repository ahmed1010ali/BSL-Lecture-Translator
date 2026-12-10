# Initial reference audit

Audited 2026-12-05. This is a Phase 1 source/dependency/licence assessment, not execution
of the research systems or the full Phase 2 per-asset audit. No reference code, weights,
dataset, avatar, font or motion is imported into the new application. Source checkouts
are quarantined under ignored `references/` and excluded from Docker contexts.

## Revisions and method

| Repository | Inspected commit |
|---|---|
| [aws-samples/genai-asl-avatar-generator](https://github.com/aws-samples/genai-asl-avatar-generator) | `4e94f3fc8ceb417d669b5a07727b428e86fe6f18` |
| [gulvarol/bsldict](https://github.com/gulvarol/bsldict) | `8629693ae210062a7cdb41373123ba2ca4e5d856` |
| [sign-language-processing/spoken-to-signed-translation](https://github.com/sign-language-processing/spoken-to-signed-translation) | `293490b751046de3628ae4fad801a1c7e8c84246` |
| [AWS ASL 3D guidance](https://github.com/aws-solutions-library-samples/guidance-for-american-sign-language-3d-avatar-translator-on-aws) | `0d38310376db63d245c78e12cc1c6fa29832446b` |
| [zhan-a/Kozha](https://github.com/zhan-a/Kozha) | `ce93d533b24740879df1e84cbb5341dfa575fc1f` |

Read README/licence/dependency declarations, traced representative translation/lookup/
rendering source paths, and inspected model/dataset download declarations. The first four
checkouts were supplied; missing Kozha was fetched with sparse checkout. Its server,
authoring backend and extension source were inspected; datasets were not checked out.
`git show` read the credits and font licence pointer as text. Reference code was not installed
or run. Download URLs and README coverage counts are declarations, not verified live
availability or independently measured vocabulary coverage. No large model/data download
was performed. See provenance/reference-inventory.json for source hashes and tree status.

## GenASL

Evidence paths at the recorded revision: `README.md`, `LICENSE`, `frontend/package.json`,
`dataprep/{env_setup.cmd,requirements.txt,create_pose_videos.py,create_sign_videos.py}`,
`backend/functions/{text2gloss,gloss2pose,process_transcription}/app.py` and their requirements.

- **Actual implementation:** ASL, with Amazon Transcribe, Bedrock, S3 and DynamoDB.
  `text2gloss/app.py` calls Bedrock Claude 3.5 Sonnet (`anthropic.claude-3-5-sonnet-20240620-v1:0`).
  `gloss2pose/app.py` splits on spaces, selects the first matching SignID, falls back to
  per-letter lookup and concatenates stored videos. Missing letters can disappear.
  Its FFmpeg command uses `shell=True` and a hardcoded `/opt/homebrew/bin/ffmpeg` path.
- **Pose/render boundary:** `create_pose_videos.py` loads MMPose whole-body RTMPose and
  Faster R-CNN detector checkpoints, then writes visualised keypoint frames. This is not
  demonstrated Blender rig retargeting or a linguistically validated expressive BSL avatar.
- **Dependencies/models/data:** dataprep requirements lists only openpyxl; actual imports
  also require boto3, OpenMMLab/MMCV/MMPose/MMDetection and the appropriate Torch/CUDA stack.
  Setup commands and checkpoint paths do not constitute a reproducible compatible lock.
  ASLLVD videos/metadata and RTMPose/detector weights are external inputs. No BSL translation
  checkpoint is supplied by this path.
- **Reuse:** stage separation, batch partition/checkpoint concept, explicit pose model/config
  pairing and media-processing orchestration ideas. Reimplement locally with durable jobs,
  typed outputs, safe process arguments and mandatory review.
- **Do not reuse as translation:** first-hit ASL lookup, fingerspelling fallback and English
  gloss generation do not meet BSL semantics, variants, context, timing or non-manual requirements.
  No three-hour lecture workflow or qualified review gate was established in the inspected path.
- **Rights:** source `LICENSE` is MIT-0. ASLLVD video/annotation/signers, derived motion and
  model weights need separate permissions; the source licence does not grant them. Block
  their use in this BSL application pending a specific provenance decision.

## BSLDict

Evidence paths: `README.md`, `bsldict/README.md`, `environment.yml`, `environment_setup.sh`,
`models/{download_models.sh,i3d.py,i3d_mlp.py,mlp.py}`, `demo/demo.py`,
`bsldict/{download_bsldict_metadata.sh,download_videos.py}`.

- **Actual implementation:** BSL isolated-sign retrieval/spotting in continuous interpreted
  video, using I3D/MLP embeddings. It is not English-to-BSL translation or avatar generation.
  Metadata exposes alternative words, source websites, version counts, video URLs, motion
  intervals and precomputed features: useful schema ideas for future dictionary provenance.
- **Data:** README describes roughly 14K clips and 9K words/phrases aggregated from signbsl.com.
  The metadata documentation qualifies this with 88 missing short-video features and a
  release of 14,122 videos corresponding to 9,261 words. These are upstream counts, not
  ingested or coverage-tested here. Isolated signs have pauses and a slower signing rate;
  joining them cannot establish natural discourse.
- **Dependencies:** Conda pins Python 3.8.3, PyTorch 1.7.0/CUDA 10.1, OpenCV 4.5.0,
  scikit-learn 0.23.2, plus download tooling. This environment must not be merged with
  Python 3.13 Django. The README lists pose keypoint release as a TODO.
- **Weights:** download script declares I3D (~52MB), MLP (~8MB), combined I3D+MLP (~59MB).
  README says training used BSL-1K and BSLDict jointly. No weight binary was downloaded or
  tested, and model redistribution/training-data rights are not inferred.
- **Reuse:** variant/source metadata design and the sign-spotting research approach, subject
  to permission and an isolated reproducibility experiment. Domain/bias/generalisation
  limitations are acknowledged by upstream.
- **Rights:** no root LICENSE was found in this checkout. The dataset terms were inaccessible
  during this initial Phase 1 audit. **Phase 2 update (2026-12-06):** the official dataset page
  and licence text were obtained, establishing CC BY 4.0 for supplied metadata. Actual metadata
  has been imported; original-provider video, weights and motion permissions are not inferred.
  See DATASET_AUDIT.md for measured schema, hashes, permissions and the metadata-only pilot.

## Spoken-to-signed translation

Evidence paths: `README.md`, `LICENSE`, `pyproject.toml`, `Dockerfile`,
`spoken_to_signed/text_to_gloss/{simple.py,nmt.py,gpt.py,asl.py}`,
`spoken_to_signed/gloss_to_pose/{concatenate.py,smoothing.py,languages.py}`,
`spoken_to_signed/gloss_to_pose/lookup/lookup.py`, `spoken_to_signed/download_lexicon.py`,
`spoken_to_signed/pose_to_video/__init__.py`, and `evaluation/asl/README.md`.

- **Actual implementation:** modular text -> gloss -> lexicon pose -> video pipeline.
  README demos cover Swiss signed languages; source also includes English-to-ASL rules/tests.
  This is evidence of implemented paths, not a validated BSL translator.
  Simple glosser tokenises/lemmatises text. Lookup supports variant priority, backup
  languages, fingerspelling and coverage reporting. Cross-language backup and silent skipping
  must not enter the proposed BSL workflow.
- **Reuse:** pose indexing, active-sign segment boundaries, interpolation/smoothing and
  coverage diagnostics are relevant research interfaces. Their output needs handshape,
  coarticulation, facial/non-manual and discourse evaluation; smooth joints alone do not
  prove intelligibility. No source was copied for Phase 1.
- **Dependencies:** Python >=3.11; pose-format>=0.15, pose_anonymization, numpy, scipy and
  simplemma. Optional extras add spaCy, Sockeye 3.1.10, OpenAI, external lexicons and HTTP
  service dependencies. Many packages are unbounded. The NMT module imports Torch/requests
  and downloads/extracts a model archive without a checksum in the inspected function.
  Do not inherit this environment or downloader unchanged.
- **Model/media availability:** NMT path declares a `dgs_de` external archive, not BSL.
  Lexicons are downloaded independently. `pose_to_video/__init__.py` raises
  NotImplementedError; README directs users to an additional pose-to-video package for
  the video path. A usable/licensed rendering model is therefore not established by
  installing core dependencies.
- **Rights:** MIT source at this revision (ZurichNLP, 2026). External lexicons, original
  signing video, pose derivatives, anonymisation/render weights and their training data
  retain separate terms. Anonymisation is not a licence grant. No BSL-approved weights
  or data are adopted.

## AWS ASL 3D guidance

Evidence paths: `README.md`, `LICENSE`, `source/{package.json,frontend/package.json}`,
`source/layers/langchain-common-deps/requirements.txt`,
`source/functions/TranslationTrigger/TranslationTrigger.py`, and
`source/ue/Source/ASLMetaHuman/Private/{Core/ASLAlgorithms.cpp,Utilities/UnrealAPI.cpp}`.

- **Actual implementation:** AWS/CDK prototype coupling Bedrock simplification and ASL
  transformations to SNS/SQS and Unreal Engine 5.3/MetaHuman. The translation handler uses
  Claude v2 prompts, tense/word-order rewriting and a stopword ignore list. This is a
  heuristic ASL demonstrator, not a BSL linguistic engine.
- **Limitations acknowledged by upstream:** loose/naive grammar, chiefly hand and arm
  movement; richer face animation and blending appear as future work. Finite prebuilt UE
  animations do not establish general-purpose natural signing or lecture-length export.
- **Dependencies/models:** boto3/botocore minimums; requests 2.32.3, LangChain 0.3.9,
  langchain-community 0.3.9, langchain-aws 0.2.7; AWS services and separately provisioned
  Bedrock access; UE/MetaHuman toolchain and assets. No locally runnable BSL weights found
  in the inspected translation path. Source dependency files are not a full lock.
- **Reuse:** message-based orchestration and separating avatar rendering from translation
  may inform architecture. AWS/CDK deployment, paid service calls, English simplification
  rules, UE assets and ASL animation data are not adopted.
- **Rights:** MIT-0 for repository source. Unreal/MetaHuman/third-party SDK and animation
  assets require independent terms; their presence under an MIT-0 repository is insufficient
  for Blender conversion or redistribution. No proprietary assets enter the application.

## Kozha

Evidence paths: `README.md`, `LICENSE`, `package.json`, `server/{server.py,requirements.txt}`,
`backend/chat2hamnosys/{README.md,requirements.txt}`, `extension/content-youtube.js`, plus
`public/credits.html` and `public/fonts/bgHamNoSysUnicode.LICENSE.txt` read through git.

- **Actual implementation:** FastAPI/spaCy preprocessing, HamNoSys/SiGML and CWASA WebGL
  rendering. It supports a BSL database, but a notation capable of describing signs is not
  itself translation. `server.py` uses stopwords, time/pronoun rules and a grammar profile
  with only time-first/verb-final switches. `process_text` truncates above 10,000 characters.
  Batch timestamp handling and the extension's windowed playback are relevant concepts,
  not proof of three-hour Teams support or offline MP4 export.
- **Review:** `plan_from_text(... reviewed_only=False)` attaches advisory review metadata;
  reviewed-only mode can force fingerspelling. The authoring backend describes a two-Deaf-
  reviewer gate for citation-form lexical entries and explicitly excludes connected
  discourse, classifier constructions, role shift and broad non-manual prosody. A reviewed
  dictionary entry cannot validate a complete lecture translation.
- **Dependencies/models:** server requirements are largely unpinned, spaCy>=3.8 with seven
  model URLs, Argos Translate, FastAPI/Uvicorn/Gunicorn. Authoring adds OpenAI, Lark/lxml,
  HTTPX and Pydantic. Core lookup can be local, but authoring/optional transcription paths
  include external services. No evaluated end-to-end BSL neural checkpoint is established.
- **Reuse:** unknown-term diagnostics, explicit corpus provenance, lexical review ideas,
  notation validation and timeline windowing are worth evaluating independently. Do not
  reproduce optional browser-supplied API-key storage or advisory-only review for production.
- **Code versus assets:** MIT source is distinct from its stated BSL DictaSign-derived data
  (upstream README reports 881 signs under CC BY-NC-SA 3.0), CWASA (upstream reports CC BY-ND),
  other unclear corpora, and the HamNoSys font. The font pointer explicitly says original
  IDGS terms must accompany it; a pointer is not binding clearance.
- **Unresolved conflict:** the independent [Hamburg corpus entry](https://www.sign-lang.uni-hamburg.de/lr/compendium/corpus/dictasign.html)
  describes researcher-specific agreements, as does the
  [lexicon entry](https://www.sign-lang.uni-hamburg.de/lr/compendium/lex/dictasignlex.html).
  Exact file lineage and authoritative terms must be checked before resolving the discrepancy.
  Kozha's reported terms/counts alone cannot clear a particular file.
  All corpora/CWASA/fonts remain excluded pending authoritative, version-specific decisions.

## Decision and remaining audit work

Build the web/orchestration foundation independently. There is no evidence here of a
drop-in, production-ready BSL lecture translator. Research environments remain unexecuted;
their advertised checkpoint links, compatibility, performance and translation quality are
unverified. Phase 2 must resolve asset rights and consent before downloads; Phase 4 requires
qualified BSL/Deaf-led evaluation of proposed translation approaches. Academic/non-commercial
use cannot be assumed solely because the intended institution is educational.
