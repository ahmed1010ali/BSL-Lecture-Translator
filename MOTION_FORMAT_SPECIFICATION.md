# Motion format and ingestion specification — `bsl-motion/1`

## Implemented contract

`backend/processing/motion.py` validates an inert JSON interchange without installing a pose,
ML, archive-execution or avatar stack. Existing synthetic timeline utilities remain compatible.
Files are bounded to 50 MiB at motion intake; a decoded inspection document accepts at most
10,000 frames, eight detections/frame and 500 points/channel. These are pilot inspection limits,
not a claim of full-corpus or long-lecture motion processing.

| Field | Meaning / enforced rule |
|---|---|
| `schema` | Exactly `bsl-motion/1` |
| `kind` | `landmarks`, `synthetic_test` or `native_reference` |
| `signed_language` | `bfi`; `und` is permitted only for explicit synthetic geometry. ASL is rejected by BSL ingestion |
| `is_bsl_translation`, `linguistic_status` | Must be `false`, `not_validated`; inspecting motion never approves translation |
| `source_format` | `dwpose`, `mediapipe`, `openpose`, `bvh`, `fbx`, `gltf`, `smplx`, `hamnosys`, `sigml` |
| `provenance` | Source ID plus retained source URL/revision/hash/adapter details where supplied; no invented signer identity |
| `fps` | Positive rational `{num, den}` or null when not established; retained separately from timestamps |
| `timebase` | Positive rational seconds per tick. E.g. 24 FPS → `{num:1,den:24}`; frame `ticks` preserves source frame time exactly |
| `coordinates` | Explicit dimensions (2/3), space, units, axes, origin and handedness. Original numbers/metadata retained, no automatic normalization/lifting |
| `tracking` | `frame_local`, `persistent`, `unknown`. Frame-local person numbers cannot become persistent signer IDs |
| `channels` | Body/left_hand/right_hand/face definitions with unique names and valid optional edge indices. Missing channels produce warnings |
| `frames` | Strictly increasing nonnegative integer ticks; optional original frame ID/dimensions; array of detections |
| detection | Unique `detection_id` in its frame; `track_id` only if persistent tracking is established; landmarks for each declared channel |
| point | `position` is finite x/y or x/y/z, or null with an explicit missing reason. `confidence` is a separate [0,1] score or null |

Confidence is not depth. DWPose interchange is explicitly 2D. Missing or low-score points remain
visible as warnings/missing values; no zero filling, smoothing or interpolation is applied.
Coordinate zeros are retained when they are present in the source. Quality uses a documented
display threshold of 0.2, separately counts null positions and low-confidence observations, and
warns about absent channels, multiple people, tracking and 2D/3D limitations. It is not a BSL
intelligibility or handedness classifier. Mixed coordinate systems (e.g. MediaPipe image/world
streams) must be kept in separate homogeneous documents with linked source provenance.

## Native format support boundaries

| Source format | Current intake | Decoding/inspection |
|---|---|---|
| DWPose | Native NPZ can be retained as opaque bytes after permission/hash checks; canonical numeric JSON accepted | Flat `frame_payloads` numeric JSON bridge implemented; explicit coordinates required. No Django NPZ/pickle loader; card pseudocode rejected by that bridge |
| MediaPipe / OpenPose | Canonical numeric JSON with declared original layout/coordinates | Common landmark viewer supports the supplied channel map; native protobuf/variant JSON decoders are not claimed |
| BVH / FBX | Registered extension, original bytes/hash/provenance preserved | No native hierarchy/Euler/FK/rig decoder or animation execution |
| glTF / GLB | Original bytes preserved | No external URI fetching, scene execution, mesh or avatar loader |
| SMPL-X | NPZ/pickle preserved as opaque native bytes; canonical numeric JSON possible after a permitted independent conversion | No model/mesh/checkpoint installed and no pickle execution. Model/shape/pose rights remain separate |
| HamNoSys / SiGML | Original notation bytes preserved | No font download, notation-to-pose translator or avatar renderer. Notation is not proof of BSL identity/meaning |

For unimplemented native decoding, the document is `native_reference`, with `native_sha256`,
source metadata and **no fabricated frames**. Verification is `verified_bytes`, meaning hash/size
and copy integrity, not semantic file-format or animation validity. It cannot be previewed as
landmarks. A successful canonical JSON validation is `decoded_json`; this still grants no
linguistic/usage approval. Native converter installation is deferred until an authorised actual
payload/schema is available. Source code examples that call unrestricted pickle loading or
`tar.extractall` are not run. Raw formats never execute through the web application.

`processing.dwpose.adapt_flat_dwpose` handles an **already numeric, independently authorised
JSON export** of the inspected writer: `fps`, `frame_indices`, `frame_payloads`, `num_persons`
and flat `person_000_*_keypoints` / `*_scores` arrays. It preserves numbers, exact indices and
rational timing, tracks detection order as frame-local, and marks absent channels explicitly.
It is not an NPZ conversion command and does not resolve the card/writer coordinate conflict.

## Reproduce the metadata audit

Use the existing README environment and Docker commands. From the project root on Windows:

```powershell
.\.venv\Scripts\python.exe scripts/fetch_motion_audit.py
.\.venv\Scripts\python.exe scripts/audit_signverse.py
docker compose up -d --build --wait --wait-timeout 180
docker compose exec -T backend python manage.py import_signverse_audit /data/catalogue/signverse/bfi-metadata.json
Get-Content -Raw scripts/smoke_phase22.py | docker compose exec -T backend python -
```

The fetcher makes explicit bounded public documentation/API requests, waits two seconds between
new requests, reuses retained snapshots and stops on access/rate restrictions. It requests only
cards, source text, licences and metadata, never tar, NPZ, ONNX, safetensors or video payloads.
The metadata importer checks the measured manifest checksum and revision and atomically refuses
non-`bfi` or duplicate source IDs. A changed upstream snapshot needs a new audit/version, not
replacement of existing provenance. Counts refer to video IDs, never assumed sign clips.
In Bash use `docker compose exec -T backend python - < scripts/smoke_phase22.py`.
Windows Docker-path/engine configuration is documented in README.md.

## Future authorised local motion import

For source motion with documented rights, prepare an inert `precomputed` metadata manifest
with `signed_language:bfi`, `slug`, `name`, `revision`, `source_url`, `provenance`, and `records`.
Each record needs `video_id` (stable source reference), `sign_language:bfi`, `format`, and
`payload_sha256`; an optional approved direct link also needs `motion_url` / `payload_extension`.
These fields describe sources; they cannot grant rights themselves.

Use the existing written-evidence review command with **17 explicit decisions** and separate
`metadata`, inherited `media`, and `motion` scope reviews, as described in PHASE21_SETUP.md:

```sh
python manage.py import_permission_review /private/motion-review.json --attest-authorised-review
python manage.py import_provider precomputed /private/motion-manifest.json --metadata-licence REVIEWED_METADATA_KEY --media-licence REVIEWED_SOURCE_KEY --motion-licence REVIEWED_MOTION_KEY
python manage.py review_asset_terms /private/acceptance.json --asset-kind motion --attest-authorised-review
python manage.py ingest_motion_asset ASSET_ID /private/input/payload.json --input-root /private/input
```

Intake requires separate reviewed motion storage permission, applicable inherited source-use and
derivative rights, privacy-domain participant grants at both scopes, per-asset contractual evidence,
an expected hash and containment within the authorised input root. No raw-video download grant
is inferred or required as a substitute for motion permission. Controlled download also requires
download/storage clearance, a selected pilot, approved public transport/host and exact payload hash.
SignVerse currently satisfies none of the combined operational human-motion gates.
Copying/storing/inspecting a separately licensed pose file checks the motion-scope permission
and inherited derivative/participant clearance; it does not require or grant original RGB download,
storage or display permission. Training, retargeting, release and other uses also check their
applicable inherited use decisions. Existing original-media gates retain their restrictions.

## Viewer and tests

Open **http://localhost:5173/motion**. It loads an original geometric fixture by default, with
48 frames, 128 points and six deliberate missing observations. It is labelled NOT BSL and `und`.
Step frames, seek, play/pause, set speed, toggle channels, mirror the view, inspect source numeric
values and record a local handedness-inspection note. Display projection/scaling never rewrites
source coordinates or swaps anatomical labels. Playback follows original tick timing; an unknown
FPS is not silently labelled 24 FPS. The final display interval uses the last observed interval
when FPS is unknown. These display mechanics do not reconstruct motion or validate signing.

`GET /api/motion/synthetic/` is public and contains only the original synthetic fixture.
`GET /api/motion/assets/` and `/api/motion/assets/{pk}/` require an authenticated session and live
clearance; there is no new public upload/permission-edit API. Native undecoded previews return 409.
There is no login UI, tenant-scoped production permission system or cleared BSL motion in this phase.

Run the existing required Python/Ruff/pip/Django and frontend checks from AGENTS.md. New tests
cover schema corruption, language filtering, inherited/participant/contract denials, hash/root
validation, native-byte quarantine, numeric DWPose export, authenticated previews, revocation,
viewer controls and explicit synthetic labelling. Real PostgreSQL/HTTP evidence is separate from
unit fixtures. No translation/3D reconstruction/linguistic evaluation is implied by these tests.
