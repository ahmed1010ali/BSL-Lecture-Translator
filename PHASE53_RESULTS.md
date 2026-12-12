# Phase 5.3 results

2026-12-10. **Real BSL video acquisition succeeded; human-motion extraction remains pending.**
The user confirmed there is no documented operator review and instructed that extraction
remain blocked. No permission was issued on the user's behalf. The preferred outcome of
an authorised recording passing through the detector has **not** been achieved.

## Actual inventory

| Result | Measured value |
| --- | --- |
| Priority source families inspected | 7 |
| Commons category entries / candidate files including Welsh winter | 45 / 46 |
| Original BSL videos acquired under individual CC BY 4.0 declarations | 5 |
| Source media downloaded / budget | 3,896,724 bytes / 5 GiB |
| Retained public documents / total known downloaded payload | 16,317,064 / 20,213,788 bytes |
| Total original video duration, including neutral portions | 10.566 seconds |
| Full decodes / decoded source frames | 5 successful / 312 |
| Duplicate acquired SHA-256 values | 0 |
| Acquired-video lexical labels | 5: 1, 2, 3, 12, 19 |
| Additional official OSF lexical CSV | 24,237 bytes; 234 concepts |
| Operator-cleared motion recordings / extracted clips / motion frames | 0 / 0 / 0 |
| Approximate English-text alignments / independently verified sentence pairs | 0 / 0 |

The five original WebMs are in `datasets/open-bsl/phase53/originals/`.
Downloaded payload counts include the CSV once, exclude duplicate local copies and do not
measure HTTP/TLS overhead. The 5-GiB limit applies to new source media.
Open the private [original-video review gallery](artifacts/translation/phase53/review.html)
for the recordings and sampled original-frame strips with attribution. These are lexical
number demonstrations, not continuous translation or motion-overlay results.

All originals matched the official MediaWiki size and SHA-1; local SHA-256 and exact page/file
revisions are retained. FFprobe and full FFmpeg decoding ran offline in the existing capture
image. All videos are 1280x720, silent, nominally 30 fps. The measured PTS endpoint rates are
29.4444-29.5545 fps, with 33-66 ms frame intervals; actual timestamps are saved, not replaced
by a uniform clock. Static strips show one signer, a visible face/active hand and movement
blur; they do not establish whole-video hand coverage, absence of every scene cut or BSL accuracy.

## Findings on the requested sources

| Source | Evidence and bounded outcome |
| --- | --- |
| Edinburgh healthcare | [Open.Ed](https://open.ed.ac.uk/british-sign-language-for-healthcare/) explicitly licences the five named videos by Leah Fransisco for the University under CC BY 4.0. All five exact entry pages were retained; catalogue durations are 621/164/230/239/86 seconds. Their published original-download URLs returned 404 to HEAD. No successful original download or caption retrieval was established. Generic catalogue `licenseType=-1` is not treated as a replacement for the specific Open.Ed grant. No other Media Hopper videos inherit it. |
| Original Commons numbers | Both requested categories returned 39 and 6 files, with no subcategories in these responses. Nineteen number files have own-work declarations: seventeen CC BY 4.0, two CC BY-SA 4.0. Five small CC BY originals were downloaded and verified, including [one](https://commons.wikimedia.org/wiki/File:BSL_1_with_lip_pattern_one.webm) and [twelve](https://commons.wikimedia.org/wiki/File:BSL_SmallC@DistalSternumhigh-TipForward_Wiggle_with_lip_pattern_%27twelve%27.webm). Author credits are preserved exactly, including Nathanael Farley/Nasfarley88. No signer identity is inferred from appearance. |
| Welsh Government | [Winter file](https://commons.wikimedia.org/wiki/File:Keep_Wales_Safe_This_Winter-_British_Sign_Language_(BSL).webm) retains historical CC BY 3.0/OGL v1 declarations and the 2021 automated check. The current original publisher page also exposes its CC BY option; its title now begins “Can be deleted”. Consultation BSL/English originals and [official English consultation material](https://www.gov.wales/proposed-changes-legislation-social-care-and-continuing-health-care) were located. OGL personal-data/third-party exclusions and performer scope require review; no media acquired or semantic alignment claimed. |
| Ortega et al. | Public OSF API and linked [Seed Concepts component](https://osf.io/vqdwu/) explicitly identify the BSL/DGS video collection and CC BY 4.0. Official BSL ZIP v1 metadata independently lists **754,701,846 bytes**, SHA-256 `99246de445a4b947491e9beb714419a2a13324667b8ed1dcaef9af705cbcf364`; this is a remote inventory hash, not a local ZIP verification. DGS is a separate 1,435,776,324-byte file. The real `data_signs.csv` was acquired and parsed: 234 distinct concepts, English/BSL/DGS filenames and categorical `hs/loc/mov` comparisons. Those fields are not joint coordinates or a motion transcription. No ZIP, participant-rating file or German video acquired. The video-component grant is assessed independently of the paper's licence; performer/privacy scope remains pending. |
| UDHR | Commons' external review remains pending, but [the original publisher](https://www.youtube.com/watch?v=bOWSqPrGa_I) was independently checked and currently exposes the CC BY option. The exact historical version is not newly certified by that label. [UN English reference](https://www.un.org/en/about-us/universal-declaration-of-human-rights) was retained. No video acquired or article/signing boundaries inferred. |
| Scottish Parliament | Exact Commons revisions for laws, environment, annual report, participation, diversity, ASL and complaints were inspected. Corresponding original publisher pages expose CC BY options; pending Commons reviews are retained as pending, while the contact-information complaint clip has a completed historical review. [Scottish Parliament policy](https://www.parliament.scot/about/copyright) permits commercial reuse within its scope, excluding personal data, unauthorised third-party rights and corporate identity, with political/endorsement restrictions. This is separate from UK Parliamentlive terms. Related English participation, diversity, ASL and complaints pages were located; no video or time-aligned transcript acquired. |
| Edinburgh heritage | The [actual licence hyperlink](https://www.ssc.education.ed.ac.uk/bslheritage/) identifies **CC BY 4.0**; it is not an unspecified CC licence. SIGN 1-10 teaching/story listings were inspected. Underlying archival performer/contract scope and exact original delivery were not established, so no archival footage acquired. |

The two Commons categories and targeted primary sources were sufficient to obtain a small
real review set. Secondary Kaggle/YouTube-ID/future-release inventories were not expanded;
they would not resolve the user's explicit operator-review hold. No source was rejected
merely because another source was blocked. No TLS/access protection was bypassed.

Evidence: `artifacts/translation/phase53/source-receipt.json` contains 56 retained public
responses with sizes/hashes and five initial sandbox socket failures. Five separate Edinburgh
HEAD responses are in `edinburgh-delivery.json`. A Commons HTTP 429 stopped the first media
attempt; a delayed retry completed the remaining three with five-second spacing. No immediate
retry loop or entire collection download occurred.

## Rights and execution status

CC BY/CC BY-SA do not inherently prohibit commercial processing or ML. No universal
AI-specific consent condition was added. Copyright permission, any separately held performer
rights, data-protection basis and operational review remain distinct. Here the user explicitly
kept extraction pending; this is not a finding that all these licences prohibit extraction.

[Manifest](BSL_SOURCE_AND_MOTION_MANIFEST.json) records actual samples, attribution, hashes,
revisions, source spans, lexical labels and pending reviews. Five private draft review records
use all 17 existing permission categories, with unknown decisions, null reviewers and no terms
acceptance. Neither `import_permission_review` nor `review_capture` was invoked. No database
grants, unsafe importer, detector bypass or application/schema change was introduced.

The [motion results](FIRST_REAL_MOTION_EXTRACTION_RESULTS.md) contain null detector metrics.
No landmarks, skeleton, retargeted avatar, synthetic substitute or training run exists for
these recordings. Larger acquisition was not pursued while processing remains held.

The next concrete prerequisite is an authorised operator's evidence-based review for the
five already-downloaded files. Review their exact source grants, performer scope, applicable
lawful basis, limited local processing, retention and output conditions; record it through
the existing commands only when supported. No original recording recruitment is required
to review this acquired set. Future training/production and linguistic approval remain separate.

## Verification

**396 project Python tests and 15 focused acquisition/index tests passed.** The focused
cases cover unsuitable licences/hosts, immutable hashes, rate limits, resumable-file refusal,
pending permissions, no fabricated motion, CSV semantics and Git exclusions. **34 frontend
tests passed; frontend build passed** with the existing large-chunk advisory. Repository Ruff,
scoped helper Ruff, pip dependency check and Django system check passed. Initial helper lint
issues were corrected before the final checks. No live infrastructure integration is claimed.

All nine BSL Compose containers remain exited. Docker Desktop was started for the two
offline FFmpeg runs. It remains active because an unrelated `mongodb` container was found
running; the shutdown guard left that work undisturbed. No project service was started.

Current-workspace preservation, final service/runtime state and full receipts are recorded in
`artifacts/translation/phase53/acceptance-receipt.json`. No application, avatar, model weights,
prior report, provenance registry or rights matrix was changed. Development status is updated.
