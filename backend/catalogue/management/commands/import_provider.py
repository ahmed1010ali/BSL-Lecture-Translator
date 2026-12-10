from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from catalogue.bslcorpus import seed_corpus_licences
from catalogue.models import Licence
from catalogue.providers import PROVIDERS


class Command(BaseCommand):
    help = "Import a reviewed provider manifest; never discovers or downloads restricted media."

    def add_arguments(self, parser):
        parser.add_argument("provider", choices=PROVIDERS)
        parser.add_argument("path", type=Path)
        parser.add_argument("--metadata-licence")
        parser.add_argument("--media-licence")
        parser.add_argument("--motion-licence")

    def handle(self, *args, **options):
        provider = PROVIDERS[options["provider"]]()
        try:
            if provider.key == "bsldict":
                dataset = provider.import_metadata(options["path"])
            else:
                data = provider.discover_metadata(options["path"])
                if provider.key == "bslcorpus":
                    metadata, media = seed_corpus_licences(data["provenance"]["open_terms_sha256"])
                else:
                    metadata = Licence.objects.get(key=options["metadata_licence"])
                    media = Licence.objects.get(key=options["media_licence"])
                licences = {"metadata_licence": metadata, "media_licence": media}
                if provider.key in {"precomputed", "signverse"}:
                    licences["motion_licence"] = Licence.objects.get(key=options["motion_licence"])
                dataset = provider.import_metadata(options["path"], **licences)
        except (ValueError, OSError, KeyError, Licence.DoesNotExist) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            f"Imported {dataset.slug}: {dataset.import_cursor} source records; no video download"
        )
