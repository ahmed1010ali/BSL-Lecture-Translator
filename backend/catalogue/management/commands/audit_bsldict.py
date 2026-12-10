import json

from django.core.management.base import BaseCommand, CommandError

from catalogue.media import audit_links, database_audit
from catalogue.models import Dataset


class Command(BaseCommand):
    help = (
        "Measure imported BSLDict data; optionally HEAD-check up to 100 pilot references. "
        "Never downloads videos."
    )

    def add_arguments(self, parser):
        parser.add_argument("--check-links", type=int, default=0)
        parser.add_argument("--allow-host", action="append", default=[])

    def handle(self, *args, **options):
        try:
            dataset = Dataset.objects.get(slug="bsldict-v1")
            if options["check_links"]:
                if not options["allow_host"]:
                    raise CommandError("Explicit public --allow-host values are required")
                audit_links(
                    dataset, limit=options["check_links"], allowed_hosts=options["allow_host"]
                )
        except Dataset.DoesNotExist as exc:
            raise CommandError("Import the real metadata first") from exc
        self.stdout.write(json.dumps(database_audit(dataset), ensure_ascii=False, indent=2))
