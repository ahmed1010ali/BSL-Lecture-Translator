"""Private local attachments and revision-bound alignment. No remote fetch or implicit grant."""

import re
import uuid

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from studio.models import Lecture, SigningAlignment, SigningTrack, SigningVideoAuthorisation
from studio.storage import digest, private_path
from studio.translation.review import qualification_for

from .alignment import binding, issues
from .rights import require_grant, require_review, require_track
from .service import enqueue, review_alignment, save_alignment


def owned(request, pk, *, reviewer=False):
    from django.db.models import Q

    query = Q(owner=request.user)
    if reviewer:
        query |= Q(assigned_reviewer=request.user)
    return get_object_or_404(
        SigningTrack.objects.select_related("lecture", "authorisation__licence").filter(query),
        pk=pk,
    )


def document(track):
    alignment = track.alignments.filter(revision=track.alignment_revision).first()
    review_status = alignment.review_status if alignment else "draft"
    linguistic_status = track.linguistic_status
    if alignment and alignment.reviewed_at:
        try:
            require_review(alignment, track)
        except (ValueError, PermissionDenied):
            review_status = "stale_review"
            if track.source_type != "technical_fixture":
                linguistic_status = "needs_review"
    return {
        "id": str(track.pk),
        "lecture_id": str(track.lecture_id),
        "source_type": track.source_type,
        "declared_language": track.declared_language,
        "sha256": track.source_sha256,
        "duration_ms": track.duration_ms,
        "frame_rate": track.frame_rate,
        "timebase": track.timebase,
        "width": track.width,
        "height": track.height,
        "provenance": track.provenance,
        "permission_status": "private_access_checked",
        "permission_evidence": track.authorisation.evidence,
        "technical_status": track.technical_status,
        "linguistic_status": linguistic_status,
        "distribution_status": track.distribution_status,
        "alignment_revision": track.alignment_revision,
        "alignment": alignment.document if alignment else binding(track, 1, []),
        "alignment_review_status": review_status,
        "conflicts": issues(alignment.document, track)
        if alignment
        else [{"code": "alignment_required"}],
        "assigned_reviewer_id": track.assigned_reviewer_id,
        "created_at": track.created_at.isoformat(),
        "updated_at": track.updated_at.isoformat(),
        "video_url": f"/api/studio/signing-tracks/{track.pk}/video/",
    }


@api_view(["GET", "POST"])
def tracks(request, lecture_id):
    lecture = get_object_or_404(Lecture, pk=lecture_id, owner=request.user)
    from studio.rights import require_lecture

    require_lecture(lecture)
    if request.method == "GET":
        result = []
        for track in SigningTrack.objects.filter(lecture=lecture, owner=request.user):
            try:
                require_track(track)
                result.append(document(track))
            except PermissionDenied:
                pass
        return Response({"tracks": result, "max_upload_bytes": settings.SIGNING_MAX_UPLOAD_BYTES})
    fingerprint = request.headers.get("X-Signing-SHA256", "")
    if not re.fullmatch("[a-f0-9]{64}", fingerprint):
        return Response({"error": "reviewed_signing_sha256_required"}, status=400)
    grant = get_object_or_404(
        SigningVideoAuthorisation, owner=request.user, video_sha256=fingerprint
    )
    require_grant(grant)
    if not lecture.transcript_sha256 or not lecture.transcript_path:
        return Response({"error": "original_transcript_snapshot_required"}, status=409)
    limit = settings.SIGNING_MAX_UPLOAD_BYTES
    try:
        size = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        size = 0
    if not 0 < size <= limit + 1024 * 1024:
        return Response({"error": "signing_upload_size_limit"}, status=413)
    video = request.FILES.get("video")
    if set(request.data) - {"video"}:
        return Response({"error": "source_metadata_is_operator_controlled"}, status=400)
    if not video or not video.name.lower().endswith(".mp4") or not 0 < video.size <= limit:
        return Response({"error": "bounded_local_mp4_required"}, status=400)
    identifier = uuid.uuid4()
    relative = f"signing/{identifier}/source.mp4"
    path = private_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".part")
    try:
        with temporary.open("wb") as handle:
            for chunk in video.chunks():
                handle.write(chunk)
        with temporary.open("rb") as handle:
            header = handle.read(12)
        if digest(temporary) != fingerprint or header[4:8] != b"ftyp":
            return Response({"error": "signing_hash_or_mp4_header_mismatch"}, status=400)
        require_grant(grant)  # Recheck after receiving the complete body.
        temporary.replace(path)
        fixture = grant.source_type == "technical_fixture"
        track = SigningTrack.objects.create(
            id=identifier,
            lecture=lecture,
            owner=request.user,
            authorisation=grant,
            source_type=grant.source_type,
            declared_language=grant.declared_language,
            source_sha256=fingerprint,
            source_path=relative,
            provenance=grant.provenance,
            linguistic_status="not_applicable" if fixture else "needs_review",
            distribution_status="prohibited" if fixture else "unknown",
        )
        from .tasks import inspect_track

        inspect_track.delay(str(track.pk))
        return Response(document(track), status=202)
    finally:
        temporary.unlink(missing_ok=True)


@api_view(["GET", "PATCH"])
def detail(request, pk):
    track = owned(request, pk, reviewer=request.method == "GET")
    require_track(track)
    if request.method == "PATCH":
        if (
            set(request.data) != {"assigned_reviewer_id"}
            or track.source_type == "technical_fixture"
        ):
            return Response({"error": "only_real_track_reviewer_assignment_allowed"}, status=400)
        from django.contrib.auth import get_user_model

        actor = get_object_or_404(get_user_model(), pk=request.data["assigned_reviewer_id"])
        if actor.pk == track.owner_id:
            raise PermissionDenied("Reviewer must be independent")
        qualification_for(
            actor, {"provenance": {"synthetic_fixture": False}, "source": {"source_english": ""}}
        )
        track.assigned_reviewer = actor
        track.save()
    return Response(document(track))


@api_view(["PUT"])
def alignment(request, pk):
    track = owned(request, pk)
    try:
        if set(request.data) != {"expected_revision", "document"}:
            raise ValueError("Expected revision and complete document required")
        result, conflicts = save_alignment(
            track, request.data["document"], request.data["expected_revision"]
        )
        if conflicts:
            return Response({"error": "alignment_conflicts", "conflicts": conflicts}, status=400)
    except (ValueError, TypeError) as error:
        return Response({"error": str(error)}, status=409)
    track.refresh_from_db()
    return Response({**document(track), "alignment_id": str(result.pk)})


@api_view(["POST"])
def review(request, pk):
    track = owned(request, pk, reviewer=True)
    try:
        if set(request.data) - {"notes", "linguistic_approved", "checklist"}:
            raise ValueError("Unsupported review fields")
        review_alignment(
            track,
            request.user,
            notes=request.data.get("notes", ""),
            linguistic_approved=request.data.get("linguistic_approved", False),
            checklist=request.data.get("checklist"),
        )
    except ValueError as error:
        return Response({"error": str(error)}, status=400)
    track.refresh_from_db()
    return Response(document(track))


@api_view(["POST"])
def render(request, pk):
    track = owned(request, pk)
    try:
        if set(request.data) != {"config"}:
            raise ValueError(
                "Private video configuration required; no learner publication endpoint"
            )
        result = enqueue(track, request.data["config"])
    except (ValueError, SigningAlignment.DoesNotExist) as error:
        return Response({"error": str(error)}, status=409)
    from studio.tasks import run_render
    from studio.views import render_document

    run_render.delay(str(result.pk))
    return Response(render_document(result), status=202)


@api_view(["GET"])
def video(request, pk):
    track = owned(request, pk, reviewer=True)
    require_track(track, verify_file=True)
    if track.technical_status != "verified":
        return Response({"error": "video_not_verified"}, status=409)
    from studio.views import serve

    return serve(private_path(track.source_path), request, "video/mp4")
