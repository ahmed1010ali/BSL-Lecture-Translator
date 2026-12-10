# BSL Lecture Translator

Phase 4.4 implements [independent signing-video delivery](PHASE44_IMPLEMENTATION.md) in the existing
Lecture Studio. **396 Python / 34 frontend tests passed**, with actual private API/PostgreSQL/Celery
composition and pixel-based measurement of six selected 30-second outputs. These are original
counter/colour fixtures, **TECHNICAL SYNCHRONISATION TEST — NOT BSL**. View the
[local review gallery](artifacts/studio/phase44/review.html), [architecture](SIGNING_TRACK_ARCHITECTURE.md),
[benchmark](SIGNING_VIDEO_BENCHMARK.md), [measurements](SYNCHRONISATION_MEASUREMENTS.md) and
[remaining real-BSL inputs](FIRST_REAL_BSL_DEMO_STATUS.md). Project services are stopped with data
preserved. Automatic BSL generation and learner distribution remain unavailable; SignSparK is blocked.

### Phase 4.4 startup and reproduction

Use the existing `.env` and Docker setup below. No model or capture profile is needed:

```powershell
docker compose up -d --build --wait postgres redis migrate backend worker studio_worker frontend
# Open http://localhost:5173/studio and sign in with an existing authorised owner account.
# Attachments need a separately reviewed exact-file SigningVideoAuthorisation before upload.
# The fixture test accounts below use unusable passwords and are deactivated when tests finish.

docker compose cp research/studio/phase44_fixtures.py studio_worker:/tmp/phase44_fixtures.py
docker compose exec -T studio_worker python /tmp/phase44_fixtures.py
docker compose cp scripts/smoke_phase44.py backend:/tmp/smoke_phase44.py
docker compose exec -T -e PYTHONPATH=/app backend python /tmp/smoke_phase44.py
# Reproduce final custom/protected/caption-safe layouts while retaining initial render jobs:
docker compose cp scripts/recheck_phase44.py backend:/tmp/recheck_phase44.py
docker compose exec -T -e PYTHONPATH=/app:/tmp backend python /tmp/recheck_phase44.py
docker compose cp research/studio/phase44_measure.py studio_worker:/tmp/phase44_measure.py
docker compose exec -T studio_worker python /tmp/phase44_measure.py

# Stop only services you started; preserve volumes. Do not use down --volumes.
docker compose stop frontend backend worker studio_worker migrate postgres redis
```

The generator verifies/reuses existing original fixtures. The HTTP smoke creates new private
lecture/track/render records and real short exports, exercises cancellation/rights failures and
checks the unchanged avatar workflow. Rechecking creates new layout jobs. These commands are
explicit experiments, not startup side effects; no model or third-party signing media is fetched.
Results remain ignored under `artifacts/studio/phase44/`. Saved evidence for this completed run
includes initial layout/measurement iterations. Copy that folder if you want an immutable copy
before rerunning the report/output-copy commands.

For genuine locally supplied media, an operator registers **existing** written signing-video
permission using `python manage.py review_signing_video /path/to/private-grant.json` in the backend.
The JSON contains owner_username, video_sha256, source_type, declared_language, licence_key,
provenance, evidence, reviewer and terms_accepted=true. This does not create licence rights or
accept a new external agreement. Real tracks declare bfi and require an independently qualified
assigned alignment reviewer; technical fixtures are und and cannot receive BSL/learner approval.
The POST attachment takes only multipart video and X-Signing-SHA256; source metadata is operator
controlled. SIGNING_MAX_UPLOAD_BYTES defaults to 536870912. Current intake requires H.264 MP4,
AAC if audio exists, square pixels and normalised orientation/start. Legacy lectures without an
original transcript snapshot need authorised intake with the original transcript; no hashes are
invented from reconstructed cue text. Exports are private composited MP4 plus SRT sidecar.

Local checks: `.venv/Scripts/python.exe -m pytest --basetemp=artifacts/studio/phase44/pytest-new-run`,
`.venv/Scripts/ruff.exe check .`, `.venv/Scripts/python.exe -m pip check`,
`.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test`,
`.venv/Scripts/python.exe backend/manage.py makemigrations --check --dry-run --settings=config.settings_test`,
`npm.cmd --prefix frontend test` and `npm.cmd --prefix frontend run build`.
Choose a new empty pytest base directory for each run. Actual container/health smoke commands
below remain applicable. Browser access host was unavailable during this phase; HTTP/React checks
and inspected rendered PNGs do not constitute browser or LMS acceptance.

Phase 4.2: [SignSparK feasibility audit](PHASE42_SIGNSPARK_FEASIBILITY.md) is ready for review.
**NO-GO for actual BSL text-to-motion integration:** business-use rights, the exact model BSL tag,
dataset-free sampling/duration and source-rig calibration are unresolved. No checkpoint or motion
dataset was downloaded; no new signing video was generated. The blocked provider, rotation adapter
and transcript timing planner have synthetic tests; these do not establish model or BSL quality.
See the [acceptance record](SIGNSPARK_BENCHMARK.md),
[next evidence required](GO_NO_GO_RECOMMENDATION.md) and
[unsent permission enquiry](SIGNSPARK_PERMISSION_ENQUIRY.md). Project services remain stopped.

Run the permitted offline audit with `.venv/Scripts/python.exe scripts/audit_phase42.py`.
It requires the pinned public text references in `provenance/phase42-signspark.json` and existing
native avatar, writing blocked/unresolved results under `artifacts/translation/phase42/`.
It does not fetch model assets or enable inference. Reproduction/check commands are in the
acceptance report. Historical Phase 4.0 commands below do not implement SignSparK.

Phase 4.0 adds a private [local Translation Playground](PHASE40_TRANSLATION_ENGINE.md) at
`/translation`, an actually executed CPU Qwen baseline, schema-validated provisional proposals,
licensed text retrieval and versioned independent review. **EXPERIMENTAL TRANSLATION — NOT
VALIDATED BSL.** No learner publication or translation-driven animation is enabled. Start with
the [Phase 4 setup](#phase-40-local-translation-research); measured results and limits are in
[TRANSLATION_EVALUATION_REPORT.md](TRANSLATION_EVALUATION_REPORT.md). Earlier phases below
are historical records; their motion defaults and rights restrictions remain in force.

Phase 3.3: the [private experiment report](PHASE33_HANDTALK_EXPERIMENT.md) and
[local review gallery](artifacts/studio/phase33_handtalk/review.html) are ready. The supplied
HandTalk source remains blocked: no exact-file permission was established. The ten displayed
videos use only the authorised project CG control. Candidate changes reduce five speed warnings
to zero, but measured CG wrist error slightly worsens (98.01 to 99.59 mm); defaults stay unchanged.
**260 Python / 27 frontend tests passed.** Services are stopped with data preserved. Reproduction,
provider tradeoffs, visual failures and remaining rights/acceptance gates are in the report.

Phase 3.2 adds a private [Local Motion Capture Studio](HUMAN_MOTION_CAPTURE.md) at `/capture`,
using an isolated CPU worker and the approved Phase 3.1 MakeHuman avatar. No authorised human
test recording is available; human acceptance remains pending. Synthetic/CG results are separate
in [PHASE32_IMPLEMENTATION.md](PHASE32_IMPLEMENTATION.md) and
[MOTION_QUALITY_BENCHMARK.md](MOTION_QUALITY_BENCHMARK.md).

Final verification passed **246 Python tests and 27 frontend tests**, build and real
PostgreSQL/Redis/Celery/Channels checks. The [local review gallery](artifacts/studio/phase32/review.html)
has eight verified synthetic thirty-second 1080p/24fps videos and six inspected PNGs. These
exercise the avatar pipeline; human motion/facial fidelity and BSL acceptance remain pending.
Project services are stopped with data preserved. See the capture guide for reproducible
synthetic calibration commands and the benchmark report for residual tracking warnings.

```powershell
# Requires the existing Phase 3.1 registered avatar and quality image below.
.venv/Scripts/python.exe scripts/fetch_phase32_models.py
docker compose --profile capture build capture_worker
docker compose --profile capture up -d --build --wait
# Open http://localhost:5173/capture; reviewed exact-file recording permission is required.
```

No model is downloaded during upload/inference. Raw/filtered observations, actual GLBs, frame
inspection and exports stay private to the owner. See the capture guide for recording review,
128 MiB/60-second limits, CPU isolation, stale recovery and distinct capture/export permissions.
Stop with `docker compose --profile capture stop` to preserve data. This phase does not run
another two-hour render.

Self-hosted infrastructure for a future British Sign Language lecture accessibility
workflow. **Phase 3 technical prototype:** Django/DRF, Channels, Celery, PostgreSQL/pgvector, Redis,
a live health dashboard, multiple dataset providers, separate copyright/contract/participant gates,
and independent transcript/timeline/checkpoint components. A licensed generic 3D avatar now
performs original synthetic joint exercises, with isolated Blender rendering and segmented
FFmpeg lecture composition. **TEST MOTION – NOT BSL.** No validated BSL translation or human
motion reconstruction is supplied. Private lecture uploads require existing reviewed file-specific
recording, participant and distribution permission; unknown rights remain blocked.

Read [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for tested results and the acceptance
gate, [REFERENCE_AUDIT.md](REFERENCE_AUDIT.md) for source findings, and
[PROJECT_PLAN.md](PROJECT_PLAN.md) for the incremental roadmap. The host OS, CPU, RAM,
storage, GPU/driver and installed tool observations are in [ENVIRONMENT.md](ENVIRONMENT.md).
Read [DATASET_AUDIT.md](DATASET_AUDIT.md) for measured findings and
[DATASET_SETUP.md](DATASET_SETUP.md) for reproducible metadata acquisition/conversion/import commands.
The live catalogue is at <http://localhost:5173/datasets>. It has a 100-entry metadata-only
pilot; original videos remain blocked because no provider permission has been supplied.
The additional UCL audit imports nine public session references with 20 elicitation candidates;
these are not isolated signs or downloaded media. Read [BSL_CORPUS_AUDIT.md](BSL_CORPUS_AUDIT.md),
[DATASET_COMPARISON.md](DATASET_COMPARISON.md) and [PHASE21_SETUP.md](PHASE21_SETUP.md)
for actual findings, independent tests, permission exports and custom institution recording setup.
Precomputed motion investigation is documented in [SIGNVERSE_DATASET_AUDIT.md](SIGNVERSE_DATASET_AUDIT.md),
[PRECOMPUTED_MOTION_AUDIT.md](PRECOMPUTED_MOTION_AUDIT.md) and
[TRANSLATION_MODEL_AUDIT.md](TRANSLATION_MODEL_AUDIT.md). The new local inspector is at
<http://localhost:5173/motion>, using an explicitly synthetic NOT BSL fixture. The SignVerse
inventory has 1,026 BSL-tagged video IDs; the BSL subtitle-clip count remains unknown and no
human motion file is cleared or downloaded. Format support and operator commands are in
[MOTION_FORMAT_SPECIFICATION.md](MOTION_FORMAT_SPECIFICATION.md).

## Docker development setup

Requires Docker Engine/Desktop running with Linux containers and Docker Compose v2+.
The local stack is a development environment, not a hardened institutional deployment.

1. Copy `.env.example` to `.env`. Replace both placeholder secrets with random values.
   To generate a value: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
2. Run `docker compose config --quiet`.
3. Run `docker compose up --build --wait --wait-timeout 180`.
4. Open <http://localhost:5173>. API liveness is
   <http://localhost:8000/api/health/live/>; dependency readiness is
   <http://localhost:8000/api/health/ready/>.

The current workspace uses backend port **8001** because 8000 was already occupied;
fresh installations use `.env.example` defaults. Dashboard and local API documentation
are at <http://localhost:5173> and <http://localhost:5173/api/docs/>.

If a host port is already in use, set `BACKEND_PORT` or `FRONTEND_PORT` in `.env`
to a free port and use that port in the URLs. Container-to-container ports stay fixed.
If changing the frontend port, also update `DJANGO_CSRF_TRUSTED_ORIGINS` to match it.

The dashboard checks Django, PostgreSQL, migration state, Redis, Celery and Channels every
10 seconds, and separately fetches its own frontend page. Celery is healthy only after a
real expiring test task completes through the broker and result backend. Failed API checks
clear earlier green statuses to unknown; 503 snapshots show individual failures. The
container health checks also cover the worker's control response and frontend HTTP server.

The migration service enables the pgvector extension. PostgreSQL and Redis have no
host ports; only frontend/API ports bind to 127.0.0.1. Migrations must finish before
the API or worker starts. A persistent volume holds PostgreSQL data. Redis is disposable
and task delivery/results. Durable render identity, status and checkpoint indexes live in PostgreSQL;
verified segment files live in the private studio directory. After broker/worker loss, use the
explicit reconciliation command below to resubmit durable work.

Integration smoke check (Bash):

```sh
docker compose exec -T backend python - < scripts/smoke_stack.py
curl --fail http://localhost:5173/api/system/
curl --fail http://localhost:5173/api/health/services/
```

PowerShell equivalent:

```powershell
Get-Content -Raw scripts/smoke_stack.py | docker compose exec -T backend python -
Invoke-RestMethod http://localhost:5173/api/system/
Invoke-RestMethod http://localhost:5173/api/health/services/
```

Use `docker compose logs --tail=80` to diagnose failures, `docker compose stop` to pause,
and `docker compose down` to remove containers while retaining data. Do not add `-v`
unless you intend to delete database volumes. Changing POSTGRES_PASSWORD after first
initialisation does not change the password stored in the existing database.

Ollama is optional: `docker compose --profile research up -d ollama`. No model is
included, pulled or recommended yet. Model licensing/evaluation belongs to later phases.
FFmpeg, FFprobe and Blender are isolated in `studio_worker`. No pose/ML environment is installed.

## Technical avatar and lecture studio

Read [PHASE3_IMPLEMENTATION.md](PHASE3_IMPLEMENTATION.md),
[HARDWARE_ASSESSMENT.md](HARDWARE_ASSESSMENT.md),
[AVATAR_ASSET_AUDIT.md](AVATAR_ASSET_AUDIT.md),
[MOTION_RETARGETING.md](MOTION_RETARGETING.md),
[TRANSLATION_EXPERIMENT.md](TRANSLATION_EXPERIMENT.md) and
[VIDEO_PIPELINE_BENCHMARK.md](VIDEO_PIPELINE_BENCHMARK.md).
The six studio sections are at <http://localhost:5173/studio>. Public synthetic fixtures can be
inspected without an account. Private writes use existing Django users, sessions and CSRF.

After the normal Compose startup and database migrations:

```powershell
.venv\Scripts\python.exe scripts/fetch_avatar.py
.venv\Scripts\python.exe scripts/prepare_avatar.py
docker compose build studio_worker
docker compose run --rm --no-deps studio_worker python manage.py studio_avatar --render
docker compose run --rm --no-deps studio_worker python manage.py studio_avatar --render --resolution 1080 --fps 6
docker compose run --rm --no-deps studio_worker python manage.py studio_joint_clips
docker compose run --rm --no-deps studio_worker python manage.py verify_studio_avatar
docker compose up -d studio_worker
docker compose run --rm --no-deps studio_worker python manage.py studio_benchmark --minutes 1 --burn-captions --queue
docker compose run --rm --no-deps studio_worker python manage.py studio_benchmark --minutes 5 --layout bottom-left --recovery
docker compose run --rm --no-deps studio_worker python manage.py studio_benchmark --minutes 120 --layout side-by-side --queue
```

These commands actually encode the requested durations; the two-hour case is not a short video
with changed metadata. Monitor actual queue/checkpoints in the studio or
`GET /api/studio/overview/`. Rendering results and MP4/SRT links appear only after verification.
`--queue` returns submission IDs, not a success claim. Without it, the benchmark command waits
for the actual media operation and raises on failure. Run heavy benchmark commands sequentially
for comparable measurements. Initial image builds need internet/package downloads and can take
several minutes. The media service uses four CPUs, 3 GiB RAM and concurrency one, without GPU.
New avatar caches use immutable content/version directories; registering another render preserves
the earlier asset and its job lineage. Run duplicate renders of the same configuration sequentially.

Runtime assets and benchmark files are in `artifacts/studio/`, excluded from Git and builds.
Each render directory contains content-hashed segments, `checkpoint.json`, `metrics.json`,
the final `combined.mp4` and `captions.srt`. PNGs and qtrle MOV retain alpha; MP4 is a solid
H.264/yuv420p composition. Output supports 720p/1080p, 6–30 fps, PiP left/right or side-by-side,
avatar width 20–60%, caption burning and original AAC packet copying. Other audio codecs are
rejected in this proof of concept. No entire lecture is loaded into the server's RAM.
Use the configured Daphne ASGI service for studio media streaming.

For a real authorised lecture, first create an ordinary account:

```powershell
docker compose exec backend python manage.py createsuperuser
```

Use existing written permission and the Phase 2 permission-review registry to establish a
media-scope licence with storage/research/derivatives/original-video-redistribution and separate
privacy permissions. Register a private JSON manifest with `video_sha256`, `licence_key`,
`owner_username`, `evidence`, `reviewer`, `terms_accepted: true` using:

```powershell
docker compose exec backend python manage.py review_lecture /data/studio/private/lecture-grant.json
```

Place that manifest locally in ignored `artifacts/studio/private/`; never commit consent or
lecture content. The command checks existing permission evidence and does not invent a grant.
Obtain the exact file fingerprint with `Get-FileHash -Algorithm SHA256 .\lecture.mp4`.
Sign in at `/studio`, open Lecture Preview, upload MP4 and timed VTT/SRT with the lowercase
fingerprint. Teams VTT speaker tags and original cue timestamps are preserved. The default
8 GiB byte limit is configurable with `STUDIO_MAX_UPLOAD_BYTES`; duration is limited to 180 minutes.
Only the owner can edit/control private work. The public synthetic demo timelines are read-only.

After broker loss or an expired worker lease:

```powershell
docker compose exec backend python manage.py recover_studio_jobs
docker compose exec backend python manage.py recover_studio_jobs --resubmit
```

The first command lists eligible work; the second explicitly resubmits it. Active leases and
explicitly cancelled work are skipped. In the UI, cancellation terminates the current media
process; retry/resume reuses only segments whose identity and SHA-256 still match. Changed
recordings, avatar files or configuration cannot reuse a checkpoint. Cancelling does not publish
an unfinished MP4. Rebuilding an image does not change a running job's code; restart the media
worker only when its queue is idle or after cancelling and saving its checkpoints.

Actual private HTTP upload, CSRF/session ownership, probing, conflict denial, running-task
cancellation and same-job resume can be checked with this **own synthetic fixture only** test
after the five-minute source exists and the media worker is running:

```powershell
Get-Content -Raw scripts/smoke_studio.py | docker compose exec -T backend python -
```

It creates an unusable-password test account, deactivates it after testing and binds its internal
execution grant to the original synthetic source's exact hash. It grants no rights to human media.

### Windows tool discovery

If PowerShell blocks `npm.ps1`, use `npm.cmd`; no execution policy change is required.
If `docker compose` is not found but Docker Desktop is installed, its bundled executable
may be at `C:\Program Files\Docker\cli-plugins\docker-compose.exe`.
Ensure the Docker engine is started before running integration checks.

## Native unit tests and frontend development

Use Python 3.13.12 and Node 24.15.0 (the tested host versions).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe backend/manage.py check --settings=config.settings_test
Set-Location frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
npm.cmd run dev
```

Unit tests use SQLite, an in-memory channel layer, mocked readiness dependencies and eager
Celery. They do not prove PostgreSQL, Redis or distributed worker behaviour. Use Compose
for the actual API/worker runtime. Native frontend development proxies `/api` and `/ws`
to 127.0.0.1:8000 by default. Native backend startup requires explicitly loading settings
from environment variables; Django does not automatically load `.env`.

Lock updates: use `pip-compile --strip-extras --output-file=backend/requirements.txt
backend/requirements.in` and the equivalent with `--allow-unsafe` for requirements-dev; run from the project
root under Python 3.13. Re-run Linux container checks after resolving on Windows.
`scripts/inspect_dependencies.py` reads public package metadata for a deliberate dependency
refresh; it is not called by application startup.

## API boundaries

| Endpoint | Result |
|---|---|
| `GET /api/health/live/` | 200 when Django responds; no dependency check |
| `GET /api/health/ready/` | Real SELECT 1 and Redis PING; 200 or 503 |
| `GET /api/health/services/` | Live service checks, migration inspection, Celery task/result and Channels message; 200 or 503 |
| `GET /api/system/` | Static phase/BSL identity and translation unavailable; not service health |
| `GET /api/openapi.json` | OpenAPI 3.1 schema |
| `GET /api/docs/` | Local HTML API reference; no CDN dependency |
| `GET /api/catalogue/datasets/` | Measured dataset/provenance/permission statistics; denies unknown/prohibited metadata access |

Public development diagnostics contain no lecture or account data. Full service checks
submit expiring diagnostic work, so use the 10-second dashboard polling interval for normal
use. Fast container readiness never submits work. Other DRF views default to authenticated
session access. `/ws/system/` requires an authenticated session and allowed origin; no login
UI or per-job subscription exists. No Docker socket is mounted in application containers.

API errors consistently return `{"error":{"code":"http_404","message":"API endpoint not found.",
"request_id":"..."}}`; health 503 responses retain the service snapshot. Every response
has `X-Request-ID`, and health responses use `Cache-Control: no-store`.

## Logging and environment variables

`docker compose logs --tail=80 backend worker` shows JSON application events with UTC
timestamp, level, logger, static event name, request/task ID and relevant status/timing.
Request bodies, query strings, unmatched URLs, credentials and raw exception text/tracebacks
are omitted. Third-party records use a generic `framework_event` to avoid logging arbitrary
payloads. Daphne's duplicate raw access stream is sent to `/dev/null` in its Linux container;
the request middleware supplies the structured access events. Celery may also print its
startup banner outside the structured log stream.
Set `LOG_LEVEL=DEBUG|INFO|WARNING|ERROR|CRITICAL` in `.env` (default INFO) and recreate services.

`.env.example` documents all configuration: host ports; Django secret/debug/allowed hosts/
trusted origins; PostgreSQL connection fields; separate Redis URLs for Celery and Channels;
logging level; and optional Ollama URL. Secrets stay in ignored `.env`. Native shell
processes must receive these environment variables explicitly; Compose loads the file.

## Repository structure and Git defaults

```text
backend/config/        Django settings, ASGI, Celery and URL wiring
backend/core/          Real probes, diagnostics, JSON logging, errors, API docs and migration
backend/catalogue/     Dataset, licence, entry, exemplar and media models; import/audit commands
backend/tests/         Foundation unit and boundary tests
frontend/src/          React dashboard and component tests
scripts/               Real-service smoke check and provenance/dependency utilities
tests/                 Repository, Git exclusions and provenance checks
provenance/            Initial rights registry and version/source metadata
research/metadata/     Independently pinned, isolated NumPy metadata converter and tests
references/            Audit-only source quarantine (checkouts ignored)
compose.yaml           Independent backend, frontend, PostgreSQL, Redis, worker and migration
.github/workflows/     Automated unit/build/integration checks
```

`.gitignore` excludes datasets, uploaded recordings, checkpoints/weights, private keys,
credentials, local environments, model files and generated audio/video. `.dockerignore`
keeps private data and references outside image contexts. `.gitattributes`/`.editorconfig`
define line endings and formatting. Repository-local Git defaults can be reproduced with:

```sh
git config --local core.autocrlf false
git config --local core.safecrlf warn
git config --local pull.ff only
git config --local fetch.prune true
```

This does not set user identity or change global Git configuration. Foundation tests include
Git exclusion checks. GitHub Actions is configured; see DEVELOPMENT_STATUS.md for actual
local results, including the controlled worker-stop and recovery check.

See [ARCHITECTURE.md](ARCHITECTURE.md), [LICENSING.md](LICENSING.md) and
[AGENTS.md](AGENTS.md) before extending the platform.


## Phase 3.1: professional educator and short motion review

The completed local review set is [artifacts/studio/phase31/review.html](artifacts/studio/phase31/review.html):
five 1080p/24fps avatar-only clips, eight inspected actual-frame screenshots and a
[one-minute composed lecture](artifacts/studio/phase31/lecture/combined.mp4). Open the HTML in a
normal browser; an editor webview may not play its AAC audio. The gallery needs no running backend.
Final checks: 200 Python tests and 24 frontend tests passed, along with the build and real-service
integration. [Measured quality and limitations](MOTION_QUALITY_REPORT.md) remain subject to human
visual acceptance. All motion is synthetic and labelled NOT BSL. Services are stopped after checks.

The new character uses audited CC0 MakeHuman core/system assets, a dark long-sleeved shirt,
53 actual rig bones, 30 finger joints and six authored face morphs. This is original technical
motion, **not British Sign Language**. See [PHASE31_AVATAR_IMPROVEMENT.md](PHASE31_AVATAR_IMPROVEMENT.md)
and [AVATAR_LICENCE_REPORT.md](AVATAR_LICENCE_REPORT.md). Existing signing-video restrictions remain blocked.

From the project root, using the existing Python environment and Docker development setup:

```powershell
.venv/Scripts/python.exe scripts/fetch_phase31_assets.py
docker compose build studio_worker
docker compose --profile quality build avatar_quality
docker compose --profile quality run --rm --no-deps avatar_quality python -m studio.phase31_cli build
docker compose --profile quality run --rm --no-deps avatar_quality python -m studio.phase31_cli render --sequence idle --fps 24 --samples 8 --still
```

The download script uses tracked archive/commit pins in `provenance/avatar-phase31-sources.json`,
checks hashes before extraction, resumes bounded Range downloads and prepares the named Blender
build context. Downloads go only to Git-ignored `datasets/avatar-audit/phase31/`. Blender 4.5.3 LTS
and MPFB run in an isolated, network-disabled quality container; no host Blender/GPU/ML install
or paid service is needed. The older pipeline's Blender image remains usable.

Inspect `artifacts/studio/phase31/clips/idle/neutral.png` before the expensive CPU render suite.
Generate the actual 18 independent/live calibration fixtures and five offline acceptance videos:

```powershell
docker compose --profile quality run --rm --no-deps avatar_quality python -c "from studio.phase31_cli import render; from studio.calibration import SEQUENCES; [render(n, samples=8, no_render=True) for n in SEQUENCES]"
docker compose --profile quality run --rm --no-deps avatar_quality python -c "from studio.phase31_cli import render,encode; [(render(n, samples=8), encode(n)) for n in ['idle','upper-body','hands','face','combined']]"
docker compose up -d --build --wait
docker compose exec -T backend python manage.py register_phase31
```

FPS is configurable from 12 to 30; `--samples` controls ray samples. All offline clips use the
same 1080p studio framing; transparent `alpha.mov` is retained and `avatar.mp4` has a neutral
background and the explicit technical warning. `encode --sequence idle --background '#303845'`
can change the solid preview background. `--no-render` creates real animated GLBs and measured
reports without claiming an offline video. These go in `calibration-metrics.json`; actual frame
renders retain separate `render-metrics.json` and encoding receipts. CPU generation takes minutes
per short clip on this machine; use its measured receipts, not real-time-performance assumptions.
Never launch two writers for the same sequence directory.

`register_phase31` requires the complete acceptance-preview set and snapshots content-addressed
versions. Optional `--calibration-preview` publishes the already verified ten-second upper-body
preview and actual live GLBs while remaining previews render; its manifest explicitly records
`acceptance_videos_complete: false`. Final registration after the complete set creates a new
immutable version. Earlier renders retain their original asset version. No avatar licence grants
rights to human signing motion or recordings.

For the one-minute own synthetic lecture, prepare/reuse only that source, then queue the real worker:

```powershell
docker compose exec -T studio_worker python manage.py studio_benchmark --minutes 1 --source-only
docker compose exec -T backend python manage.py phase31_lecture
# Use the UUID returned by the preceding command once its Render Queue status is complete:
docker compose exec -T studio_worker python manage.py phase31_lecture --collect RENDER_UUID
```

The collected file is `artifacts/studio/phase31/lecture/combined.mp4`, with subtitles, actual frame,
FFprobe streams and measured timing/hash receipts. It repeats the ten-second technical exercise
six times; it is not a minute of translation. Original source AAC is copied and verified. This phase
must not run another 120-minute source or render.

Open `/studio` on the existing frontend URL (default `http://localhost:5173/studio`). Select the
professional educator to inspect its real 18 GLBs, timeline, actual source targets, skeleton, local
quaternions/world positions, finger/face controls and offline outputs. WebGL failure is explicit;
the verified offline videos remain available. Comparison video playback has its own controls.
Exports support left/right/side layouts, independent in-window scaling, a reserved caption band,
and explicitly protected normalised slide rectangles. An overlap or oversized window is rejected.
The professional asset's empty transparent side margins are removed automatically for a larger
portrait window; actual tested hands remain inside that content region. Automatic slide OCR or
collision-free signing is not claimed.

Run checks from the project root (frontend commands run from its directory):

```powershell
.venv/Scripts/python.exe -m pytest
.venv/Scripts/ruff.exe check .
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
Get-Content scripts/smoke_stack.py -Raw | docker compose exec -T backend python -
Get-Content scripts/smoke_phase31.py -Raw | docker compose exec -T backend python -
docker compose exec -T studio_worker python manage.py verify_studio_avatar
```

After all clips finish, run the strict file verifier and actual screenshot extraction:

```powershell
docker compose --profile quality run --rm --no-deps avatar_quality python /quality-tools/review_outputs.py
```

It checks actual H.264 timing/frame counts, qtrle/ARGB alpha pixels and full alpha decoding,
checks the bound source/report/GLB/video hashes and extracts eight labelled review PNGs from
completed MP4s. `--available` explicitly reports a partial set while rendering continues.
The optional visual-review export profile is x264 fast/CRF20; the original draft remains
ultrafast/CRF28. Source-only fixture preparation does not render another lecture.

Detailed actual results and known appearance/motion limits are in [MOTION_QUALITY_REPORT.md](MOTION_QUALITY_REPORT.md).
VS Code's AAC preview limitation is documented by [Microsoft](https://code.visualstudio.com/api/extension-guides/webview#supported-media-formats);
it is distinct from a failed FFmpeg decode or changed audio packet payload. External-player playback
must be reported separately. Stop the development services after review with `docker compose stop`.


## Phase 4.0 local translation research

The private Playground is `http://localhost:5173/translation`. It retains the existing studio and
requires a local Django account. No authoritative BSL references, approved training examples or
qualified human reviewer were invented. See [the implementation report](PHASE40_TRANSLATION_ENGINE.md)
for module/API details and [measured experiments](TRANSLATION_EVALUATION_REPORT.md) for limits.
The existing foundation setup above supplies `.env`, dependencies and Docker Desktop/Linux containers.

Download the one explicitly selected licensed checkpoint, then start the independent CPU runtime:

```powershell
.venv/Scripts/python.exe scripts/fetch_phase40_model.py
docker compose --profile llm up -d --build --wait postgres redis backend worker frontend llm
docker compose exec -T backend python manage.py prepare_phase40
# Create an account interactively if this installation has none; no default password is supplied.
docker compose exec backend python manage.py createsuperuser
```

The transfer is about 469 MiB plus the separate runtime image. It resumes `.part` files, checks
exact byte ranges and full SHA-256, and refuses corrupt files. Startup rechecks the checkpoint hash.
Weights stay in `datasets/translation-models/phase40/`, outside Git and web builds. No model is
fetched during web requests. CPU inference uses eight threads and a 4-GiB container limit; reserve
RAM for PostgreSQL, the web services and other applications. The optional `llm` service has no
published port or external network. Backend/frontend retain their existing loopback ports.

On this Windows machine, if Docker's normal command/context is unavailable, the tested equivalent
is the installed Compose executable with the Linux-engine named pipe and the existing project-local
Docker CLI configuration. Do not overwrite a configuration containing credentials:

```powershell
$env:DOCKER_HOST='npipe:////./pipe/dockerDesktopLinuxEngine'
$env:DOCKER_CONFIG="$PWD\.docker-local"
$phase40Compose='C:\Program Files\Docker\cli-plugins\docker-compose.exe'
& $phase40Compose --profile llm up -d --build --wait postgres redis backend worker frontend llm
```

Compose supplies `TRANSLATION_LLM_URL=http://llm:8080` and `/data/translation` for private records.
Native development can set the local URL/root in `.env`; it needs a separately started local model
server. The manual provider works without a model, explicitly recording that no inference occurred.
Ollama is an optional adapter for already installed local models, not a required global installation.
A missing provider is reported with no external fallback.

To reproduce guidance/RAG experiments on this existing workspace, import the audited saved HTML
and its provenance receipt (this grants article text use only):

```powershell
docker compose run --rm --no-deps `
  --volume "${PWD}\datasets\translation-linguistics\phase40:/reference-evidence:ro" `
  --volume "${PWD}\provenance\phase40-linguistic-evidence.json:/reference-evidence.json:ro" `
  backend python manage.py import_phase40_reference /reference-evidence /reference-evidence.json
```

The public source/licence URLs and measured hashes are in the receipt; private HTML is deliberately
not committed. On a fresh checkout, the explicit bounded helper fetches only the two public text
evidence pages, checks the exact article DOI/CC BY link and writes a new dated receipt. It never
imports media or grants and refuses to overwrite existing evidence:

```powershell
.venv/Scripts/python.exe scripts/fetch_phase40_reference.py
docker compose run --rm --no-deps `
  --volume "${PWD}\datasets\translation-linguistics\phase40-current:/reference-evidence:ro" `
  backend python manage.py import_phase40_reference /reference-evidence /reference-evidence/evidence.json
```

Retain the original receipt, inspect a changed source version and choose a new destination when
refreshing evidence; do not modify an old hash to bypass verification. If access or the published
licence changes, acquisition fails. Without the reference import, B is explicitly blocked; A, C
(with available metadata only), D and manual records remain usable. Follow DATASET_SETUP.md first
if a fresh database has no BSLDict metadata; an empty catalogue supplies no invented candidates.
No approved sentence examples or semantic embedding model are present.

Run the real paired experiment; it takes tens of minutes on this CPU, stores raw outputs/failures
and resumes completed input/condition pairs without regenerating them:

```powershell
docker compose exec -T backend python manage.py evaluate_phase40 --provider llama_cpp `
  --model qwen2.5-0.5b-phase40 --limit 100
Get-Content scripts/smoke_stack.py -Raw | docker compose exec -T backend python -
Get-Content scripts/smoke_phase40.py -Raw | docker compose exec -T backend python -
```

Results: `artifacts/translation/phase40/evaluation-inputs.json`, `experiments.jsonl`,
`model-comparison.json`, JSON schemas and integration receipts. Preserve an existing experiment
before changing input/model/prompt versions or knowledge/catalogue contents. A fingerprint mismatch
refuses to mix input/model/prompt runs; per-record knowledge snapshots still require separate audit
when corpus contents change. Private
JSON/CSV draft export includes history and the experimental label. Neither schema-valid JSON nor
an LLM gloss enables animation or learner distribution. The live integration creates explicitly
synthetic, source-hash-bound review fixtures and disables their accounts/qualification afterwards;
it does not register real human credentials.

An actual reviewer must have an existing active account and independently checked BSL credentials.
An operator can record these using `record_bsl_reviewer PATH_TO_PRIVATE_JSON`, with fields
`reviewer_username`, `verified_by_username` (a different active staff account), `evidence`,
`credentials_independently_checked: true`, and a future timezone-aware `expires_at`. Keep that file
under ignored `private/`. For a private manifest saved on the host, mount it read-only, for example:

```powershell
docker compose run --rm --no-deps `
  --volume "${PWD}\private\reviewer.json:/reviewer.json:ro" `
  backend python manage.py record_bsl_reviewer /reviewer.json
```

No self-qualification API exists. Owner assignment and qualified decisions
are revisioned in the Playground. Missing/expired/revoked qualification blocks approval; edits
invalidate it. [Schema/review details](BSL_TRANSLATION_SCHEMA.md) and
[terminology handling commands](ACADEMIC_TERMINOLOGY_REPORT.md) describe the remaining workflow.

Run the root Python/Ruff/pip/Django checks and frontend tests/build listed above. The actual final
check receipts are recorded in DEVELOPMENT_STATUS. Browser visual acceptance remains separate
from automated React and real HTTP checks.

Stop the project after review, preserving PostgreSQL volumes and all private artefacts:

```powershell
docker compose --profile llm --profile capture --profile research stop
docker compose --profile llm --profile capture --profile research ps --status running
```

Do not use `down -v` to stop this workspace. No new long video render is part of Phase 4.
