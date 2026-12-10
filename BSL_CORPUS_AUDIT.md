# BSL Corpus audit — 2026-12-06

## Outcome and scope

Public metadata was inspected and a bounded metadata pilot was prepared. No human video,
restricted interview/conversation file, EAF payload, human motion or model was downloaded.
The current pilot remains operationally blocked. This is not a completed translation dataset.
Machine-readable measurements: [provenance/bslcorpus-audit.json](provenance/bslcorpus-audit.json).
Source receipts and PostgreSQL provenance: [DATASET_PROVENANCE.json](DATASET_PROVENANCE.json).

## Official scope and a conflicting catalogue notice

The [current open-access page](https://bslcorpusproject.org/cava/open-access-data/) identifies
narrative and lexical elicitation as open data under CC BY-SA 4.0. Only unlocked files qualify.
Downloading requires agreement to the stated repository terms, including citation and providing
new annotations/transcriptions/translations to the Registrar. No institutional acceptance has
been supplied in this project. The project has not agreed on the institution's behalf.

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en) permits copyright
reproduction, sharing and adaptation, including commercial purposes, subject to its conditions.
Attribution, licence notices, change notices and applicable ShareAlike obligations must be
preserved. Privacy/personality rights are outside the grant. These provisions do not establish
participant clearance for AI training, facial/hand/body motion, retargeting or public avatars.
Whether particular motion, model or software outputs are adaptations requires a specific review;
the application does not automatically impose ShareAlike on all software/model weights.

**A material file-level conflict was observed:** the public CAVA `BF1n` record
`alma9931460892404761` / `DTL:1009261` carries an older BY-NC-SA 2.0 UK rights notice.
Its current project-wide notice instead specifies BY-SA 4.0. The public PNX metadata response
was saved as `datasets/bslcorpus/evidence/primo-narrative-one.json`, with its URL/hash recorded
in the provenance receipts. The two notices cannot establish the same commercial permission.
No assumption about replacement, dual licensing or licence applicability has been made.
This single record does not prove that every other file has the conflict. The sampled lexical
records only say open, without establishing their precise file licence.

The implemented registry therefore records **unknown media permissions for this unmatched
pilot**, while preserving the published CC copyright terms in the evidence. This is a conservative
asset-matching decision, not a claim that CC BY-SA prohibits motion or commercial use.

## Measured availability

| Observation | Actual result | Limit |
|---|---:|---|
| Public lexical collection reported total | 372 records | Catalogue API total, not a video count or complete corpus census |
| Lexical catalogue metadata inspected | 20 records | First page only; all marked open |
| Narrative catalogue metadata inspected | 1 record (`BF1n`) | Public descriptive metadata only |
| Sampled delivery status unavailable | 21 / 21 | Responses have no delivery links; media availability is not established |
| Direct download links in sampled delivery records | 0 | No stream URL extraction or access bypass attempted |
| Belfast age 16–40 lexical index | 6 session embeds | Public page, not 6 isolated signs |
| Belfast age 16–40 narrative index | 6 session embeds | Public page, not downloaded video files |
| Lexical elicitation prompt list | 102 English prompts | Prompts have no inspected sign-level alignment |
| Candidate lexical concepts selected | 20 | Selection from that actual list only |
| Candidate continuous samples selected | 3 narrative sessions | Metadata references only |
| Imported audit manifest | 9 session references | 6 lexical sessions + 3 selected narrative sessions |
| Downloaded/verified original videos | 0 / 0 | Rights and file delivery unresolved |
| Downloaded EAF files | 0 | No claimed real annotation import success |
| Checked broken media URLs | Not measured | No direct Corpus media URLs were available to check |
| Media format, duration, dimensions, sign timings | Unknown | Neither filename guesses nor embed IDs establish these fields |

Public Primo metadata uses `info.total` and `docs[].pnx.display`, `pnx.control`, and `delivery`.
Observed fields include titles, record IDs, creator, date and rights. A `not_restricted` flag
coexists with a delivery status of unavailable and an empty `link` list; it is not proof of a
usable media file. Source response URLs, hashes and sizes are retained in the provenance file.
Website embeds use `rs-slide[data-title]` and `data-vimeoid`. They are source references only.
The observer never requests Vimeo configuration, manifests, signed streams or protected content.

The [lexical page](https://bslcorpusproject.org/data/region/belfast/lexical-elicitation-task/16-40/)
contains these candidate prompts:
ADDRESS, AFTERNOON, AMERICA, BIRTHDAY, BISCUIT, BRITAIN, BROWN, BUSINESS, CHAIR, SIT,
CHINA, CHRISTMAS, COLOUR, COMPUTER, COOK (verb), DEAD, DEAF, DOCTOR, FAMILY, FLOWER.
These are elicitation concepts, not 20 verified BSL signs or timestamped clips.

Lexical session IDs observed: `BF1+2l-comp`, `BF9+10l-comp`, `BF15+16l-comp`,
`BF21+22l-comp`, `BF23+24l-comp`, `BF25+26l-comp`.
The selected [narrative references](https://bslcorpusproject.org/data/region/belfast/narratives/16-40/)
are `BF1+2n-comp`, `BF9+10n-comp`, `BF15+16n-comp`. Their source embed identifiers and
page checksums are retained in the private manifest. No individual signer identity, semantic
variant, gloss, duration or participant consent has been inferred from a session ID.

## ELAN and linguistic annotations

The [official CAVA documentation](https://bslcorpusproject.org/cava/) describes ELAN `.eaf`
annotations for some Belfast/Glasgow narratives and some conversations in other regions,
plus English narrative translations across eight regions. Conversation access remains excluded.
Its release notes and annotation conventions are linked documentation, not a guarantee that an
individual annotation file is currently downloadable or open. The lexical-collection `eaf` query
and the `BF6n.eaf` title probe both returned zero hits. These limited probes are not evidence
that all open narrative annotations are absent. Exact open EAF URLs and real tier schemas
remain unverified in this run; no restricted annotation files were requested.

The implemented EAF reader supports ELAN time slots, alignable and referenced annotations,
tier IDs/participants and media descriptors without opening referenced media. Synthetic tests
verify alignment, references, cycle detection and entity rejection. This tests format capability;
it does not claim to have inspected the contents of an actual Corpus EAF file. English prompt
lookup and transcript parsing also do not establish BSL grammar or translation quality.

## Attribution and required confirmation

Follow the [official citation page](https://bslcorpusproject.org/cava/acknowledgements-and-citation/):
cite Schembri, Fenlon, Rentelis and Cormier's 2011 video corpus, UCL, ESRC project
RES-620-28-6001, CAVA and copyright. Cite the applicable 2014/2017 annotation edition when
verified and used. Preserve exact file-level credit, licence/disclaimer and change notices.

Before media access, obtain from UCL/CAVA:

1. The currently working, authorised delivery method and exact unlocked lexical/narrative
   file inventory; formats, checksums, durations and available open EAF/translation links.
2. A reconciliation of the current BY-SA 4.0 notice and the BF1n legacy BY-NC-SA 2.0 UK
   record, identifying the licence/version applicable to every proposed source file/derivative.
3. Confirmation of relevant participant/performer/privacy scope for motion and facial feature
   extraction, AI training/evaluation, retargeting, generic avatars and distributed lecture outputs.
   Describe permitted users, processing countries, retention, public/commercial use and any
   additional consent/approval requirements. No identity/voice cloning is proposed.
4. An institutional decision accepting the actual download terms and a workflow for returning
   annotations/translations; treatment of ShareAlike for the specific planned outputs/models,
   continued derivative use and any exclusions/takedown obligations.

The published Registrar contact is `bslcorpusproject@ucl.ac.uk`. No email was sent, agreement
accepted, or permission invented. The existing comprehensive SignBSL request remains a
separate provider request and must not be reused as evidence of UCL permission.

## Reproduction and remaining gate

Use [PHASE21_SETUP.md](PHASE21_SETUP.md). Raw evidence lives under ignored
`datasets/bslcorpus/evidence/`; the inert import manifest is under
`datasets/catalogue/bslcorpus/manifest.json`. Re-fetching is explicit, bounded and rate limited;
existing snapshots are reused. Rebuild a new manifest version if the upstream material changes.
Technical tests can pass while file delivery, licensing and qualified BSL review remain blocked.
