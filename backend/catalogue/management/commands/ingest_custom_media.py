from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from catalogue.models import MediaAsset
from catalogue.providers import CustomDatasetProvider


class Command(BaseCommand):
    help = "Copy/verify authorised institution MP4s after separate licence and terms reviews."

    def add_arguments(self, parser):
        parser.add_argument("dataset")
        parser.add_argument("--input-root", type=Path, required=True)

    def handle(self, *args, **options):
        provider = CustomDatasetProvider()
        assets = MediaAsset.objects.filter(
            variant__entry__dataset__slug=options["dataset"],
            variant__entry__dataset__provider="custom",
        )
        count = 0
        for asset in assets:
            row = asset.variant.raw_metadata
            references = {item.get("reference") for item in asset.licence.evidence}
            if row["permission_reference"] not in references:
                raise CommandError("Recording permission does not match the reviewed written grant")
            provider.ingest_recording(
                asset, options["input_root"] / row["file"], options["input_root"]
            )
            count += 1
        self.stdout.write(f"Verified {count} authorised local recordings")
