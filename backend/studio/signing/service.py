"""Append-only alignment editing and purpose-separated review/dispatch."""

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from processing.jobs import input_digest
from processing.models import ProcessingJob

from studio.models import SigningAlignment, SigningTrack, StudioRender
from studio.pipeline import validated_config
from studio.translation.review import CHECKLIST, qualification_for, qualification_snapshot

from .alignment import issues
from .rights import require_review, require_track


@transaction.atomic
def save_alignment(track, document, expected_revision):
    track = (
        SigningTrack.objects.select_for_update(of=("self",))
        .select_related("lecture", "authorisation__licence")
        .get(pk=track.pk)
    )
    require_track(track)
    if type(expected_revision) is not int or expected_revision != track.alignment_revision:
        raise ValueError("Stale alignment revision")
    if StudioRender.objects.filter(
        signing_track=track, job__status__in=("running", "queued")
    ).exists():
        raise ValueError("Alignment is locked during active render")
    conflicts = issues(document, track)
    if conflicts:
        return None, conflicts
    if document["revision"] != expected_revision + 1:
        raise ValueError("New alignment must increment revision")
    alignment = SigningAlignment.objects.create(
        track=track,
        revision=document["revision"],
        document=document,
        document_sha256=input_digest(document),
    )
    track.alignment_revision = alignment.revision
    track.linguistic_status = (
        "not_applicable" if track.source_type == "technical_fixture" else "needs_review"
    )
    track.distribution_status = (
        "prohibited" if track.source_type == "technical_fixture" else "unknown"
    )
    track.save()
    return alignment, []


@transaction.atomic
def review_alignment(track, actor, *, notes, linguistic_approved=False, checklist=None):
    track = (
        SigningTrack.objects.select_for_update(of=("self",))
        .select_related("lecture", "authorisation__licence")
        .get(pk=track.pk)
    )
    require_track(track, composing=True, verify_file=True)
    if track.source_type == "technical_fixture" and linguistic_approved is not False:
        raise PermissionDenied("Technical footage cannot receive linguistic approval")
    if not track.alignment_revision:
        raise ValueError("Save an alignment revision before review")
    alignment = track.alignments.get(revision=track.alignment_revision)
    from .alignment import verify_document

    verify_document(alignment, track)
    if alignment.reviewed_at:
        raise ValueError("Review is immutable; save a new alignment revision")
    if (
        not isinstance(notes, str)
        or not 1 <= len(notes.strip()) <= 8000
        or type(linguistic_approved) is not bool
    ):
        raise ValueError("Reasoned review notes and explicit review scope required")
    if track.source_type == "technical_fixture":
        if (
            not actor.is_active
            or not actor.is_staff
            or actor.pk != track.owner_id
            or linguistic_approved
        ):
            raise PermissionDenied("Technical fixture review cannot approve BSL or distribution")
        alignment.review_status = "technical_reviewed"
    else:
        if actor.pk != track.assigned_reviewer_id or actor.pk == track.owner_id:
            raise PermissionDenied("Assigned independent reviewer required")
        q = qualification_for(
            actor, {"provenance": {"synthetic_fixture": False}, "source": {"source_english": ""}}
        )
        alignment.qualification, alignment.qualification_snapshot = q, qualification_snapshot(q)
        alignment.review_status = "qualified_reviewed"
        if linguistic_approved and (
            not isinstance(checklist, dict)
            or set(checklist) != CHECKLIST
            or any(value is not True for value in checklist.values())
        ):
            raise ValueError("Full qualified linguistic checklist required")
    alignment.reviewed_by, alignment.reviewed_at = actor, timezone.now()
    alignment.review_notes, alignment.linguistic_approved = notes, linguistic_approved
    alignment.review_checklist = checklist or {}
    alignment.save()
    if linguistic_approved:
        track.linguistic_status = "approved"
        track.save()
    return alignment


def render_inputs(render):
    track, alignment = render.signing_track, render.alignment
    lecture = render.lecture
    return {
        "pipeline": "independent-video/1",
        "lecture_sha256": lecture.source_sha256,
        "transcript_sha256": lecture.transcript_sha256,
        "transcript_revision": lecture.transcript_revision,
        "signing_sha256": track.source_sha256,
        "signing_source_type": track.source_type,
        "signing_metadata": {
            "duration_ms": track.duration_ms,
            "frame_rate": track.frame_rate,
            "timebase": track.timebase,
            "width": track.width,
            "height": track.height,
            "probe_sha256": input_digest(track.probe),
        },
        "provenance": track.provenance,
        "alignment_revision": alignment.revision,
        "alignment_sha256": alignment.document_sha256,
        "alignment": alignment.document,
        "review": {
            "status": alignment.review_status,
            "reviewer": alignment.reviewed_by_id,
            "notes": alignment.review_notes,
            "at": alignment.reviewed_at.isoformat() if alignment.reviewed_at else None,
            "qualification": alignment.qualification_snapshot,
            "linguistic_approved": alignment.linguistic_approved,
        },
        "cues": lecture.cues,
        "config": render.config,
    }


@transaction.atomic
def enqueue(track, config):
    track = (
        SigningTrack.objects.select_for_update(of=("self",))
        .select_related("lecture", "authorisation__licence")
        .get(pk=track.pk)
    )
    require_track(track, composing=True, verify_file=True)
    if track.technical_status != "verified" or track.lecture.status != "ready":
        raise ValueError("Both media inputs must pass technical inspection")
    alignment = track.alignments.get(revision=track.alignment_revision)
    require_review(alignment, track)
    config = validated_config(config, independent=True)
    job = ProcessingJob.objects.create(
        kind="independent_video_composite", input_data={}, input_sha256=""
    )
    render = StudioRender.objects.create(
        job=job, lecture=track.lecture, signing_track=track, alignment=alignment, config=config
    )
    job.input_data = render_inputs(render)
    job.input_sha256 = input_digest(job.input_data)
    job.save()
    return render
