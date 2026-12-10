"""Inspection uses the existing isolated media worker; Django never executes ffprobe."""

from celery import shared_task
from processing.jobs import input_digest

from studio.models import SigningTrack, StudioRender
from studio.pipeline import probe
from studio.storage import private_path

from .media import metadata
from .rights import label, require_review, require_track
from .service import render_inputs


@shared_task(time_limit=600, soft_time_limit=570)
def inspect_track(track_id):
    track = SigningTrack.objects.select_related("lecture", "authorisation__licence").get(
        pk=track_id
    )
    try:
        require_track(track, verify_file=True)
        data = probe(private_path(track.source_path))
        for key, value in metadata(data).items():
            setattr(track, key, value)
        track.probe, track.technical_status = data, "verified"
    except Exception:
        track.technical_status = "rejected"
    track.save()
    return {"status": track.technical_status}


def preflight(render, *, verify_file=False):
    # Re-query every time: revoked grants or changed alignment cannot hide in cached model objects.
    fresh = StudioRender.objects.select_related(
        "lecture",
        "signing_track__lecture",
        "signing_track__authorisation__licence",
        "alignment__reviewed_by",
    ).get(pk=render.pk)
    track = fresh.signing_track
    if track.lecture_id != fresh.lecture_id or track.technical_status != "verified":
        raise ValueError("Signing source is not verified for this lecture")
    require_track(track, composing=True, verify_file=verify_file)
    require_review(fresh.alignment, track)
    if input_digest(render_inputs(fresh)) != fresh.job.input_sha256:
        raise ValueError("Independent render inputs changed")
    return fresh


def descriptor(render):
    track = render.signing_track
    return {
        "width": track.width,
        "height": track.height,
        "label": label(track, render.alignment),
        "binding": render_inputs(render),
    }


def plan(render):
    return [
        {
            "start_ms": item["timeline_start_ms"],
            "end_ms": item["timeline_end_ms"],
            "source_in_ms": item["source_in_ms"],
        }
        for item in render.alignment.document["segments"]
        if item["kind"] == "signing"
    ]
