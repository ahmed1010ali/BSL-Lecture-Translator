"""Exact-file, purpose and live review checks shared by intake, worker and downloads."""

import json

from catalogue.models import Usage
from catalogue.rights import require_permission
from django.core.exceptions import PermissionDenied

from studio.rights import require_lecture
from studio.storage import digest, private_path
from studio.translation.review import qualification_for, qualification_snapshot

from .alignment import verify_document

TYPES = {"human_interpreter", "external_ai", "local_ai", "rendered_avatar", "technical_fixture"}
TECHNICAL_LABEL = "TECHNICAL SYNCHRONISATION TEST \u2014 NOT BSL"
AI_LABEL = "AI-GENERATED SIGNING \u2014 NOT LINGUISTICALLY VALIDATED"


def require_grant(grant, *, composing=False):
    if (
        grant.source_type not in TYPES
        or not grant.terms_accepted
        or not grant.reviewed_at
        or not grant.evidence.strip()
        or not grant.reviewer.strip()
        or not grant.provenance
    ):
        raise PermissionDenied("Reviewed file-specific signing permission required")
    fixture = grant.source_type == "technical_fixture"
    if grant.declared_language != ("und" if fixture else "bfi"):
        raise PermissionDenied("BSL must be declared separately from non-linguistic fixtures")
    fixture_licence = any(
        isinstance(item, dict) and item.get("technical_fixture_only")
        for item in grant.licence.evidence
    )
    if fixture_licence != fixture:
        raise PermissionDenied("Technical fixture permission cannot clear real media")
    if not fixture:
        manifest = private_path("phase44/fixtures/manifest.json")
        if manifest.is_file():
            known = json.loads(manifest.read_text(encoding="utf-8"))
            if any(row["sha256"] == grant.video_sha256 for row in known["files"]):
                raise PermissionDenied("Known technical fixture bytes cannot be registered as BSL")
    if fixture:
        try:
            receipt = json.loads(
                private_path("phase44/fixtures/manifest.json").read_text(encoding="utf-8")
            )
            allowed = receipt["files"]
            if not receipt["no_human_participants"] or not any(
                row["sha256"] == grant.video_sha256
                and row["role"] == "secondary_video"
                and digest(private_path(row["path"])) == grant.video_sha256
                for row in allowed
            ):
                raise ValueError
            if grant.provenance.get("fixture_manifest_sha256") != digest(
                private_path("phase44/fixtures/manifest.json")
            ):
                raise ValueError
        except (ValueError, OSError, KeyError, TypeError) as error:
            raise PermissionDenied(
                "Only hash-verified project-generated technical footage is eligible"
            ) from error
    uses = (Usage.STORAGE, Usage.RESEARCH)
    if composing:
        uses += (Usage.DERIVATIVES, Usage.PRIVACY)
    for use in uses:
        require_permission(grant.licence, use, scope="media")


def require_track(track, *, composing=False, verify_file=False):
    require_lecture(track.lecture, exporting=composing, verify_file=verify_file)
    grant = track.authorisation
    if (
        track.owner_id != track.lecture.owner_id
        or grant.owner_id != track.owner_id
        or grant.video_sha256 != track.source_sha256
        or grant.source_type != track.source_type
        or grant.declared_language != track.declared_language
        or grant.provenance != track.provenance
    ):
        raise PermissionDenied("Signing recording owner, type or provenance mismatch")
    require_grant(grant, composing=composing)
    if track.source_type == "technical_fixture" and (
        track.linguistic_status != "not_applicable" or track.distribution_status != "prohibited"
    ):
        raise PermissionDenied("Technical footage cannot become learner-approved BSL")
    if verify_file and digest(private_path(track.source_path)) != track.source_sha256:
        raise PermissionDenied("Signing video content changed")
    if verify_file:
        lecture = track.lecture
        if (
            not lecture.transcript_path
            or digest(private_path(lecture.transcript_path)) != lecture.transcript_sha256
        ):
            raise PermissionDenied("Original transcript snapshot changed or missing")


def require_review(alignment, track):
    verify_document(alignment, track)
    if (
        not alignment.reviewed_at
        or not alignment.review_notes.strip()
        or not alignment.reviewed_by_id
    ):
        raise PermissionDenied("The exact alignment revision requires review")
    actor = alignment.reviewed_by
    if not actor.is_active:
        raise PermissionDenied("Reviewer is inactive")
    if track.source_type == "technical_fixture":
        if (
            alignment.review_status != "technical_reviewed"
            or not actor.is_staff
            or alignment.linguistic_approved
        ):
            raise PermissionDenied("Only non-linguistic technical review is available for fixtures")
    else:
        if (
            actor.pk == track.owner_id
            or actor.pk != track.assigned_reviewer_id
            or alignment.review_status != "qualified_reviewed"
        ):
            raise PermissionDenied("Independent assigned qualified alignment review required")
        q = qualification_for(
            actor, {"provenance": {"synthetic_fixture": False}, "source": {"source_english": ""}}
        )
        if (
            alignment.qualification_id != q.pk
            or alignment.qualification_snapshot != qualification_snapshot(q)
        ):
            raise PermissionDenied("Reviewer qualification changed")


def label(track, alignment):
    if track.source_type == "technical_fixture":
        return TECHNICAL_LABEL
    if (
        track.source_type in {"external_ai", "local_ai", "rendered_avatar"}
        and not alignment.linguistic_approved
    ):
        return AI_LABEL
    return "PRIVATE SIGNING PREVIEW - DISTRIBUTION NOT APPROVED"
