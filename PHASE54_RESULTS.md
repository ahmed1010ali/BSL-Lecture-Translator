# Phase 5.4 — first human pilot pending required decision details

Date: 2026-12-12. **Normalisation software and synthetic video checks completed; real
five-file BSL extraction has not run.** No human motion JSON or human comparison video is
claimed. The developer reports verbal agreement from the Kent Business College project
manager. This is recorded accurately as reported internal verbal agreement, not a written
approval, an identified reviewer's findings or a grant of every required permission.

## Exact remaining decision

The bundled clarification requests the actual approver's name/authority and approval date;
the developer's name/role as the reporting person; confirmed extraction/normalisation,
private visualisation and optional generic-avatar scope separately; actual performer-rights
and applicable data-processing/controller/basis findings; authorised access and retention/
review date. Ortega acquisition and subsequent processing are separate decisions. No reply
to those details has been supplied during this execution. An existing applicable grant can
suffice; no universal additional performer release or AI-specific consent is presumed.

The record is [internal-decision.pending.json](artifacts/translation/phase54/internal-decision.pending.json).
It is not an importable permission review. No `import_permission_review`, `review_capture`,
human extraction, rights-row update or operational database modification ran. The existing
review workflow, unknown-denies behaviour, exact-file hashes, terms, owner and live
revocation/export gates remain in place. Actual local owner account selection will be bound
when the authorised scope/reviewer is established; no identity was inferred from a username.

## Implemented and tested

Added optional `extract_motion --normalise` to the independent `extract`/`visualise` path.
Defaults and avatar reproduction are preserved. The normalised file remains separate from
detector/raw/processed observations. A fixed clip scale, canonical shoulder/torso/hip/limb/
finger lengths, relative body movement, observed head/torso rotations, direction quaternions,
palm axes, relative signing targets and dimensionless image-plane references are explicit.
Distinct hand/body world origins and image coordinates are not merged into a calibrated
3-D scene. Every native source timestamp, available confidence and original missing mask
is retained; no resampling or interpolation is introduced by normalisation.

Attainable wrist targets use two-bone arm IK; unreachable/degenerate chains remain missing
with the target retained. Axial bone twist is not invented. The reduced representation
omits the 478-point source face mesh and fitted face-matrix translation, retaining available
expression coefficients, head rotation and positional references. Mouth/eyebrow information
is limited to what the existing detector actually observes. This is **not guaranteed
anonymisation**. Standard proportions can change elbow placement, contact and fingertip
relationships. Neither numeric invariants nor coefficient retention establishes accurate
human reconstruction or preservation of all linguistic distinctions; qualified BSL review
is still required.

Visual mode can add a canonical skeleton and four-panel original/overlay/raw/canonical
comparison using the original clock. Private creation needs the separate visualisation
decision. Downloads retain motion-redistribution checks; source-containing comparison
exports also need original-video redistribution. No avatar/likeness reconstruction, new
model, dependency, schema migration, infrastructure or training was introduced.

## Actual measurements

All **five existing originals / 3,896,724 bytes** were hash-verified against retained
provenance, unchanged. **Human extractions: 0; human normalised files: 0; human comparison
videos: 0; operational grants: 0.** The requested manifest records those pending samples
without fabricated output paths or benchmark runs.

The offline CPU Docker check used original mathematical landmarks on a generated no-person
background, with **no detector inference, human media, model, avatar, project database or
credential mounts**. Network disabled; existing local image only, read-only runtime, four
CPU limit / 4 GiB memory limit. Its 25-frame test produced four real MP4s: overlay, raw
skeleton, canonical skeleton and comparison. All decoded completely, each with 25 frames
and **0.0 ms measured preview PTS error**. A comparison frame was directly inspected: all
four panels and source disclaimer visible, canonical hands/head axes drawn, no source face
mesh in the canonical panel. These are software fixtures, not human-motion results.

Synthetic transform measured 0.133220 s including benchmark calculations; 1,100 measured
bones, maximum canonical length error 3.33e-16 canonical units, maximum hand-direction
error 1.21e-6 degrees, fitted wrist error 0.0, 50/50 arms fitted, expression coefficients
unchanged. Anatomical/linguistic accuracy remains null. These invariants are not calibrated
human detector performance. The container emitted non-fatal font-cache warnings; encoding,
decode, timestamp and visual checks succeeded.

Evidence: [runtime receipt](artifacts/translation/phase54/synthetic-runtime-20261212T095914798Z/runtime-receipt.json),
[manifest](BSL_NORMALISED_MOTION_MANIFEST.json),
[benchmark](MOTION_NORMALISATION_BENCHMARK.json),
[local review gallery](artifacts/translation/phase54/review.html).

## Verification and reproducible commands

From the project root, the required checks actually ran:

```powershell
.venv/Scripts/python.exe -m pytest --junitxml=artifacts/translation/phase54/foundation-regression.xml
.venv/Scripts/ruff.exe check .
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test
.venv/Scripts/python.exe backend/manage.py makemigrations --check --dry-run --settings=config.settings_test
Push-Location frontend
npm.cmd test
npm.cmd run build
Pop-Location
```

**432 Python tests passed in 27.58 s**, including 17 new Phase 5.4 cases and the existing
capture/avatar/rights suites. **34 frontend tests passed across 10 files**; TypeScript/Vite
build succeeded with the existing large-chunk warning. Ruff, pip and Django checks passed;
no migrations detected. These tests use isolated test storage/SQLite, not live PostgreSQL
integration. No infrastructure changed; Compose integration was not rerun.

Initial focused run: 35 passed in 7.98 s before the additional body-translation test. Early
lint line-length/fixture-import issues were corrected. Baseline-check helper mistakes
(extraneous token after comparisons, then misreading an integer as a list) were corrected;
the successful verification and intentional changes are recorded privately. Earlier
artifacts/reports, original videos, model pins and avatar source are preserved.

To repeat the synthetic rendering check with the installed Docker engine and existing image:

```powershell
& .\artifacts\translation\phase54\run_runtime_smoke.ps1
```

It writes a fresh `synthetic-runtime-*` directory, never human results. Docker was initially
stopped. A sandboxed launch did not start it; a permitted host launch succeeded, and Docker
API access required the host execution context. All nine BSL services remained exited.
The one-off test container removed itself; no volumes were deleted. Docker Desktop was
restored to its original stopped state after the check; final teardown evidence is in the
Phase 5.4 verification receipt. No emails, remote uploads or new dataset requests were sent.

## Ortega and next execution

The separately gated BSL archive remains `https://osf.io/download/4gu73/`, expected
**754,701,846 bytes**, SHA-256
`99246de445a4b947491e9beb714419a2a13324667b8ed1dcaef9af705cbcf364`.
No archive download, local integrity/ZIP safety inventory or first-ten processing occurred.
Actual usable video count remains unknown. Acquisition requires its own decision; exact-file
processing review follows legitimate acquisition/integrity/inventory and a successful
five-file pilot. No broad dataset research was conducted.

Once the missing findings are genuinely confirmed, register evidence-backed reviews through
the existing two commands, bind the existing active local owner and exact WebM hashes,
then use the guarded independent CLI with `--normalise`. Native originals need no conversion.
Mount private Phase 5.4 storage as `STUDIO_ROOT` for that run so actual motion and authorised
visual outputs reside under `artifacts/translation/phase54/`. Use visualise only for its
approved scope; the generic MakeHuman avatar remains a separate optional decision. Human
acceptance and this phase's extraction objective remain pending, with the essential missing
details identified above.
