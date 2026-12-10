# BSL dataset comparison — 2026-12-06

| Criterion | Oxford BSLDict v1 | UCL BSL Corpus open audit | Institution-owned recordings |
|---|---|---|---|
| Actual local source | Official pickle, converted to pinned inert JSON | Official public pages and sampled CAVA public metadata | No recordings supplied |
| Measured coverage | 9,283 labels, 14,122 exemplar references | 372 reported lexical catalogue records; 20 lexical + 1 narrative metadata records inspected; two Belfast pages show 6 lexical + 6 narrative session embeds | 0 imported records |
| Isolated vocabulary | Dictionary labels; exemplar is not automatically a linguistic variant | 102 elicitation prompts; 20 candidates; no inspected isolated sign alignments | Manifest supports English meaning, gloss, context and variant |
| Continuous material | Not established by this dictionary audit | 3 actual narrative references selected; no media downloaded | Current custom importer supports lexical MP4s |
| Annotations | Original metadata fields retained; no gloss invented | ELAN documented officially; no actual EAF payload obtained; exact tier contents unknown | Institution supplies reviewed gloss/context/permission references |
| Download availability | 10 video HEAD responses succeeded; bodies unverified; rest untested | 21 sampled CAVA delivery records unavailable, 0 direct links; public embeds only | Local authorised input root; no external downloader needed |
| Copyright evidence | CC BY 4.0 metadata; original-media grant not supplied | Project open-data CC BY-SA 4.0; sampled BF1n legacy BY-NC-SA 2.0 UK conflict needs reconciliation | Written evidence from an authorised institution/rightsholder required |
| Participant rights | Unknown | Unknown for proposed motion/AI/avatar use | Explicit reviewed scope required; manifest assertions alone grant nothing |
| Operational pilot | 100 metadata-only references; all retrievals blocked | 20 candidate prompts + 3 narrative references within 9 imported session records; retrievals blocked | Available importer; no real authorised pilot supplied |
| Recommended next action | Obtain provider/file-specific rights through existing comprehensive request | Resolve file-level licence conflict, delivery and participant scope with UCL/CAVA | Commission qualified BSL contributors with a comprehensive written release and separate linguistic review |

These are different units: dictionary labels, elicitation prompts, session records and downloaded
files cannot be added to produce a combined BSL vocabulary count. The Corpus sample is bounded
and is not a whole-corpus availability census. Zero downloaded videos does not establish that
no videos exist. Unknown permissions are never operational clearance.

Evidence and details: [DATASET_AUDIT.md](DATASET_AUDIT.md),
[BSL_CORPUS_AUDIT.md](BSL_CORPUS_AUDIT.md), [PERMISSION_MATRIX.csv](PERMISSION_MATRIX.csv),
[DATASET_PROVENANCE.json](DATASET_PROVENANCE.json).
