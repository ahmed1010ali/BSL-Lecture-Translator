import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from catalogue.bsldict import import_bsldict, select_pilot


class Command(BaseCommand):
    help = (
        "Import inspected BSLDict converter JSON with resumable batch checkpoints. "
        "No video downloads."
    )

    def add_arguments(self, parser):
        parser.add_argument("path", type=Path)
        parser.add_argument("--pilot-limit", type=int, default=100)

    def handle(self, *args, **options):
        try:
            dataset = import_bsldict(options["path"])
            pilot = select_pilot(dataset, options["pilot_limit"])
        except (ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            json.dumps(
                {
                    "dataset": dataset.slug,
                    "cursor": dataset.import_cursor,
                    "complete": dataset.import_complete,
                    "pilot_labels": pilot,
                }
            )
        )
