"""Reconcile durable DB work after broker loss or an expired worker lease."""

import json
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from studio.models import StudioRender
from studio.tasks import run_render


class Command(BaseCommand):
    help = (
        "List stale/unqueued studio work; "
        "--resubmit explicitly requeues it using verified checkpoints"
    )

    def add_arguments(self, parser):
        parser.add_argument("--resubmit", action="store_true")

    def handle(self, *args, **options):
        expired = timezone.now() - timedelta(minutes=2)
        candidates = StudioRender.objects.filter(job__cancel_requested=False).filter(
            Q(job__status="queued") | Q(job__status="running", heartbeat__lt=expired)
        )
        for pk in candidates.values_list("pk", flat=True):
            with transaction.atomic():
                render = StudioRender.objects.select_for_update().select_related("job").get(pk=pk)
                if (
                    render.job.cancel_requested
                    or render.job.status not in ("queued", "running")
                    or (
                        render.job.status == "running"
                        and render.heartbeat
                        and render.heartbeat >= expired
                    )
                ):
                    continue
                if options["resubmit"]:
                    render.lease_token = ""
                    render.save(update_fields=["lease_token"])
                    render.job.status = "queued"
                    render.job.error_code = "recovered_after_worker_or_broker_loss"
                    render.job.save(update_fields=["status", "error_code"])
                    transaction.on_commit(lambda identifier=str(pk): run_render.delay(identifier))
                self.stdout.write(
                    json.dumps({"render_id": str(pk), "resubmitted": options["resubmit"]})
                )
