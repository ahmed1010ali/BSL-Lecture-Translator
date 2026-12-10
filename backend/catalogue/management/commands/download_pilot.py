import json
import urllib.error
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError

from catalogue.http import DownloadError, PublicClient
from catalogue.media import download_asset
from catalogue.models import MediaAsset


class Command(BaseCommand):
    help = (
        "Download at most 100 rights-cleared pilot videos; unknown or prohibited "
        "permissions deny all network work."
    )

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--allow-host", action="append", default=[])
        parser.add_argument("--dataset", default="bsldict-v1")

    def handle(self, *args, **options):
        if not 1 <= options["limit"] <= 100:
            raise CommandError("Limit must be 1–100")
        client = PublicClient(
            options["allow_host"],
            state_path=Path(settings.MEDIA_ASSET_ROOT) / "http-cooldowns.json",
        )
        counts = {"verified": 0, "blocked": 0, "failed": 0}
        for asset in (
            MediaAsset.objects.filter(
                is_pilot=True, variant__entry__dataset__slug=options["dataset"]
            )
            .select_related("licence", "variant__entry__dataset__media_licence")
            .order_by("id")[: options["limit"]]
        ):
            try:
                download_asset(asset, client)
                counts["verified"] += 1
            except PermissionDenied:
                counts["blocked"] += 1
            except urllib.error.HTTPError as exc:
                counts["failed"] += 1
                if exc.code == 429:
                    break
            except (DownloadError, OSError):
                counts["failed"] += 1
        self.stdout.write(json.dumps(counts))
