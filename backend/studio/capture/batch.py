"""Small private batches reusing exact-file authorisations, capture modes and immutable receipts."""

import hashlib
import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from catalogue.http import file_sha256

from studio.models import AvatarAsset, LectureAuthorisation
from studio.storage import atomic_json, digest, private_path

from .modes import processing_mode
from .pipeline import process
from .rights import require_capture
from .schema import config

IDENTIFIER = re.compile(r"[a-zA-Z0-9_-]{1,64}\Z")


@dataclass
class CaptureContext:
    owner_id: int
    authorisation_id: int
    source_path: str
    source_sha256: str
    avatar: object = None
    authorisation: object = None

    def refresh(self):
        self.authorisation = LectureAuthorisation.objects.select_related("licence").get(
            pk=self.authorisation_id,
            owner_id=self.owner_id,
            owner__is_active=True,
            video_sha256=self.source_sha256,
        )
        if self.avatar is not None:
            self.avatar = AvatarAsset.objects.get(pk=self.avatar.pk)


def output_path(context, mode, manifest, kind, *, download=False):
    allowed = {
        "detector",
        "raw",
        "processed",
        "diagnostics",
        "benchmark",
        "normalised",
        "normalisation_benchmark",
    }
    if mode == "visualise":
        allowed |= {
            "overlay",
            "skeleton",
            "visual_timing",
            "normalised_skeleton",
            "motion_comparison",
        }
    if mode == "avatar":
        allowed = set(manifest)
    if kind not in allowed or kind not in manifest:
        raise ValueError("Output is outside this processing mode")
    if kind in {"overlay", "skeleton", "normalised_skeleton", "motion_comparison"}:
        export = (
            ("overlay" if kind in {"overlay", "motion_comparison"} else "skeleton")
            if mode == "visualise"
            else "comparison"
        )
    elif kind in {"avatar", "raw-avatar"}:
        export = "motion_avatar"
    elif manifest[kind]["mime"] == "application/json":
        export = "motion"
    else:
        export = "avatar"
    context.refresh()
    require_capture(
        context,
        mode=mode,
        extracting=True,
        verify_file=True,
        exporting=export if download else None,
    )
    path = private_path(manifest[kind]["path"])
    if not path.is_file() or digest(path) != manifest[kind]["sha256"]:
        raise ValueError("Capture output integrity mismatch")
    return path


def pipeline_fingerprint():
    paths = sorted(Path(__file__).parent.glob("*.py"))
    paths += [
        p
        for p in [
            Path("/capture-tools/extract.py"),
            Path("/capture-tools/visualise_motion.py"),
            Path("/model-pins.json"),
        ]
        if p.is_file()
    ]
    return {str(p): file_sha256(p) for p in paths}


def validate_batch(data):
    if not isinstance(data, dict) or set(data) != {"batch_id", "items"}:
        raise ValueError("Batch requires only batch_id and items; it cannot supply permissions")
    if not isinstance(data["batch_id"], str) or not IDENTIFIER.fullmatch(data["batch_id"]):
        raise ValueError("Invalid private batch ID")
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ValueError("Batch must contain 1-100 files")
    identifiers = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {"sample_id", "source_path", "source_sha256"}:
            raise ValueError("Each file needs sample_id, private source_path and SHA-256 only")
        if (
            not isinstance(item["sample_id"], str)
            or not IDENTIFIER.fullmatch(item["sample_id"])
            or item["sample_id"] in identifiers
        ):
            raise ValueError("Invalid or duplicate sample ID")
        identifiers.add(item["sample_id"])
        if not isinstance(item["source_path"], str) or Path(item["source_path"]).is_absolute():
            raise ValueError("Source must be a relative private studio reference")
        if not isinstance(item["source_sha256"], str) or not re.fullmatch(
            "[a-f0-9]{64}", item["source_sha256"]
        ):
            raise ValueError("Invalid immutable source SHA-256")
    return data


def run_batch(
    data,
    *,
    owner,
    mode="extract",
    avatar=None,
    options=None,
    progress=lambda row: None,
    normalise_motion=False,
):
    data, mode = validate_batch(data), processing_mode(mode)
    if mode != "avatar" and avatar is not None:
        raise ValueError("Independent processing must not select an avatar")
    if normalise_motion and mode == "avatar":
        raise ValueError("Normalisation is independent of avatar reproduction")
    options = config(({"max_gap_ms": 0} if mode != "avatar" else {}) | (options or {}))
    root = private_path(
        ("phase54" if normalise_motion else "phase532") + "/batches/" + data["batch_id"]
    )
    root.mkdir(parents=True, exist_ok=True)
    lock = root / "batch.lock"
    # No automatic removal of a crashed-process lock: operator must first confirm no writer remains.
    with lock.open("x", encoding="utf-8") as stream:
        stream.write("Exclusive batch writer\n")
    try:
        state_path = root / "state.json"
        state = json.loads(state_path.read_text()) if state_path.exists() else {"entries": []}
        if state_path.exists() and state.get("owner_id") != owner.pk:
            raise ValueError("Existing private batch belongs to another owner")
        old = {
            row["fingerprint"]: row for row in state["entries"] if row.get("status") == "complete"
        }
        state = {
            "batch_id": data["batch_id"],
            "owner_id": owner.pk,
            "mode": mode,
            "validated_bsl": False,
            "entries": [],
        }
        cache, software = dict(old), pipeline_fingerprint()
        for item in data["items"]:
            row = {
                "sample_id": item["sample_id"],
                "source_sha256": item["source_sha256"],
                "source_path": item["source_path"],
                "status": "running",
                "validated_bsl": False,
            }
            try:
                source = private_path(item["source_path"])
                if source.is_relative_to(root) or not source.is_file():
                    raise ValueError("Source must be an existing input outside batch outputs")
                grant = LectureAuthorisation.objects.get(
                    video_sha256=item["source_sha256"], owner=owner
                )
                context = CaptureContext(
                    owner.pk, grant.pk, item["source_path"], item["source_sha256"], avatar
                )
                context.refresh()
                require_capture(context, extracting=True, verify_file=True, mode=mode)
                identity = {
                    "source_sha256": item["source_sha256"],
                    "owner_id": owner.pk,
                    "authorisation_id": grant.pk,
                    "review_receipt": {
                        "licence_key": context.authorisation.licence.key,
                        "evidence_sha256": context.authorisation.licence.evidence_sha256 or None,
                        "file_reviewed_at": context.authorisation.reviewed_at.isoformat(),
                    },
                    "mode": mode,
                    "normalise_motion": normalise_motion,
                    "options": options,
                    "avatar_sha256": avatar.sha256 if avatar is not None else None,
                    "avatar_manifest": avatar.manifest if avatar is not None else None,
                    "software": software,
                    "pipeline": "phase532/1",
                }
                fingerprint = hashlib.sha256(
                    json.dumps(identity, sort_keys=True).encode()
                ).hexdigest()
                row["fingerprint"] = fingerprint
                cached = cache.get(fingerprint)
                if cached:
                    try:
                        for name in cached["outputs"]:
                            output_path(context, mode, cached["outputs"], name)
                    except (ValueError, OSError):
                        cached = None
                if cached:
                    row.update(
                        status="complete",
                        outputs=cached["outputs"],
                        reused=True,
                        duplicate_of=cached["sample_id"]
                        if cached["sample_id"] != item["sample_id"]
                        else None,
                    )
                else:
                    attempt = (root / item["sample_id"] / str(uuid.uuid4())).resolve()
                    if not attempt.is_relative_to(root):
                        raise ValueError("Attempt directory escaped its private batch")
                    attempt.mkdir(parents=True)
                    atomic_json(attempt / "input-provenance.json", identity)
                    progress({"sample_id": item["sample_id"], "status": "processing", "mode": mode})

                    def heartbeat(current=context):
                        current.refresh()
                        require_capture(current, extracting=True, mode=mode)

                    outputs, quality = process(
                        source,
                        attempt,
                        options,
                        mode=mode,
                        context=context,
                        expected_rig=avatar.manifest.get("rig_source") if avatar else None,
                        heartbeat=heartbeat,
                        normalise_motion=normalise_motion,
                    )
                    context.refresh()
                    require_capture(context, extracting=True, verify_file=True, mode=mode)
                    for entry in outputs.values():
                        path = private_path(entry["path"])
                        if (
                            not path.is_relative_to(attempt)
                            or not path.is_file()
                            or digest(path) != entry["sha256"]
                        ):
                            raise ValueError("Processor output escaped its attempt or changed")
                    row.update(
                        status="complete",
                        outputs=outputs,
                        reused=False,
                        diagnostics=quality,
                        validated_bsl=False,
                    )
                    cache[fingerprint] = row
            except Exception as error:
                row.update(status="failed", error_type=type(error).__name__)
                row.pop("outputs", None)
            state["entries"].append(row)
            atomic_json(state_path, state)
            progress(
                {
                    "sample_id": item["sample_id"],
                    "status": row["status"],
                    "completed_items": len(state["entries"]),
                    "total_items": len(data["items"]),
                }
            )
        return state
    finally:
        lock.unlink(missing_ok=True)
