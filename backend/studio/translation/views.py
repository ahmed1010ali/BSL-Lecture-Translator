"""Authenticated owner/assigned-reviewer research API. No public, training or animation export."""

import csv
import io
import json
import uuid

from catalogue.models import Usage
from catalogue.rights import require_permission
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from studio.models import Lecture, ReviewerQualification, TerminologyEntry, TranslationDraft
from studio.rights import require_lecture

from .engine import generate
from .providers import availability
from .retrieval import dictionary
from .review import current_approval, initial_revision, read_allowed, revise
from .schema import DOCUMENT_SCHEMA, LABEL, SCHEMA


class GenerationThrottle(UserRateThrottle):
    rate = "12/min"

    def allow_request(self, request, view):
        return request.method != "POST" or super().allow_request(request, view)


def require_transcript(lecture):
    require_lecture(lecture)
    if lecture.origin != "generated_synthetic":
        for use in (Usage.DERIVATIVES, Usage.PRIVACY):
            require_permission(lecture.authorisation.licence, use, scope="media")


def source_for(data, actor):
    if data.get("lecture_id"):
        uuid.UUID(str(data["lecture_id"]))
        lecture = get_object_or_404(Lecture, pk=data["lecture_id"], owner=actor)
        require_transcript(lecture)
        index = next(
            (i for i, c in enumerate(lecture.cues) if str(c["id"]) == str(data.get("segment_id"))),
            None,
        )
        if index is None:
            raise ValueError("Unknown transcript segment")
        cue = lecture.cues[index]
        source = {
            "segment_id": str(cue["id"]),
            "source_english": cue["text"],
            "speaker": cue.get("speaker"),
            "start_ms": cue["start_ms"],
            "end_ms": cue["end_ms"],
            "previous_context": lecture.cues[index - 1]["text"] if index else "",
            "following_context": lecture.cues[index + 1]["text"]
            if index + 1 < len(lecture.cues)
            else "",
        }
        return source, lecture
    source = data.get("source")
    if not isinstance(source, dict):
        raise ValueError("Provide source text or an owned permitted transcript segment")
    return source, None


def serialise(draft, actor, *, history=False):
    read_allowed(draft, actor)
    approved = current_approval(draft)
    result = {
        "id": str(draft.pk),
        "revision": draft.revision,
        "document": draft.document,
        "effective_review_status": "needs_qualified_bsl_review"
        if draft.review_status == "approved" and not approved
        else draft.review_status,
        "approval_current": approved,
        "owner_id": draft.owner_id,
        "assigned_reviewer_id": draft.assigned_reviewer_id,
        "animation_eligible": False,
        "created_at": draft.created_at.isoformat(),
    }
    if history:
        result["history"] = [
            {
                "number": r.number,
                "action": r.action,
                "actor": r.actor.username,
                "notes": r.notes,
                "created_at": r.created_at.isoformat(),
                "document": r.document,
                "checklist": r.checklist,
                "qualification_id": r.qualification_id,
            }
            for r in draft.revisions.select_related("actor").order_by("number")[:200]
        ]
    return result


@api_view(["GET"])
def status(request):
    reviewers = ReviewerQualification.objects.filter(
        active=True,
        synthetic_test_only=False,
        expires_at__gt=timezone.now(),
        user__is_active=True,
        verified_by__is_active=True,
        verified_at__lte=timezone.now(),
    ).select_related("user", "verified_by")
    return Response(
        {
            "label": LABEL,
            "actor_id": request.user.pk,
            "providers": availability(),
            "semantic_embedding_model": None,
            "retrieval": (
                "PostgreSQL full-text/lexical; "
                "optional pgvector column is not populated automatically"
            ),
            "qualified_reviewers": [
                {"id": q.user_id, "name": q.user.username}
                for q in reviewers
                if q.verified_by_id != q.user_id and q.verified_by.is_staff and q.evidence.strip()
            ],
            "terminology": list(
                TerminologyEntry.objects.values(
                    "id", "domain", "term", "definition", "strategy", "review_status"
                )
            ),
            "no_learner_publication": True,
        }
    )


@api_view(["GET", "POST"])
@throttle_classes([GenerationThrottle])
def drafts(request):
    if request.method == "GET":
        query = TranslationDraft.objects.filter(
            Q(owner=request.user) | Q(assigned_reviewer=request.user), document__schema=SCHEMA
        ).select_related("owner", "lecture")
        result = []
        for draft in query.order_by("-updated_at")[:100]:
            try:
                result.append(serialise(draft, request.user))
            except PermissionDenied:
                continue
        return Response(result)
    try:
        if set(request.data) - {"source", "lecture_id", "segment_id", "provider", "model", "mode"}:
            raise ValueError("Unknown/protected generation fields")
        source, lecture = source_for(request.data, request.user)
        doc = generate(
            source,
            request.user,
            provider=request.data.get("provider", "manual"),
            model=request.data.get("model"),
            mode=request.data.get("mode", "A"),
        )
        if lecture:
            require_transcript(lecture)
            doc["provenance"]["lecture_sha256"] = lecture.source_sha256
        from .retrieval import recheck_document

        recheck_document(doc, request.user)
        with transaction.atomic():
            draft = TranslationDraft.objects.create(
                owner=request.user, lecture=lecture, document=doc
            )
            initial_revision(draft, request.user)
        return Response(serialise(draft, request.user, history=True), status=201)
    except (ValueError, KeyError, TypeError) as error:
        return Response(
            {"error": "invalid_translation_input", "detail": str(error)[:300]}, status=400
        )


@api_view(["GET", "PATCH"])
def detail(request, pk):
    draft = get_object_or_404(
        TranslationDraft.objects.filter(
            Q(owner=request.user) | Q(assigned_reviewer=request.user), document__schema=SCHEMA
        ),
        pk=pk,
    )
    if request.method == "PATCH":
        try:
            draft = revise(pk, request.user, request.data)
        except (ValueError, KeyError, TypeError, ReviewerQualification.DoesNotExist) as error:
            return Response(
                {"error": str(error)[:300]}, status=409 if str(error) == "stale_revision" else 400
            )
    return Response(serialise(draft, request.user, history=True))


@api_view(["GET"])
def lookup(request):
    text = request.query_params.get("q", "")
    if len(text) > 1000:
        return Response({"error": "bounded_query_required"}, status=400)
    return Response(dictionary(text))


@api_view(["GET"])
def schema(request):
    return Response(DOCUMENT_SCHEMA)


def csv_cell(value):
    text = str(value)
    return (
        "'" + text
        if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r"))
        else text
    )


@api_view(["GET"])
def export(request, pk, kind):
    draft = get_object_or_404(TranslationDraft, pk=pk, owner=request.user, document__schema=SCHEMA)
    data = serialise(draft, request.user, history=True)
    if kind == "json":
        content, mime = json.dumps(data, ensure_ascii=False, indent=2), "application/json"
    elif kind == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(
            [
                "label",
                "draft_id",
                "revision",
                "source_english",
                "effective_review_status",
                "structured_research_json",
            ]
        )
        writer.writerow(
            [
                csv_cell(v)
                for v in (
                    LABEL,
                    draft.pk,
                    draft.revision,
                    draft.document["source"]["source_english"],
                    data["effective_review_status"],
                    json.dumps(data, ensure_ascii=False),
                )
            ]
        )
        content, mime = stream.getvalue(), "text/csv; charset=utf-8"
    else:
        return Response({"error": "research_json_or_csv_only"}, status=400)
    response = HttpResponse(content, content_type=mime)
    response["Content-Disposition"] = f'attachment; filename="research-{draft.pk}.{kind}"'
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@api_view(["GET"])
def mapping(request, pk):
    draft = get_object_or_404(TranslationDraft, pk=pk, owner=request.user, document__schema=SCHEMA)
    read_allowed(draft, request.user)
    if not current_approval(draft):
        raise PermissionDenied("Qualified independent approval of the current revision is required")
    return Response(
        {
            "mapping_ready": False,
            "animation_eligible": False,
            "reason": (
                "No reviewed sign-to-permitted-motion binding registry is available; "
                "no render is scheduled"
            ),
            "selected_sign_ids": draft.document["proposal"]["candidate_sign_ids"],
        },
        status=409,
    )
