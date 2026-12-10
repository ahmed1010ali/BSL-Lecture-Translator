"""Owner-only capture workflow, no URL fetching or implicit permission issuance."""

import re
import uuid

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from studio.models import AvatarAsset, CaptureSession, LectureAuthorisation
from studio.storage import digest, private_path
from studio.views import serve

from .rights import require_capture
from .schema import LABEL, config


def owned(request, pk):
    return get_object_or_404(
        CaptureSession.objects.select_related("authorisation__licence", "avatar", "job"),
        pk=pk,
        owner=request.user,
    )


def document(session):
    base = f"/api/studio/capture/{session.pk}/"
    return {
        "id": str(session.pk),
        "title": session.title,
        "status": session.status,
        "source_url": base + "files/source/",
        "options": session.options,
        "label": LABEL,
        "validated_bsl": False,
        "diagnostics": session.diagnostics,
        "error_code": session.job.error_code if session.job_id else "",
        "checkpoint": session.job.checkpoint if session.job_id else 0,
        "outputs": {name: base + f"files/{name}/" for name in session.output_manifest},
    }


@api_view(["GET", "POST"])
def sessions(request):
    if request.method == "GET":
        return Response(
            {
                "sessions": [
                    document(s)
                    for s in CaptureSession.objects.filter(owner=request.user).select_related(
                        "job"
                    )[:100]
                ],
                "providers": [{"key": "mediapipe_tasks", "name": "Local MediaPipe Tasks (CPU)"}],
                "max_seconds": 60,
                "label": LABEL,
                "validated_bsl": False,
            }
        )
    fingerprint = request.headers.get("X-Recording-SHA256", "")
    if not re.fullmatch("[a-f0-9]{64}", fingerprint):
        return Response({"error": "reviewed_recording_sha256_required"}, status=400)
    grant = get_object_or_404(LectureAuthorisation, video_sha256=fingerprint, owner=request.user)
    # Permissions before multipart parsing and any application recording write.
    provisional = CaptureSession(owner=request.user, authorisation=grant, source_sha256=fingerprint)
    require_capture(provisional)
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    limit = settings.CAPTURE_MAX_UPLOAD_BYTES
    if not 0 < length <= limit + 1024 * 1024:
        return Response({"error": "capture_upload_size_limit"}, status=413)
    video = request.FILES.get("video")
    if not video or not video.name.lower().endswith(".mp4") or not 0 < video.size <= limit:
        return Response({"error": "short_mp4_required"}, status=400)
    try:
        avatar_id = int(request.data.get("avatar_id", ""))
    except (ValueError, TypeError):
        return Response({"error": "approved_avatar_id_required"}, status=400)
    avatar = get_object_or_404(AvatarAsset, pk=avatar_id, manifest__profile_version="phase31")
    identifier = uuid.uuid4()
    path = private_path(f"phase32/sessions/{identifier}/source.mp4")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".part")
    try:
        with temporary.open("wb") as handle:
            for chunk in video.chunks():
                handle.write(chunk)
        with temporary.open("rb") as handle:
            header = handle.read(12)
        if digest(temporary) != fingerprint or header[4:8] != b"ftyp":
            return Response({"error": "recording_hash_or_mp4_header_mismatch"}, status=400)
        temporary.replace(path)
        session = CaptureSession.objects.create(
            id=identifier,
            owner=request.user,
            authorisation=grant,
            avatar=avatar,
            title=str(request.data.get("title") or "Authorised motion capture")[:240],
            source_path=str(path.relative_to(settings.STUDIO_ROOT)).replace("\\", "/"),
            source_sha256=fingerprint,
        )
        return Response(document(session), status=201)
    finally:
        temporary.unlink(missing_ok=True)


@api_view(["GET", "POST"])
def detail(request, pk):
    session = owned(request, pk)
    require_capture(session)
    if request.method == "POST":
        from .tasks import enqueue_capture, run_capture

        try:
            options = config(request.data.get("options", {}))
            job = enqueue_capture(session, options)
        except ValueError as error:
            return Response({"error": str(error)}, status=400)
        run_capture.delay(str(session.pk), str(job.pk))
        session.refresh_from_db()
        return Response(document(session), status=202)
    return Response(document(session))


@api_view(["POST"])
def cancel(request, pk):
    session = owned(request, pk)
    require_capture(session)
    if session.job_id:
        session.job.cancel_requested = True
        session.job.save(update_fields=["cancel_requested", "updated_at"])
    return Response({"cancel_requested": True})


@api_view(["GET"])
def file(request, pk, kind):
    session = owned(request, pk)
    download = request.GET.get("download") == "1"
    if kind == "source":
        require_capture(session, exporting="original" if download else None, verify_file=True)
        return serve(private_path(session.source_path), request, "video/mp4", attachment=download)
    entry = session.output_manifest.get(kind)
    if not entry:
        return Response({"error": "capture_output_not_available"}, status=404)
    export_scope = (
        "motion"
        if kind in ("raw", "filtered", "constraints", "diagnostics", "measurements")
        else ("comparison" if kind in ("overlay", "comparison") else "avatar")
    )
    if kind in ("avatar", "raw-avatar"):
        export_scope = "motion_avatar"
    require_capture(session, extracting=True, exporting=export_scope if download else None)
    path = private_path(entry["path"])
    if not path.is_file() or digest(path) != entry["sha256"]:
        raise PermissionDenied("Capture output integrity verification failed")
    return serve(path, request, entry["mime"], attachment=download)
