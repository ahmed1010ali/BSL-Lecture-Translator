# Precomputed motion investigation — Phase 2.2

Audit date: 2026-12-06. Precomputed 2D landmarks could remove a future approved 2D extraction
step. They do not supply 3D rig motion, source/participant permission or a validated English-to-BSL
translation model. This phase does not perform human extraction, avatar generation or publication.

## Resources inspected

| Resource | Language and actual evidence | Formats/components | Licence/access and limitation |
|---|---|---|---|
| [SignVerse-2M](https://huggingface.co/datasets/SignerX/SignVerse-2M) | 1,026 `bfi` video IDs counted from pinned split metadata; subtitle-clip count unknown | DWPose 2D body/hands/face NPZ and caption JSON in tar shards; inspected writer differs from card | Derived data CC BY-NC 4.0; original rights not conveyed; inherited/participant scope unresolved. Mapping conflicts; zero human payloads fetched |
| [SignAvatars](https://github.com/ZhengdiYu/SignAvatars) | Explicit subsets use How2Sign/WLASL ASL and PHOENIX German signing; HamNoSys subset's exact BSL coverage not established | Published 70K sequences / 8.34M annotations (author figures); SMPL-X/MANO pickle annotations, text/notation mapping, visualization code | Request form for noncommercial research; no agreement submitted. Root data licence not independently found; form licence link returns repository. Embedded viewer/SMPL-X licences do not clear dataset/meshes/performers |
| [Studio Galt archive](https://github.com/StudioGalt/Sign-Language-Mocap-Archive) | Explicitly ASL. Published catalog summary: 2,741 motions, 2,663 current, 2,161 grouped signs; zero audited current motions; one with facial animation beyond blinks | FBX/Blender, glTF/GLB, JSON quaternion packs; rig/version catalog and raw-take links. These are source summary counts, not a local motion re-count | Root CC0 obtained and hashed; third-party/rig/performer rights still need applicable scope. No BSL substitution. Could be considered separately for labelled technical testing; synthetic data suffices here, so no ASL assets were downloaded |
| [BOBSL](https://www.robots.ox.ac.uk/~vgg/data/bobsl/) | BSL, official v1.4 figures: 1,940 episodes excluding 272 challenge episodes; 37 signers | Directly relevant **precomputed keypoints (675 GB)**; also MediaPipe-related pose embeddings (291 GB), RGB, subtitles and gloss annotations. Embeddings are not automatically rig landmarks | BBC agreement/password required; website excludes independent researchers, secondary students and commercial organisations. Locked files not accessed; no eligibility or educational-deployment permission assumed |
| [chrisns/bsl-experiment](https://github.com/chrisns/bsl-experiment) | Archived BSL **isolated recognition** experiment. Actual model metadata has 18,871 labels, 142 input dimensions | Listed ONNX checkpoint is 31,652,333 bytes; MediaPipe classifier preprocessing and UI patterns could inform a separate review | MIT code licence inspected; varied source-data licensing acknowledged. No grammar, no Deaf-user validation per README. No weight downloaded, copied code or generation capability inferred |
| [SIGNATURE-BSL](https://iet.open.ac.uk/projects/signature-bsl) | OU BSL motion/volumetric research initiative and public demonstrator | Studio capture, Unity/XR plans, Tetavi player pointers on demo page | No open downloadable motion inventory or data/model licence established on inspected pages. Demo visibility is not reuse permission; no player streams/bundles/assets fetched |

Source receipts retain inspected repository trees: SignAvatars
`bbfb35056aaad252ae67c60b44eb91618506d4a8`; bsl-experiment
`ac0aee044e24949382436d798c4cd04f4925fb9d`. Existing reference checkouts remain unchanged.
Large repositories were not cloned. Documentation, licences and public metadata were read as
text only; their pipelines and sample downloaders were not run. CC0's waiver concerns rights
the affirmer can waive and does not settle unrelated parties' rights by assumption.

## Implemented boundary

`PrecomputedMotionProvider` extends the existing provider architecture, with `SignVerseProvider`
for the inspected metadata. It imports source references, preserves language/format/provenance,
checks distinct motion and inherited source permissions, supports bounded controlled downloads
and local checksum-verified copies, and exposes authorised canonical landmark previews.
Seventeen per-use decisions distinguish visualisation, reconstruction, motion redistribution,
training, retargeting, derivatives and avatar distribution from original-video operations.
Participant and contractual evidence remain separate. No original permission checks were removed.

Native DWPose, MediaPipe, OpenPose, BVH, FBX, glTF, SMPL-X, HamNoSys and SiGML formats are
registered for future intake. Canonical numeric JSON and the inspected flat DWPose JSON bridge
can be validated/displayed. Other native bytes can be preserved in a provenance envelope after
rights checks, with **verified_bytes**, never falsely marked decoded. Native binary/notation
decoders, quaternion kinematics, 2D-to-3D lifting and avatar retargeting are not implemented.
No NumPy/MediaPipe/OpenPose/SMPL-X/Torch/Blender dependencies were installed into Django.

See [MOTION_FORMAT_SPECIFICATION.md](MOTION_FORMAT_SPECIFICATION.md) for the exact contract,
format support limits and reproducible commands. This registration interface is not a claim that
all nine native formats have interchangeable skeletons or functioning animation decoders.

## Local inspection and readiness

The `/motion` page displays body, anatomical left/right hand and facial landmarks, frame stepping,
timestamp-based playback, speed control, timeline seeking, channel visibility, optional 3D-plane
projections and display-only mirroring. Original coordinates/confidence are inspectable, missing
points are not interpolated, and hand inspection is a session note rather than linguistic approval.
Its default is a locally generated 48-frame, 128-point geometric fixture, labelled **NOT BSL**
with language `und`, including six deliberately missing observations.

The authorised asset catalogue and previews require an authenticated session plus live motion,
source, privacy, storage and contract checks. The default fixture is the only public motion endpoint.
Private paths/native binaries are not exposed. No real authorised BSL motion exists in this run.
The attempted live browser inspection was unavailable because the browser access host could not
connect; actual HTTP/API checks and automated React control/render tests are recorded separately.

Technical readiness is demonstrated by tests and real database/HTTP checks, not by motion or
translation quality. Dataset availability is a metadata inventory; licensing and linguistic readiness
remain blocked. [SIGNVERSE_DATASET_AUDIT.md](SIGNVERSE_DATASET_AUDIT.md) explains measured
counts/delivery conflicts; [TRANSLATION_MODEL_AUDIT.md](TRANSLATION_MODEL_AUDIT.md) addresses
the distinct translation requirement. No educational output is approved for release.
