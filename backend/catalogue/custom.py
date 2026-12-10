"""Institution-authorised local MP4 ingestion; manifests cannot grant their own rights."""

import shutil
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from .http import file_sha256
from .media import verify_video
from .models import MediaAsset, Usage
from .rights import require_operation


def ingest_recording(asset, source, authorized_root):
    require_operation(asset, Usage.STORAGE)
    require_operation(asset, Usage.PRIVACY)
    row = asset.variant.raw_metadata
    if asset.variant.entry.dataset.provider != "custom" or not row.get("permission_reference"):
        raise PermissionDenied("Written institution permission reference required")
    if not {Usage.STORAGE, Usage.PRIVACY} <= set(row.get("permission_scope", [])):
        raise PermissionDenied("Recording-level written scope must include storage and privacy")
    for licence in (asset.licence, asset.variant.entry.dataset.media_licence):
        if not any(
            item.get("reference") == row["permission_reference"] for item in licence.evidence
        ):
            raise PermissionDenied("Recording permission reference must match reviewed evidence")
    root = Path(authorized_root).resolve()
    source = Path(source)
    if (
        source.is_symlink()
        or not source.resolve().is_relative_to(root)
        or source.suffix.lower() != ".mp4"
    ):
        raise ValueError("Source must be an authorised MP4 under the institution input root")
    if source.stat().st_size > 250 * 1024 * 1024:
        raise ValueError("Custom pilot file exceeds 250 MiB")
    if file_sha256(source) != row["file_sha256"]:
        raise ValueError("Custom source checksum mismatch")
    props = verify_video(source)
    destination = Path(settings.MEDIA_ASSET_ROOT).resolve() / f"asset-{asset.pk}.mp4"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink():
        raise ValueError("Symlink destination refused")
    temporary = destination.with_suffix(".copying")
    if temporary.is_symlink():
        raise ValueError("Symlink temporary destination refused")
    shutil.copyfile(source, temporary)
    if file_sha256(temporary) != props["sha256"]:
        raise ValueError("Copied file checksum mismatch")
    temporary.replace(destination)
    asset.local_path = destination.name
    asset.sha256 = props["sha256"]
    asset.file_bytes = props["bytes"]
    asset.duration_seconds = props["duration_seconds"]
    asset.duplicate_of = (
        MediaAsset.objects.exclude(pk=asset.pk)
        .filter(sha256=asset.sha256, verification="verified")
        .first()
    )
    asset.verification = "verified"
    asset.verified_at = timezone.now()
    asset.save()
    return asset
