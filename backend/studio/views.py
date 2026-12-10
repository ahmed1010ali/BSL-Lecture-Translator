import json
import re
import uuid

from asgiref.sync import sync_to_async
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import AvatarAsset, Lecture, LectureAuthorisation, StudioRender, TranslationDraft
from .research import local_models, provisional
from .rights import require_avatar, require_lecture
from .storage import digest, private_path
from .tasks import enqueue_render, inspect_lecture, run_render
from .timing import validate_plan


def visible_lectures(user):
    from django.db.models import Q

    query = Q(owner__isnull=True, origin="generated_synthetic")
    if user.is_authenticated:
        query |= Q(owner=user)
    return Lecture.objects.filter(query)


def lecture_for(user, pk):
    from django.shortcuts import get_object_or_404

    return get_object_or_404(visible_lectures(user), pk=pk)


def render_for(user, pk):
    from django.shortcuts import get_object_or_404

    return get_object_or_404(
        StudioRender.objects.select_related("job", "lecture", "avatar").filter(
            lecture__in=visible_lectures(user)
        ),
        pk=pk,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def session(request):
    return Response(
        {
            "authenticated": request.user.is_authenticated,
            "csrf_token": get_token(request),
            "username": request.user.get_username(),
            "technical_only": True,
        }
    )


@require_POST
@csrf_protect
def sign_in(request):
    try:
        value = json.loads(request.body)
        if len(value.get("username", "")) > 150 or len(value.get("password", "")) > 256:
            raise ValueError
        user = authenticate(request, username=value.get("username"), password=value.get("password"))
        if not user or not user.is_active:
            return JsonResponse({"error": "invalid_credentials"}, status=403)
        login(request, user)
        return JsonResponse({"authenticated": True, "csrf_token": get_token(request)})
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({"error": "invalid_request"}, status=400)


@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return JsonResponse({"authenticated": False})


def avatar_document(avatar):
    require_avatar(avatar)
    return {
        "id": avatar.pk,
        "slug": avatar.slug,
        "name": avatar.name,
        "source_url": avatar.source_url,
        "licence": avatar.licence.name,
        "verification": avatar.verification,
        "manifest": avatar.manifest,
        "glb_url": f"/api/studio/avatars/{avatar.pk}/file/",
        "preview_url": f"/api/studio/avatars/{avatar.pk}/file/?format=mp4",
        "motion_url": (
            f"/api/studio/avatars/{avatar.pk}/file/?exercise=upper-body&format=motion"
            if avatar.manifest.get("joint_exercises", {}).get("upper-body", {}).get("document_path")
            else None
        ),
        "exercises": [
            {
                "key": key,
                "url": f"/api/studio/avatars/{avatar.pk}/file/?exercise={key}",
                "duration_seconds": entry.get("duration_seconds"),
                "fps": entry.get("fps"),
                "preview_url": f"/api/studio/avatars/{avatar.pk}/file/?exercise={key}&format=mp4"
                if entry.get("preview_path")
                else None,
                "document_url": (
                    f"/api/studio/avatars/{avatar.pk}/file/?exercise={key}&format=motion"
                )
                if entry.get("document_path")
                else None,
            }
            for key, entry in avatar.manifest.get("joint_exercises", {}).items()
        ],
        "technical_only": True,
        "validated_bsl": False,
    }


@api_view(["GET"])
@permission_classes([AllowAny])
def overview(request):
    avatars = []
    for avatar in AvatarAsset.objects.select_related("licence").order_by("-pk"):
        try:
            avatars.append(avatar_document(avatar))
        except PermissionDenied:
            pass
    lectures = [
        {
            "id": str(lecture.pk),
            "title": lecture.title,
            "duration_ms": lecture.duration_ms,
            "origin": lecture.origin,
            "status": lecture.status,
        }
        for lecture in visible_lectures(request.user).order_by("-created_at")[:100]
    ]
    renders = [
        render_document(r)
        for r in StudioRender.objects.select_related("job")
        .filter(lecture__in=visible_lectures(request.user))
        .order_by("-job__updated_at")[:100]
    ]
    return Response(
        {
            "avatars": avatars,
            "lectures": lectures,
            "renders": renders,
            "technical_only": True,
            "validated_bsl": False,
            "local_models": local_models(),
        }
    )


def serve(path, request, content_type, attachment=False):
    """Bounded HTTP ranges support real seeking without reading whole lectures."""
    if not path.is_file():
        from django.http import Http404

        raise Http404
    size = path.stat().st_size
    raw_range = request.headers.get("Range", "")
    start, end = 0, size - 1
    if raw_range:
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", raw_range)
        if not match or not any(match.groups()):
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
        first, last = match.groups()
        start = int(first) if first else max(0, size - int(last))
        end = min(int(last), size - 1) if first and last else size - 1
        if start > end or start >= size:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})

    async def chunks():
        # ASGI must receive an async iterator: Django buffers synchronous file iterators.
        remaining = end - start + 1
        with path.open("rb") as handle:
            handle.seek(start)
            while remaining:
                data = await sync_to_async(handle.read, thread_sensitive=False)(
                    min(65536, remaining)
                )
                if not data:
                    break
                remaining -= len(data)
                yield data

    response = StreamingHttpResponse(
        chunks(), status=206 if raw_range else 200, content_type=content_type
    )
    response["Content-Length"] = str(max(0, end - start + 1))
    if raw_range:
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    if attachment:
        from django.utils.http import content_disposition_header

        response["Content-Disposition"] = content_disposition_header(True, path.name)
    response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "private, no-store"
    return response


@api_view(["GET"])
@permission_classes([AllowAny])
def avatar_file(request, pk):
    from django.shortcuts import get_object_or_404

    avatar = get_object_or_404(AvatarAsset, pk=pk)
    require_avatar(avatar)
    if request.GET.get("format", "glb") not in ("glb", "mp4", "motion"):
        return Response({"error": "unknown_preview_format"}, status=400)
    exercise = request.GET.get("exercise")
    if not exercise and request.GET.get("format") == "motion":
        return Response({"error": "select_a_measured_exercise"}, status=400)
    if exercise:
        clip = avatar.manifest.get("joint_exercises", {}).get(exercise)
        if not clip:
            return Response({"error": "unknown_technical_exercise"}, status=400)
        format = request.GET.get("format", "glb")
        fields = {
            "glb": ("path", "sha256", "model/gltf-binary"),
            "mp4": ("preview_path", "preview_sha256", "video/mp4"),
            "motion": ("document_path", "document_sha256", "application/json"),
        }
        if format not in fields:
            return Response({"error": "unknown_preview_format"}, status=400)
        path_field, checksum_field, mime = fields[format]
        if not clip.get(path_field):
            return Response({"error": "this_calibration_output_was_not_rendered"}, status=404)
        path = verified_avatar_path(clip[path_field], clip[checksum_field])
        return serve(path, request, mime)
    if request.GET.get("format") == "mp4":
        path = private_path(avatar.clip_path).parent / "avatar.mp4"
        if not path.is_file():
            raise Http404("Registered preview is unavailable")
        if digest(path) != avatar.manifest.get("preview_sha256"):
            raise PermissionDenied("Preview verification failed")
        return serve(path, request, "video/mp4")
    path = verified_avatar_path(avatar.glb_path, avatar.sha256)
    return serve(path, request, "model/gltf-binary")


def verified_avatar_path(relative, checksum):
    path = private_path(relative)
    if not path.is_file():
        raise Http404("Registered avatar file is unavailable")
    if digest(path) != checksum:
        raise PermissionDenied("Avatar file integrity verification failed")
    return path


@api_view(["POST"])
def upload(request):
    # Grant lookup occurs before parsing multipart data or writing any upload to disk.
    fingerprint = request.headers.get("X-Recording-SHA256", "")
    if not re.fullmatch("[a-f0-9]{64}", fingerprint):
        return Response({"error": "reviewed_recording_sha256_required"}, status=400)
    grant = LectureAuthorisation.objects.filter(
        video_sha256=fingerprint, owner=request.user
    ).first()
    if not grant:
        raise PermissionDenied("Register reviewed file-specific permission before uploading")
    provisional_lecture = Lecture(
        owner=request.user, authorisation=grant, source_sha256=fingerprint
    )
    require_lecture(provisional_lecture)
    from django.conf import settings

    length = int(request.META.get("CONTENT_LENGTH") or 0)
    if not 0 < length <= settings.STUDIO_MAX_UPLOAD_BYTES + 12 * 1024 * 1024:
        return Response({"error": "upload_size_limit"}, status=413)
    media, transcript = request.FILES.get("video"), request.FILES.get("transcript")
    if (
        not media
        or not transcript
        or not media.name.lower().endswith(".mp4")
        or media.size > settings.STUDIO_MAX_UPLOAD_BYTES
        or transcript.size > 10 * 1024 * 1024
    ):
        return Response({"error": "mp4_and_timed_transcript_required"}, status=400)
    from processing.transcripts import parse_transcript

    try:
        transcript_bytes = transcript.read()
        cues = parse_transcript(
            transcript_bytes.decode("utf-8-sig"), transcript.name.rsplit(".", 1)[-1].lower()
        )
        if not cues or any(c["start_ms"] is None for c in cues):
            raise ValueError
    except (ValueError, UnicodeError):
        return Response({"error": "invalid_timed_transcript"}, status=400)
    identifier = uuid.uuid4()
    relative = f"lectures/{identifier}/source.mp4"
    path = private_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".part")
    try:
        with temporary.open("wb") as handle:
            for chunk in media.chunks():
                handle.write(chunk)
        if digest(temporary) != fingerprint:
            return Response({"error": "recording_hash_mismatch"}, status=400)
        temporary.replace(path)
        import hashlib

        transcript_relative = (
            f"lectures/{identifier}/original.{transcript.name.rsplit('.', 1)[-1].lower()}"
        )
        private_path(transcript_relative).write_bytes(transcript_bytes)
        lecture = Lecture.objects.create(
            id=identifier,
            owner=request.user,
            authorisation=grant,
            title=str(request.data.get("title", "Authorised lecture"))[:240],
            source_path=relative,
            source_sha256=fingerprint,
            cues=cues,
            transcript_path=transcript_relative,
            transcript_sha256=hashlib.sha256(transcript_bytes).hexdigest(),
            transcript_revision=1,
        )
        inspect_lecture.delay(str(lecture.pk))
        return Response({"id": str(lecture.pk), "status": lecture.status}, status=202)
    finally:
        temporary.unlink(missing_ok=True)


@api_view(["GET", "PATCH"])
@permission_classes([AllowAny])
def lecture_detail(request, pk):
    lecture = lecture_for(request.user, pk)
    require_lecture(lecture)
    if request.method == "PATCH":
        if not request.user.is_authenticated or lecture.owner_id != request.user.pk:
            raise PermissionDenied("Only the recording owner can edit its timeline")
        if StudioRender.objects.filter(
            lecture=lecture, job__status__in=("running", "queued")
        ).exists():
            return Response({"error": "timeline_locked_during_render"}, status=409)
        try:
            plan = request.data["timeline"]
            conflicts = validate_plan(plan, lecture.duration_ms)
            lecture.timeline = plan
            lecture.save(update_fields=["timeline"])
        except (ValueError, TypeError, KeyError):
            return Response({"error": "invalid_timeline"}, status=400)
    else:
        conflicts = (
            validate_plan(lecture.timeline, lecture.duration_ms) if lecture.duration_ms else []
        )
    return Response(
        {
            "id": str(lecture.pk),
            "title": lecture.title,
            "duration_ms": lecture.duration_ms,
            "cues": lecture.cues,
            "transcript_sha256": lecture.transcript_sha256,
            "transcript_revision": lecture.transcript_revision,
            "source_sha256": lecture.source_sha256,
            "groups": lecture.groups,
            "timeline": lecture.timeline,
            "conflicts": conflicts,
            "status": lecture.status,
            "origin": lecture.origin,
            "can_edit": request.user.is_authenticated and lecture.owner_id == request.user.pk,
            "video_url": f"/api/studio/lectures/{lecture.pk}/video/",
            "technical_only": True,
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def lecture_video(request, pk):
    lecture = lecture_for(request.user, pk)
    require_lecture(lecture)
    return serve(private_path(lecture.source_path), request, "video/mp4")


def render_document(render):
    return {
        "id": str(render.pk),
        "lecture_id": str(render.lecture_id),
        "status": render.job.status,
        "checkpoint": render.job.checkpoint,
        "attempts": render.job.attempts,
        "metrics": render.metrics,
        "config": render.config,
        "error_code": render.job.error_code,
        "output_url": f"/api/studio/renders/{render.pk}/video/" if render.output_path else None,
        "subtitles_url": f"/api/studio/renders/{render.pk}/subtitles/"
        if render.subtitle_path
        else None,
        "technical_only": True,
        "validated_bsl": False,
        "signing_track_id": str(render.signing_track_id) if render.signing_track_id else None,
        "source_kind": "independent_video" if render.signing_track_id else "synthetic_avatar",
        "distribution_approved": False,
    }


@api_view(["POST"])
def start_render(request):
    from django.shortcuts import get_object_or_404

    try:
        lecture_id = uuid.UUID(str(request.data.get("lecture_id")))
        avatar_id = int(request.data.get("avatar_id"))
    except (ValueError, TypeError, AttributeError):
        return Response({"error": "invalid_lecture_or_avatar_identifier"}, status=400)
    lecture = get_object_or_404(Lecture, pk=lecture_id, owner=request.user)
    avatar = get_object_or_404(AvatarAsset, pk=avatar_id)
    try:
        render = enqueue_render(lecture, avatar, request.data.get("config", {}))
    except (ValueError, TypeError):
        return Response({"error": "invalid_config_or_timeline"}, status=400)
    run_render.delay(str(render.pk))
    return Response(render_document(render), status=202)


@api_view(["POST"])
def render_control(request, pk):
    render = render_for(request.user, pk)
    if render.lecture.owner_id != request.user.pk:
        raise PermissionDenied("Only the recording owner can control this render")
    action = request.data.get("action")
    if action == "cancel":
        render.job.cancel_requested = True
        render.job.save(update_fields=["cancel_requested"])
    elif action == "resume" and render.job.status in ("cancelled", "failed"):
        if render.signing_track_id:
            from .signing.tasks import preflight

            try:
                preflight(render, verify_file=True)
            except ValueError:
                return Response({"error": "independent_render_binding_changed"}, status=409)
        render.job.cancel_requested = False
        render.job.status = "queued"
        render.job.save(update_fields=["cancel_requested", "status"])
        run_render.delay(str(render.pk))
    else:
        return Response({"error": "invalid_job_transition"}, status=409)
    return Response(render_document(render))


@api_view(["GET"])
@permission_classes([AllowAny])
def render_file(request, pk, kind):
    if kind not in {"video", "subtitles"}:
        from django.http import Http404

        raise Http404
    render = render_for(request.user, pk)
    require_lecture(render.lecture, exporting=True)
    if render.signing_track_id:
        from .signing.tasks import preflight

        try:
            preflight(render, verify_file=True)
        except ValueError:
            return Response({"error": "independent_render_binding_changed"}, status=409)
    else:
        require_avatar(render.avatar)
    if render.job.status != "complete":
        return Response({"error": "render_not_complete"}, status=409)
    if kind == "video":
        path = private_path(render.output_path)
        if digest(path) != render.metrics.get("output_sha256"):
            raise PermissionDenied("Export verification failed")
        return serve(path, request, "video/mp4")
    return serve(
        private_path(render.subtitle_path), request, "application/x-subrip", attachment=True
    )


@api_view(["GET", "POST"])
def research_drafts(request):
    if request.method == "GET":
        return Response(
            [
                {"id": str(d.pk), "document": d.document, "reviewer_notes": d.reviewer_notes}
                for d in TranslationDraft.objects.filter(owner=request.user).order_by(
                    "-updated_at"
                )[:50]
            ]
        )
    try:
        output = provisional(
            request.data["source_sentence"],
            request.data["start_ms"],
            request.data["end_ms"],
            request.data.get("context", ""),
            request.data.get("model") or None,
        )
    except (ValueError, KeyError, TypeError):
        return Response({"error": "invalid_research_input"}, status=400)
    draft = TranslationDraft.objects.create(owner=request.user, document=output)
    return Response({"id": str(draft.pk), "document": output}, status=201)


@api_view(["PATCH"])
def review_draft(request, pk):
    from django.shortcuts import get_object_or_404

    draft = get_object_or_404(TranslationDraft, pk=pk, owner=request.user)
    if draft.document.get("schema") == "bsl-research/1":
        return Response({"error": "use_versioned_translation_review_endpoint"}, status=400)
    # Collect notes only. This interface cannot grant qualified linguistic approval.
    notes = request.data.get("reviewer_notes", "")
    if not isinstance(notes, str) or len(notes) > 16000 or set(request.data) != {"reviewer_notes"}:
        return Response({"error": "notes_only_no_approval_authority"}, status=400)
    draft.reviewer_notes = notes
    draft.save()
    return Response(
        {"id": str(draft.pk), "review_status": draft.review_status, "reviewer_notes": notes}
    )
