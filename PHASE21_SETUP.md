# Phase 2.1 setup and operator workflow

Start with the environment and startup commands in [README.md](README.md). No paid API,
model, human video or motion download is needed for the technical checks below.

## Bounded public Corpus metadata

On Windows, from the project root with the documented `.venv` dependencies installed:

```powershell
.\.venv\Scripts\python.exe scripts/fetch_corpus_evidence.py
.\.venv\Scripts\python.exe scripts/build_corpus_manifest.py
.\.venv\Scripts\python.exe scripts/audit_corpus_evidence.py
docker compose up -d --build --wait --wait-timeout 180
docker compose exec -T backend python manage.py import_provider bslcorpus /data/catalogue/bslcorpus/manifest.json
Get-Content -Raw scripts/smoke_phase21.py | docker compose exec -T backend python -
```

The fetcher requests five public documentation/index pages and four bounded public metadata
queries. It obeys robots policy, waits at least two seconds per request, stops on access/rate
errors, and reuses existing evidence snapshots. It never retrieves video streams or restricted
files. Its Primo endpoint is the public metadata endpoint used by the linked catalogue client,
without authentication, private APIs or media access. Delete only an intentionally chosen local
snapshot to re-fetch it; retain old evidence and use a new manifest slug/version on source changes.
The manifest importer accepts inert JSON, records original fields/hashes and is idempotent;
changed bytes for an existing slug are rejected. English prompts remain separate from sessions.

In Bash replace the PowerShell pipe with:

```sh
docker compose exec -T backend python - < scripts/smoke_phase21.py
```

These commands require working Docker access. On the tested Windows host, `docker` is not on
PATH; use the same engine/Compose configuration documented in README.md or run the full Compose
plugin path. No `.env` credentials should be printed or checked into Git.

## Permission and provenance exports

After importing the real manifests, export actual database decisions:

```powershell
Get-Content -Raw scripts/export_dataset_registry.py | docker compose exec -T backend python - | Set-Content -Encoding utf8 artifacts/phase21-registry-export.json
.\.venv\Scripts\python.exe scripts/write_dataset_reports.py
```

This regenerates `PERMISSION_MATRIX.csv` and `DATASET_PROVENANCE.json`. Private custom
datasets are excluded. The matrix covers 14 separate uses, metadata/media scopes and evidence
fields. An allowed copyright row alone never clears access, contractual conditions or privacy.
Exports are snapshots; live statistics come from PostgreSQL at `/datasets` and
`GET /api/catalogue/datasets/`. Search is `GET /api/catalogue/search/?q=address&provider=bsldict`
(maximum 20 results). Private institution catalogues require an authenticated session.

## Institution-owned MP4 import

Copy [examples/custom-dataset.example.json](examples/custom-dataset.example.json) into a
private directory and fill it with actual recordings and documentation. The empty template is
deliberately invalid. Include English meaning, gloss, stable sign ID, context/variant, pseudonymous
contributor ID, original attribution, MP4 relative filename and SHA-256, written permission
reference/scope and the actual permission reviewer/date. This permission review is distinct from
qualified linguistic approval; imported records are never automatically labelled valid BSL.

An authorised institutional reviewer supplies separate metadata and media review JSON files:

```json
{
  "key": "institution-media-v1",
  "name": "Actual written institutional grant",
  "scope": "media",
  "source_url": "https://institution.example/private-register",
  "permission_reference": "ACTUAL-WRITTEN-REFERENCE",
  "evidence_file": "actual-signed-evidence.pdf",
  "evidence_sha256": "ACTUAL_SHA256",
  "attribution": "ACTUAL_REQUIRED_CREDIT",
  "conditions": "ACTUAL_SCOPE_AND_RESTRICTIONS",
  "permissions": []
}
```

`permissions` must contain **exactly one row per `Usage` value** (see PERMISSION_MATRIX.csv).
Each row requires `usage`, `decision` (`allowed`, `prohibited`, `unknown`), `evidence_url`,
`evidence_text`, `asset_scope`, `conditions`, `verified_at` (ISO datetime), `reviewer`, and
applicable `attribution_requirements` / `sharealike`. Unknown stays blocked; do not copy a CC
copyright statement into a participant release. Metadata and media reviews have separate keys.
Store signed documents privately; use references/hashes, not personal details, in exported data.

Run within a trusted environment with access to the private files:

```sh
python manage.py import_permission_review /private/metadata-review.json --attest-authorised-review
python manage.py import_permission_review /private/media-review.json --attest-authorised-review
python manage.py import_provider custom /private/manifest.json --metadata-licence institution-metadata-v1 --media-licence institution-media-v1
```

This imports metadata only. It cannot grant rights from the manifest itself. Before copying
recordings, the authorised operator records separate per-asset terms acceptance with
`review_asset_terms /private/acceptance.json --attest-authorised-review`. Its JSON includes
`asset_ids`, `decision`, `reference`, `reviewer`, `verified_at`, `evidence_file`, `evidence_sha256`.
The exact evidence hash is checked. It does not alter copyright/privacy decisions.

The validation environment must have **FFprobe on PATH**. The lean Django image currently
does not include FFmpeg/FFprobe; no human-media ingestion is claimed to have run there. Use
an institution-controlled validation environment with the same Django dependencies/settings,
private database/storage access and an approved FFmpeg installation. Then run:

```sh
python manage.py ingest_custom_media institution-pilot-v1 --input-root /private/recordings
```

Only MP4 files within the specified input root qualify. Storage and participant grants, matching
written-reference evidence, recording-level scopes, accepted terms, checksums and FFprobe results
are required. File-size limit is 250 MiB. Copies use a temporary file, verified hashes and duplicate
detection; private storage is outside web roots. No upload/permission-edit API is exposed.

For future third-party retrieval, `download_pilot --dataset SLUG` still checks the independent
licence/contract/participant gates, explicit public host allowlist, rate limits, resumable validators,
MP4/FFprobe validation and pilot membership. Corpus manifests reject constructed download URLs:
a supplied direct link requires a matching observed public CAVA file record/evidence. That evidence
does not override any permission gate. No such file URL has been verified in this audit.

## Independent technical checks

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe backend/manage.py check --settings=config.settings_test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

The new `processing` package parses VTT/Teams-style VTT, SRT and explicitly untimed text;
checks timeline overlaps/bounds; validates a synthetic-only motion schema; and runs bounded
checkpointed Celery jobs with immutable input checksums, retry safety and cancellation.
It neither translates English into BSL nor extracts human motion.

Actual FFmpeg smoke test, entirely synthetic and without network after the image build:

```powershell
docker build -f research/video/Dockerfile -t bsl-video-test:0.21 .
New-Item -ItemType Directory -Force artifacts/technical-video | Out-Null
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory 1g --cpus 2 --pids-limit 128 --tmpfs /tmp:rw,noexec,nosuid,size=64m --mount "type=bind,source=${PWD}/artifacts/technical-video,target=/output" bsl-video-test:0.21
```

The generated two-second test combines colour sources, a marker, synthetic audio and captions;
it burns a NOT BSL notice into the image, preserves the synthetic lecture audio, embeds subtitles,
checks streams/duration and fully decodes the result. Its receipt is
`artifacts/technical-video/verification.json`. This validates technical composition only.
The separate image installs Debian FFmpeg, isolated from Python web/model dependencies;
its OS packages are not immutable pinned image digests or a production dependency clearance.
