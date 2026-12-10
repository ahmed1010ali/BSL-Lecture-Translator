# Dataset audit operations

Run from the repository root after the foundation setup in README.md. These commands acquire
the explicitly published CC BY metadata only. They never run the reference video downloader.
See DATASET_AUDIT.md for measured schema, rights distinctions and current limitations.

## Acquire and convert the real release

```powershell
python scripts/fetch_bsldict_source.py
docker build -f research/metadata/Dockerfile -t bsl-metadata-audit:0.2 .
$auditWorkspace = (Get-Location).Path
New-Item -ItemType Directory -Force datasets/catalogue/bsldict | Out-Null
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 64 --mount "type=bind,source=$auditWorkspace\datasets\bsldict\source,target=/input,readonly" --mount "type=bind,source=$auditWorkspace\datasets\catalogue\bsldict,target=/output" bsl-metadata-audit:0.2 /input/bsldict_v1.pkl /output/metadata.json
```

The fetch script saves the licence/page evidence and the exact published pickle under ignored
`datasets/bsldict/source/`. Downloads are length/hash checked and resumable with validators.
The normal workflow rejects incomplete bodies before promoting `.part` files. The one-off
`scripts/resume_bsldict_metadata.py` also documents how the initial legacy partial transfer
was recovered; it is not a video downloader.

Only the isolated converter loads pickle, with an explicit NumPy allowlist. Its root and
input are read-only, networking is disabled and resources are bounded. The output is inert
JSON with vectors removed. Python 3.13.12 / NumPy 2.5.5 are pinned separately from Django.
No ML package or reference environment is installed in the web runtime.

For Bash, run as a non-root host user and prepare the output mount with:

```sh
mkdir -p datasets/catalogue/bsldict
docker run --rm --user "$(id -u):$(id -g)" --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 64 --mount "type=bind,source=$(pwd)/datasets/bsldict/source,target=/input,readonly" --mount "type=bind,source=$(pwd)/datasets/catalogue/bsldict,target=/output" bsl-metadata-audit:0.2 /input/bsldict_v1.pkl /output/metadata.json
```

The Bash UID/GID override lets your normal non-root account write the bind output. Windows
Docker Desktop maps bind permissions for the image's default non-root user.

## Import into PostgreSQL through Celery

```sh
docker compose up --build --wait --wait-timeout 180
docker compose exec -T backend python manage.py queue_bsldict
```

The queue command prints a task ID. Inspect its actual result:

```sh
docker compose exec -T backend python manage.py shell -c "from config.celery import app; print(app.AsyncResult('returned-task-id').get(timeout=300))"
docker compose exec -T backend python manage.py audit_bsldict
```

An operator can also import/resume synchronously:

```sh
docker compose exec -T backend python manage.py import_bsldict /data/catalogue/bsldict/metadata.json --pilot-limit 100
```

The real imported counts are 9,283 source labels and 14,122 exemplars/media references.
All original fields remain available for audit. Batch writes and cursors commit atomically;
re-running is idempotent. Changed hashes are rejected instead of replacing provenance.
The pilot limit is 1–100 real labels, with one selected reference per label; it does not
download video. No fixture data is inserted into the live database.

Backend/worker mount only normalized JSON, read-only, at `/data/catalogue`. The original
pickle is not mounted into Django. `/data/media` is a separate private named volume,
outside web roots. Source metadata/media directories are excluded from Git and images.

Open **<http://localhost:5173/datasets>**. The read-only API is
`GET /api/catalogue/datasets/`. It returns actual PostgreSQL statistics/provenance and a
ten-label pilot preview, an empty list before import, and 403 when metadata use is not
affirmatively permitted. It exposes no local paths, binary files or mutation endpoint.

## Optional bounded link checking

```sh
docker compose exec -T backend python manage.py audit_bsldict --check-links 10 --allow-host media.signbsl.com
```

This is HEAD-only: no original video body is read. Checks consult robots rules, use explicit
public hosts, wait at least two seconds between requests, stop on 429 and persist Retry-After
cooldowns. Re-running continues with unchecked pilot references. A small sample is never
extrapolated to the whole collection. YouTube embeds are references, not direct MP4 files;
no extractor or platform-restriction bypass is included.

## Original media stays blocked

```sh
docker compose exec -T backend python manage.py download_pilot --limit 100
```

With the audited 100-entry pilot and registry this returns 100 blocked, 0 verified and
0 failed before contacting any original-video URL. The user supplied no provider clearance.
Unknown and prohibited decisions deny use; the metadata CC grant cannot clear media.

The module requires evidenced/reviewed collection and item permissions, pilot membership,
FFprobe and an explicit public host allowlist before downloading. It implements resume,
size/length/hash checks, HTML rejection, private-host/redirect restrictions, duplicate hashes
and MP4/FFprobe verification. FFprobe is not installed in the current backend; install it in
the intended validation environment before any permitted-media work. No live video-validation
success is claimed. There is no public API for changing rights or triggering downloads.

## Checks

Native foundation/ingestion tests:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
Get-Content -Raw scripts/smoke_dataset.py | docker compose exec -T backend python -
```

In Bash use `docker compose exec -T backend python - < scripts/smoke_dataset.py` for the
real PostgreSQL acceptance check after the default 100-entry import. It checks real counts,
idempotence, permission denials and the catalogue API. Unit fixtures are explicitly synthetic
and never populate the production catalogue.

Separate converter tests, with no host dataset or network:

```sh
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 2g --tmpfs /tmp:rw,noexec,nosuid,size=64m --entrypoint python bsl-metadata-audit:0.2 /audit/test_converter.py
```

For future schema changes generate migrations inside the Linux application container, or
ensure the command PATH does not select an unrelated global formatter. In this environment
Django found a global Anaconda Black process that hung; the already-written migration was
verified and formatted with the project Ruff instead. No global installation was changed.

## Phase 2.1 extension

For the UCL Corpus observer, multi-provider importer, institutional MP4 workflow, explicit rights/terms reviews, dictionary search, permission/provenance exports and synthetic technical checks, see [PHASE21_SETUP.md](PHASE21_SETUP.md). Existing BSLDict commands and pinned metadata remain supported; original media remains blocked.
