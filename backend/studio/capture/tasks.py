"""Leased, cancellable capture jobs; revocation is rechecked while children are running."""

import json
import time
import uuid
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone
from processing.jobs import input_digest
from processing.models import ProcessingJob

from studio.models import CaptureSession
from studio.pipeline import InterruptedRender
from studio.storage import private_path

from .pipeline import process
from .rights import require_capture
from .schema import config


def inputs(session):
    return {
        "source_sha256": session.source_sha256,
        "avatar_sha256": session.avatar.sha256,
        "options": session.options,
        "pipeline": "phase32/1",
    }


def enqueue_capture(session, options):
    require_capture(session, extracting=True, verify_file=True)
    with transaction.atomic():
        current = CaptureSession.objects.select_for_update(of=("self",)).get(pk=session.pk)
        if current.job_id and current.job.status in ("queued", "running"):
            raise ValueError("Capture already queued or running")
        current.options = config(options)
        job = ProcessingJob.objects.create(
            kind="local_motion_capture",
            input_data=inputs(current),
            input_sha256=input_digest(inputs(current)),
        )
        current.job, current.status, current.output_manifest = job, "queued", {}
        current.diagnostics = {}
        current.lease_token, current.heartbeat = "", None
        current.save()
    return job


@shared_task(
    bind=True, acks_late=True, reject_on_worker_lost=True, time_limit=10800, soft_time_limit=10700
)
def run_capture(self, session_id, job_id):
    token = str(uuid.uuid4())
    with transaction.atomic():
        session = (
            CaptureSession.objects.select_for_update(of=("self",))
            .select_related("job", "avatar", "authorisation__licence")
            .get(pk=session_id)
        )
        if str(session.job_id) != job_id or session.job.status not in ("queued", "running"):
            return {"status": "stale_or_complete"}
        if (
            session.lease_token
            and session.heartbeat
            and session.heartbeat > timezone.now() - timedelta(minutes=2)
        ):
            return {"status": "already_running"}
        session.lease_token, session.heartbeat, session.status = token, timezone.now(), "running"
        session.save()
        job = session.job
        job.status, job.error_code, job.attempts = "running", "", job.attempts + 1
        job.save()
    last = [0.0]

    def heartbeat():
        if time.monotonic() - last[0] < 2:
            return
        fresh = CaptureSession.objects.select_related("avatar", "authorisation__licence").get(
            pk=session_id
        )
        if fresh.lease_token != token or str(fresh.job_id) != job_id:
            raise InterruptedRender("lease_lost")
        require_capture(fresh, extracting=True)
        CaptureSession.objects.filter(pk=session_id, lease_token=token).update(
            heartbeat=timezone.now()
        )
        last[0] = time.monotonic()

    def cancelled():
        return ProcessingJob.objects.filter(pk=job_id, cancel_requested=True).exists()

    try:
        require_capture(session, extracting=True, verify_file=True)
        if input_digest(inputs(session)) != job.input_sha256:
            raise ValueError("Capture inputs changed")
        if cancelled():
            raise InterruptedRender("cancelled")
        directory = private_path(f"phase32/sessions/{session.pk}/runs/{token}")
        manifest, quality = process(
            private_path(session.source_path),
            directory,
            session.options,
            cancelled=cancelled,
            heartbeat=heartbeat,
            expected_rig=session.avatar.manifest.get("rig_source"),
            mode="avatar",
        )
        if cancelled():
            raise InterruptedRender("cancelled")
        heartbeat()
        require_capture(
            CaptureSession.objects.select_related("authorisation__licence", "avatar").get(
                pk=session_id
            ),
            extracting=True,
            verify_file=True,
        )
        with transaction.atomic():
            current = CaptureSession.objects.select_for_update(of=("self",)).get(
                pk=session_id, lease_token=token, job_id=job_id
            )
            status = (
                "needs_review"
                if quality.get("retargeting_status") == "needs_review"
                else "complete"
            )
            current.output_manifest, current.diagnostics, current.status = (
                manifest,
                quality,
                status,
            )
            current.lease_token = ""
            current.save()
            job.status, job.checkpoint, job.result = (
                status,
                len(manifest),
                {"outputs": len(manifest), "validated_bsl": False},
            )
            job.save()
        return {"status": status}
    except Exception as error:
        status = "cancelled" if isinstance(error, InterruptedRender) else "rejected"
        # Public diagnostics contain stable codes, not paths, raw records or subprocess output.
        code = "capture_cancelled" if status == "cancelled" else "capture_failed_review_private_log"
        owned_lease = CaptureSession.objects.filter(pk=session_id, lease_token=token).update(
            status=status, lease_token=""
        )
        if owned_lease:
            ProcessingJob.objects.filter(pk=job_id).update(status=status, error_code=code)
        directory = private_path(f"phase32/sessions/{session_id}/runs/{token}")
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "failure.json").write_text(
            json.dumps({"type": type(error).__name__, "detail": str(error)})
        )
        return {"status": status, "error_code": code}
