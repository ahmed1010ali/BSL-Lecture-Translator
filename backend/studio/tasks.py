import time
import uuid
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone
from processing.jobs import input_digest
from processing.models import ProcessingJob

from .models import Lecture, StudioRender
from .pipeline import InterruptedRender, compose, probe
from .rights import require_avatar, require_lecture
from .storage import digest, private_path
from .timing import default_plan, groups, validate_plan


@shared_task(time_limit=600, soft_time_limit=570)
def inspect_lecture(lecture_id):
    lecture = Lecture.objects.get(pk=lecture_id)
    try:
        require_lecture(lecture, verify_file=True)
        data = probe(private_path(lecture.source_path))
        duration = round(float(data["format"]["duration"]) * 1000)
        lecture.groups = groups(lecture.cues, duration)
        lecture.duration_ms, lecture.probe = duration, data
        lecture.timeline = default_plan(duration, lecture.cues)
        lecture.status = "ready"
    except Exception:
        lecture.status = "rejected"
    lecture.save()
    return {"status": lecture.status}


def render_inputs(render):
    return {
        "lecture_sha256": render.lecture.source_sha256,
        "avatar_sha256": render.avatar.sha256,
        "timeline": render.lecture.timeline,
        "cues": render.lecture.cues,
        "config": render.config,
    }


def enqueue_render(lecture, avatar, config):
    from .pipeline import validated_config

    require_lecture(lecture, exporting=True)
    require_avatar(avatar)
    if lecture.status != "ready" or validate_plan(lecture.timeline, lecture.duration_ms):
        raise ValueError("Lecture must be ready with no timeline conflicts")
    config = validated_config(
        {**config, "avatar_crop": avatar.manifest.get("compositing_crop", [0, 0, 1, 1])}
    )
    with transaction.atomic():
        job = ProcessingJob.objects.create(
            kind="technical_avatar_composite", input_sha256="", input_data={}
        )
        render = StudioRender.objects.create(job=job, lecture=lecture, avatar=avatar, config=config)
        job.input_data = render_inputs(render)
        job.input_sha256 = input_digest(job.input_data)
        job.save(update_fields=["input_data", "input_sha256", "updated_at"])
    return render


@shared_task(
    bind=True, acks_late=True, reject_on_worker_lost=True, time_limit=43200, soft_time_limit=43100
)
def run_render(self, render_id):
    token = str(uuid.uuid4())
    with transaction.atomic():
        render = (
            StudioRender.objects.select_for_update(of=("self",))
            .select_related("job", "lecture", "avatar")
            .get(pk=render_id)
        )
        if render.job.status == "complete":
            return {"status": "complete"}
        if (
            render.lease_token
            and render.heartbeat
            and render.heartbeat > timezone.now() - timedelta(minutes=2)
        ):
            return {"status": "already_running"}
        render.lease_token, render.heartbeat = token, timezone.now()
        render.save(update_fields=["lease_token", "heartbeat"])
        job = render.job
        job.status, job.error_code = "running", ""
        job.attempts += 1
        job.save(update_fields=["status", "error_code", "attempts", "updated_at"])
    directory = private_path(f"renders/{render_id}")
    try:
        if render.signing_track_id:
            from .signing.tasks import descriptor, plan, preflight

            render = preflight(render, verify_file=True)
        else:
            require_avatar(render.avatar)
        require_lecture(render.lecture, exporting=True, verify_file=True)
        if (
            render.avatar_id
            and digest(private_path(render.avatar.glb_path)) != render.avatar.sha256
        ):
            raise ValueError("Avatar content changed")
        if (
            render.avatar_id
            and digest(private_path(render.avatar.clip_path))
            != render.avatar.manifest["alpha_clip_sha256"]
        ):
            raise ValueError("Avatar clip content changed")
        if render.avatar_id and input_digest(render_inputs(render)) != job.input_sha256:
            raise ValueError("Render inputs changed")

        def cancelled():
            return ProcessingJob.objects.filter(pk=render_id, cancel_requested=True).exists()

        last_heartbeat = [0.0]

        def heartbeat():
            if time.monotonic() - last_heartbeat[0] >= 2:
                if not StudioRender.objects.filter(pk=render_id, lease_token=token).exists():
                    raise InterruptedRender("Render lease changed")
                if render.signing_track_id:
                    preflight(render)
                StudioRender.objects.filter(pk=render_id, lease_token=token).update(
                    heartbeat=timezone.now()
                )
                last_heartbeat[0] = time.monotonic()

        def committed(count):
            ProcessingJob.objects.filter(pk=render_id).update(checkpoint=count)

        metrics = compose(
            private_path(render.lecture.source_path),
            private_path(
                render.signing_track.source_path
                if render.signing_track_id
                else render.avatar.clip_path
            ),
            directory,
            render.lecture.cues,
            plan(render) if render.signing_track_id else render.lecture.timeline,
            render.config,
            cancelled=cancelled,
            heartbeat=heartbeat,
            committed=committed,
            **({"independent": descriptor(render)} if render.signing_track_id else {}),
        )
        if render.signing_track_id:
            preflight(render, verify_file=True)
        render.metrics = metrics
        render.output_path = f"renders/{render_id}/combined.mp4"
        render.subtitle_path = f"renders/{render_id}/captions.srt"
        job.status, job.result = (
            "complete",
            {"technical_only": True, "validated_bsl": False, "metrics": metrics},
        )
    except InterruptedRender:
        job.status, job.error_code = "cancelled", "cancelled_resumable"
    except Exception as error:
        job.status = "failed"
        job.error_code = (
            "render_permission_denied"
            if type(error).__name__ == "PermissionDenied"
            else "render_failed_resumable"
        )
        # Exception details stay out of API and job logs (lecture names/transcript privacy).
    finally:
        render.lease_token = ""
        render.save(
            update_fields=["metrics", "output_path", "subtitle_path", "lease_token", "heartbeat"]
        )
        job.save(update_fields=["status", "result", "error_code", "updated_at"])
        job.refresh_from_db(fields=["checkpoint"])
    return {"status": job.status, "checkpoint": job.checkpoint}
