# BSL training data quality

2026-12-09. Quality measurements concern **English annotations only**. No acquired human
video means no measured hand/face visibility, codec, FPS, decoding integrity or BSL
semantic alignment. A valid VTT is not a validated English-BSL training pair.

## Measured annotation findings

The existing `processing.transcripts.parse_transcript` parsed **669/669 VTT files** with
**49,197 cues**, no strict parse failures. All 2,007 annotation members decoded as UTF-8;
all three ZIPs passed complete CRC/size/published-MD5 checks. There are **39,861 unique
exact cue texts** and **9,336 repeated text occurrences**. Repeated speaker names and
parliamentary boilerplate are not proof of duplicate signing videos; do not deduplicate
motion by English string alone. No byte-level human video duplication was measured.

The cue-duration sum is **283,781.349 seconds** (approximately 78.83 h) of English cue
intervals. It is neither decoded video duration nor natural BSL signing duration. VTT
times are speech/forced-alignment times. TSV rows use tab-separated quoted fields while
the first header line is comma-separated; its `HH:MM:SS:FF` strings must not be treated
as milliseconds or assigned a guessed frame rate. Raw forms were retained.

The release README's proposed split lists **8 train / 4 dev / 7 test signer IDs**, with
no overlap among the 19 documented IDs. This verifies the table, not actual identities in
the uninspected videos. A later pilot needs recording-level and signer-level grouping,
source/date lineage, semantic near-duplicate checks and held-out recording evaluation.
Keep adjacent clips/overlapping windows and repeated takes together.

Twenty metadata records are sampled across four recordings. Their English cue times,
texts and source member hashes are real; signing boundaries and motion are null. No
word-timing or subtitle boundary has been promoted to a BSL semantic boundary.

## Required media checks: not run

| Check | Actual Phase 5.1 result |
| --- | --- |
| FFprobe / full video decode / corrupt video count | Not run; 0 permitted acquired videos |
| FPS, variable-frame-rate timestamps, resolution, audio | Unknown |
| Hands/fingers/face visible; cropping, self-occlusion, different signers | Not inspected; no frames acquired |
| Subtitle-to-BSL semantic correspondence and interpretation lag | Not verified |
| True 3D geometry / hand orientation ground truth | Not available |
| Qualified BSL correctness / Deaf comprehensibility | Not evaluated |

## Common representation: reuse the existing contract

Reuse **`bsl-motion/1`**, not a new coordinate format. It already carries `bfi`, rational
FPS/timebase, monotonic timestamps, named body/left-hand/right-hand/face channels,
coordinate units/axes/origin/handedness, confidence and explicit missing-point reasons.
`is_bsl_translation: false` and `linguistic_status: not_validated` must remain accurate.
Frame-local detection IDs cannot become persistent signer identities without tracking.

The existing **`local-capture/1`** is the detector's raw interchange: 33 body, 21+21 hand,
478 face points, separate image-normalised and camera-world coordinates, confidence,
face matrix/blendshapes where the model supplies them. Preserve it separately and convert
only with a recorded loss/coordinate mapping. It has a 60-second / 1,801-frame bound;
do not silently truncate a continuous sample to fit it.

A training index may refer to these existing files and add: sample/source/revision IDs,
English text and original text times, **independent** signing intervals/natural duration,
raw source and motion SHA-256, permission references, pseudonymous source-provided signer
group, annotation/reviewer status, transform version and normalisation parameters.
`training-index-proposal.json` records these requirements with **zero records**, not fake
training coordinates. This is a design, not an implemented training loader or approved schema
migration. No application model/format was changed.

Raw data stay immutable; split before fitting normalisation, preserve variable lengths and
missing masks, and keep filtered/interpolated estimates outside raw observations. Missing
hands/faces must remain missing; unavailable detector confidence is null. MediaPipe depth
is an estimate, not calibrated multicamera 3D; DWPose confidence is not z. Dropping full
face channels reduces storage but can erase grammatical/non-manual information. No face
identity inference, voice cloning or inferred participant identity is proposed.

## Future acceptance

Have independent qualified BSL reviewers mark semantic correspondence, grammar, handshape,
orientation, location, movement, both-hand interaction, spatial reference, non-manuals,
facial expression, negation, conditionals, terminology, numbers/dates, fingerspelling,
continuity and natural duration. Add Deaf-user comprehension testing with consent.
Automatic MPJPE, missing-point rates, DTW/retrieval and visual realism do not replace this.
Keep the original Phase 5 academic benchmark held out of training and avoid synthetic
gloss-derived labels as ground truth.
