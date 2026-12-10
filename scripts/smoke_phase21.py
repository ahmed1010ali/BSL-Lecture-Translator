"""Run inside the migrated backend: real PostgreSQL, Redis/Celery and public metadata API."""

import json
import os
from io import StringIO
from urllib.request import urlopen

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.models import Dataset, MediaAsset, Usage  # noqa: E402
from catalogue.rights import require_operation  # noqa: E402
from django.core.exceptions import PermissionDenied  # noqa: E402
from django.core.management import call_command  # noqa: E402
from processing.jobs import create_synthetic_job  # noqa: E402
from processing.tasks import validate_synthetic_job  # noqa: E402


def main():
    dataset = Dataset.objects.get(slug="bslcorpus-open-audit")
    assert dataset.entries.count() == 9 and dataset.import_complete
    assets = MediaAsset.objects.filter(variant__entry__dataset=dataset)
    assert assets.count() == 9 and assets.filter(is_pilot=True).count() == 3
    assert len(dataset.audit["candidate_lexical_prompts"]) == 20
    assert not assets.exclude(local_path="").exists()
    for asset in assets.select_related("variant__entry__dataset__media_licence", "licence"):
        for use in (Usage.DOWNLOAD, Usage.MOTION, Usage.TRAINING, Usage.AVATAR_DISTRIBUTION):
            try:
                require_operation(asset, use)
            except PermissionDenied:
                continue
            raise AssertionError("Uncleared Corpus file was allowed")
    output = StringIO()
    call_command("download_pilot", dataset=dataset.slug, limit=3, stdout=output)
    assert json.loads(output.getvalue()) == {"verified": 0, "blocked": 3, "failed": 0}
    print("PASS real PostgreSQL: 9 source sessions, 20 candidate prompts, 3 narrative references")
    print("PASS original/AI/derivative operations denied; all 3 pilot retrievals blocked")
    data = [{"text": "Synthetic checkpoint test", "format": "txt"}] * 23
    job = create_synthetic_job(data)
    result = validate_synthetic_job.delay(str(job.pk), chunk_size=7).get(timeout=30)
    job.refresh_from_db()
    assert result == {"status": "succeeded", "checkpoint": 23} and len(job.result) == 23
    again = validate_synthetic_job.delay(str(job.pk)).get(timeout=30)
    assert again == result
    cancelled = create_synthetic_job(data)
    cancelled.cancel_requested = True
    cancelled.save()
    assert validate_synthetic_job.delay(str(cancelled.pk)).get(timeout=30)["status"] == "cancelled"
    print("PASS real Celery/Redis/PostgreSQL: 23-item checkpoint job, repeat and cancellation")
    for path in ("/api/catalogue/datasets/", "/api/catalogue/search/?q=address&provider=bsldict"):
        with urlopen("http://127.0.0.1:8000" + path, timeout=10) as response:
            payload = json.load(response)
        assert payload.get("datasets") or payload.get("results")
    print("PASS real HTTP: multi-provider statistics and BSLDict dictionary search")


if __name__ == "__main__":
    main()
