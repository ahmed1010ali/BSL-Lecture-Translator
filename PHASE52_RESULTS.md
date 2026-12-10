# Phase 5.2 results

2026-12-09. **Outcome B: original recording pilot package ready; no BSL media acquired.**
The final bounded open-source check is closed. The commercial project still has **0 newly
acquired BSL recordings, 0 verified English-BSL pairs and 0 extracted human-motion clips**.
Outcomes A and C are not achieved. No training, fine-tuning, model download, purchase,
external recording upload, contributor contact or agreement signing occurred.

## Track A: final acquisition check

| Source | Actual finding and decision |
| --- | --- |
| BSL Corpus | Project/UCL alternative pages lead to the same catalogue. A new Glasgow G1n record has a legacy NC-SA notice and no delivery links; a bounded EAF query found no records. No exact usable file obtained. This is not a rejection of all open Corpus recordings. |
| Dicta-Sign BSL | Selected task page references four BSL parts; its transcript and selected English subtitle links return 404. Institutional catalogue describes individual researcher agreements. No matched commercial file grant or working annotation package established. |
| EASIER Wordnet | Official alternative site and BSL TAB links found. Website v0.6 credits state NC-SA; DOI v4.0 states CC BY. Release equivalence/dual licensing not established. Three TAB requests returned 200 but were not retained because of the capture helper's MIME guard; no further retry after the licence discrepancy. HTML inspection counted 157 BSL sign references, 449 distinct synsets and 501 links, not motion or sentence pairs. |
| NVSign | One official-page release check found no usable dataset/BSL manifest or commercial dataset grant. Marked unavailable for this phase; investigation stopped. |
| Limited additional lead: Lothian Diary | Original paper mentions BSL; the inspected deposit has a CC BY licence and aggregate diaries, but no identified BSL file/pair manifest. No bulk download merely to find whether it contains usable BSL. |

Sources: [Corpus open data](https://bslcorpusproject.org/cava/open-access-data/),
[UCL catalogue route](https://www.ucl.ac.uk/library/collections/digital-collections/ucl-departmental-and-research-data-collections/bslcp-repository),
[Dicta-Sign BSL task](https://www.sign-lang.uni-hamburg.de/dicta-sign/portal/bsl/task_wrappers/t1s1.html),
[institutional catalogue](https://www.sign-lang.uni-hamburg.de/lr/compendium/corpus/dictasign.html),
[EASIER alternate download](https://www.sign-lang.uni-hamburg.de/easier/sign-wordnet/download.html),
[site credits/licence](https://www.sign-lang.uni-hamburg.de/easier/sign-wordnet/credit.html),
[DOI release](https://www.fdr.uni-hamburg.de/record/14190),
[NVSign official page](https://cogvis-cvssp.github.io/papers/signrefine/),
[Lothian deposit](https://datashare.ed.ac.uk/items/1af232b7-d511-4cc0-9bbc-96d6fae75aee).

CC BY/CC BY-SA do not inherently prohibit commercial adaptations or machine learning.
No universal separate AI-consent condition was invented. A usable exact-file grant,
applicable participant/contract scope and documented data-protection basis still need to
match the intended processing. The EASIER discrepancy does not revoke a different DOI
grant or transfer lexical rights to external videos. Existing operational rights remain unchanged.

The retained evidence comprises **21 public documents/responses, 1,716,948 source bytes**
from **29 bounded requests**. Eight requests failed or were not retained: 404s, access
restrictions and the three MIME rejections are distinguished in the receipt. Text extracts
are derivative local copies and are excluded from that source-byte total. No TLS/access
restriction was bypassed. **New signing media/motion: 0 bytes of the 5-GiB budget**.
Source URLs, fetch times, statuses, hashes and sizes are in
`artifacts/translation/phase52/source-receipt.json`; decisions are in `track-a-outcome.json`.

## Track B: concrete package

[Recording pack](BSL_RECORDING_PACK.md): 30 original Project Risk Management sentences,
all requested categories, six meaning-contrast groups, natural BSL recording instructions
and an independent [contributor checklist](artifacts/translation/phase52/contributor-checklist.md).
No BSL gloss, contributor identity, permission or approval has been fabricated. The entire
existing Phase 5 academic benchmark remains held out and unchanged.

Private handoff directory: `datasets/open-bsl/phase52/`. All nine requested directories exist.
It contains 30 individual English prompt files plus CSV/JSON, an empty sample manifest,
exact-file capture-review template, independent semantic and technical review templates,
purpose-specific scope decisions, and these **unsigned drafts for professional review**:

- `rights/contributor-agreement.draft.md`
- `rights/participant-information-and-consent.draft.md`

The drafts distinguish commercial use, body/hand/face processing, motion retention,
future training/fine-tuning, synthetic avatar outputs, optional actual likeness,
redistribution, compensation, attribution and withdrawal. Actual entities, contacts,
lawful basis, retention, fees, signatures and purpose decisions remain pending.

[Acquisition manifest](BSL_DATASET_MANIFEST.json) separates 30 pending English prompts
from an empty acquired-sample list. Human fields are null/pending and training/distribution
eligibility is false. These are preparation materials, not a BSL dataset. Private data and
artifacts are ignored by Git; storage access control/encryption must be arranged separately.

## Missing prerequisites and next actions

1. College supplies its actual legal entity/contact, compensation and retention proposal,
   and obtains professional legal/data-protection review of the private drafts and choices.
2. College engages a qualified BSL contributor and an independent qualified BSL reviewer;
   agree scope, accessibility, compensation and secure transfer before recording.
3. Record original complete natural BSL takes using the pack; supply originals, prompt/take
   mapping and reviewed rights references. Record source SHA-256 and the exact-file grant
   through the existing workflow; do not automatically import these templates as grants.
4. Independently review meaning and signing intervals. Only then select 3-5 permitted clips
   for real capture/overlay measurements; permit complete-phrase retrieval only for approved
   equivalents. Avatar preview follows technical checks; training requires a later decision.

[Motion benchmark](FIRST_REAL_BSL_MOTION_BENCHMARK.md) is explicitly blocked. No extraction,
retrieval query or render ran; FPS, memory, coverage, accuracy and latency are **null**, not
invented zeros. The package stops here for human review.

## Verification

**17 focused tests passed in 5.87 seconds**: ten package/overwrite-protection cases and
seven existing permission/project-boundary cases. Scoped Ruff checks passed for the two
audit helpers. Initial long-line lint failure was corrected before the final passing run.
No unrelated full regression suite, frontend build or infrastructure integration rerun.

All 21 retained source hashes/sizes, 30 prompt TXT/CSV/JSON mappings, held-out exclusion,
six contrast groups, null human fields, blocked eligibility and Git exclusions verified.
The 576-file prior baseline has **575 unchanged files**; only `DEVELOPMENT_STATUS.md` was
intentionally updated. All nine Compose containers were observed **exited**; prior exit
codes are historical stop results, not a new runtime health test. Initial sandbox pipe
denial was resolved with a read-only status query; no services were started.

Executed checks and preservation hashes are recorded in
`artifacts/translation/phase52/acceptance-receipt.json`. No application, infrastructure,
licence registry, avatar or prior evidence changes are part of this phase. Only this phase's
new deliverables and the development-status entry are intended changes.
