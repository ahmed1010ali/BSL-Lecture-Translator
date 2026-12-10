# SignSparK benchmark / acceptance record - Phase 4.2

This is a **blocked feasibility record**, not an inference benchmark. Date: 2026-12-08.

| Requested measurement | Actual result |
|---|---|
| Checkpoint downloaded / loaded | no / no |
| Actual SignSparK generations | 0 |
| Five-sentence preflight | 5 blocked requests; not 5 failed or successful model runs |
| Verified model BSL token | unknown; application target is bfi |
| Text-only generation success | not executed / not established |
| Reference motion used | none; no model inference was run |
| Generated duration / FPS | null / null |
| Model processing time / peak RAM / peak VRAM | null / null / null |
| Invalid actual model rotations / mapping failures | unmeasured / unmeasured |
| Actual avatar/skeleton/hand/face videos | 0 |
| Actual motion timing conflicts | unmeasured; natural durations unavailable |
| Qualified linguistic assessment | pending |

The exact five requested English sentences and blocked outputs are in
`artifacts/translation/phase42/five-sentence-preflight.json`. Their very small
`preflight_wall_seconds` values measure permission/readiness checks, **not model performance**.
No file was described as generated signing when it came from a fixture. The 30-second VTT is
original English test text, not a recording, motion source, generated video or BSL reference.

## Checks actually run

- Offline audit verified all **42** saved source/config/licence/card file hashes and the exact
  unchanged native MakeHuman SHA. Forty target bone names matched the existing rig document.
- Baseline first attempt: **211 passed, 98 setup errors**, caused by denied access to the old
  Windows `Temp/pytest-of-khalil` directory. No product failure was concealed. A new workspace-local
  pytest base directory resolved it: baseline **309 passed in 17.66 seconds**.
- Final full Python suite: **367 passed in 18.85 seconds**, including 58 new synthetic
  mathematical/contract cases. These test every named joint, row rotations/half-turns, handedness,
  calibration rejection, cancellation, bounded transient retries, cached-result revocation and
  source-preserving timing conflicts. They do not validate model output or human signing.
- Frontend: **31 tests passed**; TypeScript/Vite build passed. The existing shared-avatar
  chunk-size warning remains non-failing. No frontend redesign or route change was made.
- Ruff, `pip check` and Django system checks passed (zero issues); receipts are in the phase
  artifacts. Core application dependencies and lock files were not changed.
- A separate clean Python environment with no pip/ML packages executed `scripts/audit_phase42.py`.
  No SignSparK module, torch, LMDB or SMPL-X package was imported into Django or that audit process.

All nine project containers were observed stopped in `services-stopped.json`; no volumes or
unrelated workloads were changed. This phase did not start an inference,
API, database or rendering service. Infrastructure was unchanged, so the previous Phase 4.0 real
PostgreSQL/Redis/Celery/Channels integration evidence remains historical and is **not claimed as a
new Phase 4.2 live integration run**. The specialised acceptance criteria remain unmet.

Reproduce the permitted audit/tests from the project root:

```powershell
.venv/Scripts/python.exe scripts/audit_phase42.py
.venv/Scripts/python.exe -m pytest --basetemp=artifacts/translation/phase42/pytest-new-run
.venv/Scripts/ruff.exe check .
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe backend/manage.py check --settings=config.settings_test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Use a new empty pytest base directory for each run. The script requires the pinned public text
files listed with exact URLs/hashes in `provenance/phase42-signspark.json`, plus the existing
authorised native avatar/rig. It verifies bytes and produces only blocked requests, a calibration
template and unresolved timing plans; it never downloads weights/data or renders a demonstration.
