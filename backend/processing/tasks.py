"""Durable checkpointed synthetic validation; no translation or human motion processing."""

from celery import shared_task
from django.db import transaction

from .jobs import input_digest
from .models import ProcessingJob
from .transcripts import parse_transcript


@shared_task(name="processing.validate_synthetic", time_limit=120)
def validate_synthetic_job(job_id, chunk_size=10):
    if not 1 <= chunk_size <= 100:
        raise ValueError("Invalid checkpoint batch size")
    with transaction.atomic():
        job = ProcessingJob.objects.select_for_update().get(pk=job_id)
        if job.kind != "synthetic_transcript_validation":
            raise ValueError("Only synthetic technical jobs implemented")
        if job.status in {"succeeded", "cancelled"}:
            return {"status": job.status, "checkpoint": job.checkpoint}
        if input_digest(job.input_data) != job.input_sha256:
            job.status, job.error_code = "failed", "input_checksum_mismatch"
            job.save()
            return {"status": job.status, "checkpoint": job.checkpoint}
        job.attempts += 1
        job.status = "running"
        job.save()
    while True:
        with transaction.atomic():
            job = ProcessingJob.objects.select_for_update().get(pk=job_id)
            if job.cancel_requested:
                job.status = "cancelled"
                job.save()
                break
            end = min(job.checkpoint + chunk_size, len(job.input_data))
            try:
                parsed = [
                    parse_transcript(item["text"], item["format"])
                    for item in job.input_data[job.checkpoint : end]
                ]
            except (ValueError, KeyError, TypeError, AttributeError):
                job.status, job.error_code = "failed", "invalid_transcript"
                job.save()
                break
            job.result += parsed
            job.checkpoint = end
            job.error_code = ""
            job.status = "succeeded" if end == len(job.input_data) else "running"
            job.save()
            if job.status == "succeeded":
                break
    return {"status": job.status, "checkpoint": job.checkpoint}
