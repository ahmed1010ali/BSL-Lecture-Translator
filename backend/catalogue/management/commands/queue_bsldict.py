from django.core.management.base import BaseCommand

from catalogue.tasks import import_metadata


class Command(BaseCommand):
    help = "Queue the pinned, local normalized metadata import through Celery; no remote downloads."

    def handle(self, *args, **options):
        result = import_metadata.delay()
        self.stdout.write(f"Queued dataset metadata import: {result.id}")
