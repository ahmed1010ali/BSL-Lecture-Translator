"""Rights-gated pilot selection, bounded HEAD checks and media file verification."""

import json
import shutil
import subprocess
import urllib.error
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.utils import timezone

from .http import AccessBlocked, DownloadError, PublicClient, download, file_sha256
from .models import MediaAsset, Usage
from .rights import require_media_use, require_operation


def verify_video(path):
    path = Path(path)
    with path.open("rb") as stream:
        header = stream.read(32)
    if path.stat().st_size < 32 or b"ftyp" not in header:
        raise DownloadError("Not an ISO MP4 file")
    executable = shutil.which("ffprobe")
    if not executable:
        raise DownloadError("FFprobe is required for file verification")
    process = subprocess.run(
        [
            executable,
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if process.returncode:
        raise DownloadError("FFprobe rejected the media file")
    try:
        props = json.loads(process.stdout)
        duration = float(props["format"]["duration"])
        streams = props["streams"]
    except (ValueError, KeyError, TypeError) as exc:
        raise DownloadError("Invalid FFprobe response") from exc
    if not 0 < duration <= 300 or not any(
        stream.get("codec_type") == "video" for stream in streams
    ):
        raise DownloadError("Expected a finite pilot video under five minutes")
    return {"duration_seconds": duration, "sha256": file_sha256(path), "bytes": path.stat().st_size}


def download_asset(asset, client):
    require_media_use(asset, Usage.RESEARCH)
    require_operation(asset, Usage.DOWNLOAD)
    require_operation(asset, Usage.STORAGE)
    if not asset.is_pilot:
        raise PermissionDenied("Only selected pilot media may be downloaded")
    if not shutil.which("ffprobe"):
        raise DownloadError("FFprobe is required before any media download")
    root = Path(settings.MEDIA_ASSET_ROOT).resolve()
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"asset-{asset.pk}.mp4"
    if not path.resolve().is_relative_to(root):
        raise DownloadError("Media path escapes private storage")
    receipt = download(
        client,
        asset.source_url,
        path,
        max_bytes=50 * 1024 * 1024,
        expected_sha256=asset.sha256 or None,
    )
    try:
        verified = verify_video(path)
    except (DownloadError, subprocess.TimeoutExpired):
        asset.verification = "invalid"
        asset.save(update_fields=["verification"])
        raise
    duplicate = (
        MediaAsset.objects.filter(sha256=verified["sha256"], verification="verified")
        .exclude(pk=asset.pk)
        .first()
    )
    asset.sha256 = verified["sha256"]
    asset.file_bytes = receipt["bytes"]
    asset.local_path = path.name
    asset.duplicate_of = duplicate
    asset.verification = "verified"
    asset.verified_at = timezone.now()
    asset.save()
    return asset


def check_link(asset, client):
    """HEAD only. Reachability never establishes a file's validity or usage rights."""
    status, http_status, detail = "error", None, "The URL could not be checked."
    try:
        with client.open(asset.source_url, method="HEAD") as response:
            http_status = response.status
            if 200 <= response.status < 300:
                content_type = response.headers.get("Content-Type", "").lower()
                status = "accessible" if content_type.startswith("video/") else "reachable_page"
                detail = "HEAD succeeded; no media body downloaded or verified."
            else:
                status = "unknown"
    except AccessBlocked as exc:
        status, detail = "policy_blocked", str(exc)
    except urllib.error.HTTPError as exc:
        http_status = exc.code
        status = {
            404: "broken",
            410: "broken",
            401: "restricted",
            403: "restricted",
            429: "rate_limited",
        }.get(exc.code, "error")
        detail = f"HEAD returned HTTP {exc.code}; no response body downloaded."
    except (OSError, ValueError):
        pass
    asset.availability = status
    asset.http_status = http_status
    asset.check_detail = detail
    asset.checked_at = timezone.now()
    asset.save(update_fields=["availability", "http_status", "check_detail", "checked_at"])
    return status


def audit_links(dataset, *, limit=10, allowed_hosts):
    if not 1 <= limit <= 100:
        raise ValueError("Link audit limit must be 1–100")
    client = PublicClient(
        allowed_hosts, state_path=Path(settings.MEDIA_ASSET_ROOT) / "http-cooldowns.json"
    )
    checked = 0
    for asset in MediaAsset.objects.filter(
        variant__entry__dataset=dataset, is_pilot=True, checked_at__isnull=True
    ).order_by("id")[:limit]:
        outcome = check_link(asset, client)
        checked += 1
        if outcome == "rate_limited":
            break  # Respect 429; do not cycle through more files or retry.
    return checked


def database_audit(dataset):
    assets = MediaAsset.objects.filter(variant__entry__dataset=dataset)
    statuses = dict(assets.values_list("availability").annotate(total=Count("id")))
    attempted = assets.exclude(availability="unchecked").count()
    tested = assets.filter(http_status__isnull=False).count()
    verified = assets.filter(verification="verified").count()
    permitted = 0
    for asset in (
        assets.filter(is_pilot=True)
        .select_related("licence", "variant__entry__dataset__media_licence")
        .prefetch_related(
            "licence__permissions", "variant__entry__dataset__media_licence__permissions"
        )
    ):
        try:
            require_operation(asset, Usage.RESEARCH)
            permitted += 1
        except PermissionDenied:
            pass
    return {
        **dataset.audit,
        "imported_entries": dataset.entries.count(),
        "imported_exemplars": assets.count(),
        "import_complete": dataset.import_complete,
        "import_cursor": dataset.import_cursor,
        "pilot_entries": dataset.entries.filter(is_pilot=True).count(),
        "pilot_media_references": assets.filter(is_pilot=True).count(),
        "pilot_media_permitted_for_research": permitted,
        "provider": dataset.provider,
        "source_records": dataset.audit.get("source_records"),
        "motion_reference_count": dataset.motions.count(),
        "verified_motion_files": dataset.motions.exclude(local_path="").count(),
        "decoded_motion_files": dataset.motions.filter(verification="decoded_json").count(),
        "candidate_note": dataset.audit.get("candidate_note", ""),
        "candidate_lexical_prompts": dataset.audit.get("candidate_lexical_prompts", []),
        "verified_media_files": verified,
        "byte_duplicate_files": assets.exclude(duplicate_of=None).count() if verified else None,
        "link_audit": {
            "attempted": attempted,
            "checked": tested,
            "unchecked": assets.count() - tested,
            "accessible": statuses.get("accessible", 0) if tested else None,
            "broken": statuses.get("broken", 0) if tested else None,
            "statuses": statuses,
            "scope": (
                "Selected pilot HEAD requests only; policy blocks are not broken links; "
                "no video bodies requested."
            ),
        },
    }
