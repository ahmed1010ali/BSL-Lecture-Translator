import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils.dateparse import parse_datetime

from catalogue.http import file_sha256
from catalogue.models import Decision, MediaAsset, MotionAsset


class Command(BaseCommand):
    help = "Record contractual acceptance for named assets; grants no copyright/privacy rights."

    def add_arguments(self, parser):
        parser.add_argument("path", type=Path)
        parser.add_argument("--attest-authorised-review", action="store_true")
        parser.add_argument("--asset-kind", choices=["video", "motion"], default="video")

    def handle(self, *args, **options):
        if not options["attest_authorised_review"]:
            raise CommandError("Written authorised acceptance required")
        data = json.loads(options["path"].read_text())
        path = (options["path"].parent / data["evidence_file"]).resolve()
        date = parse_datetime(data["verified_at"])
        if (
            not date
            or not data["reviewer"]
            or not data["reference"]
            or data["decision"] not in Decision.values
            or file_sha256(path) != data["evidence_sha256"]
        ):
            raise CommandError("Acceptance requires exact evidence, reviewer and date")
        model = MotionAsset if options["asset_kind"] == "motion" else MediaAsset
        assets = model.objects.filter(pk__in=data["asset_ids"])
        if assets.count() != len(set(data["asset_ids"])):
            raise CommandError("Unknown asset IDs")
        assets.update(
            terms_status=data["decision"],
            terms_evidence=f"{data['reference']} (SHA-256: {data['evidence_sha256']})",
            terms_reviewer=data["reviewer"],
            terms_verified_at=date,
        )
        self.stdout.write("Recorded named-asset acceptance; privacy/copyright grants unchanged")
