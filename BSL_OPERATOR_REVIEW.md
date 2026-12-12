# Operator decision: five-file local BSL motion pilot

2026-12-10 — **DRAFT FOR AN AUTHORISED HUMAN DECISION. No approval recorded.**
The previous instruction to keep extraction blocked remains effective. This document asks
for a limited technical decision; future training or commercial deployment approval is not required.

## Exact evidence

All five immutable originals were rehashed in Phase 5.3.1: **3,896,724 bytes**. Each matches
its retained original-file size/SHA-1 and local SHA-256. Each exact Commons revision contains
both an own-work declaration and a self-published CC BY 4.0 declaration. Author credit is
Nathanael Farley for 1/2/3 and Nasfarley88 for 12/19; that credit does not identify the signer.

| Concept / source | Local original in `datasets/open-bsl/phase53/originals/` | SHA-256 |
| --- | --- | --- |
| [1](https://commons.wikimedia.org/wiki/File:BSL_1_with_lip_pattern_one.webm) | `commons-37636790.webm` | `c04ffd98d70df928bc1a85e8b8dd9f20f69eb7605b1e45c2cb74eb37129c203b` |
| [2](https://commons.wikimedia.org/wiki/File:BSL_V@DistalSternumhigh-PalmBack_with_lip_pattern_of_%27two%27.webm) | `commons-37645364.webm` | `ee3a1e621e3b92b788b6f343cde2f75af8ba0553e63320bb747b324287834c30` |
| [3](https://commons.wikimedia.org/wiki/File:BSL_6@DistalSternumhigh-PalmBack_with_lip_pattern_of_%27three%27.webm) | `commons-37723642.webm` | `db3bb973fac73c6d97f28b97d5546e3fad85cc0bb3484c8ff296204349a26df3` |
| [12](https://commons.wikimedia.org/wiki/File:BSL_SmallC@DistalSternumhigh-TipForward_Wiggle_with_lip_pattern_%27twelve%27.webm) | `commons-37813293.webm` | `7fba9a36098b5f0fbad6501ca7f344f8b2e7314a8d9d0ae602e630795c3bd45f` |
| [19](https://commons.wikimedia.org/wiki/File:BSL_6u%22@DistalSternumhigh-PalmBack_Upanddown_with_lip_pattern_%27nineteen%27.webm) | `commons-37814304.webm` | `1b89a3322a769f95fdf743a6e7f9dc25871d5591dad39b30bee643203707651c` |

Exact page/file revisions, evidence-file hashes and current draft status:
`artifacts/translation/phase531/verification.json`. The 56 retained Phase 5.3 public responses
were hash-verified; all five existing permission drafts remain unknown/unapproved.

## Separate decisions and evidence limits

| Issue | Supported now | Outstanding human finding |
| --- | --- | --- |
| Copyright | Declared CC BY 4.0 permits reproduction/adaptation, including commercial copyright use, subject to its conditions | Match the grant and credit to these exact files and intended derivatives |
| Performer rights | CC BY's copyright-and-similar-rights definition includes performance rights the licensor holds | Determine whether such rights apply to these lexical demonstrations and, if applicable, whether the grant covers them; own-work alone does not independently prove signer/rightsholder identity |
| Privacy/personality | The licence has a limited waiver/non-assertion provision for rights the licensor holds | Determine applicable law, controller, lawful processing basis, transparency, minimisation, access and retention; a copyright licence is not that assessment |
| Local body/hand/face extraction; motion storage; private overlays/skeletons | Compatible with the declared copyright adaptation scope | Human operational decision A, including actual facial/movement data assessment |
| Private generic-avatar reproduction | Independent fixed avatar appearance can be distinguished from reproducing a person | Separate decision B; source-motion and existing avatar grants both need to support the operation |
| Training, commercial output distribution, production | CC BY does not inherently forbid ML/commercial use | Outside this request; keep operational decisions unknown/not requested |
| Actual likeness reproduction | No supporting scoped decision | Outside A/B: no face/voice/identity cloning or appearance matching |

There is **no universal additional AI-specific consent requirement**. A sufficient existing
grant need not be replaced by a new release. A human may document that further performer
permission is unnecessary where supported; a separate release is not presumed mandatory.
Sources: [CC BY 4.0 §§1(c), 2, 3](https://creativecommons.org/licenses/by/4.0/legalcode.en),
[UK performers' rights guidance](https://www.gov.uk/government/publications/performers-rights/performers-rights).

Privacy assessment must consider the applicable jurisdictions rather than assume UK law
universally applies. If relevant, consent is one possible basis; legitimate interests requires
a documented purpose/necessity/balancing assessment. No lawful basis is selected here.
No recognition is proposed, but the capability of derived facial/movement data to identify
a person still needs assessment; intent alone does not settle its classification. Do not
infer health status from BSL use. [ICO legitimate interests](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/legitimate-interests/what-is-the-legitimate-interests-basis/),
[ICO biometric recognition](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/biometric-data-guidance-biometric-recognition/biometric-recognition/).

## Decision A and separate decision B

**A — pending:** these five files only; local offline existing CPU provider; body/head,
shoulder/elbow/wrist, fingers and facial observations/available expression values; raw and
processed private storage; private technical overlays and skeleton previews. Preserve
actual timestamps/confidence/missingness. No external upload, recognition, voice/likeness
cloning, model training, public distribution or commercial deployment. Reviewer specifies
the authorised local owner, access roles and a finite derived-data retention/review date.

**B — pending, optional separate scope:** private motion reproduction using the existing
generic MakeHuman character, without changing its appearance to resemble the signer.
This does not authorise actual likeness, public/commercial outputs or training.

**Current software coupling matters:** [the capture gate](backend/studio/capture/rights.py)
requires media `local_storage`, `research`, `participant_privacy_likeness`, plus
`motion_extraction`, `motion_retargeting`, `generated_derivative_assets`, `motion_visualisation`
for extraction. It also checks the independently licensed Phase 3.1 avatar. Neither media
`model_training`, `commercial` nor `production_deployment` is a capture prerequisite.
An allowed `participant_privacy_likeness` row must describe this limited processing;
the enum's name does not confer actual-likeness cloning rights.

[The stock queued task](backend/studio/capture/tasks.py) calls
[the pipeline](backend/studio/capture/pipeline.py) with avatar rendering enabled. Even its
internal `render=False` branch still builds avatar GLB files. **A alone therefore does not
authorise the existing queued job.** B must support its avatar work before that job runs;
otherwise keep A's decision separate and stop at this technical boundary. No extraction-only
job or permission-schema change is implemented here. Do not call the unguarded extractor CLI
directly to bypass these checks.

Private inline viewing has the base extraction checks. Existing explicit downloads add
export checks: motion JSON requires `motion_data_redistribution`; overlay/comparison download
requires `original_video_redistribution` and `avatar_video_distribution`. These decisions
can remain unknown when exports are outside the approved operation. Do not silently enlarge
private review into permission for public redistribution.

## What the operator must complete

Record A and B independently as allow / decline / unresolved, with actual name/authority,
date, source hashes, performer-rights finding, applicable processing basis/assessment,
privacy scope, retention/access conditions and the local account. Record why any extra grant
is or is not needed. No new contributor recruitment or future training agreement is required
merely to decide this five-file pilot. The supplied decision record is unsigned:
`artifacts/translation/phase531/scoped-decision.pending.json`.

Ten new review/capture templates are in `artifacts/translation/phase531/templates/`.
All 17 permission decisions remain unknown. Reviewer/date/evidence/terms acceptance remain
unfilled. The original Phase 5.3 templates are preserved. `draft_only`/`ready_for_import`
are explanatory fields, **not enforcement switches in the existing import command**.

After a genuine review, create completed files under
`artifacts/translation/phase531/private/approvals/`. Each media review needs a real
`permission_reference`, relative `evidence_file`, its SHA-256 (evidence <=10 MiB), attribution,
conditions and exactly one row per current `Usage` value. **Every row**, including a reviewed
unknown decision, needs actual reviewer, ISO date/time, evidence URL/text, asset scope and
conditions. Unknown still blocks use. A checkbox or renamed template is not a rights grant.

The current upload accepts MP4. Only after relevant processing permission exists, produce
a separately hashed MP4 derivative, preserve the original WebM, and verify duration/PTS and
lineage. `video_sha256` in the capture review must be that exact uploaded MP4's hash; the
known WebM hash is a parent reference, not a substitute. Neither extra template lineage
field is automatically validated by these commands; retain the checked file schedule in
the actual decision evidence.

**Command syntax for the operator after completion**, with the existing backend/database
running as documented in README. These commands register decisions; they do not queue capture:

```powershell
$env:DOCKER_HOST = 'npipe:////./pipe/dockerDesktopLinuxEngine'
$env:DOCKER_CONFIG = Join-Path $PWD '.docker-local'
$phase531Compose = 'C:\Program Files\Docker\cli-plugins\docker-compose.exe'
& $phase531Compose exec -T backend python manage.py import_permission_review /data/translation/phase531/private/approvals/commons-37636790-media.review.json --attest-authorised-review
& $phase531Compose exec -T backend python manage.py review_capture /data/translation/phase531/private/approvals/commons-37636790-capture.review.json
```

Repeat with IDs `37645364`, `37723642`, `37813293`, `37814304` and their actual completed
files. The backend mounts `artifacts/translation/` at `/data/translation/`.
`import_permission_review` verifies evidence bytes and explicit rows; its attestation is the
operator's responsibility. `review_capture` checks the existing media grant's storage,
research/privacy permissions, binds hash/owner and requires evidence/reviewer/accepted terms;
it does not issue missing permissions. Remaining extraction/export checks occur live.
No operational approval command has been executed against the project database. Automated
permission tests use isolated test fixtures and are not reviews of these recordings.

## Separate Ortega acquisition and processing decision

The existing [video component](https://osf.io/vqdwu/) explicitly carries CC BY 4.0.
Official BSL ZIP v1: `https://osf.io/download/4gu73/`, **754,701,846 bytes**, remote SHA-256
`99246de445a4b947491e9beb714419a2a13324667b8ed1dcaef9af705cbcf364`.
These are remote facts, not local archive verification. Existing CSV has 234 concepts and
234 BSL filename references; `hs/loc/mov` compare BSL/DGS categories, not motion coordinates.

**C — acquisition pending:** review this exact BSL archive's grant/performer scope and
lawful acquisition/storage basis, recipients and retention. Public component licensing is
supported; the current record does not document the remaining operator findings. Five-file
decision A/B does not authorise this larger collection. **D — processing pending separately:**
after acquisition, decide specific actual file hashes and the limited processing/output scope.
No German archive, participant-rating collection, training or commercial output is included.

Only if C is independently documented may the exact BSL archive be downloaded and its
actual bytes/SHA-256 checked. Then inspect ZIP metadata before extraction, reject absolute/
traversing/symlink paths and unexpected payloads, bound member count and expanded bytes within
the remaining budget, stream CRC checks without executing contents, and count actual video
members. Different bytes/hash require review, not silent revision substitution. Actual usable
video count and per-file processing remain unknown until that work occurs. Neither C nor D
has been approved; no archive download was attempted.
