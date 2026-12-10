from pathlib import Path

from django.core.management.base import BaseCommand

from catalogue.models import MotionAsset
from catalogue.motion_provider import PrecomputedMotionProvider


class Command(BaseCommand):
    help = "Ingest a locally authorised motion payload; no rights are granted by this command"

    def add_arguments(self, parser):
        parser.add_argument("asset_id", type=int)
        parser.add_argument("path", type=Path)
        parser.add_argument("--input-root", required=True, type=Path)

    def handle(self, *args, **options):
        asset = MotionAsset.objects.select_related("dataset__media_licence", "licence").get(
            pk=options["asset_id"]
        )
        PrecomputedMotionProvider().ingest_local(
            asset, options["path"], authorized_root=options["input_root"]
        )
        self.stdout.write(
            f"Stored {asset.source_id}: {asset.verification}; linguistic status not validated"
        )
