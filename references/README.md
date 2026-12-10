# Reference quarantine

Phase 4.2 adds `signspark-phase42/`: 42 pinned public source/config/licence/card text files only.
Exact URLs, sizes and hashes are in `provenance/phase42-signspark.json`. No checkpoint, LMDB,
corpus motion, SMPL-X body model or source video is included. These files are read-only audit
material; do not import them into the web application or execute their download/load helpers.
The offline `scripts/audit_phase42.py` checks their hashes without running their code.

The five reference source checkouts are audit material, not application dependencies.
They are excluded from git tracking and all Docker build contexts. Do not run downloaders,
copy their datasets/assets or install their requirements into the application environment.
Revisions and findings are recorded in REFERENCE_AUDIT.md and provenance/reference-inventory.json.
Kozha uses a sparse checkout; not all files in its tree are present locally.
