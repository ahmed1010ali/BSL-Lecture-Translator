# SignVerse-2M audit — 2026-12-06

## Finding

The inspected metadata contains **1,026 unique source-video IDs tagged `bfi`**, split into
924 train, 51 validation and 51 test IDs. **The exact number of BSL subtitle clips is unknown.**
These are different units. The dataset's approximate two-million multilingual clip claim must
not be reported as a BSL sample count. No source motion, caption payload, video, micro-dataset
or model weight was downloaded; verified BSL motion files remain zero.

Sources: [official dataset card](https://huggingface.co/datasets/SignerX/SignVerse-2M),
[pinned split CSV](https://huggingface.co/datasets/SignerX/SignVerse-2M/blob/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/SignVerse-2M-metadata_split.csv),
[public file tree](https://huggingface.co/datasets/SignerX/SignVerse-2M/tree/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa).
Audited revision: `0c7e956a8471acad3a9cebaeb66bb23bf5deaafa`.
Measured receipts: [provenance/signverse-audit.json](provenance/signverse-audit.json) and
[provenance/signverse-delivery-audit.json](provenance/signverse-delivery-audit.json).
Raw public evidence is retained under ignored `datasets/motion-audit/evidence/` with URL/SHA-256
receipts. Application input is inert, checksum-pinned `datasets/catalogue/signverse/bfi-metadata.json`.

## Actual metadata measurements

| Item | Measured result | Interpretation |
|---|---:|---|
| Split CSV data rows / unique IDs | 39,197 / 39,197 | Source-video inventory, not subtitle segments |
| BSL-tagged rows / unique IDs | 1,026 / 1,026 | Language tags are upstream labels, not independent linguistic verification |
| BSL splits | train 924; val 51; test 51 | Exact row counts |
| BSL runtime-status rows | 1,026 | Each has blank duration, English subtitle, English-source, process-status and archive-name fields |
| BSL IDs named in archive folder mapping | 1,015 | Membership asserted by the public progress manifest; tar contents unverified |
| BSL IDs in uploaded-folder dictionary | 1,011 | Different progress inventory; does not prove available clips |
| BSL IDs with no archive mapping | 11 | No guessed file location substituted |
| Candidate shard names containing mapped BSL IDs | 101 | Mixed-language tar archives; not a BSL-only release |
| Candidate names found in current tree | 101 / 101 | File names exist; contents were not fetched |
| Candidate shard declared-size disagreements | 101 / 101 | Progress manifest sizes differ from current repository file sizes |
| Size disagreements across all comparable archive names | 723 | Mapping must be reconciled before selective retrieval |
| Progress archive names absent from current tree | 3 | 000074, 000088 and 000215; not evidence of broken individual BSL clips |
| Current `.tar` files / total bytes | 724 / 598,541,107,200 | Approx. 598.54 GB decimal; native tar files only |
| All current repository file bytes | 598,623,122,093 | Logical current-tree sizes; not local storage consumed |
| API `usedStorage` | 915,508,634,355 bytes | Different repository storage accounting; do not equate to current downloadable bytes |
| Candidate BSL-containing shard bytes | 54,464,296,960 | Approx. 54.46 GB, including other languages; mapping conflicts make BSL membership unverified |
| Actual BSL motion bytes / durations / clip count | Unknown | No payload inspected |

The original CSV is headerless with 39,197 rows. Treating its first video ID as a column heading
would lose a row. The split CSV has an actual header: `video_id,sign_language,split`.
The card's 39,196-video overview differs from this measured inventory; both are recorded with
their units/version scope. The Croissant shard CSV enumerates only 176 files, versus 724 in
the inspected tree, so it is not used as a complete release inventory.

The runtime CSV exposes status fields and local processing-path columns, not an authoritative
subtitle-segment inventory. All inspected BSL rows lack duration/subtitle values. No actual
English sentences, gloss labels, signer identities or per-sign alignments have been inferred.
Source IDs originate in the publisher's described YouTube-derived collection; no per-source
creator licence or participant permission inventory was found. Other-language runtime values
and local processing paths are retained privately, not served through the public catalogue API.

## Representation and schema: documentation versus writer

The card documents 24 FPS, 18 body points, 21 points per hand and 68 face points: 128 total.
It describes per-video `poses.npz`, `caption.json` and a completion marker inside tar shards.
Its simplified NPZ example uses `frames`, `frame_ids`, `num_frames`, `person_0` and arrays
containing x/y/confidence triples. Confidence is a score, **not a z coordinate**.

The [inspected extraction writer](https://huggingface.co/datasets/SignerX/SignVerse-2M/blob/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/scripts/pipeline02_extract_dwpose_from_video.py)
has a different concrete layout: `fps`, `total_frames`, `frame_indices`, `frame_widths`,
`frame_heights` and object-dtype `frame_payloads`; each frame has `num_persons`, dimensions
and flat keys such as `person_000_body_keypoints` / `person_000_body_scores`, with separate
face/left-hand/right-hand arrays. It can also write per-frame NPZ files. Person numbering
represents per-frame detection order; persistent signer tracking is not established.

The card describes pixel coordinates. The inspected visualizer multiplies stored body x/y
values by image width/height when drawing, implying a normalized-coordinate path. Exact
released-file conventions are therefore unresolved until an authorised payload/version is
inspected. The implemented bridge requires explicit coordinate metadata and preserves numbers;
it does not choose a pixel/normalized interpretation, rescale coordinates or lift 2D into 3D.

The card's subtitle example includes `video_id`, `sign_language`, `title`, `duration_s`,
timed `segments` with text, `document_text` and `english_source`. These are documented fields,
not measured BSL caption contents. The English-source field distinguishes native/selected
translated subtitle supervision; automatic processing is not an expert BSL translation label.
Actual BSL durations, subtitle coverage, frame timestamps and missing-point frequencies are
unknown. The writer/visualizer handle absent people/channels and zero/low scores, but observed
payload missing-value semantics have not been validated. Zero coordinates are never silently
converted into invented positions. Facial points alone do not fully encode non-manual grammar.

The publisher mentions a face-excluded variant but links back to the generic dataset directory;
no uniquely identified, verified face-free BSL subset was established. Takedown statements in
the card do not demonstrate automatic erasure of independent offline copies. Source-ID lineage,
retention/deletion responsibilities and release updates need an institutional workflow.

## Download mechanism and availability

Public Hugging Face metadata reports `gated=false`. Files can be addressed through a pinned
`/resolve/<revision>/<path>` URL or a future approved Hub client. The repository is organized
into multilingual tar shards; the inspected tree has no direct `bfi/` directory or independent
language download configuration. The upload manifest can suggest shard names, but the measured
size discrepancies prevent treating its per-video mapping as verified. Directory enumeration
and file sizes are availability evidence for names, not verification of tar members or legal use.

The listed `micro_dataset.zip` is 70,763,788 bytes. Its languages and per-file rights were not
established, so it was not downloaded as an assumed BSL pilot. No archive extraction or HTTP
range retrieval of motion payloads was attempted. A language-specific delivery/index request
to the publisher is preferable to downloading dozens of gigabytes to discover their contents.

## Permissions and operational decision

The [card licence](https://huggingface.co/datasets/SignerX/SignVerse-2M/blob/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/README.md)
applies **CC BY-NC 4.0** to derived pose annotations and structured subtitle metadata, and
expressly conveys no original-video rights. The [CC legal code](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en)
permits relevant copyright reproduction/adaptation for noncommercial purposes, with attribution,
licence/change notices and its other conditions. It does not clear third-party privacy/personality
rights. Educational activity is not automatically noncommercial merely because it is educational.

| Proposed use | Published derived-data copyright scope | Current operational result |
|---|---|---|
| Educational research, download/local storage | Allowed conditionally within NC scope | Human-motion operations blocked: source/participant/terms clearance unresolved |
| ML training, reconstruction, 3D retargeting, animation | Adaptation copyright grant within NC scope; no guarantee of technical/linguistic suitability | Blocked by inherited source and participant gates |
| Generated educational-video distribution | Conditional NC copyright scope; verify output obligations | Blocked; no reviewed motion, translation or deployment clearance |
| Commercial use | Prohibited by this licence; separate grant needed | Blocked |
| Original-video redistribution | Not conveyed by derived-data licence | Unknown and blocked |
| Participant privacy/likeness and production deployment | Not established for this project | Unknown and blocked |

The database keeps metadata, motion copyright and inherited original-source scopes separate.
Allowed copyright entries in PERMISSION_MATRIX.csv are conditional evidence, not final operational
clearance. Seventeen independent uses are tracked, adding motion visualization, reconstruction and
motion-data redistribution to the existing fourteen. Old unknown grants remain blocked. The three
selected BSL metadata pilot references have no direct verified motion file, accepted terms or source
participant grant. No human pilot is marked complete. Synthetic geometric motion is used instead.

Before a BSL payload pilot, request: reconciled per-video/shard/checksum mapping and NPZ schema;
exact BSL caption/clip counts and coordinate/missing-value conventions; source-derived motion and
participant-use evidence for the proposed training/avatar/distribution scope; confirmation of NC
classification or separate commercial terms; and retention/takedown requirements. Do not request
identity cloning. No message or agreement was sent/accepted on the user's behalf.
