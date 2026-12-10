# Open BSL dataset inventory

2026-12-09. The user confirmed a **commercial project / paid service**. This is a bounded
official-source investigation, not a claim that no other BSL dataset exists. Published
statistics, local measurements and unknowns are distinguished. No new human video or
motion was acquired. Full per-dataset fields, including null values, are in
`artifacts/translation/phase51/dataset-inventory.json`; rights are in
[OPEN_BSL_LICENSING_MATRIX.csv](OPEN_BSL_LICENSING_MATRIX.csv).

Classification: A = intended training/output permissions confirmed; B = affirmatively
permitted narrower research/technical use only; C = public/free material with unresolved
downstream rights; D = access/separate authorisation required; E = unsuitable or prohibited
for this use. No A/B **commercial signing-media training** source qualified. Metadata-only
copyright allowances are scoped separately; NC research allowances do not clear research
undertaken for this explicitly commercial project. CSV decisions are canonical
`allowed` / `prohibited` / `unknown`, with separate scope and conditions columns.

## Availability and suitability

| Resource / revision | Contents and observed availability | Commercial generation decision |
| --- | --- | --- |
| [BSL-Hansard](https://zenodo.org/records/8159071), DOI 8159071, v1.1; McGill and Saggion, UPF | Actual release listing: 15 files, 48,613,825,227 bytes; 10 video ZIPs total 48,578,364,792 bytes. Three acquired annotation archives contain 669 matching recording stems each. Published 669 videos, 19 signers and 80:21:50, not locally decoded media measurements | C: metadata licence and Parliament audiovisual reuse conditions must be reconciled. Smallest video ZIP 2,838,620,934 bytes exceeds 2 GiB |
| [BSL Corpus](https://bslcorpusproject.org/cava/open-access-data/), current project/catalogue snapshots | Project permits unlocked narrative/lexical material under BY-SA 4.0 with download conditions; restricted conversations/interviews differ. New Birmingham records BM4l, BM5+6l, BM5l say open but have unavailable delivery and no file links. Catalogue total 372 lexical references | C for unmatched open files, D for restricted records. The earlier BF1n legacy licence conflict is file-specific; it does not disqualify every open file |
| [BSLDict](https://www.robots.ox.ac.uk/~vgg/research/bsldict/), v1 / code `8629693…` | Reused pinned local inert metadata: 9,283 lexical labels, 14,122 references, source-reported 44,543.14 s. Not sentence pairs. Existing original pickle remains quarantined and was not loaded | C: supplied metadata CC BY 4.0, linked videos require separate source clearance |
| [BOBSL](https://www.robots.ox.ac.uk/~vgg/data/bobsl/), v1.4, BBC/Oxford | Published approximately 1,400 h, 1,940 main episodes, 272 additional challenge episodes, 37 main-partition signers. English subtitles, manual/pseudo annotations, OpenPose body/hand/face resources documented. Access is gated | E for this commercial use under standard terms, which expressly exclude commercial organisations and independent researchers. No payload fetched |
| [BANZ-FS](https://xins0909.github.io/BANZ-FS/), code/site `4abee6d880dea128e4f30315ed4e40f379092169` | Pinned download/format docs list Drive folders and Recognition/Detection/Translation archives. Published >35,000 FS instances and 116 signers cover mixed Auslan/BSL/NZSL; verified BSL-only count, bytes, FPS and motion files unknown | E: actual dataset download page specifies **CC BY-NC-SA 4.0**. Website MIT licence is not its video licence |
| [SignVerse-2M](https://huggingface.co/datasets/SignerX/SignVerse-2M), `0c7e956a8471acad3a9cebaeb66bb23bf5deaafa` | Current revision unchanged. Reuse measured 1,026 `bfi` source IDs, splits 924/51/51; exact BSL clips/captions/duration unknown. Prior tree: 598,623,122,093 bytes, candidate mixed BSL-containing shards 54,464,296,960 bytes with unresolved membership/size conflicts | E: CC BY-NC 4.0 derived data, no original-video grant. No mixed shards or micro ZIP fetched |
| [ECHO](https://hdl.handle.net/1839/00-0000-0000-0001-4892-C), BSL lexical handle `49AF-B` | Institutional compendium links BSL narratives/lexical/poetry, ELAN and English translations. Its 1.5 h / 8 participants are multilingual totals, not BSL-only counts. Actual archive retrieval failed certificate validation | D: exact item terms/access unverified; compendium reports BY-NC-ND 3.0, not commercial extraction permission |
| [SignSparK_data](https://huggingface.co/datasets/LionelLow/SignSparK_data), `9fe7e04ef59204c787cd6094c747f889efff6ba0` | Public card and 11-file name inventory inspected; revision unchanged. Source-specific LMDB / SMPL-X data are not an unrestricted BSL training release | D; existing research/source restrictions preserved. No LMDB or restricted weights downloaded |
| [Dicta-Sign](https://www.sign-lang.uni-hamburg.de/dicta-sign/portal/), dated HTML hashes; no dataset version established | Actual BSL portal has eight pair sections with task references; one BSL task page has four parts and a Download link. Basic lexicon/HamNoSys and partial EAF/iLex/IMDI resources documented. Counts of unique downloadable BSL videos/English pairs remain unknown | C; primary BSL file terms unmatched. Higher-resolution/stereo data restricted. Advertised isolated DGS/GSL training data cannot be counted as BSL |
| [BSL SignBank](https://bslsignbank.ucl.ac.uk/about/faq/), UCL DCAL, dated snapshot | Lexical English lookup and neutral sign demonstrations; no sentence parallel corpus acquired. FAQ states public non-commercial use and bulk download only through funded DCAL collaborations | D; software licence does not grant commercial/bulk video access |
| [EASIER Wordnet](https://www.fdr.uni-hamburg.de/record/14190), DOI 10.25592/uhhfdm.14190, v4.0 | Explicit `bfi` gloss/ID/video-reference TAB files, displayed 14.0/15.0/40.3 kB; entire multilingual release displayed 6.9 MB. These are lexical mappings, not videos/motion. Three file requests failed TLS validation; page announces UHH-network/VPN-only object storage | D for delivery; CC BY 4.0 metadata is a useful independently licensed lexical lead, but conveys no linked-video rights |
| [Glasgow BSL RF dataset](https://researchdata.gla.ac.uk/1350/), DOI 10.5525/gla.researchdata.1350 | Institutional data record: two approximately 1-GB RARs, 15 classes, 4 participants; radar Doppler signals, not RGB/hand/face landmarks | E by modality. CC BY 4.0 data exist, but cannot supply visual sentence-level generation. Not downloaded |
| [NVSign / SignRefine](https://cogvis-cvssp.github.io/papers/signrefine/), Surrey, arXiv 2609.08496v1 | New lead: project claims 44,759 segments / 317 source videos / 78.1 h / estimated 2,184 signers, English timing, 2D, SMPL/MANO/FLAME and depth. No linked released data/weights/code contract established on the inspected page | C; promising research description, **zero verified downloadable or permitted pairs**. Website/paper licence does not license data |
| [SignON BSL collection](https://signon-project.eu/co-creation/data-collection/sl-recordings-bsl/), project snapshots | BSL participant collection and consent information; public SLR processing code is not corpus access. No usable release manifest or commercial recording grant established | D; do not inherit consortium/private access from Apache software |
| [SSC curriculum glossaries](https://www.ssc.education.ed.ac.uk/BSL/), Edinburgh, dated snapshot | Subject-specialist terminology, signed definitions/examples, useful for domain design; no bulk paired training manifest | D: source page requires express permission for use elsewhere |
| [Studio Galt archive](https://huggingface.co/datasets/StudioGaltMocap/sign-language-mocap-archive), advertised 2026-12-01 | CC0 motion is advertised, but explicitly ASL. No independently identified BSL subset | E by language. No substitution/download |

For unmeasured fields (video resolution, FPS, audio, unique media count, duration, aligned
sentences, 3D, signer grouping, accessible payload size), JSON uses null or a labelled
published claim. References and dictionary labels are never added to sentence counts.
BOBSL, SignVerse, SignSparK and Corpus historical totals were reused where current sources
were unchanged, rather than downloading or rebuilding earlier inventories.

## Licence reconciliation

For Hansard, Zenodo's **annotation/data record** lists CC BY 4.0. Parliament's Open
Parliament Licence excludes audiovisual broadcasts. The applicable Parliamentlive clip
terms restrict purpose to reporting proceedings, restrict commercial/professional use
without written consent and constrain digital manipulation. The separate April-2026
website-video licence expressly excludes Parliamentlive material; its AI-training ban must
not be presented as the applicable Parliamentlive clause. No grant was found reconciling
the uploader's broad label with commercial motion training of the original recordings.
[Actual Parliamentlive terms](https://www.parliament.uk/site-information/copyright-parliament/pru-licence-agreements/downloading--sharing-terms--conditions/),
[copyright exclusions](https://www.parliament.uk/site-information/copyright-parliament/).

For Corpus, CC BY-SA 4.0 permits commercial copyright adaptations subject to its terms;
it does **not** itself prohibit AI. Current project download terms require attribution and
return of new annotations/transcriptions/translations. Three independently sampled open
records still lack matching exact licences/downloads; file/participant/terms review remains
unresolved. Do not infer every weight/output must be ShareAlike without examining whether
it is an adaptation. Existing BF1n evidence is preserved separately.

For BANZ-FS, the pinned [download document](https://github.com/XinS0909/BANZ-FS/blob/4abee6d880dea128e4f30315ed4e40f379092169/docs/en/3.4.2-dataset-download.md)
establishes NC-SA, correcting third-party claims of CC BY. Exact original author/institution
attribution could not be resolved from the site; OpenReview verification/403 was respected.
This is recorded as missing information rather than invented authorship.

## Precomputed motion priority

Only source descriptions are established for human motion: SignVerse's 2D DWPose, BOBSL's
OpenPose, SignSparK/HandMDM's SMPL-X-derived channels and NVSign's claimed richer parameters.
None is an operationally cleared commercial BSL pilot here. See existing
[SignVerse schema discrepancies](SIGNVERSE_DATASET_AUDIT.md): 18 body + 42 hand + 68 face
points / 24 fps are card claims; concrete writer layout, coordinate scaling, missing frames,
person tracking and caption pairing still require permitted payload inspection.

HandMDM documentation specifies 274 features: 13 upper-body rotations (78), two hands
(90 each), jaw (6), expressions (10), 25 fps, LMDB frame keys starting at 1. This is a
documented representation, not newly acquired motion; BOBSL permissions still apply.
HamNoSys/SiGML are linguistic notation, not automatically complete timed facial/body motion.
No independently cleared BSL BVH, MANO, SMPL-X, joint-rotation or full facial-motion release
was identified in this bounded search.
