"""Explicit recovery for stale capture leases; current grants remain mandatory."""

import json
from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from studio.capture.rights import require_capture
from studio.capture.tasks import run_capture
from studio.models import CaptureSession


class Command(BaseCommand):
    help = "Requeue stale capture jobs after rights/file checks; preserve completed output"

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(minutes=2)
        count = 0
        for pk in CaptureSession.objects.filter(status__in=("queued", "running")).values_list(
            "pk", flat=True
        )[:100]:
            with transaction.atomic():
                session = (
                    CaptureSession.objects.select_for_update(of=("self",))
                    .select_related("job", "avatar", "authorisation__licence")
                    .get(pk=pk)
                )
                if (
                    not session.job_id
                    or session.job.status not in ("queued", "running")
                    or (session.heartbeat or session.job.updated_at) > cutoff
                ):
                    continue
                try:
                    require_capture(session, extracting=True, verify_file=True)
                except (PermissionDenied, FileNotFoundError, ValueError):
                    session.status, session.lease_token = "rejected", ""
                    session.save(update_fields=["status", "lease_token"])
                    session.job.status = "rejected"
                    session.job.error_code = "capture_recovery_rights_or_input_denied"
                    session.job.save(update_fields=["status", "error_code", "updated_at"])
                    continue
                session.status, session.lease_token, session.heartbeat = "queued", "", None
                session.save(update_fields=["status", "lease_token", "heartbeat"])
                transaction.on_commit(
                    lambda sid=str(pk), jid=str(session.job_id): run_capture.delay(sid, jid)
                )
                count += 1
        self.stdout.write(json.dumps({"stale_capture_jobs_requeued": count}))
